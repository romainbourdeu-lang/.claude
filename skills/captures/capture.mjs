// Captures d'écran de l'application d'essai locale : téléphone et PC, sombre et clair.
//   node capture.mjs <dossier> nom=#/route [nom=#/route …]
// Adresse, identifiant et mot de passe : ceux d'outils/claude/essai.sh, ou CAPTURE_ADRESSE,
// CAPTURE_IDENTIFIANT et CAPTURE_MOT_DE_PASSE. Seul localhost est accepté.
import { existsSync, mkdirSync, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { chromium } from "playwright-core";

const [dossier, ...ecrans] = process.argv.slice(2);
if (!dossier || !ecrans.length || ecrans.some((e) => !/^[\w-]+=#\//.test(e))) {
  console.error("Usage : node capture.mjs <dossier> nom=#/route [nom=#/route …]");
  process.exit(2);
}
const adresse = process.env.CAPTURE_ADRESSE ?? "http://localhost:8000";
if (!["localhost", "127.0.0.1"].includes(new URL(adresse).hostname)) {
  console.error("Captures sur localhost seulement : données fictives, jamais la vraie installation.");
  process.exit(2);
}
const identifiant = process.env.CAPTURE_IDENTIFIANT ?? "essai";
const motDePasse = process.env.CAPTURE_MOT_DE_PASSE ?? "essai-jetable";

// Chromium déjà installé par Playwright, quelle que soit sa version.
function navigateur() {
  const base = join(homedir(), ".cache/ms-playwright");
  const versions = existsSync(base) ? readdirSync(base).filter((d) => /^chromium-\d+$/.test(d)) : [];
  for (const v of versions.sort().reverse()) {
    for (const d of readdirSync(join(base, v))) {
      const chemin = join(base, v, d, "chrome");
      if (existsSync(chemin)) return chemin;
    }
  }
  console.error("Chromium introuvable : npx playwright install chromium");
  process.exit(1);
}

const TAILLES = {
  telephone: { viewport: { width: 360, height: 780 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  pc: { viewport: { width: 1440, height: 900 } },
};

mkdirSync(dossier, { recursive: true });
const chrome = await chromium.launch({ executablePath: navigateur() });
const problemes = [];
let session; // Une seule connexion, réutilisée : chaque essai compte dans les limites du serveur.
try {
  for (const [taille, options] of Object.entries(TAILLES)) {
    for (const apparence of ["sombre", "clair"]) {
      const contexte = await chrome.newContext({
        ...options,
        locale: "fr-FR",
        timezoneId: "Europe/Paris",
        storageState: session,
      });
      await contexte.addInitScript((a) => location.protocol.startsWith("http") && localStorage.setItem("apparence", a), apparence);
      const page = await contexte.newPage();
      let ecran = "connexion";
      const signaler = (texte) => problemes.push(`${ecran}-${taille}-${apparence} : ${texte}`);
      page.on("pageerror", (e) => signaler(`erreur : ${e.message}`));
      page.on("console", (m) => {
        if (m.type() === "error" && ecran !== "connexion") signaler(`console : ${m.text().slice(0, 200)}`);
      });
      if (!session) {
        await page.goto(adresse);
        await page.fill('input[name="identifiant"]', identifiant);
        await page.fill('input[name="mot_de_passe"]', motDePasse);
        await page.click("main.connexion form button");
        await page.waitForSelector("main.connexion", { state: "detached", timeout: 15000 });
        session = await contexte.storageState();
      }
      for (const e of ecrans) {
        const [nom, route] = [e.slice(0, e.indexOf("=")), e.slice(e.indexOf("=") + 1)];
        ecran = nom;
        await page.goto("about:blank");
        await page.goto(`${adresse}/${route}`);
        await page.waitForLoadState("networkidle").catch(() => {});
        await page.waitForTimeout(300);
        // Largeur demandée, pas innerWidth : un téléphone élargit la page pour y faire tenir ce qui déborde.
        const deborde = (await page.evaluate(() => document.documentElement.scrollWidth)) - options.viewport.width;
        if (deborde > 0) signaler(`déborde de ${deborde} px en largeur`);
        const fichier = join(dossier, `${nom}-${taille}-${apparence}.png`);
        await page.screenshot({ path: fichier });
        console.log(fichier);
      }
      await contexte.close();
    }
  }
} finally {
  await chrome.close();
}
console.log(problemes.length ? `\nÀ regarder :\n- ${[...new Set(problemes)].join("\n- ")}` : "\nAucun débordement ni erreur.");
