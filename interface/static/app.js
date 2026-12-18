/* Écran de contrôle de la lampe vocale (étape 13).
   Ce fichier ne fait AUCUN traitement du signal : il envoie les demandes au serveur Python
   (app.py), puis dessine ce qu'il renvoie (lampe, mot, confiance, signal, spectrogramme). */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const ico = (n) => `<svg class="i"><use href="#i-${n}"/></svg>`;
const nombre = (v, d = 2) => Number(v).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });

// orthographe affichée (les noms de fichiers n'ont ni accent ni tiret)
const AFFICHAGE = { allume_toi: "allume-toi", eteint_toi: "éteins-toi", takkal: "takkal",
                    Houbbu: "houbbu", fayal: "fayal", gnif: "gnif" };
const LANGUES = { fr: "Français", wo: "Wolof", pu: "Pulaar" };
const ICONE_BRUIT = { "": "volume-x", "white_noise.wav": "radio", "running_tap.wav": "droplets",
                      "doing_the_dishes.wav": "utensils-crossed", "ventilateur.wav": "fan" };
const PIEGES = { silence: "Silence", inconnu: "Mot inconnu" };

const S = { conf: null, mode: "inconnue", utilisateur: null, bruit: "", snr: 10, seuil: null,
            occupe: false, dernier: null, vue: "entree", lampe: "off" };

// ------------------------------------------------------------------ outils
async function api(url, corps) {
  const opt = corps === undefined ? {}
    : corps instanceof FormData ? { method: "POST", body: corps }
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) };
  const r = await fetch(url, opt);
  const j = await r.json().catch(() => ({ erreur: `Erreur du serveur (${r.status})` }));
  if (!r.ok) throw new Error(j.erreur || `Erreur ${r.status}`);
  return j;
}

function toast(texte, type = "") {
  const t = document.createElement("div");
  t.className = `toast ${type}`;
  t.innerHTML = `${ico(type === "info" ? "info" : "triangle-alert")}<span></span>`;
  t.lastChild.textContent = texte;
  $("#toasts").append(t);
  setTimeout(() => t.remove(), 4500);
}

function rejouer(el, classe) {          // relance une animation CSS même si la classe est déjà là
  el.classList.remove(classe);
  void el.offsetWidth;
  el.classList.add(classe);
}

function radio(groupe, bouton) {
  $$("[role=radio]", groupe).forEach((b) => b.setAttribute("aria-checked", String(b === bouton)));
}

function params() {
  return { bruit: S.bruit, snr: S.bruit ? S.snr : null, seuil: S.seuil,
           utilisateur: S.mode === "mixte" ? S.utilisateur : null };
}

const motAffiche = (commande) => AFFICHAGE[S.conf.mots[commande]] ?? PIEGES[commande] ?? commande;

