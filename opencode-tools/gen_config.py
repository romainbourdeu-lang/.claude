#!/usr/bin/env python3
"""Génère opencode.json : deux agents OpenCode par modèle gratuit.

- ro-<nom> : lecture seule (aucune modification, commandes de lecture seulement) ;
- rw-<nom> : peut modifier les fichiers du dépôt (hors fichiers protégés)
  et lancer les tests et le typage, rien d'autre.
Plus deux alias : « lecteur » (ro du modèle par défaut) et « worker » (rw).

Usage : python3 -I .claude/opencode-tools/gen_config.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = json.loads((Path(__file__).parent / "models.json").read_text())

# Commandes de lecture autorisées. Toute autre commande est refusée.
READ_ALLOW = [
    "rg *", "grep *", "ls", "ls *", "cat *", "head *", "tail *", "wc *",
    "find *", "sed -n *", "sort *", "uniq *", "diff *", "tree *", "file *",
    "git status*", "git diff*", "git log*", "git show*", "git blame*",
    "git ls-files*", "git grep*",
]
# Refus prioritaires (la dernière règle qui correspond l'emporte dans OpenCode,
# donc ils sont placés après les autorisations).
DENY_ALWAYS = [
    "*>*", "*;*", "*&&*", "*||*", "*`*", "*$(*", "*| sh*", "*| bash*",
    "*|sh*", "*|bash*", "*xargs*", "*tee *",
    "find * -delete*", "find * -exec*", "find * -ok*", "find * -fprint*",
    "sed -n *w *",
    # Secrets : jamais lus par un worker gratuit (leurs données peuvent être conservées).
    "* .env*", "*/.env*", "*id_rsa*", "*id_ed25519*", "*.pem*", "*/.ssh*", "*~/.ssh*",
    "*/.aws*", "*credentials*", "*.netrc*", "*.npmrc*", "*api_key*", "*/.config/*",
]
# En plus pour les agents qui écrivent : tests ciblés et compilation.
RW_ALLOW = [
    "npx vitest run *", "npm test*", "npx tsc*", "rtk vitest run *", "rtk tsc*",
    # Compilateur Deca (sous-module projet/). Maven seulement sous des formes exactes, sans
    # argument libre (un argument libre permettrait -D…, -f autre.xml, exec:exec…) ; une seule
    # classe de test passe par mvn-test-classe.sh, qui vérifie le nom. Les workers tournent à la
    # racine Projet-GL (ow.py) : d'où les formes « -f projet/pom.xml » et « projet/test-deca.sh ».
    "./test-deca.sh", "./test-deca.sh *", "projet/test-deca.sh", "projet/test-deca.sh *",
    "mvn -q -B -o compile", "mvn -q -B -o test",
    "mvn -q -B -o -f projet/pom.xml compile", "mvn -q -B -o -f projet/pom.xml test",
    ".claude/opencode-tools/mvn-test-classe.sh *",
    "src/test/script/launchers/test_* *",
]
# Refus propres aux agents qui écrivent, placés après RW_ALLOW (dernière règle gagnante) :
# « test-deca.sh … -- OPT » passe OPT à pytest (-p charge un module, -c change la config…).
RW_DENY = ["*test-deca.sh*--*"]
# Fichiers que même un agent « rw » ne doit jamais modifier.
# Jamais modifiés par un worker, plus les motifs de .claude/fichiers-proteges.txt (propres au projet).
PROTECTED = [".git/*", ".claude/*", "opencode.json", "AGENTS.md", "CLAUDE.md", ".gitignore", ".env*",
             # Exécutables autorisés plus haut, et configuration de Maven et de pytest qui pilote
             # ce qu'ils exécutent : un worker ne doit pas pouvoir les réécrire. (Dans OpenCode,
             # « * » couvre aussi les « / » : « *conftest.py » vaut à toute profondeur.)
             "test-deca.sh", "projet/test-deca.sh", "*pom.xml", "*.mvn/*", "*conftest.py",
             "*pytest.ini", "*pyproject.toml", "*setup.cfg", "*tox.ini",
             "projet/src/test/script/*"]
_proteges = Path(__file__).resolve().parents[1] / "fichiers-proteges.txt"
if _proteges.exists():
    PROTECTED += [l.strip() for l in _proteges.read_text().splitlines() if l.strip() and not l.startswith("#")]

COMMON = {
    "webfetch": "deny",
    "websearch": "deny",
    "task": "deny",
    "question": "deny",
    "external_directory": "deny",
    "doom_loop": "deny",
}

PROMPT_RO = (
    "Tu es un exécutant en LECTURE SEULE piloté par un agent superviseur (Claude). "
    "Tu ne modifies rien. Fais uniquement la tâche demandée, sans bavardage. "
    "Réponse finale : courte, factuelle, avec chemins et numéros de ligne exacts. "
    "Si une information te manque ou qu'une commande est refusée, dis-le en une ligne au lieu d'inventer."
)
PROMPT_RW = (
    "Tu es un exécutant piloté par un agent superviseur (Claude). "
    "Fais uniquement la modification demandée, dans le périmètre indiqué, sans refactorer autour. "
    "Respecte le style du fichier voisin (code, commentaires et textes en français). "
    "Tu ne commites jamais. Si tu lances des tests, cible-les (projet/test-deca.sh <mot du chemin>, .claude/opencode-tools/mvn-test-classe.sh Classe ; compilation : mvn -q -B -o -f projet/pom.xml compile). "
    "Réponse finale : liste des fichiers modifiés et résultat des tests, en 10 lignes maximum. "
    "Si la tâche est ambiguë ou impossible, arrête-toi et explique pourquoi en une ligne."
)


def bash_rules(extra_allow, extra_deny=()):
    rules = {"*": "deny"}
    for p in READ_ALLOW + extra_allow:
        rules[p] = "allow"
    for p in DENY_ALWAYS + list(extra_deny):
        rules[p] = "deny"
    return rules


def ro_agent(name, model_id, role):
    return {
        "description": f"Lecture seule ({role}) — {model_id}",
        "mode": "primary",
        "model": model_id,
        "prompt": PROMPT_RO,
        "permission": {**COMMON, "edit": "deny", "bash": bash_rules([])},
    }


def rw_agent(name, model_id, role):
    edit = {"*": "allow"}
    for p in PROTECTED:
        edit[p] = "deny"
    return {
        "description": f"Écriture dans le dépôt ({role}) — {model_id}",
        "mode": "primary",
        "model": model_id,
        "prompt": PROMPT_RW,
        "permission": {**COMMON, "edit": edit, "bash": bash_rules(RW_ALLOW, RW_DENY)},
    }


def main():
    agents = {}
    for short, m in MODELS["models"].items():
        if m.get("desactive"):
            continue
        agents[f"ro-{short}"] = ro_agent(short, m["id"], m["role"])
        agents[f"rw-{short}"] = rw_agent(short, m["id"], m["role"])
    default = MODELS["default"]
    agents["lecteur"] = {**agents[f"ro-{default}"], "description": "Alias : lecture seule, modèle par défaut"}
    agents["worker"] = {**agents[f"rw-{default}"], "description": "Alias : écriture, modèle par défaut"}
    config = {
        "$schema": "https://opencode.ai/config.json",
        "_genere_par": ".claude/opencode-tools/gen_config.py — ne pas modifier à la main",
        "share": "disabled",
        "instructions": ["AGENTS.md"],
        "default_agent": "lecteur",
        "agent": agents,
    }
    out = ROOT / "opencode.json"
    out.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    print(f"{out} : {len(agents)} agents")


if __name__ == "__main__":
    main()
