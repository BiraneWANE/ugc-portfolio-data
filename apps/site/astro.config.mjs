// @ts-check
import { defineConfig } from 'astro/config';

// Site statique : les pages sont générées à l'avance (voir docs/decisions/0001).
export default defineConfig({
  output: 'static',
});