// ------------------------------------------------------------ démarrage
async function init() {
  try {
    S.conf = await api("/api/etat");
  } catch (e) {
    toast("Le serveur ne répond pas. Lancez python app.py dans le dossier interface.");
    return;
  }
  const c = S.conf;
  S.seuil = c.seuil;

  const puce = $("#puce-micro");
  const ok = !c.micro.startsWith("indisponible");
  puce.classList.add(ok ? "ok" : "ko");
  $("#nom-micro").textContent = ok ? "Micro prêt" : "Micro indisponible";
  puce.title = c.micro;
  $("#n-refs").textContent = c.n_corpus;
  majLampeReelle(c.lampe);

  // locuteurs du corpus
  $("#locuteur").insertAdjacentHTML("beforeend", c.locuteurs.map((l) => `<option>${l}</option>`).join(""));

  // boutons des mots du corpus : 3 pour allumer, 3 pour éteindre, 2 pièges
  const bouton = (cmd) => {
    const [, langue] = cmd.split("_");
    const sous = langue ? LANGUES[langue] : "à ignorer";
    return `<button class="mot-corpus${langue ? "" : " piege"}" data-commande="${cmd}"><b>${motAffiche(cmd)}</b><small>${sous}</small></button>`;
  };
  $("#mots-corpus").innerHTML =
    `<span class="groupe-mots on">${ico("lightbulb")}Allumer</span>` + c.commandes.filter((x) => x.startsWith("on")).map(bouton).join("") +
    `<span class="groupe-mots">${ico("lightbulb-off")}Éteindre</span>` + c.commandes.filter((x) => x.startsWith("off")).map(bouton).join("") +
    `<span class="groupe-mots">${ico("triangle-alert")}Pièges</span><div class="large">${bouton("silence")}${bouton("inconnu")}</div>`;

  // bruits et niveaux
  const bruits = [{ fichier: "", nom: "Aucun" }, ...c.bruits];
  $("#bruits").innerHTML = bruits.map((b) =>
    `<button class="bruit" role="radio" aria-checked="${b.fichier === ""}" data-bruit="${b.fichier}">${ico(ICONE_BRUIT[b.fichier] || "volume-2")}${b.nom}</button>`).join("");
  $("#niveaux").innerHTML = Object.entries(c.niveaux).sort((a, b) => b[1] - a[1]).map(([nom, snr]) =>
    `<button role="radio" aria-checked="${snr === S.snr}" data-snr="${snr}">${nom[0].toUpperCase() + nom.slice(1)} <small>${snr} dB</small></button>`).join("");
  majBruit();

  // curseur de prudence : de 75 % à 130 % du seuil réglé à l'étape 9
  const curseur = $("#seuil");
  Object.assign(curseur, { min: (c.seuil * 0.75).toFixed(2), max: (c.seuil * 1.3).toFixed(2), step: "0.01", value: c.seuil });
  majSeuil();

  majMode();
  brancher();
  // ?demo=on_wo&loc=L03 : affiche directement un exemple du corpus (captures d'écran pour la présentation)
  const q = new URLSearchParams(location.search);
  if (q.get("demo")) document.documentElement.classList.add("capture");
  if (q.get("demo")) lancer(() => api("/api/corpus", { commande: q.get("demo"), locuteur: q.get("loc") || "", ...params() }));
}

// ------------------------------------------------------------ événements
function brancher() {
  $("#parler").addEventListener("click", parler);
  document.addEventListener("keydown", (e) => {
    const champ = ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName);
    if (e.code === "Space" && !champ && !$("#enrolement").open) {
      e.preventDefault();
      if (!e.repeat) parler();
    }
  });

  $("#mots-corpus").addEventListener("click", (e) => {
    const b = e.target.closest("[data-commande]");
    if (b) lancer(() => api("/api/corpus", { commande: b.dataset.commande, locuteur: $("#locuteur").value, ...params() }));
  });

  const depot = $("#depot");
  $("#fichier").addEventListener("change", (e) => e.target.files[0] && envoyerFichier(e.target.files[0]));
  depot.addEventListener("dragover", (e) => { e.preventDefault(); depot.classList.add("survol"); });
  depot.addEventListener("dragleave", () => depot.classList.remove("survol"));
  depot.addEventListener("drop", (e) => {
    e.preventDefault();
    depot.classList.remove("survol");
    if (e.dataTransfer.files[0]) envoyerFichier(e.dataTransfer.files[0]);
  });

  $("#bruits").addEventListener("click", (e) => {
    const b = e.target.closest("[data-bruit]");
    if (!b) return;
    radio($("#bruits"), b);
    S.bruit = b.dataset.bruit;
    majBruit();
    reanalyser();
  });
  $("#niveaux").addEventListener("click", (e) => {
    const b = e.target.closest("[data-snr]");
    if (!b) return;
    radio($("#niveaux"), b);
    S.snr = Number(b.dataset.snr);
    majBruit();
    reanalyser();
  });

  let attente;
  $("#seuil").addEventListener("input", () => {
    majSeuil();
    clearTimeout(attente);
    attente = setTimeout(reanalyser, 180);
  });
  $("#seuil-defaut").addEventListener("click", () => {
    $("#seuil").value = S.conf.seuil;
    majSeuil();
    reanalyser();
  });

  $$(".mode [data-mode]").forEach((b) => b.addEventListener("click", () => choisirMode(b.dataset.mode)));

  $("#choix-signal").addEventListener("click", (e) => {
    const b = e.target.closest("[data-signal]");
    if (!b) return;
    radio($("#choix-signal"), b);
    S.vue = b.dataset.signal;
    if (S.dernier) dessinerSignal(S.dernier, true);
  });
  $("#ecouter-entree").addEventListener("click", () => ecouter("entree"));
  $("#ecouter-nettoye").addEventListener("click", () => ecouter("nettoye"));

  let redim;
  window.addEventListener("resize", () => {
    clearTimeout(redim);
    redim = setTimeout(() => S.dernier && dessinerSignal(S.dernier, false), 150);
  });

  brancherEnrolement();
}

