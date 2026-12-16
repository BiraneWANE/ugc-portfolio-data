// Espace de la créatrice : connexion, ajout de vidéos (envoi direct chez Bunny), demandes reçues.
const $ = (sel) => document.querySelector(sel);
const STATUTS = { nouvelle: 'Nouvelle', en_cours: 'En cours', acceptee: 'Acceptée', refusee: 'Refusée', sans_suite: 'Sans suite' };
let THEMES = {};

async function api(chemin, { method = 'GET', body } = {}) {
  const r = await fetch(`/admin${chemin}`, {
    method,
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-Espace': '1' },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (r.status === 401 && chemin !== '/connexion') { afficher('connexion'); throw new Error('Session expirée.'); }
  if (!r.ok) {
    let detail = 'Une erreur est survenue.';
    try { const d = await r.json(); if (typeof d.detail === 'string') detail = d.detail; } catch {}
    throw new Error(detail);
  }
  return r.status === 204 ? null : r.json();
}

function etat(el, texte, type = '') { el.textContent = texte; el.className = `etat ${type}`; }

function afficher(ecran) {
  $('#ecran-connexion').hidden = ecran !== 'connexion';
  $('#ecran-espace').hidden = ecran !== 'espace';
  if (ecran === 'espace') { chargerConfig().then(() => { chargerVideos(); chargerDemandes(); }); }
}

// --- Thèmes de la créatrice ---
async function chargerConfig() {
  const config = await api('/config').catch(() => ({ themes: [] }));
  THEMES = Object.fromEntries(config.themes.map((t) => [t.id, t.label]));
  const choix = document.querySelector('select[name=theme]');
  choix.replaceChildren(...config.themes.map((t) => element('option', { value: t.id }, t.label)));
}

// --- Connexion ---
$('#form-connexion').addEventListener('submit', async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.target));
  try {
    await api('/connexion', { method: 'POST', body: data });
    e.target.reset();
    etat($('#etat-connexion'), '');
    afficher('espace');
  } catch (err) { etat($('#etat-connexion'), err.message, 'erreur'); }
});
$('#deconnexion').addEventListener('click', async () => { await api('/deconnexion', { method: 'POST' }).catch(() => {}); afficher('connexion'); });

// --- Onglets ---
document.querySelectorAll('[data-onglet]').forEach((bouton) => bouton.addEventListener('click', () => {
  document.querySelectorAll('[data-onglet]').forEach((b) => b.setAttribute('aria-selected', String(b === bouton)));
  $('#onglet-videos').hidden = bouton.dataset.onglet !== 'videos';
  $('#onglet-demandes').hidden = bouton.dataset.onglet !== 'demandes';
  $('#onglet-suivi').hidden = bouton.dataset.onglet !== 'suivi';
  if (bouton.dataset.onglet === 'suivi') chargerSuivi();
}));

// --- Envoi d'un fichier chez Bunny (protocole TUS : par morceaux, reprend après une coupure) ---
const MORCEAU = 8 * 1024 * 1024;
const b64 = (s) => btoa(unescape(encodeURIComponent(s)));

async function envoyerFichier(fichier, envoi, titre, surProgression) {
  const base = { 'Tus-Resumable': '1.0.0', ...envoi.headers };
  const creation = await fetch(envoi.endpoint, {
    method: 'POST',
    headers: { ...base, 'Upload-Length': String(fichier.size), 'Upload-Metadata': `filetype ${b64(fichier.type || 'video/mp4')},title ${b64(titre)}` },
  });
  if (creation.status !== 201) throw new Error("Bunny a refusé l'envoi.");
  const adresse = new URL(creation.headers.get('Location'), envoi.endpoint).href;
  let decalage = 0;
  let essais = 0;
  while (decalage < fichier.size) {
    try {
      const r = await fetch(adresse, {
        method: 'PATCH',
        headers: { ...base, 'Content-Type': 'application/offset+octet-stream', 'Upload-Offset': String(decalage) },
        body: fichier.slice(decalage, decalage + MORCEAU),
      });
      if (!r.ok) throw new Error(String(r.status));
      decalage = Number(r.headers.get('Upload-Offset'));
      essais = 0;
      surProgression(Math.round((decalage / fichier.size) * 100));
    } catch {
      if (++essais > 5) throw new Error('Connexion perdue. Réessayez plus tard.');
      await new Promise((ok) => setTimeout(ok, 2000 * essais));
      const tete = await fetch(adresse, { method: 'HEAD', headers: base }).catch(() => null);
      if (tete?.ok) decalage = Number(tete.headers.get('Upload-Offset'));
    }
  }
}

