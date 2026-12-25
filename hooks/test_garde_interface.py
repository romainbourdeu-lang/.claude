"""Tests du hook : python3 -I .claude/hooks/test_garde_interface.py"""
import sys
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

    def test_push_reecrit(self):
        self.verifier("ask", "git push --force-with-lease origin claude/x")

    def test_pcd(self):
        dangers = ["ssh.exe pcd 'cd x && docker compose down -v'", 'ssh pcd "docker compose down --volumes"',
                   "ssh.exe -o BatchMode=yes pcd 'docker compose exec app python manage.py exemples --neuf'",
                   "ssh pcd 'python manage.py acces --couper moi'", "ssh -t pcd 'sudo pcd-claude-admin 2'",
                   "ssh pcd 'sed -i s/CLE_SECRETE=.*/x/ .env'", "ssh pcd 'sudo reboot'"]
        self.verifier("ask", *dangers)
        self.verifier("deny", *dangers, pile=True)

    def test_pcd_lecture(self):
        self.verifier(None, "ssh.exe pcd 'docker ps; df -h'", "ssh pcd 'docker compose down'",
                      "ssh pcd 'sudo pcd-claude-admin statut'", "ssh pcd 'sudo pcd-claude-admin off'",
                      "ssh pcd 'docker compose up -d --build --wait'")

    def test_ailleurs(self):
        self.verifier(None, "docker compose down -v", "outils/claude/essai.sh exemples")
        self.verifier("ask", "docker compose down -v", sur_pcd=True)


if __name__ == "__main__":
    unittest.main()
