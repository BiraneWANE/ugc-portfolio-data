// @ts-check
import { defineConfig } from 'astro/config';

// Site statique : les pages sont générées à l'avance (voir docs/decisions/0001).
export default defineConfig({
  output: 'static',
  // Jamais de script écrit directement dans la page : la politique de sécurité du site
  // (public/_headers) n'autorise que les fichiers du site lui-même.
  vite: { build: { assetsInlineLimit: 0 } },
});
