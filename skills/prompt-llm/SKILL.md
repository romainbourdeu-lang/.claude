---
name: prompt-llm
description: "Liste de contrôle pour modifier les prompts du LLM de Conv'IA (règles, fiche, requête d'un tour, fils, résumés, mode Histoire) sans casser le cache, les pensées privées ni le format, et outil pour voir le prompt réellement envoyé. À charger avant toute modification de src/domain/prompt/, conversation/thread.ts, memory/ ou des consignes envoyées au modèle."
---

# Modifier un prompt sans casser l'existant

## Voir ce qui part vraiment au modèle (sans GPU)
```bash
npx vitest run -c vitest.outils.config.ts                      # messagerie, 2 messages types
DUMP_FORMAT=roleplay DUMP_MESSAGES="msg 1|msg 2" npx vitest run -c vitest.outils.config.ts
```
- Un fichier par appel au LLM : `tests/llm/out/prompts/NN-<type>.txt` (`tour-message`, `tour-scene`, `json-…`, `libre-<début de la consigne>`).
- `index.txt` : taille (~tokens) de chaque appel et **part du préfixe commun** entre deux tours. Elle doit rester haute (les tours d'un même message utilisateur partagent ~100 %) ; une baisse signale qu'un élément propre au locuteur a été placé trop tôt.
- Comparer avant/après : copier le dossier avant la modification, puis `diff -r`.
- Les réponses factices des appels sans schéma ne sont pas du JSON valide : le moteur peut relancer ; seuls les prompts comptent.

## Liste de contrôle
1. **Préfixe commun** (`src/domain/prompt/turn.ts`) : 1 message système + 1 message utilisateur. Règles, situation, présents et historique d'abord, **identiques pour tous les personnages** ; rien de propre au locuteur avant l'historique. Vérifier avec `index.txt`.
2. **Gabarits Mistral** : alternance stricte user/assistant, pas deux messages du même rôle à la suite.
3. **Pensées privées** : jamais dans le prompt d'un autre personnage, ni dans les fils, ni dans les résumés partagés. Les tests existants le vérifient : les lancer.
4. **Sortie structurée** : `MESSAGE_SCHEMA` / `ROLEPLAY_SCHEMA` (`turn.ts`) ; toute nouvelle clé doit être lue par `engine.ts` et prévue dans le faux client des tests. Penser à `responseBudget` / `maxTokensFor` (réponse coupée sinon).
5. **Constantes** de comportement (seuils, probabilités, tailles) dans `src/domain/director/tuning.ts`, commentées.
6. **Un seul emplacement LLM** : chaque appel en plus retarde les réponses (point ouvert : latence). Mesurer avant d'ajouter un appel ; toute tâche de fond doit accepter un `AbortSignal`.
7. **Français** : consignes en français, exemples en français ; le modèle imite le style des consignes (pas de listes ni d'emphase si on n'en veut pas dans les réponses).
8. **Tests** : mettre à jour `src/domain/prompt/*.test.ts` (dont `turn.test.ts`) et vérifier `rtk vitest run` + `rtk tsc -b` (agent `test-runner`).
9. **Banc** si le comportement change : skill `essai-conversation` (niveau 1 au minimum, niveau 2-3 pour une vraie amélioration), sur Cydonia IQ3_M.

## Où sont les prompts
- `prompt/system.ts` (règles), `prompt/sheet.ts` (fiche → texte), `prompt/levels.ts`, `prompt/turn.ts` (requête d'un tour, schémas, budgets).
- `conversation/thread.ts` (fils local et général, envies), `memory/` (résumé roulant, fermeture, humeurs), `images/prompts.ts` (prompts d'image écrits par le LLM).
