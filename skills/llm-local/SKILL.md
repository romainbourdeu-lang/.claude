---
name: llm-local
description: "Démarrer, vérifier et arrêter un modèle de langage local pour les tests de Conv'IA (Rocinante dans WSL, Cydonia sous Windows) avec scripts/llm.sh. À utiliser avant tout test réel, simulation ou essai de prompt sur un vrai modèle."
allowed-tools: Bash(scripts/llm.sh *)
---

# Modèle local de test

## Commandes
```bash
scripts/llm.sh up rocinante [ctx=8192] [port=8089]   # Rocinante-X 12B, dans WSL, tout sur le GPU (~26 tok/s, prêt en ~70 s)
scripts/llm.sh up cydonia-iq3 [ctx] [port]           # Cydonia 24B IQ3_M, sous Windows, en partie en RAM (~10 tok/s, prêt en ~30 s)
scripts/llm.sh up cydonia                            # Cydonia 24B IQ4_XS (plus lent, à éviter sauf comparaison)
scripts/llm.sh up <chemin .gguf>                     # /mnt/… → WSL ; C:\… ou D:\… → Windows
scripts/llm.sh status                                # modèle, santé, VRAM
scripts/llm.sh url                                   # pour LLAMA_URL=$(scripts/llm.sh url)
scripts/llm.sh down                                  # arrêt par PID du serveur lancé par le script
```
Réglé comme l'appli : `-np 1`, `-fa on`, `--jinja`, cache KV `q8_0`, `--fit on`. `EXTRA_ARGS="…"` pour des options en plus (samplers, etc.). État dans `tests/llm/out/llm-server.state`, journal WSL dans `tests/llm/out/llm-server.log`, journal Windows dans `/mnt/c/Users/<utilisateur Windows>/ConvIA-bench/server-test.log`.

## Ensuite
- Tests réels : `LLAMA_URL=$(scripts/llm.sh url) LLAMA_CTX=8192 npm run test:llm` (ou un fichier précis).
- Appel direct : `curl -s $(scripts/llm.sh url)/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[…],"max_tokens":200}'` ; la réponse contient `timings.predicted_per_second`.
- **Toujours `scripts/llm.sh down` à la fin**, même après un échec : la VRAM (12 Go) ne supporte qu'un modèle, et les images ont besoin de toute la VRAM.

## Règles
- Un seul serveur à la fois. Le script refuse de démarrer si un `llama-server` tourne déjà ; si c'est `llama-server.exe` sous Windows, c'est sans doute l'appli de l'utilisateur : **ne jamais l'arrêter**, attendre ou lui demander.
- Jamais `pkill -f`, jamais `Stop-Process -Name` : arrêt par PID uniquement (le script le fait).
- Modèles en lecture seule (`C:\ConvIA\models`). Bancs : Cydonia IQ3_M et Rocinante, jamais Mistral Nemo.
- Pour un banc complet avec mesures de VRAM et RAM, préférer `tests/llm/bench/run-model-win.sh` / `run-groupe.sh` (skill `banc`).
- Choix du modèle pour itérer vite : Rocinante (2,5 × plus rapide) pour mettre au point ; Cydonia IQ3_M (modèle de l'utilisateur) pour juger le résultat.
