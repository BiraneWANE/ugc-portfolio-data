#!/usr/bin/env node
// Applique la configuration d'une créatrice au site avant sa construction.
//   node infra/appliquer-cliente.mjs clientes/demo
// Le dossier doit contenir site.json, pricing.json et theme.json. Les fichiers sont vérifiés,
// puis copiés dans apps/site/src/data ; theme.json devient apps/site/src/styles/theme.css.
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const racine = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const dossier = resolve(process.argv[2] ?? join(racine, 'clientes/demo'));
const lire = (nom) => JSON.parse(readFileSync(join(dossier, nom), 'utf8'));

function verifier(condition, message) {
  if (!condition) { console.error(`Configuration invalide : ${message}`); process.exit(1); }
}

const site = lire('site.json');
const pricing = lire('pricing.json');
const theme = lire('theme.json');

for (const cle of ['name', 'city', 'handle', 'email', 'tagline', 'intro', 'themes', 'videos', 'method', 'faq']) {
  verifier(site[cle] !== undefined, `site.json, clé « ${cle} » manquante`);
}
verifier(Array.isArray(pricing.formats) && pricing.formats.length > 0, 'pricing.json doit contenir au moins une formule');
verifier(pricing.formats.every((f) => Number.isInteger(f.price) && f.price > 0), 'chaque formule doit avoir un prix entier positif');
verifier(pricing.packDiscount >= 0 && pricing.packDiscount < 1, 'packDiscount doit être entre 0 et 1');
const couleur = /^#[0-9a-fA-F]{6}$/;
for (const [nom, valeur] of Object.entries(theme.couleurs ?? {})) {
  verifier(/^[a-z0-9-]+$/.test(nom) && couleur.test(valeur), `theme.json, couleur « ${nom} » invalide`);
}

// Logos des marques : fichiers du dossier logos/ de la créatrice, copiés dans le site.
const logos = (site.brands ?? []).filter((m) => m && typeof m === 'object' && m.logo).map((m) => m.logo);
for (const logo of logos) {
  verifier(/^[a-z0-9-]+\.(svg|webp|png)$/.test(logo), `logo « ${logo} » : nom en minuscules, sans espace, en .svg, .webp ou .png`);
  verifier(existsSync(join(dossier, 'logos', logo)), `logo « ${logo} » introuvable dans le dossier logos`);
}
const dossierLogos = join(racine, 'apps/site/public/logos');
rmSync(dossierLogos, { recursive: true, force: true });
if (logos.length > 0) {
  mkdirSync(dossierLogos, { recursive: true });
  for (const logo of logos) copyFileSync(join(dossier, 'logos', logo), join(dossierLogos, logo));
}

writeFileSync(join(racine, 'apps/site/src/data/site.json'), JSON.stringify(site, null, 2) + '\n');
writeFileSync(join(racine, 'apps/site/src/data/pricing.json'), JSON.stringify(pricing, null, 2) + '\n');
const variables = Object.entries(theme.couleurs).map(([n, v]) => `  --${n}: ${v};`).join('\n');
writeFileSync(join(racine, 'apps/site/src/styles/theme.css'),
  `/* Fichier généré par infra/appliquer-cliente.mjs à partir de theme.json : ne pas modifier à la main. */\n:root {\n${variables}\n}\n`);
const initiales = site.name.split(/\s+/).filter((m) => m && m !== 'UGC').slice(0, 2).map((m) => m[0].toUpperCase()).join('');
const accent = theme.couleurs.accent ?? '#A44A28';
const fond = theme.couleurs.fond ?? '#F4EDE4';
writeFileSync(join(racine, 'apps/site/public/favicon.svg'),
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="${accent}"/>` +
  `<text x="32" y="42" font-family="Georgia, serif" font-size="28" font-weight="700" text-anchor="middle" fill="${fond}">${initiales.replace(/[<>&"]/g, '')}</text></svg>\n`);
console.log(`Configuration appliquée : ${site.name} (${dossier})`);
