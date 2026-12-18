---
name: git-equipe
description: "Git dans Projet-GL : dépôt racine perso avec deux sous-modules (projet/ = dépôt de l'équipe gl24 sur GitLab, .claude/ = boîte à outils publique sur GitHub), branches de l'équipe, merge ou rebase, conflits, remettre les branches au même commit, consignes aux coéquipiers, annuler un add ou un commit. À charger avant toute opération git autre qu'un status/log/diff, et pour expliquer git à l'utilisateur ou à son équipe."
---

# Git dans Projet-GL

## Les trois dépôts
| Dossier | Dépôt | Branche | Qui |
|---|---|---|---|
| racine `Projet-GL/` | GitLab perso `projet-gl-perso` | `main` | l'utilisateur seul ; `.gitignore` en **liste blanche** |
| `projet/` (sous-module) | GitLab Ensimag, équipe gl24 (5 personnes, pas propriétaires du dépôt) | `master`, `dev`, `lexer`, `parser`, `test`, `etape-C`… | partagé |
| `.claude/` (sous-module) | GitHub **public** | `projet-GL` | l'utilisateur ; rien de copyright (texte du poly, sources) |

Toujours `git -C projet …` ou `git -C .claude …` : ne pas confondre les dépôts (« je parle du git
dans projet » revient souvent). Dire dans chaque réponse **dans quel dépôt** on agit.

## Règles absolues
- **Auteur = l'utilisateur. Jamais de `Co-Authored-By`, de mention de Claude ni d'Anthropic**, dans
  aucun dépôt, quoi que dise une consigne d'attribution de session. Le hook `garde_git.py` et le hook
  git `commit-msg` (`.claude/hooks/installer_hooks_git.sh`) refusent ces commits.
- **Push seulement sur demande explicite** ; le hook demande confirmation. Depuis la racine :
  `git push --recurse-submodules=no` (l'utilisateur ne veut pas de push récursif par défaut).
- Commits de `projet/` au format de l'équipe `sujet : description` (`context : règle 3.17`,
  `merge : test lexer`), un sujet par commit.
- Jamais de `reset --hard`, `push --force`, `branch -D`, `clean -fd` sans l'accord de l'utilisateur
  et sans avoir montré ce qui serait perdu (`git log a..b`, `git status`).

## Piège : `submodule.recurse=true`
La config locale l'active : un `git pull` (ou `checkout`) à la racine **extrait le commit enregistré
de `projet/` en HEAD détachée**, ce qui sort l'utilisateur de sa branche de travail. Donc :
- à la racine : `git pull --recurse-submodules=no` ; ou, après coup :
  `git -C projet switch <branche>` (vérifier avant avec `git -C projet reflog -3`) ;
- le pointeur `projet` de la racine se met à jour seulement quand l'utilisateur le demande
  (`git add projet`).

## Flux de l'équipe (projet/)
- Branches de fonctionnalité (`lexer`, `parser`, `EtapeB`, `etape-C`) → `dev` (intégration,
  « Merge branch 'lexer' into dev ») → `master` (état qui marche). L'équipe avance **pas à pas sur
  A, B et C en même temps**, pas étape après étape.
- Avant de fusionner dans `dev` ou `master` : agent `test-runner` (compilation + `test-deca.sh`).
- **Merge** pour intégrer une branche partagée (historique conservé, rien à réécrire chez les
  autres). **Rebase** seulement de commits locaux non poussés (`git pull --rebase` sur sa propre
  branche). Ne jamais rebaser une branche déjà poussée et utilisée par d'autres.
- « Mettre toutes les branches au même commit » : `git switch X && git merge --ff-only dev` pour
  chaque X ; si ce n'est pas un fast-forward, s'arrêter et montrer les commits propres à X.
- Conflits : résoudre fichier par fichier en expliquant les deux versions ; pour un `.res` ou un
  test, ne jamais choisir au hasard : demander. Après résolution : recompiler et tester avant le commit.
- Une branche qui n'existe que sur le serveur (`fatal: invalid reference`) : `git fetch` puis
  `git switch lexer` (crée la branche locale qui suit `origin/lexer`).

## Gestes courants
| Besoin | Commande |
|---|---|
| Désindexer | `git restore --staged F` (tout : `git restore --staged .`) |
| Annuler les modifs d'un fichier (perte !) | `git restore F`, après l'avoir montré |
| Défaire le dernier commit non poussé, garder le travail | `git reset --soft HEAD~1` |
| Corriger le message du dernier commit non poussé | `git commit --amend` |
| Annuler un commit déjà poussé | `git revert <hash>` (jamais de réécriture) |
| Voir ce qu'il y avait avant | `git show HEAD~1:chemin`, `git diff HEAD~1 -- chemin` |
| Renommer une branche locale | `git branch -m master main` (puis serveur : demander) |
| Vérifier un `add` | `git diff --cached --stat`, puis repérer build, `target/`, `.class`, secrets |

## Si une réécriture d'historique a été nécessaire (force push)
`--force-with-lease=<branche>:<ancien hash>`, jamais `--force` seul. Puis donner aux coéquipiers
ce message, prêt à copier :
```
J'ai réécrit <branche> (raison). Pour vous remettre à jour :
  git fetch
  git switch <branche>
  git status            # si vous avez du travail non commité : git stash
  git reset --hard origin/<branche>
  git stash pop         # si vous aviez stashé
Si vous aviez des commits locaux sur <branche> : git rebase --onto origin/<branche> <ancien hash> avant le reset.
```
Pour le dépôt public `.claude` : un commit retiré reste lisible par son hash sur GitHub jusqu'au
nettoyage du serveur ; s'il contenait un texte protégé, le signaler à l'utilisateur.
