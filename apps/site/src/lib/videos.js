/**
 * Liste des vidéos affichées dans la galerie.
 * Au moment de la construction du site, on lit les vidéos publiées depuis l'espace de la créatrice
 * (service des demandes, adresse /videos). Si le service ne répond pas ou n'a encore aucune vidéo,
 * on garde les exemples de src/data/site.json : le site se construit toujours.
 */
export async function loadVideos(fallback, apiUrl, fetchImpl = fetch) {
  if (!apiUrl) return fallback;
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8000);
    const response = await fetchImpl(`${apiUrl}/videos`, { signal: controller.signal });
    clearTimeout(timer);
    if (!response.ok) return fallback;
    const videos = await response.json();
    return Array.isArray(videos) && videos.length > 0 ? videos : fallback;
  } catch {
    return fallback;
  }
}
