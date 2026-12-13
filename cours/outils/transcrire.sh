#!/usr/bin/env bash
# Lance la transcription en exposant les bibliothèques CUDA du venv.
cd "$(dirname "$0")/.."
SP=$(outils/.venv/bin/python -c 'import site;print(site.getsitepackages()[0])')
export LD_LIBRARY_PATH="$SP/nvidia/cublas/lib:$SP/nvidia/cudnn/lib:${LD_LIBRARY_PATH:-}"
exec outils/.venv/bin/python -I outils/transcrire.py "${1:-sources/audio}" "${2:-transcriptions}"
