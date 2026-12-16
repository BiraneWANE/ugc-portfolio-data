// Nombre d'années qui se met à jour tout seul chaque 1er janvier.
// Dans site.json, écrire par exemple « {ans depuis 2017} ans » : le site affiche 9 en 2026, 10 en 2027…
const MODELE = /\{ans depuis (\d{4})\}/g;

export function contientAnnees(texte) {
  return typeof texte === 'string' && texte.search(MODELE) !== -1;
}

export function remplirAnnees(texte, annee = new Date().getFullYear()) {
  if (typeof texte !== 'string') return texte;
  return texte.replace(MODELE, (_, debut) => String(Math.max(0, annee - Number(debut))));
}