function majBruit() {
  const aucun = !S.bruit;
  $("#niveaux").setAttribute("aria-disabled", String(aucun));
  const nom = S.conf.bruits.find((b) => b.fichier === S.bruit)?.nom;
  $("#note-bruit").textContent = aucun
    ? "Le bruit est ajouté au signal avant toute la chaîne, comme dans les mesures."
    : `${nom} ajouté avec un SNR de ${S.snr} dB, mesuré sur la parole. Changez de bruit : le même ordre est réanalysé aussitôt.`;
}

function majSeuil() {
  S.seuil = Number($("#seuil").value);
  $("#valeur-seuil").textContent = nombre(S.seuil);
}

function choisirMode(mode) {
  if (mode === "mixte" && !S.utilisateur) {
    const prets = S.conf.utilisateurs.filter((u) => u.n > 0).sort((a, b) => b.n - a.n);
    if (!prets.length) {
      toast("Enrôlez d'abord une voix : la lampe a besoin de vos exemples.", "info");
      ouvrirEnrolement();
      return;
    }
    S.utilisateur = prets[0].nom;
  }
  S.mode = mode;
  majMode();
  reanalyser();
}

function majMode() {
  $$(".mode [data-mode]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.mode === S.mode)));
  $("#libelle-mixte").textContent = S.utilisateur ? `Corpus + ${S.utilisateur}` : "Ma voix + corpus";
}

// ---------------------------------------------------------- les demandes
async function lancer(demande) {
  if (S.occupe) return;
  S.occupe = true;
  try {
    afficher(await demande());
  } catch (e) {
    toast(e.message);
  } finally {
    S.occupe = false;
  }
}

function reanalyser() {
  if (S.dernier) lancer(() => api("/api/reanalyser", params()));
}

function envoyerFichier(f) {
  const donnees = new FormData();
  donnees.append("fichier", f);
  Object.entries(params()).forEach(([k, v]) => v !== null && v !== "" && donnees.append(k, v));
  lancer(() => api("/api/fichier", donnees));
  $("#fichier").value = "";
}

function consigne(titre, detail) {
  $("#consigne-titre").textContent = titre;
  $("#consigne-detail").innerHTML = detail;
}

async function parler() {
  if (S.occupe) return;
  S.occupe = true;
  const b = $("#parler");
  b.disabled = true;
  rejouer(b, "enregistre");
  consigne("Parlez maintenant", "Dites un des six ordres, dans la langue de votre choix.");
  const fin = setTimeout(() => {
    b.classList.remove("enregistre");
    b.classList.add("calcule");
    consigne("Analyse en cours", "Nettoyage, MFCC, puis comparaison DTW.");
  }, 2000);
  try {
    afficher(await api("/api/micro", params()));
  } catch (e) {
    toast(e.message);
  } finally {
    clearTimeout(fin);
    b.classList.remove("enregistre", "calcule");
    b.disabled = false;
    consigne("Appuyez, puis parlez", "Enregistrement de 2 secondes. Raccourci : <kbd>Espace</kbd>");
    S.occupe = false;
  }
}

// ------------------------------------------------------------ affichage
function verdict(r) {
  if (!r.attendu) return null;
  if (!S.conf.commandes.includes(r.attendu))
    return r.action ? { c: "faux", t: "Fausse alarme", i: "triangle-alert" } : { c: "juste", t: "Bien ignoré", i: "check" };
  if (!r.action) return { c: "", t: "Ordre ignoré", i: "circle-help" };
  if (r.commande === r.attendu) return { c: "juste", t: "Juste", i: "check" };
  if (r.concept === r.attendu.split("_")[0]) return { c: "juste", t: "Bonne action", i: "check" };
  return { c: "faux", t: "Erreur", i: "x" };
}

function afficher(r) {
  S.dernier = r;
  const scene = $("#scene");
  const accepte = Boolean(r.action);

  // 1. la lampe
  if (accepte) {
    const avant = S.lampe;
    S.lampe = r.action;
    scene.dataset.lampe = r.action;
    if (r.action === "on") {
      rejouer(scene, "allumage");
      if (avant !== "on") particules();
    } else {
      rejouer(scene, "extinction");
    }
  } else {
    rejouer(scene, "doute");
  }
  $("#etat-lampe").textContent = accepte
    ? (r.action === "on" ? "La lampe est allumée" : "La lampe est éteinte")
    : "La lampe ne bouge pas";

  // 2. le mot reconnu
  const mot = $("#mot");
  mot.className = "mot";
  mot.textContent = accepte ? motAffiche(r.commande) : "Je n'ai pas compris";
  if (!accepte) mot.classList.add("refuse");
  rejouer(mot, "entre");

  const v = verdict(r);
  const etiquettes = [];
  if (accepte) {
    etiquettes.push(`<span class="etiquette">${ico("languages")}${LANGUES[r.langue]}</span>`);
    etiquettes.push(r.action === "on"
      ? `<span class="etiquette on">${ico("lightbulb")}Allumer</span>`
      : `<span class="etiquette off">${ico("lightbulb-off")}Éteindre</span>`);
  } else {
    etiquettes.push(`<span class="etiquette">${ico("circle-help")}Le plus proche : ${motAffiche(r.commande)}</span>`);
  }
  if (v) etiquettes.push(`<span class="etiquette ${v.c}">${ico(v.i)}${v.t}</span>`);
  $("#etiquettes").innerHTML = etiquettes.join("");

  $("#explication").innerHTML = accepte
    ? `Doute de <b>${nombre(r.doute)}</b>, sous le seuil de <b>${nombre(r.seuil)}</b> : la lampe obéit.`
    : `Le mot le plus proche, « ${motAffiche(r.commande)} », est trop loin : doute de <b>${nombre(r.doute)}</b>, au-dessus du seuil de <b>${nombre(r.seuil)}</b>. Dans le doute, la lampe ne fait rien.`;

  // 3. confiance, distances, détails
  jauge(r.confiance ?? 0);
  distances(r);
  details(r);
  $("#n-refs").textContent = r.n_references;

  // 4. chaîne de traitement, signal, historique
  chaine(r);
  dessinerSignal(r, true);
  $("#signal-vide").classList.add("cache");
  $("#ecouter-entree").disabled = false;
  $("#ecouter-nettoye").disabled = !r.nettoye;
  historique(r);
  majLampeReelle(r.lampe_reelle);
}

function jauge(c) {
  const arc = $("#jauge-valeur");
  arc.style.strokeDashoffset = 251.33 * (1 - c);
  arc.classList.toggle("faible", c < 0.5);
  const el = $("#confiance");
  const depart = Number(el.dataset.v || 0);
  const but = Math.floor(c * 100);          // 49,7 % doit rester sous le trait des 50 %
  el.dataset.v = but;
  if (document.documentElement.classList.contains("capture")) { el.textContent = but; return; }
  const t0 = performance.now();
  const pas = (t) => {
    const p = Math.min(1, (t - t0) / 900);
    el.textContent = Math.round(depart + (but - depart) * (1 - Math.pow(1 - p, 3)));
    if (p < 1) requestAnimationFrame(pas);
  };
  requestAnimationFrame(pas);
}

function distances(r) {
  const d = r.distances_par_commande;
  const valeurs = Object.values(d).filter((x) => x !== null);
  const max = Math.max(r.seuil * 1.5, ...valeurs) * 1.05;
  const meilleur = r.commande;
  const zone = $("#distances");
  if (!zone.children.length) {
    zone.innerHTML = S.conf.commandes.map((c) =>
      `<div class="distance ${c.split("_")[0]}" data-c="${c}"><span class="nom"><i></i>${motAffiche(c)}</span>` +
      `<span class="piste"><span class="barre"></span><span class="seuil-trait"></span></span><span class="val">-</span></div>`).join("");
  }
  for (const ligne of zone.children) {
    const c = ligne.dataset.c;
    const val = d[c];
    ligne.classList.toggle("meilleur", c === meilleur);
    $(".barre", ligne).style.width = val === null ? "100%" : `${(100 * val) / max}%`;
    $(".seuil-trait", ligne).style.left = `${(100 * r.seuil) / max}%`;
    $(".val", ligne).textContent = val === null ? "-" : nombre(val);
  }
}

function details(r) {
  const origine = r.reference_origine.startsWith("utilisateur:")
    ? `${r.reference_origine.split(":")[1]} (enrôlé)` : `${r.reference_origine.split(":")[1]} (corpus)`;
  const nomBruit = r.bruit ? `${S.conf.bruits.find((b) => b.fichier === r.bruit)?.nom}, ${r.snr_ajoute} dB` : "aucun";
  const lignes = [
    ["Source", r.source],
    ...(r.attendu ? [["Mot attendu", motAffiche(r.attendu)]] : []),
    ...(r.locuteur_exclu ? [["Retiré des références", r.locuteur_exclu]] : []),
    ["Bruit ajouté", nomBruit],
    ["SNR estimé", r.snr_estime === null ? "-" : `${nombre(r.snr_estime, 1)} dB`],
    ["Nettoyage", r.nettoye ? "appliqué" : "inutile"],
    ["Parole détectée", `${nombre(r.debut)} à ${nombre(r.fin)} s`],
    ["Références", r.n_references],
    ["Plus proche", origine],
    ["Calcul", `${Math.round(r.duree_calcul * 1000)} ms`],
    ...(r.lampe_reelle ? [["Lampe réelle", r.lampe_reelle.ok ? `ordre reçu en ${r.lampe_reelle.ms} ms` : "injoignable"]] : []),
  ];
  const dl = $("#details");
  dl.innerHTML = lignes.map(([k]) => `<dt>${k}</dt><dd></dd>`).join("");
  $$("dd", dl).forEach((dd, i) => { dd.textContent = lignes[i][1]; });
}

// vraie lampe sur la Raspberry Pi (étape 15) : voyant affiché seulement si app.py --lampe est utilisé
let lampeSignalee = false;
function majLampeReelle(l) {
  if (!l) return;
  const puce = $("#puce-lampe");
  puce.hidden = false;
  puce.classList.toggle("ok", l.ok);
  puce.classList.toggle("ko", !l.ok);
  $("#nom-lampe").textContent = l.ok ? `Lampe réelle ${l.etat === "on" ? "allumée" : "éteinte"}` : "Lampe réelle injoignable";
  puce.title = l.ok ? `${l.url} (réponse en ${l.ms} ms)` : `${l.url} : ${l.erreur}`;
  if (!l.ok && !lampeSignalee) toast("La vraie lampe ne répond pas. L'écran continue de marcher sans elle.");
  lampeSignalee = !l.ok;
}

function chaine(r) {
  const etapes = $$("#chaine li");
  etapes.forEach((li) => li.classList.remove("actif", "saute"));
  etapes.forEach((li, i) => setTimeout(() => {
    li.classList.add(li.dataset.etape === "nettoyage" && !r.nettoye ? "saute" : "actif");
  }, 110 * i));
}

function historique(r) {
  const h = $("#historique");
  const el = document.createElement("span");
  const type = r.action || "rien";
  const icone = { on: "lightbulb", off: "lightbulb-off", rien: "circle-help" }[type];
  const heure = new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  el.className = `histo ${type}`;
  el.innerHTML = `${ico(icone)}<span></span><time>${heure}</time>`;
  el.children[1].textContent = r.action ? motAffiche(r.commande) : "ignoré";
  h.prepend(el);
  while (h.children.length > 6) h.lastChild.remove();
}

function particules() {
  const scene = $("#scene");
  const boite = $("#lampe").getBoundingClientRect();
  const base = scene.getBoundingClientRect();
  const cx = boite.left - base.left + boite.width / 2;
  const cy = boite.top - base.top + boite.width * (200 / 300);
  for (let k = 0; k < 16; k++) {
    const p = document.createElement("span");
    p.className = "particule";
    const angle = Math.random() * Math.PI * 2;
    const r = 30 + Math.random() * 50;
    p.style.left = `${cx + Math.cos(angle) * r}px`;
    p.style.top = `${cy + Math.sin(angle) * r}px`;
    p.style.setProperty("--x", `${(Math.random() - 0.5) * 80}px`);
    p.style.setProperty("--d", `${2 + Math.random() * 2}s`);
    p.style.animationDelay = `${Math.random() * 0.4}s`;
    scene.append(p);
    p.addEventListener("animationend", () => p.remove());
  }
}

// --------------------------------------------------------------- dessins
function preparer(canvas) {
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h };
}

