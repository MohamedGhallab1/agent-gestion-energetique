// Appels vers l'API FastAPI, avec le jeton de session de l'utilisateur connecté.
const CLE = 'energypilot_session';

export const session = {
  lire() {
    try { return JSON.parse(localStorage.getItem(CLE)); } catch { return null; }
  },
  ecrire(valeur) { localStorage.setItem(CLE, JSON.stringify(valeur)); },
  effacer() { localStorage.removeItem(CLE); },
};

function entetes(extra = {}) {
  const s = session.lire();
  return { 'Content-Type': 'application/json', ...(s ? { Authorization: `Bearer ${s.token}` } : {}), ...extra };
}

export async function appeler(chemin, options = {}) {
  const r = await fetch(chemin, { ...options, headers: entetes(options.headers) });
  if (r.status === 401 && !chemin.includes('/api/connexion')) {
    session.effacer();
    window.dispatchEvent(new Event('session-expiree'));
  }
  if (!r.ok) {
    let detail = r.statusText;
    try { detail = (await r.json()).detail || detail; } catch { /* réponse non JSON */ }
    throw new Error(detail);
  }
  const type = r.headers.get('content-type') || '';
  return type.includes('application/json') ? r.json() : r.text();
}

// Téléchargement d'un fichier protégé (rapport TXT, alertes CSV)
export async function telecharger(chemin, nom) {
  const r = await fetch(chemin, { headers: entetes() });
  if (!r.ok) throw new Error(r.statusText);
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement('a');
  a.href = url;
  a.download = nom;
  a.click();
  URL.revokeObjectURL(url);
}

export const fmt = (x, d = 0) =>
  Number(x).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d });