$('#form-video').addEventListener('submit', async (e) => {
  e.preventDefault();
  const form = e.target;
  const data = new FormData(form);
  const fichier = data.get('fichier');
  const bouton = form.querySelector('button[type=submit]');
  const barre = $('#progression');
  bouton.disabled = true;
  try {
    etat($('#etat-video'), 'Préparation…');
    const { video, envoi } = await api('/videos', {
      method: 'POST',
      body: {
        titre: data.get('titre'), marque: data.get('marque'), theme: data.get('theme'), contexte: data.get('contexte'),
        enfant_visible: data.get('enfant_visible') === 'on', accord_parents: data.get('accord_parents') === 'on',
      },
    });
    barre.hidden = false;
    await envoyerFichier(fichier, envoi, video.titre, (p) => { barre.value = p; etat($('#etat-video'), `Envoi : ${p} %`); });
    etat($('#etat-video'), 'Vidéo envoyée. Elle sera prête dans quelques minutes : cliquez ensuite sur « Publier ».', 'ok');
    form.reset();
    chargerVideos();
  } catch (err) {
    etat($('#etat-video'), err.message, 'erreur');
  } finally {
    bouton.disabled = false;
    barre.hidden = true;
    barre.value = 0;
  }
});

// --- Listes ---
function element(tag, attrs = {}, texte = '') {
  const el = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
  if (texte) el.textContent = texte; // jamais innerHTML : les textes viennent de l'extérieur
  return el;
}

let tourVideos = 0;
async function chargerVideos() {
  const liste = $('#liste-videos');
  const tour = ++tourVideos;
  const videos = await api('/videos').catch(() => []);
  if (tour !== tourVideos) return; // un chargement plus récent a eu lieu entre-temps
  liste.replaceChildren();
  if (!videos.length) liste.append(element('li', {}, 'Aucune vidéo pour l\'instant.'));
  for (const v of videos) {
    const li = element('li');
    const titre = element('strong', {}, `${v.marque ? v.marque + ' · ' : ''}${v.titre}`);
    const meta = element('span', { class: 'meta' }, `${THEMES[v.theme] ?? v.theme}${v.contexte ? ' · ' + v.contexte : ''}`);
    const badge = element('span', { class: v.publiee ? 'badge ok' : 'badge' }, v.publiee ? 'En ligne' : 'Non publiée');
    const actions = element('div', { class: 'actions' });
    const publier = element('button', { type: 'button' }, v.publiee ? 'Retirer du site' : 'Publier');
    publier.addEventListener('click', async () => {
      try { await api(`/videos/${v.id}`, { method: 'PATCH', body: { publiee: !v.publiee } }); chargerVideos(); }
      catch (err) { alerte(li, err.message); }
    });
    const supprimer = element('button', { type: 'button', class: 'discret' }, 'Supprimer');
    supprimer.addEventListener('click', async () => {
      if (!confirm(`Supprimer définitivement « ${v.titre} » ?`)) return;
      try { await api(`/videos/${v.id}`, { method: 'DELETE' }); chargerVideos(); } catch (err) { alerte(li, err.message); }
    });
    actions.append(publier, supprimer);
    li.append(titre, meta, badge, actions);
    liste.append(li);
  }
}

function alerte(li, texte) {
  const p = element('p', { class: 'etat erreur', role: 'alert' }, texte);
  li.append(p);
}

