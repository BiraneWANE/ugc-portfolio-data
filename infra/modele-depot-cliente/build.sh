#!/usr/bin/env bash
# Construit le site d'une créatrice : récupère le produit, applique la configuration, construit.
# Utilisé par Cloudflare Pages (commande de construction : bash build.sh ; dossier de sortie : dist).
set -euo pipefail

PRODUCT_REPO="${PRODUCT_REPO:-github.com/BiraneWANE/ugc-portfolio-data}"
PRODUCT_REF="${PRODUCT_REF:-main}"   # une étiquette de version (ex. v1.0.0) fige le produit utilisé

if [ -n "${PRODUCT_TOKEN:-}" ]; then
  # Tant que le dépôt du produit est privé : jeton GitHub en lecture seule, stocké comme secret dans Cloudflare.
  URL="https://x-access-token:${PRODUCT_TOKEN}@${PRODUCT_REPO}.git"
else
  URL="https://${PRODUCT_REPO}.git"
fi

URL="${PRODUCT_URL:-$URL}"   # pour les essais en local
rm -rf produit dist
git clone --quiet --depth 1 --branch "$PRODUCT_REF" "$URL" produit
node produit/infra/appliquer-cliente.mjs config
(cd produit/apps/site && npm ci --no-audit --no-fund && npm run build)
cp -r produit/apps/site/dist dist
echo "Site construit dans dist/"
