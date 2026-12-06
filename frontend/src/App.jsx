import { useEffect, useState } from 'react';
import {
  Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { appeler, fmt, session, telecharger } from './api.js';

const MENU = [
  { id: 'accueil', libelle: 'Tableau de bord', icone: '🏠' },
  { id: 'conso', libelle: 'Consommation', icone: '⚡' },
  { id: 'alertes', libelle: 'Alertes', icone: '🔔' },
  { id: 'agent', libelle: 'Agent IA', icone: '🤖' },
  { id: 'rapports', libelle: 'Rapports', icone: '📄' },
  { id: 'params', libelle: 'Paramètres', icone: '⚙' },
];

const LIBELLE_TYPE = {
  marche_hors_production: 'Marche hors production',
  fuite_air: "Fuite d'air",
  pic_consommation: 'Pic électrique',
};
const NIVEAU = {
  pic_consommation: ['Critique', 'bg-red-900/60 text-red-300'],
  fuite_air: ['Moyen', 'bg-amber-900/60 text-amber-300'],
  marche_hors_production: ['Info', 'bg-blue-900/60 text-blue-300'],
};
const LIBELLE_ENERGIE = { electricite: 'Électricité', gaz: 'Gaz', air_comprime: 'Air comprimé' };
const COULEUR_ENERGIE = { electricite: '#3b82f6', gaz: '#f59e0b', air_comprime: '#34d399' };

function Carte({ titre, children, className = '' }) {
  return (
    <div className={`rounded-xl border border-bord bg-carte p-4 ${className}`}>
      {titre && <h3 className="mb-3 text-sm font-semibold">{titre}</h3>}
      {children}
    </div>
  );
}

function Kpi({ libelle, valeur, detail, couleur = 'text-slate-100' }) {
  return (
    <Carte>
      <div className="text-sm text-slate-400">{libelle}</div>
      <div className={`mt-2 text-2xl font-bold ${couleur}`}>{valeur}</div>
      <div className="mt-1 text-xs text-slate-400">{detail}</div>
    </Carte>
  );
}

// ---------- Connexion ----------

function PageConnexion({ onConnecte }) {
  const [email, setEmail] = useState('');
  const [motDePasse, setMotDePasse] = useState('');
  const [erreur, setErreur] = useState('');
  const [chargement, setChargement] = useState(false);
  const [photoAbsente, setPhotoAbsente] = useState(false);

  async function envoyer(e) {
    e.preventDefault();
    setErreur('');
    setChargement(true);
    try {
      const r = await appeler('/api/connexion', {
        method: 'POST',
        body: JSON.stringify({ email, mot_de_passe: motDePasse }),
      });
      session.ecrire(r);
      onConnecte(r);
    } catch (err) {
      setErreur(err.message);
    } finally {
      setChargement(false);
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-emerald-950 p-6">
      {!photoAbsente && (
        <img
          src="/usine.jpg"
          alt="Usine"
          onError={() => setPhotoAbsente(true)}
          className="absolute inset-0 h-full w-full object-cover"
        />
      )}
      <div className="absolute inset-0 bg-fond/30" />

      <div className="relative w-full max-w-sm rounded-2xl border border-bord/60 bg-fond/55 p-8 shadow-2xl backdrop-blur-sm">
        <div className="mb-6 text-center">
          <div className="text-3xl font-bold text-emerald-400">⚡ EnergyPilot</div>
          <div className="mt-1 text-sm text-slate-200">Industrial Energy Intelligence</div>
          <div className="mt-3 text-sm font-semibold text-slate-100">Maîtrisez votre consommation énergétique</div>
        </div>

        <form onSubmit={envoyer} className="space-y-4">
          <h1 className="text-xl font-semibold">Connexion</h1>
          <label className="block text-sm text-slate-400">
            Adresse e-mail professionnelle
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-bord bg-carte px-3 py-2 text-slate-100 outline-none focus:border-emerald-400"
            />
          </label>
          <label className="block text-sm text-slate-400">
            Mot de passe
            <input
              type="password"
              required
              value={motDePasse}
              onChange={(e) => setMotDePasse(e.target.value)}
              className="mt-1 w-full rounded-lg border border-bord bg-carte px-3 py-2 text-slate-100 outline-none focus:border-emerald-400"
            />
          </label>
          {erreur && <p className="rounded-lg bg-red-900/40 p-3 text-sm text-red-200">{erreur}</p>}
          <button
            disabled={chargement}
            className="w-full rounded-lg bg-emerald-400 py-2.5 font-semibold text-emerald-950 disabled:opacity-60"
          >
            {chargement ? 'Connexion…' : 'Se connecter'}
          </button>
          <p className="text-center text-xs text-slate-500">© 2026 EnergyPilot. Tous droits réservés.</p>
        </form>
      </div>
    </div>
  );
}

// ---------- Graphiques et tableaux ----------

function GraphiqueConso({ serie, hauteur = 220 }) {
  return (
    <ResponsiveContainer width="100%" height={hauteur}>
      <AreaChart data={serie} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="degrade" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#34d399" stopOpacity={0.35} />
            <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#1f3554" strokeDasharray="3 3" />
        <XAxis dataKey="label" stroke="#8ea3c0" tick={{ fontSize: 11 }} />
        <YAxis stroke="#8ea3c0" tick={{ fontSize: 11 }} tickFormatter={(v) => fmt(v)} />
        <Tooltip
          contentStyle={{ background: '#101e33', border: '1px solid #1f3554' }}
          formatter={(v) => [`${fmt(v)} kWh`, 'Consommation']}
        />
        <Area type="monotone" dataKey="valeur" stroke="#34d399" strokeWidth={2.5} fill="url(#degrade)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

function Repartition({ valeurs, libelles, couleurs }) {
  const total = Object.values(valeurs).reduce((a, b) => a + b, 0) || 1;
  const donnees = Object.entries(valeurs).map(([cle, valeur]) => ({
    cle,
    nom: libelles[cle] || cle,
    valeur,
    couleur: couleurs[cle] || '#8ea3c0',
    pourcent: (valeur / total) * 100,
  }));
  return (
    <div className="flex items-center gap-4">
      <div className="relative">
        <PieChart width={170} height={170}>
          <Pie data={donnees} dataKey="valeur" innerRadius={55} outerRadius={80} stroke="none">
            {donnees.map((d) => <Cell key={d.cle} fill={d.couleur} />)}
          </Pie>
        </PieChart>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
          <div className="text-sm font-bold">{fmt(total / 1000, 1)}</div>
          <div className="text-[10px] text-slate-400">kWh éq.</div>
        </div>
      </div>
      <ul className="flex-1 space-y-2 text-sm">
        {donnees.map((d) => (
          <li key={d.cle} className="flex justify-between gap-2">
            <span><span style={{ color: d.couleur }}>●</span> {d.nom}</span>
            <b>{fmt(d.pourcent, 0)} %</b>
          </li>
        ))}
      </ul>
    </div>
  );
}

function TableauAlertes({ alertes, limite }) {
  const liste = limite ? alertes.slice(0, limite) : alertes;
  if (liste.length === 0) {
    return <p className="text-sm text-slate-400">Aucune alerte.</p>;
  }
  return (
    <div className="max-h-80 overflow-auto">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-carte text-left text-slate-400">
          <tr>
            <th className="py-2">Niveau</th>
            <th>Alerte</th>
            <th>Date</th>
            <th>Équipement</th>
            <th className="text-right">Coût est.</th>
          </tr>
        </thead>
        <tbody>
          {liste.map((a, i) => {
            const [nom, classe] = NIVEAU[a.type];
            return (
              <tr key={i} className="border-t border-bord">
                <td className="py-2"><span className={`rounded px-2 py-0.5 text-xs ${classe}`}>{nom}</span></td>
                <td>{LIBELLE_TYPE[a.type]}</td>
                <td className="text-slate-400">{a.dt}</td>
                <td>{a.machine}</td>
                <td className="text-right">{fmt(a.cout, 2)} DH</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function Assistant({ date, hauteur = 'h-48' }) {
  const [messages, setMessages] = useState([
    { auteur: 'ia', texte: 'Bonjour. Posez-moi une question sur votre consommation.' },
  ]);
  const [saisie, setSaisie] = useState('');

  async function envoyer(e) {
    e.preventDefault();
    const q = saisie.trim();
    if (!q) return;
    setMessages((m) => [...m, { auteur: 'moi', texte: q }]);
    setSaisie('');
    try {
      const r = await appeler('/api/assistant', {
        method: 'POST',
        body: JSON.stringify({ question: q, date }),
      });
      setMessages((m) => [...m, { auteur: 'ia', texte: r.reponse, moteur: r.moteur }]);
    } catch (err) {
      setMessages((m) => [...m, { auteur: 'ia', texte: `Erreur : ${err.message}` }]);
    }
  }

  return (
    <div className="flex h-full flex-col">
      <div className={`${hauteur} space-y-2 overflow-auto pr-1`}>
        {messages.map((m, i) => (
          <div
            key={i}
            className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${
              m.auteur === 'moi' ? 'ml-auto bg-blue-600' : 'border border-bord bg-[#0f2a3a]'
            }`}
          >
            {m.texte}
            {m.moteur === 'regles' && <div className="mt-1 text-[10px] text-slate-400">Réponse par règles</div>}
          </div>
        ))}
      </div>
      <form onSubmit={envoyer} className="mt-2 flex gap-2">
        <input
          value={saisie}
          onChange={(e) => setSaisie(e.target.value)}
          placeholder="Posez votre question…"
          className="min-w-0 flex-1 rounded-lg border border-bord bg-fond px-3 py-2 text-sm outline-none focus:border-emerald-400"
        />
        <button className="shrink-0 rounded-lg bg-emerald-400 px-4 font-semibold text-emerald-950">➤</button>
      </form>
    </div>
  );
}

function Parametres({ params, onSauver }) {
  const [v, setV] = useState(params);
  const [message, setMessage] = useState('');
  useEffect(() => setV(params), [params]);

  async function enregistrer(e) {
    e.preventDefault();
    const corps = {
      plein: +v.plein, creux: +v.creux, debut: +v.debut, fin: +v.fin,
      fuite_air_m3: +v.fuite_air_m3, pic_kwh: +v.pic_kwh, part_pct: +v.part_pct,
    };
    try {
      await appeler('/api/parametres', { method: 'PUT', body: JSON.stringify(corps) });
      setMessage('Paramètres enregistrés.');
      onSauver();
    } catch (err) {
      setMessage(`Erreur : ${err.message}`);
    }
  }

  const champ = (cle, libelle, extra = {}) => (
    <label className="block text-sm text-slate-400">
      {libelle}
      <input
        className="mt-1 w-full rounded-lg border border-bord bg-fond px-3 py-2 text-slate-100"
        value={v[cle]}
        onChange={(e) => setV({ ...v, [cle]: e.target.value })}
        {...extra}
      />
    </label>
  );

  return (
    <form onSubmit={enregistrer} className="grid max-w-3xl gap-4 md:grid-cols-2">
      <Carte titre="💰 Tarifs">
        <div className="space-y-3">
          {champ('plein', 'Heures pleines (DH/kWh)', { type: 'number', step: '0.01' })}
          {champ('creux', 'Heures creuses (DH/kWh)', { type: 'number', step: '0.01' })}
          {champ('debut', 'Début des heures creuses (0 à 23 h)', { type: 'number', min: 0, max: 23 })}
          {champ('fin', 'Fin des heures creuses (0 à 23 h)', { type: 'number', min: 0, max: 23 })}
        </div>
      </Carte>
      <Carte titre="🎯 Seuils et pilotage">
        <div className="space-y-3">
          {champ('fuite_air_m3', "Fuite d'air suspectée au-delà de (m³/h)", { type: 'number', step: '0.5' })}
          {champ('pic_kwh', 'Pic au-delà de (kWh/h)', { type: 'number', step: '5' })}
          {champ('part_pct', 'Part des heures pleines décalée (%)', { type: 'number', min: 0, max: 100 })}
          <button className="mt-2 rounded-lg bg-emerald-400 px-4 py-2 font-semibold text-emerald-950">
            Enregistrer
          </button>
          {message && <p className="text-sm text-slate-300">{message}</p>}
        </div>
      </Carte>
    </form>
  );
}

// ---------- Tableau de bord (après connexion) ----------

function Tableau({ utilisateur, onDeconnexion }) {
  const [vue, setVue] = useState('accueil');
  const [periode, setPeriode] = useState('semaine');
  const [date, setDate] = useState('2018-02-05');
  const [version, setVersion] = useState(0);
  const [tb, setTb] = useState(null);
  const [erreur, setErreur] = useState('');
  const [alertes, setAlertes] = useState([]);

  useEffect(() => {
    appeler(`/api/tableau-de-bord?periode=${periode}&date=${date}`)
      .then((d) => { setTb(d); setErreur(''); })
      .catch((e) => setErreur(e.message));
    appeler('/api/alertes').then(setAlertes).catch(() => {});
  }, [periode, date, version]);

  const nbATraiter = alertes.filter((a) => a.type !== 'marche_hors_production').length;

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-52 flex-col gap-1 border-r border-bord bg-panneau p-3">
        <div className="px-2 pb-5 pt-2 text-xl font-bold text-emerald-400">⚡ EnergyPilot</div>
        {MENU.map((m) => (
          <button
            key={m.id}
            onClick={() => setVue(m.id)}
            className={`flex items-center gap-2 rounded-lg px-3 py-2 text-left text-sm ${
              vue === m.id ? 'bg-carte text-slate-100 shadow-[inset_3px_0_0_#34d399]' : 'text-slate-400 hover:bg-carte'
            }`}
          >
            <span>{m.icone}</span>
            <span>{m.libelle}</span>
            {m.id === 'alertes' && nbATraiter > 0 && (
              <span className="ml-auto rounded-full bg-red-500 px-2 text-xs text-white">{nbATraiter}</span>
            )}
          </button>
        ))}
        <div className="mt-auto space-y-2 px-2 pt-6 text-xs text-slate-400">
          <div>Connecté : {utilisateur.nom}</div>
          <button onClick={onDeconnexion} className="rounded-lg border border-bord px-3 py-1.5 hover:border-emerald-400">
            Déconnexion
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 p-6">
        <header className="mb-5 flex flex-wrap items-center gap-3">
          <div>
            <h1 className="text-2xl font-semibold">🎛 {MENU.find((m) => m.id === vue)?.libelle}</h1>
            <p className="text-sm text-slate-400">Usine ABC · vue d'ensemble de votre consommation</p>
          </div>
          <div className="ml-auto flex gap-2">
            <select
              value={periode}
              onChange={(e) => setPeriode(e.target.value)}
              className="rounded-lg border border-bord bg-carte px-3 py-2 text-sm"
            >
              <option value="jour">Jour</option>
              <option value="semaine">Semaine</option>
              <option value="mois">Mois</option>
            </select>
            <input
              type="date"
              value={date}
              min="2018-01-01"
              max="2018-12-31"
              onChange={(e) => setDate(e.target.value)}
              className="rounded-lg border border-bord bg-carte px-3 py-2 text-sm"
            />
          </div>
        </header>

        {erreur && <p className="mb-4 rounded-lg bg-red-900/40 p-3 text-sm text-red-200">{erreur}</p>}
        {!tb && !erreur && <p className="text-slate-400">Chargement…</p>}

        {tb && vue === 'accueil' && (
          <div className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
              <Kpi libelle="⚡ Consommation électrique" valeur={`${fmt(tb.kpi.consommation)} kWh`}
                detail={`Période : ${periode}`} />
              <Kpi libelle="💰 Facture estimée" valeur={`${fmt(tb.kpi.facture)} DH`}
                detail={`Tarifs : ${fmt(tb.parametres.plein, 2)} / ${fmt(tb.parametres.creux, 2)} DH`} />
              <Kpi libelle="🔥 Consommation gaz" valeur={`${fmt(tb.kpi.gaz_m3)} m³`}
                detail="Semaine simulée, 1er au 7 juin 2026" />
              <Kpi libelle="⚠ Alertes à traiter" valeur={nbATraiter} couleur="text-red-300"
                detail={<button className="text-emerald-400" onClick={() => setVue('alertes')}>Voir détails →</button>} />
            </div>

            <div className="grid gap-4 xl:grid-cols-3">
              <Carte titre="📊 Évolution de la consommation électrique" className="xl:col-span-2">
                <GraphiqueConso serie={tb.serie} />
                <p className="mt-2 text-xs text-slate-400">Source : données réelles de l'usine, année 2018.</p>
              </Carte>
              <Carte titre="🧩 Consommation par énergie">
                <Repartition valeurs={tb.energies} libelles={LIBELLE_ENERGIE} couleurs={COULEUR_ENERGIE} />
                <p className="mt-2 text-xs text-slate-400">
                  Semaine simulée. Gaz converti en kWh à {fmt(10)} kWh/m³ et air comprimé à 0,1 kWh/m³ (hypothèses).
                </p>
              </Carte>
            </div>

            <div className="grid gap-4 xl:grid-cols-4">
              <Carte titre="🔔 Alertes récentes" className="xl:col-span-2">
                <TableauAlertes alertes={alertes} limite={5} />
                <p className="mt-2 text-xs text-slate-400">Source : simulation, semaine du 1er au 7 juin 2026.</p>
              </Carte>
              <Carte titre="🤖 Agent IA : votre assistant énergétique">
                <Assistant date={date} />
              </Carte>
              <Carte titre="📄 Rapport & export">
                <p className="mb-3 text-sm text-slate-400">Générez un rapport complet ou exportez les alertes.</p>
                <button onClick={() => telecharger('/api/rapport.txt', 'rapport_energie.txt')}
                  className="mb-2 block w-full rounded-lg bg-emerald-400 py-2 font-semibold text-emerald-950">
                  Générer un rapport (TXT)
                </button>
                <button onClick={() => telecharger('/api/alertes/export.csv', 'alertes_energie.csv')}
                  className="block w-full rounded-lg border border-bord py-2 text-sm">
                  Exporter les alertes (CSV)
                </button>
                <div className="mt-4 text-sm text-slate-400">
                  Tarif HP : {fmt(tb.parametres.plein, 2)} DH/kWh<br />
                  Tarif HC : {fmt(tb.parametres.creux, 2)} DH/kWh
                </div>
              </Carte>
            </div>

            <Carte titre="💡 Recommandations clés">
              <div className="flex flex-wrap items-center gap-6">
                <ul className="flex-1 space-y-1 text-sm">
                  {tb.recommandations.map((r, i) => (
                    <li key={i}><span className="text-emerald-400">✔</span> {r}</li>
                  ))}
                </ul>
                <div className="min-w-56 rounded-xl border border-emerald-800 bg-emerald-950/60 p-4 text-center">
                  <div className="text-sm text-slate-400">Économie potentielle</div>
                  <div className="mt-1 text-2xl font-bold text-emerald-400">≈ {fmt(tb.economie.mois)} DH / mois</div>
                  <div className="mt-1 text-xs text-slate-400">
                    {fmt(tb.economie.an)} DH par an, soit {fmt(tb.parametres.part_pct)} % des heures pleines décalées
                  </div>
                </div>
              </div>
            </Carte>
          </div>
        )}

        {tb && vue === 'conso' && (
          <Carte titre="⚡ Consommation détaillée (période choisie)">
            <GraphiqueConso serie={tb.serie} hauteur={380} />
          </Carte>
        )}

        {vue === 'alertes' && (
          <Carte titre={`🔔 Toutes les alertes (${alertes.length})`}>
            <TableauAlertes alertes={alertes} />
          </Carte>
        )}

        {vue === 'agent' && (
          <Carte titre="🤖 Agent IA" className="max-w-2xl">
            <Assistant date={date} hauteur="h-96" />
            <p className="mt-2 text-xs text-slate-400">
              Si Ollama tourne en local, les réponses viennent du modèle. Sinon, l'assistant répond par règles.
            </p>
          </Carte>
        )}

        {vue === 'rapports' && (
          <Carte titre="📄 Rapports et exports" className="max-w-xl">
            <div className="flex gap-3">
              <button onClick={() => telecharger('/api/rapport.txt', 'rapport_energie.txt')}
                className="rounded-lg bg-emerald-400 px-4 py-2 font-semibold text-emerald-950">Rapport (TXT)</button>
              <button onClick={() => telecharger('/api/alertes/export.csv', 'alertes_energie.csv')}
                className="rounded-lg border border-bord px-4 py-2">Alertes (CSV)</button>
            </div>
          </Carte>
        )}

        {tb && vue === 'params' && (
          <Parametres params={tb.parametres} onSauver={() => setVersion((v) => v + 1)} />
        )}
      </main>
    </div>
  );
}

// ---------- Racine : connexion ou tableau de bord ----------

export default function App() {
  const [utilisateur, setUtilisateur] = useState(session.lire());

  useEffect(() => {
    const expiree = () => setUtilisateur(null);
    window.addEventListener('session-expiree', expiree);
    return () => window.removeEventListener('session-expiree', expiree);
  }, []);

  async function deconnecter() {
    try { await appeler('/api/deconnexion', { method: 'POST' }); } catch { /* session déjà fermée */ }
    session.effacer();
    setUtilisateur(null);
  }

  if (!utilisateur) return <PageConnexion onConnecte={setUtilisateur} />;
  return <Tableau utilisateur={utilisateur} onDeconnexion={deconnecter} />;
}
