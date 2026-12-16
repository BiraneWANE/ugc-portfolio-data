// Textes provisoires de site.json, écrits entre crochets en attendant les vraies infos
// (ex. « [Marque 1] », « [XX] »). Ils ne doivent jamais s'afficher sur le site en ligne.
export function estProvisoire(texte) {
  return typeof texte === 'string' && /\[[^\]]*\]/.test(texte);
}

// Une marque s'écrit « Kobo » ou { "nom": "Kobo", "logo": "kobo.svg" } (fichier du dossier logos).
// Résultat : toujours { nom, logo }, sans les marques provisoires ; liste vide si la créatrice
// a mis "afficherMarques": false (par exemple en attendant de valider la liste).
export function marquesReelles(marques = [], afficher = true) {
  if (afficher === false) return [];
  return marques
    .map((m) => (typeof m === 'string' ? { nom: m, logo: null } : { nom: m?.nom, logo: m?.logo ?? null }))
    .filter((m) => m.nom && !estProvisoire(m.nom));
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
