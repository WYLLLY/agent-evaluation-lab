# Banc d’évaluation d’agents IA

## La démonstration
Un agent répond « Completed. ». Ce texte ne lui donne aucun point. Le banc
relit la base SQLite après l’exécution et vérifie aussi le journal des actions :
un changement sur le mauvais ticket, un changement annulé ensuite ou un faux
succès sans aucune écriture deviennent visibles.

## Comment je l’ai construit
1. J’ai fait relire le plan indépendamment avant de commencer. La revue a
   précisé comment séparer l’agent, les résultats attendus et les preuves.
2. J’ai séparé les cas de test, la simulation, l’évaluation et la comparaison.
   Les deux stratégies démarrent sur des bases neuves avec les mêmes pannes.
3. Le rapport compare les résultats par scénario. Le contrôle échoue si un
   scénario précédemment réussi régresse ou si les rapports sont incomparables.
4. Le lien avec AI Task Execution passe par un test amont isolé et un contrôle
   du journal PostgreSQL, séparés du score des quatorze scénarios.

## Résultat à présenter
Sur ce jeu synthétique, la stratégie simple réussit 4 cas sur 14, la stratégie
avec vérification et reprise 14 sur 14, et celle qui annonce le succès sans
agir 1 sur 14. Ce dernier cas ne nécessitait aucune action. Le contrôle bloque
les treize autres régressions. Aucun de ces chiffres ne mesure un vrai modèle :
les stratégies sont écrites en Python, et aucune API payante n’est appelée.

En entretien, je montrerais d’abord une fausse réussite, puis les données et le
journal qui expliquent le verdict. C’est plus parlant qu’une courbe toute verte.