function animer(dessin, anime) {
  if (!anime || matchMedia("(prefers-reduced-motion: reduce)").matches) return dessin(1);
  const t0 = performance.now();
  const pas = (t) => {
    const p = Math.min(1, (t - t0) / 650);
    dessin(1 - Math.pow(1 - p, 3));
    if (p < 1) requestAnimationFrame(pas);
  };
  requestAnimationFrame(pas);
}

function zoneParole(ctx, r, w, h) {
  if (!(r.fin > r.debut)) return;
  const x0 = (r.debut / r.duree) * w, x1 = (r.fin / r.duree) * w;
  ctx.fillStyle = "rgba(255,181,71,.10)";
  ctx.fillRect(x0, 0, x1 - x0, h);
  ctx.strokeStyle = "rgba(255,181,71,.55)";
  ctx.setLineDash([4, 4]);
  ctx.lineWidth = 1;
  for (const x of [x0, x1]) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
  ctx.setLineDash([]);
}

function grilleTemps(ctx, r, w, h) {
  ctx.strokeStyle = "rgba(255,255,255,.05)";
  ctx.lineWidth = 1;
  for (let t = 0.5; t < r.duree; t += 0.5) {
    const x = Math.round((t / r.duree) * w) + 0.5;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
  }
}

function dessinerOnde(canvas, onde, r, couleurs, anime) {
  const { ctx, w, h } = preparer(canvas);
  const n = onde.max.length;
  const m = Math.max(1e-6, ...onde.max.map(Math.abs), ...onde.min.map(Math.abs));
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, couleurs[0]); grad.addColorStop(0.5, couleurs[1]); grad.addColorStop(1, couleurs[0]);
  const col = w / n;
  animer((p) => {
    ctx.clearRect(0, 0, w, h);
    grilleTemps(ctx, r, w, h);
    zoneParole(ctx, r, w, h);
    ctx.fillStyle = grad;
    const fin = Math.floor(n * p);
    for (let i = 0; i < fin; i++) {
      const haut = h / 2 - (onde.max[i] / m) * (h / 2 - 10);
      const bas = h / 2 - (onde.min[i] / m) * (h / 2 - 10);
      ctx.fillRect(i * col, haut, Math.max(1, col * 0.72), Math.max(1, bas - haut));
    }
  }, anime);
}

