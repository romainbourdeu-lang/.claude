#!/usr/bin/env python3
"""Audit de consommation d'une session Claude Code (sans lire la transcription dans Claude).

Usage : python3 -I .claude/audit/audit_session.py [ID_DE_SESSION | --derniere] [--detail]
  --derniere : la session la plus récemment modifiée (hors celle passée en --exclure)
  --exclure ID : session à ignorer (ex. celle qui lance l'audit)
  --detail : liste aussi les plus gros résultats d'outils lus par la session principale

Montre : tokens par modèle (session principale / sous-agents), outils utilisés par la
session principale (ce qu'elle fait elle-même), délégations (agents, ow, Gemini), et les
plus gros contenus qu'elle a fait entrer dans son contexte.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DOSSIER = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(__file__).resolve().parents[2]))  # transcriptions de ce projet


def lignes(f):
    with open(f, errors="replace") as fh:
        for l in fh:
            try:
                yield json.loads(l)
            except ValueError:
                continue


def taille(contenu):
    if isinstance(contenu, str):
        return len(contenu)
    if isinstance(contenu, list):
        return sum(taille(c.get("text") or c.get("content") or "") if isinstance(c, dict) else len(str(c)) for c in contenu)
    return len(str(contenu))


def categorie_bash(cmd):
    c = cmd.strip()
    regles = [
        ("recherche web (Gemini)", r"web_research\.py"),
        ("résumé (Gemini)", r"gemini_summarize\.py"),
        ("worker OpenCode (ow)", r"opencode-tools/ow|opencode run"),
        ("modèle local (llm.sh)", r"scripts/llm\.sh|dev-llama|run-model|run-groupe|run-sim"),
        ("tests / typage", r"vitest|tsc|cargo (test|check|xwin)|npm (test|run)"),
        ("git", r"^(rtk )?git "),
        ("lecture de fichiers (cat/sed/head/tail)", r"^(rtk )?(cat|sed|head|tail|less|rtk read)\b"),
        ("recherche dans le code (grep/find/ls)", r"^(rtk )?(grep|rg|find|ls|tree|wc)\b"),
        ("python / node ad hoc", r"python|node |npx (vite-node|tsx)"),
    ]
    for nom, motif in regles:
        if re.search(motif, c):
            return nom
    return "autre"


def analyser(f, detail=False):
    usage = defaultdict(lambda: Counter())
    vus = set()
    outils = Counter()
    bash = Counter()
    agents = Counter()
    gros = []
    ids_outils = {}
    for e in lignes(f):
        m = e.get("message") or {}
        if e.get("type") == "assistant" and isinstance(m, dict):
            mid = m.get("id")
            u = m.get("usage") or {}
            if mid and mid not in vus and u:
                vus.add(mid)
                modele = m.get("model", "?")
                for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"):
                    usage[modele][k] += u.get(k) or 0
                usage[modele]["appels"] += 1
            for c in m.get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    nom = c.get("name")
                    inp = c.get("input") or {}
                    outils[nom] += 1
                    ids_outils[c.get("id")] = (nom, inp)
                    if nom == "Bash":
                        bash[categorie_bash(inp.get("command", ""))] += 1
                    if nom in ("Agent", "Task"):
                        agents[f"{inp.get('subagent_type', '(défaut)')}" + (f" model={inp['model']}" if inp.get("model") else "")] += 1
        if e.get("type") == "user" and isinstance(m, dict):
            for c in m.get("content") or [] if isinstance(m.get("content"), list) else []:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    nom, inp = ids_outils.get(c.get("tool_use_id"), ("?", {}))
                    t = taille(c.get("content"))
                    desc = inp.get("command") or inp.get("file_path") or inp.get("description") or inp.get("pattern") or ""
                    gros.append((t, nom, str(desc)[:110].replace("\n", " ")))
    return usage, outils, bash, agents, sorted(gros, reverse=True)


def fmt(n):
    return f"{n / 1000:,.0f}k".replace(",", " ")


def resume_usage(usage):
    out = []
    for modele, u in sorted(usage.items(), key=lambda x: -x[1]["output_tokens"]):
        total_in = u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
        out.append(f"  {modele:28} {u['appels']:5} appels | entrée {fmt(total_in):>8} (dont cache relu {fmt(u['cache_read_input_tokens'])}, écrit {fmt(u['cache_creation_input_tokens'])}) | sortie {fmt(u['output_tokens']):>6}")
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    detail = "--detail" in args
    exclure = args[args.index("--exclure") + 1] if "--exclure" in args else None
    ids = [a for a in args if not a.startswith("--") and a != exclure]
    if not ids or "--derniere" in args:
        fichiers = sorted((p for p in DOSSIER.glob("*.jsonl") if p.stem != exclure), key=lambda p: p.stat().st_mtime)
        f = fichiers[-1]
    else:
        f = DOSSIER / f"{ids[0]}.jsonl"
    print(f"# Session {f.stem}  ({f.stat().st_size // 1024} Ko)\n")
    usage, outils, bash, agents, gros = analyser(f, detail)
    print("## Session principale : tokens par modèle")
    print(resume_usage(usage))
    print("\n## Session principale : outils utilisés elle-même")
    print("  " + " · ".join(f"{n} {c}" for n, c in outils.most_common()))
    if bash:
        print("  Bash : " + " · ".join(f"{n} {c}" for n, c in bash.most_common()))
    print("\n## Délégations à des agents")
    print("  " + (" · ".join(f"{n} ×{c}" for n, c in agents.most_common()) or "aucune"))
    total = sum(t for t, _, _ in gros)
    print(f"\n## Contenu entré dans le contexte principal par les outils : ~{fmt(total / 4)} tokens")
    for t, nom, desc in gros[: 15 if detail else 6]:
        print(f"  ~{fmt(t / 4):>5} tokens  {nom:6} {desc}")

    sous = DOSSIER / f.stem / "subagents"
    if sous.is_dir():
        par_type = defaultdict(lambda: defaultdict(Counter))
        for sf in sous.glob("*.jsonl"):
            u, o, b, _, _ = analyser(sf)
            meta = sf.with_suffix(".meta.json")
            typ = "?"
            if meta.exists():
                try:
                    typ = json.loads(meta.read_text()).get("agentType", "?")
                except ValueError:
                    pass
            for modele, c in u.items():
                par_type[typ][modele].update(c)
        print(f"\n## Sous-agents ({len(list(sous.glob('*.jsonl')))} lancés) : tokens par type et modèle")
        for typ, u in sorted(par_type.items()):
            for modele, c in u.items():
                total_in = c["input_tokens"] + c["cache_creation_input_tokens"] + c["cache_read_input_tokens"]
                print(f"  {typ:22} {modele:28} {c['appels']:4} appels | entrée {fmt(total_in):>7} | sortie {fmt(c['output_tokens']):>6}")


if __name__ == "__main__":
    main()
