// Vidéos de la galerie, lues une seule fois pendant la construction et partagées par
// l'en-tête, le haut de page et la galerie (qui se cachent s'il n'y a aucune vraie vidéo).
import site from '../data/site.json';
import { loadVideos } from './videos.js';
import { videosAffichables } from './provisoire.js';

let promesse;
export function videosDuSite() {
  const api = import.meta.env.PUBLIC_API_URL;
  promesse ??= loadVideos(site.videos, api).then((v) => videosAffichables(v, Boolean(api)));
  return promesse;
}