// palette chaude (du fond de la nuit au blanc de l'ampoule), 256 couleurs
const PALETTE = (() => {
  const reperes = [[0, [10, 12, 17]], [0.3, [52, 24, 70]], [0.55, [168, 52, 70]], [0.78, [255, 143, 61]], [1, [255, 236, 190]]];
  const lut = [];
  for (let k = 0; k < 256; k++) {
    const t = k / 255;
    const j = reperes.findIndex(([x]) => x >= t);
    const [x1, c1] = reperes[Math.max(0, j - 1)], [x2, c2] = reperes[j];
    const a = x2 === x1 ? 0 : (t - x1) / (x2 - x1);
    lut.push(c1.map((v, i) => Math.round(v + (c2[i] - v) * a)));
  }
  return lut;
})();

function dessinerSpectre(canvas, S2, r, anime) {
  const { ctx, w, h } = preparer(canvas);
  const nf = S2.length, nt = S2[0].length;
  const image = new ImageData(nt, nf);
  for (let f = 0; f < nf; f++) {
    for (let t = 0; t < nt; t++) {
      const [R, G, B] = PALETTE[S2[f][t]];
      const k = ((nf - 1 - f) * nt + t) * 4;           // basses fréquences en bas
      image.data[k] = R; image.data[k + 1] = G; image.data[k + 2] = B; image.data[k + 3] = 255;
    }
  }
  const hors = document.createElement("canvas");
  hors.width = nt; hors.height = nf;
  hors.getContext("2d").putImageData(image, 0, 0);
  ctx.imageSmoothingEnabled = true;
  animer((p) => {
    ctx.clearRect(0, 0, w, h);
    ctx.drawImage(hors, 0, 0, Math.max(1, nt * p), nf, 0, 0, w * p, h);
    const x0 = (r.debut / r.duree) * w, x1 = (r.fin / r.duree) * w;
    ctx.strokeStyle = "rgba(255,255,255,.5)";
    ctx.setLineDash([4, 4]);
    for (const x of [x0, x1]) if (x <= w * p) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
    ctx.setLineDash([]);
  }, anime);
}

