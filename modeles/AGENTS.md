# Consignes des workers OpenCode

Tu es un worker piloté par un superviseur (Claude Code). Ce fichier est lu par OpenCode ; Claude, lui, lit `CLAUDE.md`.

## Le projet en bref
<À compléter : une ou deux phrases sur le projet, où est le code, comment lancer un test ciblé.>

## Règles
- Fais **uniquement** la tâche demandée, dans les fichiers indiqués. Pas de refactorisation autour, pas de « bonus ».
- Code et commentaires dans la langue et le style du fichier voisin.
- Tests : cible toujours un fichier précis ; ne lance pas toute la suite.
- Ne commite jamais, ne pousse jamais, n'installe aucun paquet.
- Ne lis ni ne copie aucune donnée personnelle ni aucun secret (`.env`, clés, jetons).
- Si la tâche est ambiguë, impossible ou demande de sortir du périmètre : arrête-toi et explique-le en une ligne.

## Réponse finale
Courte : fichiers modifiés (ou résultat demandé), résultat des tests, doutes éventuels. 10 lignes maximum.
