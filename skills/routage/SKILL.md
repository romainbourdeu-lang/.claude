---
name: routage
description: "Quoi confier à Gemini, à OpenCode, à Haiku ou à Sonnet pour économiser les tokens. À charger avant de déléguer."
---

# Routage des tâches

Commande courte : la lancer directement (un agent coûte environ 15 000 tokens au démarrage). Sinon, le premier qui sait faire :

| À qui | Quoi | Comment |
|---|---|---|
| **Gemini** (clé API) | Résumer ou interroger un long fichier ou journal ; recherche web | `gemini_summarize.py`, `web_research.py` (skills `gemini-…`) |
| **OpenCode** (gratuit) | Chercher ou lister dans le code, renommer, texte répétitif, test simple sur un modèle existant | `ow`, `ow --rw` (skill `opencode-worker`) ; relire le diff |
| **Haiku**, effort low | Plusieurs étapes simples : tests et lecture des échecs, captures, état de PCD, documentation mécanique | `code-explorer`, `test-runner`, `verif-visuel`, `verif-pcd`, `doc-writer` |
| **Sonnet** | Code, bug difficile, relecture, sécurité | `implementer`, `debugger`, `reviewer`, `relecteur-securite` |

- La session principale conçoit, décide et vérifie. Jamais de sous-agent Opus sans l'accord de Romain.
- Connexion, accès, mails, jetons, fichiers reçus, `pcd/` : `relecteur-securite` en plus de `reviewer`, et jamais OpenCode.
- Petit sujet : ni plan ni chef. Une seule passe de relecture. Pas deux agents qui écrivent les mêmes fichiers.
- Rapports courts. Ne pas refaire ce qu'un agent a vérifié, sauf le diff d'un worker gratuit.
- **Gemini et OpenCode : code et données fictives seulement.** Jamais de mail, document, jeton ni `.env`.

## Dans un projet claude.ai (cloud)
Le sous-module n'est pas chargé : ni skills, ni agents, ni hooks. Au besoin : `git submodule update --init .claude`, puis lire
seulement le fichier utile. Pour un agent, lancer un sous-agent `haiku` ou `sonnet` avec la consigne de `agents/<nom>.md`,
un seul à la fois. Pas de pile ni de chef de chantier.
- Gemini : résumés seulement (la recherche passe par DuckDuckGo, bloqué : utiliser WebSearch). Il faut la clé, posée par
  Romain dans les réglages de l'environnement, et `pip install google-genai`. Clé posée en secret réseau : lancer avec
  `GEMINI_API_KEY=factice`.
- OpenCode : seulement si `opencode.ai` et `models.dev` sont autorisés. `npm i -g opencode-ai`, puis
  `python3 -I .claude/opencode-tools/gen_config.py`. Sinon, Haiku.

## Sur les PC de Romain seulement
- Travaux longs ou parallèles : la pile (lire `pile.md`, à côté).
- Gros sujet : plan validé, puis `chef-de-chantier` (4 tâches au plus), `architect-reviewer` à la fin.
- `agy` : ne pas utiliser. `Explore`, `Plan`, `general-purpose`, `claude`, `fork` sont bloqués.
