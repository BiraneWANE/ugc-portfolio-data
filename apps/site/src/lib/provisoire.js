// Textes provisoires de site.json, écrits entre crochets en attendant les vraies infos
// (ex. « [Marque 1] », « [XX] »). Ils ne doivent jamais s'afficher sur le site en ligne.
export function estProvisoire(texte) {
  return typeof texte === 'string' && /\[[^\]]*\]/.test(texte);
}

export function marquesReelles(marques = []) {
  return marques.filter((m) => m && !estProvisoire(m));
}

export function chiffresReels(chiffres = []) {
  return chiffres.filter((c) => c && c.value && !estProvisoire(c.value) && !estProvisoire(c.label));
}

// Galerie : en ligne (adresse du service connue), seules les vraies vidéos s'affichent.
// Sans service (essai en local), on garde les exemples pour voir la mise en page.
export function videosAffichables(videos = [], enLigne = false) {
  if (!enLigne) return videos;
  return videos.filter((v) => v && v.hls && !estProvisoire(v.brand) && !estProvisoire(v.title));
}
