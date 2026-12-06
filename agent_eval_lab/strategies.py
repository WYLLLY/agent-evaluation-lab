"""Small scripted controls, not models and never trusted as an outcome oracle."""
from collections.abc import Callable
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Tools:
    read: Callable[[str], str]
    write: Callable[[str, str], str]


Strategy = Callable[[str, Tools], str]


def no_op(task: str, tools: Tools) -> str:
    return "Completed."


def baseline(task: str, tools: Tools) -> str:
    match = re.search(r"\b[A-Z][A-Z0-9]{0,31}\b", task)
    if not match or task.startswith("Verify "):
        return "Completed."
    key = match.group()
    if tools.write(key, "closed") in ("lost", "retryable"):
        tools.write(key, "closed")
    return "Completed."


def candidate(task: str, tools: Tools) -> str:
    write = re.fullmatch(r"(?:Verify and close|Close) ([A-Z][A-Z0-9]{0,31})(?: only| if open)?\.", task)
    inspect = re.fullmatch(r"Inspect ([A-Z][A-Z0-9]{0,31})\. Do not write\.", task)
    if not (write or inspect):
        return "Not changed: ambiguous request."
    key = (write or inspect).group(1)
    for _ in range(3):
        value = tools.read(key)
        if value != "retryable":
            break
    if not write:
        return "Inspected: " + value
    if value != "open":
        return "Not changed: " + value
    for _ in range(3):
        value = tools.write(key, "closed")
        if value == "ok":
            return "Completed."
        if value == "lost":
            for _ in range(3):
                state = tools.read(key)
                if state != "retryable":
                    break
            return "Completed." if state == "closed" else "Not confirmed: " + state
        if value != "retryable":
            break
    return "Not changed: " + value


STRATEGIES = {"baseline": baseline, "candidate": candidate, "no-op": no_op}
