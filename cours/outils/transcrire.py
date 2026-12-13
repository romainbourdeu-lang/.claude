#!/usr/bin/env python3
"""Transcrit des MP3 de cours avec faster-whisper (GPU, sinon CPU).

Usage : outils/.venv/bin/python -I outils/transcrire.py sources/audio transcriptions
Produit pour chaque fichier X.mp3 : X.srt, X.txt (horodaté par paragraphe, ~60 s).
Vocabulaire du cours (aide Whisper pour les noms propres) : outils/vocabulaire.txt, une ligne.
Déjà transcrit (X.txt existe) : sauté, donc relançable après une coupure.
"""
import os
import sys
import glob
import site

# Rendre visibles les bibliothèques CUDA installées par pip (cuBLAS, cuDNN).
for sp in site.getsitepackages():
    for sub in ("nvidia/cublas/lib", "nvidia/cudnn/lib"):
        p = os.path.join(sp, sub)
        if os.path.isdir(p):
            os.environ["LD_LIBRARY_PATH"] = p + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from faster_whisper import WhisperModel  # noqa: E402

_voc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vocabulaire.txt")
VOCAB = open(_voc, encoding="utf-8").read().strip() if os.path.exists(_voc) else None


def hms(t: float, srt: bool = False) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    if srt:
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    return f"{int(h):d}:{int(m):02d}:{int(s):02d}" if h else f"{int(m):02d}:{int(s):02d}"


def main(src: str, dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    try:
        model = WhisperModel("large-v3", device="cuda", compute_type="float16")
    except Exception as e:  # pas de GPU utilisable : CPU, bien plus lent
        print("GPU indisponible, passage au CPU :", e, flush=True)
        model = WhisperModel("medium", device="cpu", compute_type="int8")
    for mp3 in sorted(glob.glob(os.path.join(src, "*.mp3"))):
        nom = os.path.splitext(os.path.basename(mp3))[0]
        txt = os.path.join(dst, nom + ".txt")
        if os.path.exists(txt):
            print("déjà fait :", nom, flush=True)
            continue
        print("transcription :", nom, flush=True)
        segments, info = model.transcribe(
            mp3, language="fr", beam_size=5, vad_filter=True,
            initial_prompt=VOCAB, condition_on_previous_text=False,
        )
        srt_lines, paras, courant, debut = [], [], [], None
        for i, seg in enumerate(segments, 1):
            srt_lines += [str(i), f"{hms(seg.start, True)} --> {hms(seg.end, True)}",
                          seg.text.strip(), ""]
            if debut is None:
                debut = seg.start
            courant.append(seg.text.strip())
            # Un paragraphe environ toutes les 60 s pour garder des repères temporels.
            if seg.end - debut > 60:
                paras.append(f"[{hms(debut)}] " + " ".join(courant))
                courant, debut = [], None
        if courant:
            paras.append(f"[{hms(debut)}] " + " ".join(courant))
        with open(os.path.join(dst, nom + ".srt"), "w", encoding="utf-8") as f:
            f.write("\n".join(srt_lines))
        with open(txt + ".tmp", "w", encoding="utf-8") as f:
            f.write(f"# Transcription automatique (Whisper large-v3) : {nom}\n")
            f.write(f"# Durée : {hms(info.duration)}\n\n")
            f.write("\n\n".join(paras) + "\n")
        os.replace(txt + ".tmp", txt)
        print("  ->", txt, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