function dessinerSignal(r, anime) {
  const nettoye = S.vue === "nettoye";
  dessinerOnde($("#onde"), nettoye ? r.onde_nettoyee : r.onde_entree, r,
               nettoye ? ["#7AB4FF", "#CFE3FF"] : ["#FF8F3D", "#FFD08A"], anime);
  dessinerSpectre($("#spectre"), nettoye ? r.spectre_nettoye : r.spectre_entree, r, anime);
  const pas = r.duree / 4;
  $(".axe-temps").innerHTML = [0, 1, 2, 3, 4].map((k) => `<span>${nombre(k * pas, k * pas % 1 ? 1 : 0)}${k === 4 || k === 0 ? " s" : ""}</span>`).join("");
}

function ecouter(quoi) {
  const lecteur = $("#lecteur");
  const bouton = $(`#ecouter-${quoi}`);
  $$(".lecture .bouton").forEach((b) => b.classList.remove("joue"));
  lecteur.src = `/api/audio/${quoi}.wav?t=${Date.now()}`;
  lecteur.play().then(() => bouton.classList.add("joue")).catch(() => toast("Lecture impossible."));
  lecteur.onended = () => bouton.classList.remove("joue");
}

// -------------------------------------------------------------- enrôlement
const E = { nom: null, faits: new Set(), courant: null, ordre: [] };

