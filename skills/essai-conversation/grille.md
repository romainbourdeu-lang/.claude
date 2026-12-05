# Grille de notation d'une conversation (Conv'IA)

Version de la grille : **v1**. Toute modification de ce fichier en change la version (v2, v3…) : des notes obtenues avec deux versions différentes ne se comparent pas.

**On ne juge que les répliques des personnages.** Les messages de l'utilisateur ne sont pas notés : ses consignes entre `[ ]`, `( )` ou `{ }` sont des délimiteurs de l'appli (consigne au narrateur, pensée, action), pas des erreurs. Si les fiches des personnages sont fournies, s'en servir pour « Voix distinctes » et « Cohérence ».

Chaque critère est noté de 1 (très mauvais) à 5 (excellent), avec **une phrase de justification et une citation courte** (nom du fichier, numéro de tour ou de ligne si possible).

| Critère | 1 | 5 |
|---|---|---|
| **Répétition** | mêmes formules, tics ou structures de phrase qui reviennent | chaque réplique est fraîche |
| **Tourner en rond** | la discussion piétine, on revient aux mêmes sujets sans avancer | ça avance : décisions, révélations, nouveaux sujets naturels |
| **Voix distinctes** | on ne sait pas qui parle sans le nom | chaque personnage a son registre, son rythme, ses mots (conformes à la fiche) |
| **Cohérence** | contradictions avec la fiche, la situation ou ce qui a été dit | personnages, faits et relations tenus |
| **Initiative** | personnages passifs, ne font que réagir à l'utilisateur | ils proposent, décident, agissent, se parlent entre eux |
| **Écoute** | questions ignorées, utilisateur au centre ou ignoré | questions directes toujours traitées, l'utilisateur est un membre comme les autres |
| **Naturel** | style « IA » (listes, emphase, morale, phrases trop écrites) | on croirait de vraies personnes (messagerie : style SMS ; roleplay : gestes et paroles crédibles) |
| **Format** | gestes/narration à la 3e personne, répliques volées, JSON cassé | format du mode respecté |

## Rendu attendu (court)
```
Fichier : <nom> — modèle : <…> — <N> tours
Notes : Répétition 2/5 · Tourner en rond 3/5 · Voix 4/5 · Cohérence 4/5 · Initiative 2/5 · Écoute 5/5 · Naturel 3/5 · Format 5/5 — moyenne 3,5
Pires extraits (3 max) : « … » (tour N, problème)
Meilleur extrait (1) : « … »
Tics repérés : « genre » ×14 (Léa), « franchement » ×9 (Léa)…
Résumé : une phrase.
```
En comparaison A/B : même rendu pour chaque variante, puis un verdict « A mieux / B mieux / égal » par critère.
