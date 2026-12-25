"""Tests du hook : python3 -I .claude/hooks/test_garde_interface.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from garde_interface import decider


class Garde(unittest.TestCase):
    def verifier(self, attendu, *commandes, **options):
        for c in commandes:
            with self.subTest(c):
                res = decider(c, **options)
                self.assertEqual(res and res[0], attendu)

    def test_push_normal(self):
        self.verifier(None, "git push", "git push -u origin claude/x", "rtk git push origin claude/main-menu",
                      "git log --grep push main", "git commit -m 'push --force sur main'", "gh pr merge 3 --merge")

    def test_push_refuse(self):
        self.verifier("deny", "git push --force", "git push -f origin claude/x", "git push origin main",
                      "git push origin HEAD:main", "git -C x push origin HEAD:refs/heads/main",
                      "cd a && rtk git push origin +claude/x", 'git "push" origin main')
        self.verifier("deny", "git push -u origin claude/x", pile=True)

    def test_push_reecrit_ou_supprime(self):
        self.verifier("deny", "git push --force-with-lease origin claude/x", "git push --forc", "git push -uf origin claude/x",
                      "git push --mirror", "git push --all", "git push --branches origin")
        self.verifier("ask", "git push origin --delete claude/x", "git push origin :claude/x", "git push -d origin claude/x")

    def test_push_cache(self):
        self.verifier("deny", "git pu\\\nsh --force", "git \\\n push origin main", "bash -c 'git push -f'",
                      "/usr/bin/git push origin main", 'sh -c "cd x && git push origin main"', "eval git push -f",
                      'echo "$(git push -f)"', "x=`git push -f`", "bash <<'EOF'\ngit push -f\nEOF",
                      "g\\it push -f", "echo a#b; git push -f", "# l'idée\ngit push -f", "(git push -f)",
                      "if true; then git push -f; fi", "cat <<EOF | sh\ngit push -f\nEOF",
                      "cat <<EOF |\ngit push -f\nEOF\nsh")

    def test_push_redirige(self):
        self.verifier("deny", "git push 2>/dev/null origin main", "git push >x --force", "git push &>x -f", "git 2>&1 push -f",
                      "git push <<<x origin main", "cat <(git push -f)", "git push <(x) origin main")
        self.verifier(None, "git push -u origin claude/x 2>&1 | tail -3", "git push > main", "git push &>> /tmp/journal")

    def test_push_heredoc(self):
        self.verifier("deny", "echo '<<EOF'\ngit push -f\nEOF", "# <<EOF\ngit push -f\nEOF", "cat <<EOF\n$(git push -f)\nEOF",
                      "cat <<EOF\n`git push -f`\nEOF", "cat <<'A' <<B\nx\nA\ny\nB\ngit push -f", "# x \\\ngit push -f",
                      'echo "$(echo "a"; git push -f)"', "x=$(( 1 + 2 )); git push -f")
        self.verifier(None, "cat <<'EOF'\n$(git push -f)\nEOF", "cat <<-EOF\n\tgit push -f\n\tEOF\ngit push",
                      "git commit -m \"$(cat <<'EOF'\nl'idée \"git push -f\"\nEOF\n)\" && git push")

    def test_push_sans_pre_push(self):
        self.verifier("deny", "git push --no-verify", "git push --no-verif origin claude/x",
                      "git -c core.hooksPath=/dev/null push", "git -c CORE.HOOKSPATH=/x push origin claude/x",
                      "env -u CLAUDECODE git push", "CLAUDECODE= git push", "GIT_CONFIG_COUNT=1 git push",
                      "unset CLAUDECODE; git push", "export GIT_CONFIG_GLOBAL=/x && git push",
                      "git config core.hooksPath /dev/null", "git config set core.hookspath /x")
        self.verifier(None, "git config --get core.hooksPath", "echo $CLAUDECODE; git push", "unset CLAUDECODE; claude -p x")

    def test_push_illisible(self):
        self.verifier("ask", "git push origin 'claude/x")
        self.verifier("deny", "git push origin 'claude/x", pile=True)
        self.verifier(None, "echo 'pas fermé")

    def test_texte(self):
        self.verifier(None, "git commit -F - <<'EOF'\nl'essai : git push --force sur main\nEOF\ngit push",
                      'gh pr create --body "$(cat <<\'EOF\'\nl\'aide : git push -f\nEOF\n)"')

    def test_pcd(self):
        dangers = ["ssh.exe pcd 'cd x && docker compose down -v'", 'ssh pcd "docker compose down --volumes"',
                   "ssh.exe -o BatchMode=yes pcd 'docker compose exec app python manage.py exemples --neuf'",
                   "ssh pcd 'python manage.py acces --couper moi'", "ssh -t pcd 'sudo pcd-claude-admin 2'",
                   "ssh pcd 'sed -i s/CLE_SECRETE=.*/x/ .env'", "ssh pcd 'sudo reboot'"]
        self.verifier("ask", *dangers)
        self.verifier("deny", *dangers, pile=True)

    def test_pcd_sur_plusieurs_lignes(self):
        self.verifier("ask", "ssh.exe -o BatchMode=yes \\\n  pcd 'docker compose down -v'", "ssh pcd 'docker compose \\\n down -v'")

    def test_push_formes_rares(self):
        self.verifier("deny", "git push origin main --get", "git -c core.hooksPath=/x push --get", "CLAUDECODE= git push --get",
                      "echo ${x:-<<EOF}\ngit push -f\nEOF", "echo ${x:- #}; git push -f", 'echo "${x:-"a"}"; git push -f',
                      "bash <<< 'git push -f'", "cat <<< 'git push -f' | sh", "git $'\\x70ush' -f", "git $'pu\\163h' origin main",
                      "env -uCLAUDECODE git push", "env --unset=CLAUDECODE git push", "env -i git push", "env - PATH=/bin git push")
        self.verifier("ask", "x=$(case a in a) git push -f;; esac)", "echo $[1<<2]\ngit push", "git pu\\\nsh 'x", "git \\\npush 'x")
        self.verifier(None, "echo ${x#y} ${#x}; git push", "git commit -m $'a\\nb' && git push", "cat <<< 'git push -f'")

    def test_pcd_lecture(self):
        self.verifier(None, "ssh.exe pcd 'docker ps; df -h'", "ssh pcd 'docker compose down'",
                      "ssh pcd 'sudo pcd-claude-admin statut'", "ssh pcd 'sudo pcd-claude-admin off'",
                      "ssh pcd 'docker compose up -d --build --wait'")

    def test_ailleurs(self):
        self.verifier(None, "docker compose down -v", "outils/claude/essai.sh exemples")
        self.verifier("ask", "docker compose down -v", sur_pcd=True)

    def test_pre_push(self):
        """Le vrai hook git, sur un dépôt jetable."""
        with tempfile.TemporaryDirectory() as tmp:
            env = {"PATH": os.environ["PATH"], "HOME": tmp, "GIT_CONFIG_GLOBAL": "/dev/null", "CLAUDECODE": "1"}

            def git(*args, **plus):
                return subprocess.run(["git", "-C", tmp + "/a", "-c", "user.name=x", "-c", "user.email=x@example.com", *args],
                                      env={**env, **plus}, capture_output=True, text=True).returncode == 0
            subprocess.run(["git", "init", "-q", "--bare", tmp + "/b"], env=env, check=True)
            subprocess.run(["git", "init", "-q", "-b", "main", tmp + "/a"], env=env, check=True)
            os.symlink(Path(__file__).resolve().parent / "git/pre-push", tmp + "/a/.git/hooks/pre-push")
            self.assertTrue(git("remote", "add", "origin", tmp + "/b"))
            self.assertTrue(git("commit", "-q", "--allow-empty", "-m", "un"))
            self.assertFalse(git("push", "origin", "HEAD"))
            self.assertFalse(git("push", "origin", "HEAD:refs/heads/x", PILE_TRAVAIL="1"))
            self.assertTrue(git("push", "origin", "HEAD:refs/heads/x"))
            self.assertTrue(git("commit", "-q", "--allow-empty", "-m", "deux"))
            self.assertTrue(git("push", "origin", "HEAD:refs/heads/x"))
            self.assertTrue(git("commit", "-q", "--amend", "--allow-empty", "-m", "trois"))
            self.assertFalse(git("push", "--force", "origin", "HEAD:refs/heads/x"))
            self.assertTrue(git("push", "--force", "origin", "HEAD:refs/heads/x", CLAUDECODE=""))
            self.assertTrue(git("push", "origin", ":x"))


if __name__ == "__main__":
    unittest.main()