function ouvrirEnrolement() {
  montrerEtape("enr-nom");
  const liste = $("#liste-utilisateurs");
  liste.innerHTML = S.conf.utilisateurs.map((u) =>
    `<button data-nom="${u.nom}">${ico("users")}${u.nom} <small>${u.n}/30</small></button>`).join("");
  $("#enrolement").showModal();
  setTimeout(() => $("#nom-utilisateur").focus(), 50);
}

function montrerEtape(id) {
  $$(".etape-enrolement").forEach((el) => { el.hidden = el.id !== id; });
}

function brancherEnrolement() {
  E.ordre = S.conf.reps_reference.flatMap((r) => S.conf.commandes.map((c) => [c, r]));
  $("#ouvrir-enrolement").addEventListener("click", ouvrirEnrolement);
  $("#fermer-enrolement").addEventListener("click", () => $("#enrolement").close());
  $("#commencer-enrolement").addEventListener("click", () => commencer($("#nom-utilisateur").value.trim()));
  $("#nom-utilisateur").addEventListener("keydown", (e) => e.key === "Enter" && commencer(e.target.value.trim()));
  $("#liste-utilisateurs").addEventListener("click", (e) => {
    const b = e.target.closest("[data-nom]");
    if (b) commencer(b.dataset.nom);
  });
  $("#prise-micro").addEventListener("click", prendre);
  $("#prise-ecouter").addEventListener("click", () => {
    const l = $("#lecteur");
    l.src = `/api/enrolement/prise.wav?t=${Date.now()}`;
    l.play();
  });
  $("#prise-garder").addEventListener("click", garder);
  $("#utiliser-voix").addEventListener("click", () => {
    S.utilisateur = E.nom;
    $("#enrolement").close();
    choisirMode("mixte");
  });
  $("#grille-prises").innerHTML =
    S.conf.commandes.map((c) => `<em>${motAffiche(c)}</em>`).join("") +
    E.ordre.map(([c, r]) => `<span data-cle="${c}_${r}"></span>`).join("");
}