let tourDemandes = 0;
async function chargerDemandes() {
  const liste = $('#liste-demandes');
  const tour = ++tourDemandes;
  const demandes = await api('/demandes').catch(() => []);
  if (tour !== tourDemandes) return;
  liste.replaceChildren();
  if (!demandes.length) liste.append(element('li', {}, 'Aucune demande pour l\'instant.'));
  for (const d of demandes) {
    const li = element('li');
    const date = new Date(d.created_at).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' });
    li.append(
      element('strong', {}, `${d.marque} · ${d.total_eur} €${d.sur_devis.length ? ' + sur devis' : ''}`),
      element('span', { class: 'meta' }, `${date} · ${d.contact} · ${d.email}`),
      element('span', { class: 'meta' }, `${d.quantite === 3 ? 'Pack de 3' : '1 vidéo'} ${d.format}${d.options.length ? ' · options : ' + d.options.join(', ') : ''}`),
      element('p', { class: 'message' }, d.message),
    );
    if (d.tri) {
      const t = d.tri;
      const badges = element('div', { class: 'actions' });
      const ajouter = (texte, classe = 'badge') => badges.append(element('span', { class: classe }, texte));
      ajouter(THEMES[t.categorie] ?? 'Autre');
      if (t.urgence === 'urgente') ajouter('Urgente', 'badge alerte');
      if (!t.complete && t.elements_manquants.length) ajouter(`Il manque : ${t.elements_manquants.join(', ')}`);
      if (t.enfant_mentionne) ajouter('Enfant à l\'image : contrat spécifique', 'badge alerte');
      if (t.hors_cadre) ajouter('Hors cadre ?', 'badge alerte');
      if (t.tentative_manipulation) ajouter('Texte suspect : prudence', 'badge alerte');
      li.append(element('span', { class: 'meta' }, 'Proposition de tri (à vérifier) :'), badges);
    }
    if (!d.tri_moteur || d.tri_moteur.startsWith('regles (repli')) {
      // L'IA n'a pas pu trier (service saturé) : tri simple par mots-clés, à refaire.
      const relancer = element('button', { type: 'button', class: 'discret' }, 'Relancer le tri par l\'IA');
      relancer.addEventListener('click', async () => {
        relancer.disabled = true;
        relancer.textContent = 'Tri en cours…';
        try { await api(`/demandes/${d.id}/tri`, { method: 'POST' }); chargerDemandes(); }
        catch (err) { relancer.disabled = false; relancer.textContent = 'Relancer le tri par l\'IA'; alerte(li, err.message); }
      });
      li.append(element('span', { class: 'meta' }, 'Tri fait sans l\'IA (service indisponible à ce moment-là).'), relancer);
    }
    const choix = element('select', { 'aria-label': 'Statut de la demande' });
    for (const [valeur, libelle] of Object.entries(STATUTS)) {
      const opt = element('option', { value: valeur }, libelle);
      if (valeur === d.statut) opt.selected = true;
      choix.append(opt);
    }
    choix.addEventListener('change', () => api(`/demandes/${d.id}`, { method: 'PATCH', body: { statut: choix.value } }).catch((err) => alerte(li, err.message)));
    const actions = element('div', { class: 'actions' });
    const lienDevis = element('a', { href: `/admin/demandes/${d.id}/devis.pdf`, class: 'lien' }, d.devis_numero ? `Devis ${d.devis_numero} (PDF)` : 'Préparer le devis (PDF)');
    const repondre = element('a', { href: `mailto:${encodeURIComponent(d.email)}?subject=${encodeURIComponent('Votre demande de vidéo UGC')}`, class: 'lien' }, 'Répondre par mail');
    const livrer = element('button', { type: 'button', class: 'discret' }, d.livree_le ? `Livrée le ${new Date(d.livree_le).toLocaleDateString('fr-FR')}` : 'Marquer comme livrée');
    livrer.addEventListener('click', async () => {
      const aujourdhui = new Date().toISOString().slice(0, 10);
      try { await api(`/demandes/${d.id}/livraison`, { method: 'POST', body: { livree_le: aujourdhui } }); chargerDemandes(); }
      catch (err) { alerte(li, err.message); }
    });
    const effacer = element('button', { type: 'button', class: 'discret' }, 'Supprimer');
    effacer.addEventListener('click', async () => {
      const question = d.devis_numero
        ? `Effacer les coordonnées et le message de « ${d.marque} » ? Le devis ${d.devis_numero} et ses montants sont gardés pour la comptabilité.`
        : `Supprimer définitivement la demande de « ${d.marque} » ? (demande de test, ou marque qui demande l'effacement de ses données)`;
      if (!confirm(question)) return;
      try { await api(`/demandes/${d.id}`, { method: 'DELETE' }); chargerDemandes(); chargerSuivi(); }
      catch (err) { alerte(li, err.message); }
    });
    actions.append(lienDevis, repondre, livrer, effacer);
    li.append(choix, actions);
    liste.append(li);
  }
}

async function chargerSuivi() {
  const [t, droits] = await Promise.all([api('/tableau').catch(() => null), api('/droits').catch(() => [])]);
  const zone = $('#chiffres');
  zone.replaceChildren();
  if (t) {
    const cases = [
      ['Demandes reçues', String(t.demandes)],
      ['Chiffre d\'affaires accepté', `${t.chiffre_affaires_accepte} €`],
      ['Panier moyen', `${t.panier_moyen} €`],
      ['Taux d\'acceptation', t.taux_acceptation === null ? '–' : `${Math.round(t.taux_acceptation * 100)} %`],
      ['Droits finissant sous 30 jours', String(t.droits_bientot_finis)],
    ];
    for (const [libelle, valeur] of cases) {
      const c = element('div', { class: 'chiffre' });
      c.append(element('strong', {}, valeur), element('span', {}, libelle));
      zone.append(c);
    }
  }
  const liste = $('#liste-droits');
  liste.replaceChildren();
  if (!droits.length) liste.append(element('li', {}, 'Aucun droit en cours.'));
  for (const d of droits) {
    const li = element('li');
    const fin = new Date(d.droits_fin).toLocaleDateString('fr-FR');
    li.append(element('strong', {}, d.marque), element('span', { class: 'meta' }, `Fin des droits : ${fin}`));
    const reste = d.jours_restants < 0 ? 'Terminés' : `${d.jours_restants} jours restants`;
    li.append(element('span', { class: d.jours_restants <= 30 ? 'badge alerte' : 'badge' }, reste));
    liste.append(li);
  }
}

// Au chargement : déjà connectée ?
api('/moi').then(() => afficher('espace')).catch(() => afficher('connexion'));