async function commencer(nom) {
  if (!/^[a-z0-9_]+$/.test(nom)) {
    toast("Identifiant : lettres minuscules sans accent, chiffres ou « _ ».");
    return;
  }
  try {
    const { faits } = await api(`/api/enrolement/${nom}`);
    E.nom = nom;
    E.faits = new Set(faits);
    suivant();
  } catch (e) {
    toast(e.message);
  }
}

function suivant() {
  const total = E.ordre.length;
  $$("#grille-prises span").forEach((s) => {
    s.classList.toggle("fait", E.faits.has(s.dataset.cle));
    s.classList.remove("courant");
  });
  $("#barre-enrolement").style.width = `${(100 * E.faits.size) / total}%`;
  $("#compteur-enrolement").textContent = `${E.faits.size} / ${total}`;
  const p = E.ordre.find(([c, r]) => !E.faits.has(`${c}_${r}`));
  if (!p) { montrerEtape("enr-fin"); return; }
  montrerEtape("enr-prise");
  E.courant = p;
  const [c] = p;
  $(`#grille-prises span[data-cle="${c}_${p[1]}"]`).classList.add("courant");
  const motEl = $("#mot-a-dire");
  motEl.textContent = motAffiche(c);
  rejouer(motEl, "entre");
  const [concept, langue] = c.split("_");
  $("#etiquettes-a-dire").innerHTML = `<span class="etiquette">${ico("languages")}${LANGUES[langue]}</span>` +
    (concept === "on" ? `<span class="etiquette on">${ico("lightbulb")}Allumer</span>` : `<span class="etiquette off">${ico("lightbulb-off")}Éteindre</span>`);
  message("Appuyez sur le micro, puis parlez.", "");
  $("#prise-ecouter").disabled = true;
  $("#prise-garder").disabled = true;
  const { ctx, w, h } = preparer($("#onde-prise"));
  ctx.clearRect(0, 0, w, h);
}

function message(texte, type) {
  const m = $("#message-prise");
  m.textContent = texte;
  m.className = `message-prise ${type}`;
}

async function prendre() {
  if (S.occupe || !E.courant) return;
  S.occupe = true;
  const b = $("#prise-micro");
  b.disabled = true;
  rejouer(b, "enregistre");
  message(`Dites « ${motAffiche(E.courant[0])} » maintenant.`, "");
  try {
    const [commande, rep] = E.courant;
    const r = await api("/api/enrolement/prise", { nom: E.nom, commande, rep });
    const faux = { debut: 0, fin: 0, duree: 2 };
    dessinerOnde($("#onde-prise"), r.onde, faux, ["#FF8F3D", "#FFD08A"], true);
    $("#prise-ecouter").disabled = false;
    if (r.probleme) {
      message(`Problème : ${r.probleme}. Recommencez.`, "ko");
      $("#prise-garder").disabled = true;
    } else {
      message("Bonne prise. Écoutez-la si vous voulez, puis gardez-la.", "ok");
      $("#prise-garder").disabled = false;
      $("#prise-garder").focus();
    }
  } catch (e) {
    message(e.message, "ko");
  } finally {
    b.classList.remove("enregistre");
    b.disabled = false;
    S.occupe = false;
  }
}

async function garder() {
  try {
    const r = await api("/api/enrolement/garder", {});
    E.faits.add(E.courant.join("_"));
    S.conf.utilisateurs = r.utilisateurs;
    suivant();
  } catch (e) {
    toast(e.message);
  }
}

init();
