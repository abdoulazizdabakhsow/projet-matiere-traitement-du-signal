/* Guide vidéo du fablab (étape 15) : Raspberry Pi 4 Model B + LED.
   Tout est dessiné dans un canvas 1280 x 720 ; chaque scène est une fonction du temps t (en s),
   donc on peut afficher n'importe quel instant avec ?t=123 (pour vérifier une image). */
"use strict";

const cv = document.getElementById("c");
const ctx = cv.getContext("2d");
const W = 1280, H = 720;

// ------------------------------------------------------------------ outils
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const doux = (x) => (x = clamp(x), x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const mix = (a, b, p) => a + (b - a) * p;

function rr(x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }

function texte(s, x, y, o = {}) {
  const { taille = 24, gras = 600, couleur = "#EDEFF3", align = "left", police = "J", alpha = 1, base = "alphabetic" } = o;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.font = `${gras} ${taille}px ${police === "M" ? "M, monospace" : "J, sans-serif"}`;
  ctx.fillStyle = couleur;
  ctx.textAlign = align;
  ctx.textBaseline = base;
  ctx.fillText(s, x, y);
  ctx.restore();
}

function largeur(s, taille, gras = 600, police = "J") {
  ctx.font = `${gras} ${taille}px ${police === "M" ? "M, monospace" : "J, sans-serif"}`;
  return ctx.measureText(s).width;
}

function lignes(s, max, taille, gras = 600) {
  const mots = s.split(" "), res = [];
  let l = "";
  for (const m of mots) {
    const essai = l ? l + " " + m : m;
    if (largeur(essai, taille, gras) > max && l) { res.push(l); l = m; } else l = essai;
  }
  if (l) res.push(l);
  return res;
}

function ombre(flou = 24, dy = 10, a = 0.5) {
  ctx.shadowColor = `rgba(0,0,0,${a})`;
  ctx.shadowBlur = flou;
  ctx.shadowOffsetY = dy;
}
function sansOmbre() { ctx.shadowColor = "transparent"; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0; }

// ------------------------------------------------------------------ fonds
function fabriquerBois() {
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d");
  let graine = 11;
  const rnd = () => (graine = (graine * 16807) % 2147483647) / 2147483647;
  const planche = H / 4;
  for (let p = 0; p < 4; p++) {
    const y0 = p * planche;
    const base = [[150, 104, 70], [138, 94, 62], [156, 110, 74], [130, 88, 58]][p];
    const gr = g.createLinearGradient(0, y0, 0, y0 + planche);
    gr.addColorStop(0, `rgb(${base.join(",")})`);
    gr.addColorStop(1, `rgb(${base.map((v) => v - 14).join(",")})`);
    g.fillStyle = gr;
    g.fillRect(0, y0, W, planche);
    for (let k = 0; k < 60; k++) {
      const yy = y0 + rnd() * planche, amp = 1 + rnd() * 5, f = 0.002 + rnd() * 0.005, ph = rnd() * 6;
      g.strokeStyle = `rgba(70,38,18,${0.05 + rnd() * 0.12})`;
      g.lineWidth = 0.5 + rnd() * 1.8;
      g.beginPath();
      for (let x = 0; x <= W; x += 6) {
        const y = yy + Math.sin(x * f + ph) * amp + Math.sin(x * 0.03 + ph) * 0.6;
        x ? g.lineTo(x, y) : g.moveTo(x, y);
      }
      g.stroke();
    }
    for (let k = 0; k < 3; k++) {          // nœuds du bois
      const nx = rnd() * W, ny = y0 + 20 + rnd() * (planche - 40);
      const ng = g.createRadialGradient(nx, ny, 1, nx, ny, 18 + rnd() * 14);
      ng.addColorStop(0, "rgba(60,30,12,.18)"); ng.addColorStop(1, "rgba(60,30,12,0)");
      g.fillStyle = ng;
      g.beginPath(); g.ellipse(nx, ny, 40, 12, 0, 0, Math.PI * 2); g.fill();
    }
    g.fillStyle = "rgba(35,18,8,.55)";
    g.fillRect(0, y0, W, 2);
  }
  const v = g.createRadialGradient(W / 2, H / 2, 250, W / 2, H / 2, 820);
  v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.55)");
  g.fillStyle = v;
  g.fillRect(0, 0, W, H);
  // lumière d'atelier venant d'en haut à gauche
  const l = g.createRadialGradient(300, 80, 50, 300, 80, 900);
  l.addColorStop(0, "rgba(255,240,220,.12)"); l.addColorStop(1, "rgba(255,240,220,0)");
  g.fillStyle = l;
  g.fillRect(0, 0, W, H);
  return c;
}
const BOIS = fabriquerBois();

function fondBois() { ctx.drawImage(BOIS, 0, 0); }
function fondNuit() {
  const g = ctx.createRadialGradient(W / 2, 0, 50, W / 2, 200, 1000);
  g.addColorStop(0, "#1A202B"); g.addColorStop(1, "#090B10");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}

// ------------------------------------------------------------------ la Raspberry Pi 4 Model B
// Dessin à l'échelle : 85 x 56 mm, s pixels par mm, (X, Y) = coin haut gauche du circuit.
function piBroche(X, Y, s, n) {
  const col = (n - 1) >> 1;
  return [X + (8.2 + col * 2.54) * s, Y + (n % 2 ? 4.77 : 2.23) * s];
}

function metal(x, y, w, h, r = 2, sombre = false) {
  const g = ctx.createLinearGradient(x, y, x + w, y + h);
  g.addColorStop(0, sombre ? "#8d939b" : "#eef0f2");
  g.addColorStop(0.45, sombre ? "#6a7078" : "#b9bec5");
  g.addColorStop(1, sombre ? "#9aa1aa" : "#dfe2e6");
  ctx.fillStyle = g;
  rr(x, y, w, h, r);
  ctx.fill();
  ctx.strokeStyle = "rgba(0,0,0,.35)";
  ctx.lineWidth = 1;
  ctx.stroke();
}

function dessinerPi(X, Y, s, o = {}) {
  const p = (mm) => mm * s;
  ctx.save();
  // carte microSD (sous la carte, côté gauche) : o.sd de 0 (sortie) à 1 (insérée)
  if (o.sd !== undefined) {
    const x = X + p(mix(-22, -2.5, doux(o.sd)));
    ombre(10, 4, 0.4);
    ctx.fillStyle = "#1d2430";
    rr(x, Y + p(22), p(15), p(11), p(1));
    ctx.fill();
    sansOmbre();
    ctx.fillStyle = "#3b82f6";
    ctx.fillRect(x + p(1.5), Y + p(23.5), p(8), p(8));
    texte("16GB", x + p(5.5), Y + p(29), { taille: p(2.6), gras: 800, couleur: "#fff", align: "center" });
  }
  // circuit imprimé
  ombre(p(5), p(2.2), 0.55);
  const pcb = ctx.createLinearGradient(X, Y, X + p(85), Y + p(56));
  pcb.addColorStop(0, "#2a8a47"); pcb.addColorStop(0.5, "#1f7a3c"); pcb.addColorStop(1, "#176a32");
  ctx.fillStyle = pcb;
  rr(X, Y, p(85), p(56), p(3));
  ctx.fill();
  sansOmbre();
  ctx.strokeStyle = "rgba(0,0,0,.35)";
  ctx.lineWidth = 1.2;
  ctx.stroke();
  // pistes discrètes
  ctx.strokeStyle = "rgba(150,230,170,.10)";
  ctx.lineWidth = Math.max(1, p(0.25));
  for (let k = 0; k < 14; k++) {
    ctx.beginPath();
    const y0 = Y + p(10 + k * 3);
    ctx.moveTo(X + p(18), y0);
    ctx.lineTo(X + p(20 + (k % 4) * 3), y0 + p(2));
    ctx.lineTo(X + p(58 - (k % 3) * 4), y0 + p(2));
    ctx.stroke();
  }
  // trous de fixation
  for (const [mx, my] of [[3.5, 3.5], [61.5, 3.5], [3.5, 52.5], [61.5, 52.5]]) {
    ctx.fillStyle = "#d4af37";
    ctx.beginPath(); ctx.arc(X + p(mx), Y + p(my), p(3), 0, 7); ctx.fill();
    ctx.fillStyle = "#3a2a1a";
    ctx.beginPath(); ctx.arc(X + p(mx), Y + p(my), p(1.4), 0, 7); ctx.fill();
  }
  // connecteur DSI (gauche), CSI (bas), puces
  ctx.fillStyle = "#f1f1ec"; rr(X + p(1.5), Y + p(15), p(3.5), p(22), p(0.5)); ctx.fill();
  ctx.fillStyle = "#2b2b2b"; ctx.fillRect(X + p(2.2), Y + p(16), p(1.2), p(20));
  ctx.fillStyle = "#f1f1ec"; rr(X + p(45.5), Y + p(35), p(3.5), p(20), p(0.5)); ctx.fill();
  ctx.fillStyle = "#2b2b2b"; ctx.fillRect(X + p(46.2), Y + p(36), p(1.2), p(18));
  metal(X + p(6), Y + p(9), p(12), p(10), p(0.6));                      // module Wi-Fi
  texte("Wi-Fi", X + p(12), Y + p(15), { taille: p(2), couleur: "#6b7280", align: "center", gras: 700 });
  metal(X + p(23), Y + p(20), p(15), p(15), p(1));                       // processeur
  texte("BROADCOM", X + p(30.5), Y + p(27), { taille: p(1.8), couleur: "#7b818a", align: "center", gras: 800 });
  texte("BCM2711", X + p(30.5), Y + p(30), { taille: p(1.6), couleur: "#7b818a", align: "center", gras: 600 });
  ctx.fillStyle = "#16181c"; rr(X + p(41), Y + p(21), p(13), p(12), p(0.6)); ctx.fill();   // mémoire
  texte("RAM", X + p(47.5), Y + p(28), { taille: p(1.8), couleur: "#555b66", align: "center", gras: 700 });
  ctx.fillStyle = "#16181c"; ctx.fillRect(X + p(58), Y + p(30), p(6), p(6));
  ctx.fillStyle = "#16181c"; ctx.fillRect(X + p(8), Y + p(38), p(5), p(5));
  // inscription
  texte("Raspberry Pi 4 Model B", X + p(7), Y + p(48.5), { taille: p(2.6), couleur: "rgba(255,255,255,.88)", gras: 700 });
  texte("© Raspberry Pi 2018", X + p(7), Y + p(51.8), { taille: p(1.7), couleur: "rgba(255,255,255,.6)", gras: 500 });
  // voyants PWR (rouge) et ACT (vert), bord gauche
  const voyant = (y, coul, allume, nom) => {
    ctx.fillStyle = allume ? coul : "#5b5b52";
    rr(X + p(0.9), Y + p(y), p(2.2), p(1.4), p(0.3));
    ctx.fill();
    if (allume) {
      const g = ctx.createRadialGradient(X + p(2), Y + p(y + 0.7), 1, X + p(2), Y + p(y + 0.7), p(5));
      g.addColorStop(0, coul); g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.save(); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = 0.7;
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(X + p(2), Y + p(y + 0.7), p(5), 0, 7); ctx.fill(); ctx.restore();
    }
    if (o.nomsVoyants) texte(nom, X - p(1), Y + p(y + 1.2), { taille: p(1.9), couleur: "#fff", align: "right", gras: 700 });
  };
  voyant(6.5, "#ff3b30", o.pwr, "PWR");
  voyant(9.5, "#34ff6a", o.act, "ACT");
  // connecteur GPIO 2 x 20
  ombre(p(1), p(0.6), 0.5);
  ctx.fillStyle = "#121212";
  rr(X + p(7.0), Y + p(1.0), p(50.8), p(5.0), p(0.4));
  ctx.fill();
  sansOmbre();
  for (let n = 1; n <= 40; n++) {
    const [x, y] = piBroche(X, Y, s, n);
    const c = o.couleurBroche && o.couleurBroche[n];
    ctx.fillStyle = c || "#d8b45a";
    ctx.fillRect(x - p(0.55), y - p(0.55), p(1.1), p(1.1));
  }
  // en-tête PoE
  ctx.fillStyle = "#121212"; ctx.fillRect(X + p(59), Y + p(1.5), p(4.6), p(4.6));
  // ports à droite : Ethernet, USB 3 (bleus), USB 2 (noirs)
  ombre(p(1.5), p(0.8), 0.45);
  metal(X + p(65), Y + p(2), p(22.5), p(16), p(0.8));
  metal(X + p(69), Y + p(21), p(18.5), p(15), p(0.8));
  metal(X + p(69), Y + p(39), p(18.5), p(15), p(0.8));
  sansOmbre();
  ctx.fillStyle = "#1c1c1c"; ctx.fillRect(X + p(85.6), Y + p(3.5), p(1.9), p(13));
  ctx.fillStyle = "#ffcc00"; ctx.fillRect(X + p(85.8), Y + p(3.8), p(1.4), p(2));
  ctx.fillStyle = "#33dd66"; ctx.fillRect(X + p(85.8), Y + p(14), p(1.4), p(2));
  ctx.fillStyle = "#1e5bd6"; ctx.fillRect(X + p(85.6), Y + p(22), p(1.9), p(13));
  ctx.fillStyle = "#1c1c1c"; ctx.fillRect(X + p(85.6), Y + p(40), p(1.9), p(13));
  ctx.strokeStyle = "rgba(0,0,0,.25)";
  for (const y of [28.5, 46.5]) { ctx.beginPath(); ctx.moveTo(X + p(69), Y + p(y)); ctx.lineTo(X + p(87.5), Y + p(y)); ctx.stroke(); }
  // ports du bas : USB-C, 2 micro-HDMI, prise audio
  ombre(p(1), p(0.6), 0.45);
  metal(X + p(7), Y + p(50), p(9), p(7.2), p(1.2));
  metal(X + p(22.5), Y + p(50.5), p(7), p(6.8), p(0.8));
  metal(X + p(36), Y + p(50.5), p(7), p(6.8), p(0.8));
  ctx.fillStyle = "#1b1b1b"; rr(X + p(50.5), Y + p(45), p(7), p(13.5), p(1)); ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#2b2b2b"; ctx.fillRect(X + p(9), Y + p(56.2), p(5), p(0.9));
  // câble d'alimentation USB-C : o.usbc de 0 (absent) à 1 (branché)
  if (o.usbc) {
    const k = doux(o.usbc), y0 = Y + p(57) + (1 - k) * p(40);
    ombre(p(2), p(1), 0.5);
    ctx.fillStyle = "#f4f4f2";
    rr(X + p(7.5), y0, p(8), p(11), p(1.4)); ctx.fill();
    ctx.fillStyle = "#f4f4f2";
    ctx.fillRect(X + p(10), y0 + p(10), p(3), p(30));
    sansOmbre();
    ctx.globalAlpha = k;
    texte("5 V 3 A", X + p(11.5), y0 + p(7), { taille: p(1.6), couleur: "#777", align: "center", gras: 700 });
    ctx.globalAlpha = 1;
  }
  ctx.restore();
}

// ------------------------------------------------------------------ plaque d'essai, LED, résistance, fils
function plaque(X, Y, pas = 16, cols = 30) {
  const w = pas * (cols + 2), h = pas * 16;
  const trou = (c, r) => {        // r : 0..4 (a-e), 5..9 (f-j)
    const y = Y + pas * (3.2 + r + (r >= 5 ? 1.6 : 0));
    return [X + pas * (1.5 + c), y];
  };
  return { X, Y, w, h, pas, cols, trou };
}

function dessinerPlaque(b) {
  const { X, Y, w, h, pas, cols, trou } = b;
  ombre(26, 12, 0.5);
  const g = ctx.createLinearGradient(X, Y, X, Y + h);
  g.addColorStop(0, "#f6f5f0"); g.addColorStop(1, "#e3e1d8");
  ctx.fillStyle = g;
  rr(X, Y, w, h, 8);
  ctx.fill();
  sansOmbre();
  // rails d'alimentation
  for (const [yy, coul] of [[0.7, "#d33"], [2.0, "#36c"], [h / pas - 2.0, "#d33"], [h / pas - 0.7, "#36c"]]) {
    ctx.strokeStyle = coul; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(X + pas, Y + yy * pas); ctx.lineTo(X + w - pas, Y + yy * pas); ctx.stroke();
  }
  // gouttière centrale
  ctx.fillStyle = "#d7d4c8";
  ctx.fillRect(X + 6, Y + pas * 8.2, w - 12, pas * 0.6);
  // trous
  for (let c = 0; c < cols; c++) {
    for (let r = 0; r < 10; r++) {
      const [x, y] = trou(c, r);
      ctx.fillStyle = "#3b3a36";
      ctx.fillRect(x - pas * 0.17, y - pas * 0.17, pas * 0.34, pas * 0.34);
    }
    for (const yy of [1.2, 1.5, h / pas - 1.5, h / pas - 1.2]) {
      if (c % 6 === 5) continue;
      ctx.fillStyle = "#3b3a36";
      ctx.fillRect(X + pas * (1.5 + c) - pas * 0.14, Y + yy * pas - pas * 0.14, pas * 0.28, pas * 0.28);
    }
    if (c % 5 === 0) texte(String(c + 1), X + pas * (1.5 + c), Y + pas * 2.95, { taille: pas * 0.5, couleur: "#888", align: "center", gras: 600 });
  }
  "abcde".split("").forEach((l, r) => texte(l, X + pas * 0.7, trou(0, r)[1] + pas * 0.18, { taille: pas * 0.5, couleur: "#999", align: "center" }));
}

function dessinerLED(x, y, echelle, allume, o = {}) {
  // x, y : centre de la tête ; les pattes descendent de o.pattes px (vue de côté)
  const e = echelle;
  ctx.save();
  const pl = o.longue ?? 46 * e, pc = o.courte ?? 38 * e;
  ctx.strokeStyle = "#b8bcc4"; ctx.lineWidth = 2.2 * e; ctx.lineCap = "round";
  const xa = x - 5 * e, xc = x + 5 * e;
  ctx.beginPath(); ctx.moveTo(xa, y + 10 * e); ctx.lineTo(xa, y + 10 * e + pl); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(xc, y + 10 * e); ctx.lineTo(xc, y + 10 * e + pc); ctx.stroke();
  // tête
  const coul = allume ? ["#fff7d6", "#ffc84a", "#ff9a1f"] : ["#ffe7a8", "#e8a640", "#b9741c"];
  const g = ctx.createRadialGradient(x - 3 * e, y - 6 * e, 1, x, y, 14 * e);
  g.addColorStop(0, coul[0]); g.addColorStop(0.5, coul[1]); g.addColorStop(1, coul[2]);
  ctx.fillStyle = g;
  ctx.globalAlpha = allume ? 1 : 0.88;
  ctx.beginPath();
  ctx.moveTo(x - 10 * e, y + 10 * e);
  ctx.lineTo(x - 10 * e, y - 2 * e);
  ctx.arc(x, y - 2 * e, 10 * e, Math.PI, 0);
  ctx.lineTo(x + 10 * e, y + 10 * e);
  ctx.closePath();
  ctx.fill();
  ctx.globalAlpha = 1;
  ctx.fillStyle = allume ? "#ffb84a" : "#c08a3a";
  rr(x - 12 * e, y + 8 * e, 24 * e, 4 * e, 1.5 * e); ctx.fill();          // collerette
  ctx.fillStyle = "rgba(0,0,0,.25)"; ctx.fillRect(x + 9.5 * e, y + 8 * e, 2.5 * e, 4 * e);   // méplat (cathode)
  ctx.fillStyle = "rgba(255,255,255,.55)";
  ctx.beginPath(); ctx.ellipse(x - 4.5 * e, y - 5 * e, 2 * e, 4.5 * e, -0.3, 0, 7); ctx.fill();
  if (allume) {
    ctx.globalCompositeOperation = "lighter";
    const h = ctx.createRadialGradient(x, y - 2 * e, 2, x, y - 2 * e, 90 * e);
    h.addColorStop(0, "rgba(255,200,90,.85)"); h.addColorStop(0.3, "rgba(255,160,60,.3)"); h.addColorStop(1, "rgba(255,140,40,0)");
    ctx.fillStyle = h;
    ctx.beginPath(); ctx.arc(x, y - 2 * e, 90 * e, 0, 7); ctx.fill();
  }
  ctx.restore();
}

function dessinerResistance(x1, y1, x2, y2, e = 1, bandes = ["#c62828", "#c62828", "#6d3b12", "#c9a227"]) {
  ctx.save();
  ctx.strokeStyle = "#b8bcc4"; ctx.lineWidth = 2 * e; ctx.lineCap = "round";
  const mx = (x1 + x2) / 2, my = Math.min(y1, y2) - 12 * e;
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x1, my); ctx.lineTo(x2, my); ctx.lineTo(x2, y2); ctx.stroke();
  const L = 46 * e, Hh = 14 * e;
  ombre(6 * e, 3 * e, 0.35);
  const g = ctx.createLinearGradient(0, my - Hh / 2, 0, my + Hh / 2);
  g.addColorStop(0, "#f2dcb3"); g.addColorStop(0.5, "#dcbf8c"); g.addColorStop(1, "#b89664");
  ctx.fillStyle = g;
  rr(mx - L / 2, my - Hh / 2, L, Hh, Hh / 2);
  ctx.fill();
  sansOmbre();
  const pos = [-14, -7, 0, 13];
  bandes.forEach((c, k) => { ctx.fillStyle = c; ctx.fillRect(mx + pos[k] * e - 2 * e, my - Hh / 2 + 1, 4 * e, Hh - 2); });
  ctx.restore();
}

function courbe(points, n = 60) {          // Bézier cubique échantillonnée
  const [a, b, c, d] = points, res = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, u = 1 - t;
    res.push([u * u * u * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t * t * t * d[0],
              u * u * u * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t * t * t * d[1]]);
  }
  return res;
}

function dessinerFil(pts, progres, coul, e = 1) {
  const n = Math.max(1, Math.floor(pts.length * clamp(progres)));
  const part = pts.slice(0, n);
  if (part.length < 2) return;
  ctx.save();
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  ombre(8 * e, 5 * e, 0.45);
  for (const [lw, c] of [[7.5 * e, "rgba(0,0,0,.55)"], [6 * e, coul]]) {
    ctx.strokeStyle = c; ctx.lineWidth = lw;
    ctx.beginPath(); part.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke();
    sansOmbre();
  }
  ctx.strokeStyle = "rgba(255,255,255,.28)"; ctx.lineWidth = 1.5 * e;
  ctx.beginPath(); part.forEach(([x, y], i) => (i ? ctx.lineTo(x - 1.2 * e, y - 1.2 * e) : ctx.moveTo(x - 1.2 * e, y - 1.2 * e))); ctx.stroke();
  // embouts noirs (femelle côté carte, mâle côté plaque)
  const [x0, y0] = part[0];
  ctx.fillStyle = "#111"; rr(x0 - 6 * e, y0 - 6 * e, 12 * e, 12 * e, 1.5 * e); ctx.fill();
  if (progres >= 1) {
    const [x1, y1] = part[part.length - 1];
    ctx.fillStyle = "#111"; rr(x1 - 5 * e, y1 - 14 * e, 10 * e, 12 * e, 1.5 * e); ctx.fill();
    ctx.fillStyle = "#c7cbd1"; ctx.fillRect(x1 - 1.2 * e, y1 - 3 * e, 2.4 * e, 4 * e);
  }
  ctx.restore();
}

// ------------------------------------------------------------------ objets du matériel
function dessinerAlim(x, y, e = 1) {
  ctx.save();
  ombre(20, 10, 0.45);
  const g = ctx.createLinearGradient(x - 60 * e, y - 50 * e, x + 60 * e, y + 50 * e);
  g.addColorStop(0, "#ffffff"); g.addColorStop(1, "#dcdcd8");
  ctx.fillStyle = g;
  rr(x - 70 * e, y - 55 * e, 140 * e, 110 * e, 22 * e); ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#c8c8c2";
  for (const dx of [-22, 22]) { ctx.beginPath(); ctx.arc(x + dx * e, y - 4 * e, 9 * e, 0, 7); ctx.fill(); }
  ctx.fillStyle = "#8f8f88";
  for (const dx of [-22, 22]) { ctx.beginPath(); ctx.arc(x + dx * e, y - 4 * e, 4 * e, 0, 7); ctx.fill(); }
  texte("5,1 V  3 A  15 W", x, y + 36 * e, { taille: 13 * e, couleur: "#8a8a84", align: "center", gras: 700 });
  ctx.strokeStyle = "#f4f4f2"; ctx.lineWidth = 9 * e; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(x + 70 * e, y + 20 * e); ctx.bezierCurveTo(x + 140 * e, y + 30 * e, x + 120 * e, y + 110 * e, x + 190 * e, y + 90 * e); ctx.stroke();
  ctx.strokeStyle = "rgba(0,0,0,.15)"; ctx.lineWidth = 1.5 * e; ctx.stroke();
  ctx.fillStyle = "#f4f4f2"; rr(x + 186 * e, y + 78 * e, 34 * e, 22 * e, 6 * e); ctx.fill();
  metal(x + 218 * e, y + 82 * e, 14 * e, 14 * e, 4 * e);
  texte("USB-C", x + 203 * e, y + 120 * e, { taille: 13 * e, couleur: "#555", align: "center", gras: 700 });
  ctx.restore();
}

function dessinerSD(x, y, e = 1) {
  ctx.save();
  ombre(14, 6, 0.45);
  ctx.fillStyle = "#1d2430";
  ctx.beginPath();
  const w = 88 * e, h = 120 * e;
  ctx.moveTo(x - w / 2, y - h / 2); ctx.lineTo(x + w / 2 - 14 * e, y - h / 2); ctx.lineTo(x + w / 2, y - h / 2 + 14 * e);
  ctx.lineTo(x + w / 2, y + h / 2); ctx.lineTo(x - w / 2, y + h / 2); ctx.lineTo(x - w / 2, y - 6 * e);
  ctx.lineTo(x - w / 2 + 6 * e, y - 12 * e); ctx.lineTo(x - w / 2, y - 20 * e); ctx.closePath();
  ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#3b82f6"; rr(x - 32 * e, y - 30 * e, 64 * e, 50 * e, 4 * e); ctx.fill();
  texte("16GB", x, y + 2 * e, { taille: 22 * e, gras: 800, couleur: "#fff", align: "center" });
  texte("microSD HC  I", x, y + 40 * e, { taille: 10 * e, gras: 700, couleur: "#cbd5e1", align: "center" });
  ctx.fillStyle = "#c9a227";
  for (let k = 0; k < 7; k++) ctx.fillRect(x - 36 * e + k * 10.5 * e, y - 56 * e, 6 * e, 12 * e);
  ctx.restore();
}

function dessinerLecteur(x, y, e = 1) {
  ctx.save();
  ombre(14, 6, 0.45);
  metal(x - 10 * e, y - 20 * e, 60 * e, 40 * e, 3 * e);
  ctx.fillStyle = "#2a2f38"; rr(x - 110 * e, y - 34 * e, 104 * e, 68 * e, 12 * e); ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#10131a"; ctx.fillRect(x - 100 * e, y - 6 * e, 40 * e, 12 * e);
  texte("SD / microSD", x - 58 * e, y + 24 * e, { taille: 11 * e, couleur: "#9aa3b2", align: "center", gras: 700 });
  ctx.fillStyle = "#1d2430"; ctx.fillRect(x + 8 * e, y - 12 * e, 28 * e, 6 * e);
  ctx.fillRect(x + 8 * e, y + 6 * e, 28 * e, 6 * e);
  ctx.restore();
}

function dessinerFils(x, y, e = 1) {
  const f1 = courbe([[x - 120 * e, y - 50 * e], [x - 40 * e, y - 120 * e], [x + 20 * e, y + 30 * e], [x + 120 * e, y - 30 * e]]);
  const f2 = courbe([[x - 120 * e, y + 10 * e], [x - 30 * e, y - 40 * e], [x + 30 * e, y + 90 * e], [x + 120 * e, y + 40 * e]]);
  dessinerFil(f1, 1, "#f08a24", e * 1.3);
  dessinerFil(f2, 1, "#222", e * 1.3);
  texte("femelle", x - 120 * e, y + 60 * e, { taille: 14 * e, couleur: "#fff", align: "center", gras: 700 });
  texte("mâle", x + 120 * e, y + 85 * e, { taille: 14 * e, couleur: "#fff", align: "center", gras: 700 });
}

function dessinerPortable(x, y, w, ecran) {
  const h = w * 0.6;
  ctx.save();
  ombre(30, 14, 0.5);
  ctx.fillStyle = "#2b2f36";
  rr(x, y, w, h, 12); ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#06080c";
  rr(x + 10, y + 10, w - 20, h - 22, 6); ctx.fill();
  ctx.save();
  ctx.beginPath(); ctx.rect(x + 14, y + 14, w - 28, h - 30); ctx.clip();
  ctx.translate(x + 14, y + 14);
  if (ecran) ecran(w - 28, h - 30);
  ctx.restore();
  const g = ctx.createLinearGradient(0, y + h, 0, y + h + 18);
  g.addColorStop(0, "#565c66"); g.addColorStop(1, "#30343b");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(x - 30, y + h + 16); ctx.lineTo(x + w + 30, y + h + 16); ctx.lineTo(x + w, y + h); ctx.lineTo(x, y + h); ctx.closePath();
  ctx.fill();
  ctx.fillStyle = "#1e2126"; ctx.fillRect(x + w / 2 - 40, y + h, 80, 4);
  ctx.restore();
}

function dessinerTelephone(x, y, e = 1, actif = true) {
  ctx.save();
  ombre(20, 10, 0.5);
  ctx.fillStyle = "#16191f";
  rr(x - 50 * e, y - 95 * e, 100 * e, 190 * e, 16 * e); ctx.fill();
  sansOmbre();
  const g = ctx.createLinearGradient(0, y - 85 * e, 0, y + 85 * e);
  g.addColorStop(0, "#1e3a5f"); g.addColorStop(1, "#0f1c2e");
  ctx.fillStyle = g;
  rr(x - 44 * e, y - 86 * e, 88 * e, 172 * e, 10 * e); ctx.fill();
  if (actif) {
    ctx.strokeStyle = "#7ab4ff"; ctx.lineWidth = 3 * e; ctx.lineCap = "round";
    for (const r of [12, 22, 32]) { ctx.beginPath(); ctx.arc(x, y - 10 * e, r * e, Math.PI * 1.2, Math.PI * 1.8); ctx.stroke(); }
    ctx.fillStyle = "#7ab4ff"; ctx.beginPath(); ctx.arc(x, y - 10 * e, 4 * e, 0, 7); ctx.fill();
    texte("Partage de", x, y + 26 * e, { taille: 11 * e, couleur: "#cfe3ff", align: "center", gras: 700 });
    texte("connexion", x, y + 40 * e, { taille: 11 * e, couleur: "#cfe3ff", align: "center", gras: 700 });
    texte("2,4 GHz", x, y + 62 * e, { taille: 14 * e, couleur: "#FFB547", align: "center", gras: 800 });
  }
  ctx.restore();
}

// ------------------------------------------------------------------ terminal, navigateur, curseur
const PROMPT_PC = "aziz@pc:~/projet-matiere$";
const PROMPT_PI = "ept@lampe:~ $";

function terminal(x, y, w, h, titre, contenu, t, o = {}) {
  ctx.save();
  ombre(30, 14, 0.55);
  ctx.fillStyle = "#0d1117";
  rr(x, y, w, h, 12); ctx.fill();
  sansOmbre();
  ctx.fillStyle = o.carte ? "#2a1f0c" : "#161b22";
  rr(x, y, w, 34, [12, 12, 0, 0]); ctx.fill();
  ["#ff5f57", "#febc2e", "#28c840"].forEach((c, k) => { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x + 20 + k * 18, y + 17, 6, 0, 7); ctx.fill(); });
  texte(titre, x + w / 2, y + 22, { taille: 14, couleur: o.carte ? "#FFB547" : "#9aa4b2", align: "center", gras: 700 });
  const taille = o.taille || 16, interligne = taille * 1.55;
  const visibles = [];
  for (const l of contenu) {
    if (t < l.t) break;
    if (l.cmd !== undefined) {
      const n = Math.floor((t - l.t) * (l.vitesse || 28));
      visibles.push({ prompt: l.prompt, texte: l.cmd.slice(0, n), cmd: true, fini: n >= l.cmd.length });
    } else visibles.push({ texte: l.out, couleur: l.couleur });
  }
  const max = Math.floor((h - 50) / interligne);
  const montrees = visibles.slice(-max);
  montrees.forEach((l, i) => {
    const yy = y + 34 + 24 + i * interligne;
    let xx = x + 16;
    if (l.cmd) {
      const pr = l.prompt || PROMPT_PC;
      texte(pr, xx, yy, { taille, police: "M", couleur: pr.startsWith("ept") ? "#FFB547" : "#4ade80", gras: 600 });
      xx += largeur(pr + " ", taille, 600, "M");
      texte(l.texte, xx, yy, { taille, police: "M", couleur: "#EDEFF3", gras: 500 });
      if (i === montrees.length - 1 && Math.floor(t * 2) % 2 === 0) {
        ctx.fillStyle = "#EDEFF3";
        ctx.fillRect(xx + largeur(l.texte, taille, 500, "M") + 2, yy - taille * 0.8, taille * 0.55, taille);
      }
    } else {
      texte(l.texte, xx, yy, { taille, police: "M", couleur: l.couleur || "#A4AAB7", gras: 500 });
    }
  });
  ctx.restore();
}

function navigateur(x, y, w, h, url, n, corps) {
  ctx.save();
  ombre(30, 14, 0.55);
  ctx.fillStyle = "#ffffff";
  rr(x, y, w, h, 12); ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#e8eaed"; rr(x, y, w, 46, [12, 12, 0, 0]); ctx.fill();
  ctx.fillStyle = "#ffffff"; rr(x + 70, y + 9, w - 90, 28, 14); ctx.fill();
  ["#ff5f57", "#febc2e", "#28c840"].forEach((c, k) => { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x + 18 + k * 16, y + 23, 5, 0, 7); ctx.fill(); });
  texte(url.slice(0, n), x + 86, y + 28, { taille: 15, couleur: "#202124", police: "M", gras: 500 });
  if (corps) corps(x + 20, y + 80);
  ctx.restore();
}

function curseur(x, y, clic = 0) {
  ctx.save();
  if (clic > 0 && clic < 1) {
    ctx.strokeStyle = `rgba(255,181,71,${1 - clic})`; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(x, y, 8 + clic * 22, 0, 7); ctx.stroke();
  }
  ctx.translate(x, y);
  ombre(6, 3, 0.5);
  ctx.fillStyle = "#fff"; ctx.strokeStyle = "#000"; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 22); ctx.lineTo(6, 17); ctx.lineTo(10, 26); ctx.lineTo(14, 24); ctx.lineTo(10, 15); ctx.lineTo(17, 15); ctx.closePath();
  ctx.fill(); sansOmbre(); ctx.stroke();
  ctx.restore();
}

// trajectoire du curseur : liste [t, x, y, clic?]
function suivre(chemin, t) {
  let a = chemin[0];
  for (let i = 0; i < chemin.length - 1; i++) {
    const b = chemin[i + 1];
    if (t >= a[0] && t <= b[0]) {
      const p = doux(seg(t, a[0], b[0]));
      return { x: mix(a[1], b[1], p), y: mix(a[2], b[2], p), clic: clicAutour(chemin, t) };
    }
    a = b;
  }
  const d = t < chemin[0][0] ? chemin[0] : chemin[chemin.length - 1];
  return { x: d[1], y: d[2], clic: clicAutour(chemin, t) };
}
function clicAutour(chemin, t) {
  for (const c of chemin) if (c[3] && t >= c[0] && t < c[0] + 0.5) return (t - c[0]) / 0.5;
  return 0;
}

// ------------------------------------------------------------------ ampoule simple (écran de contrôle)
function ampoule(x, y, r, allume) {
  ctx.save();
  if (allume) {
    const h = ctx.createRadialGradient(x, y, 4, x, y, r * 3.2);
    h.addColorStop(0, "rgba(255,190,90,.55)"); h.addColorStop(1, "rgba(255,150,50,0)");
    ctx.fillStyle = h; ctx.beginPath(); ctx.arc(x, y, r * 3.2, 0, 7); ctx.fill();
  }
  ctx.strokeStyle = "#3A4150"; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(x, y - r * 2.4); ctx.lineTo(x, y - r * 1.3); ctx.stroke();
  ctx.fillStyle = "#2B313C"; rr(x - r * 0.35, y - r * 1.35, r * 0.7, r * 0.5, 4); ctx.fill();
  const g = ctx.createRadialGradient(x, y + r * 0.1, 2, x, y, r);
  if (allume) { g.addColorStop(0, "#FFF4D6"); g.addColorStop(0.7, "#FFC566"); g.addColorStop(1, "#FF9A3D"); }
  else { g.addColorStop(0, "#2A303B"); g.addColorStop(1, "#1A1E26"); }
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,.15)"; ctx.lineWidth = 1.5; ctx.stroke();
  ctx.restore();
}

// ------------------------------------------------------------------ habillage commun
function entete(sc, t) {
  if (sc.partie === undefined) return;
  const a = seg(t, 0, 0.5);
  ctx.save();
  ctx.globalAlpha = a;
  ctx.fillStyle = "rgba(10,12,17,.78)";
  const etiquette = sc.etiquette || `PARTIE ${sc.partie}`;
  const lw = largeur(etiquette, 14, 800) + largeur(sc.titre, 20, 700) + 70;
  rr(28, 26, lw, 46, 23); ctx.fill();
  ctx.fillStyle = "#FFB547"; rr(36, 34, largeur(etiquette, 14, 800) + 24, 30, 15); ctx.fill();
  texte(etiquette, 48, 54, { taille: 14, gras: 800, couleur: "#241304" });
  texte(sc.titre, 36 + largeur(etiquette, 14, 800) + 40, 56, { taille: 20, gras: 700 });
  ctx.fillStyle = "rgba(10,12,17,.6)";
  rr(W - 290, 30, 262, 38, 19); ctx.fill();
  texte("Étape 15 · Raspberry Pi 4 Model B", W - 159, 54, { taille: 13, gras: 600, couleur: "#A4AAB7", align: "center" });
  ctx.restore();
}

function sousTitre(sc, t) {
  if (!sc.st) return;
  let actuel = null, debut = 0;
  for (const [t0, s] of sc.st) if (t >= t0) { actuel = s; debut = t0; }
  if (!actuel) return;
  const a = seg(t, debut, debut + 0.35);
  const ls = lignes(actuel, 1040, 26, 600);
  const h = 22 + ls.length * 36;
  ctx.save();
  ctx.globalAlpha = a;
  ctx.fillStyle = "rgba(8,10,14,.82)";
  const w = Math.max(...ls.map((l) => largeur(l, 26, 600))) + 56;
  rr(W / 2 - w / 2, H - 34 - h, w, h, 14); ctx.fill();
  ls.forEach((l, i) => texte(l, W / 2, H - 34 - h + 42 + i * 36 + (1 - a) * 6, { taille: 26, gras: 600, align: "center" }));
  ctx.restore();
}

function progression(T, total) {
  ctx.fillStyle = "rgba(255,255,255,.08)"; ctx.fillRect(0, 0, W, 4);
  ctx.fillStyle = "#FFB547"; ctx.fillRect(0, 0, W * T / total, 4);
}

function encadreTexte(x, y, w, titre, items, t, t0, coul = "#4ADE80") {
  ctx.save();
  const h = 70 + items.length * 44;
  ctx.globalAlpha = seg(t, t0, t0 + 0.5);
  ombre(30, 12, 0.5);
  ctx.fillStyle = "rgba(17,21,28,.94)"; rr(x, y, w, h, 16); ctx.fill();
  sansOmbre();
  ctx.fillStyle = coul; ctx.fillRect(x, y + 16, 4, h - 32);
  texte(titre, x + 28, y + 42, { taille: 22, gras: 800, couleur: coul });
  items.forEach((it, i) => {
    const ti = t0 + 0.6 + i * 0.9;
    const p = seg(t, ti, ti + 0.4);
    if (p <= 0) return;
    ctx.globalAlpha = p;
    ctx.fillStyle = coul; ctx.beginPath(); ctx.arc(x + 40, y + 80 + i * 44, 11, 0, 7); ctx.fill();
    ctx.strokeStyle = "#0A0C11"; ctx.lineWidth = 3; ctx.beginPath();
    ctx.moveTo(x + 34, y + 80 + i * 44); ctx.lineTo(x + 39, y + 85 + i * 44); ctx.lineTo(x + 47, y + 75 + i * 44); ctx.stroke();
    texte(it, x + 62, y + 88 + i * 44, { taille: 21, gras: 600 });
  });
  ctx.restore();
}

// ------------------------------------------------------------------ montage (positions communes)
const PI = { X: 70, Y: 130, s: 6.2 };
const BB = plaque(690, 318, 17, 28);
const LED_COL = 15, RES_COL = 8;
function posLED() { const [xa] = BB.trou(LED_COL, 3), [xc] = BB.trou(LED_COL + 1, 3); return [(xa + xc) / 2, BB.trou(LED_COL, 3)[1] - 83]; }
function filOrange() {
  const [x0, y0] = piBroche(PI.X, PI.Y, PI.s, 11), [x1, y1] = BB.trou(RES_COL, 0);
  return courbe([[x0, y0], [x0 + 70, y0 - 70], [x1 - 140, y1 - 120], [x1, y1]], 90);
}
function filNoir() {
  const [x0, y0] = piBroche(PI.X, PI.Y, PI.s, 9), [x1, y1] = BB.trou(LED_COL + 1, 0);
  return courbe([[x0, y0], [x0 + 20, y0 - 95], [x1 - 90, y1 - 160], [x1, y1]], 90);
}

function dessinerMontage(o) {
  // o : led (0..1 posée), res (0..1), orange (0..1), noir (0..1), allume (bool), pi : options de dessinerPi
  dessinerPlaque(BB);
  dessinerPi(PI.X, PI.Y, PI.s, o.pi || {});
  if (o.res > 0) {
    const k = doux(o.res);
    const [x1, y1] = BB.trou(RES_COL, 1), [x2, y2] = BB.trou(LED_COL, 1);
    ctx.save(); ctx.globalAlpha = k; ctx.translate(0, (1 - k) * -60);
    dessinerResistance(x1, y1, x2, y2, 1.05);
    ctx.restore();
  }
  if (o.led > 0) {
    const k = doux(o.led);
    const [x, y] = posLED();
    ctx.save(); ctx.globalAlpha = Math.min(1, k * 1.5);
    dessinerLED(x, y - (1 - k) * 80, 2.1, o.allume, { longue: 62, courte: 62 });
    ctx.restore();
  }
  if (o.orange > 0) dessinerFil(filOrange(), o.orange, "#f08a24", 1);
  if (o.noir > 0) dessinerFil(filNoir(), o.noir, "#262626", 1);
}

function etiquette(x, y, s, coul = "#FFB547", a = 1, align = "center") {
  ctx.save();
  ctx.globalAlpha = a;
  const w = largeur(s, 17, 700) + 24;
  const x0 = align === "center" ? x - w / 2 : align === "right" ? x - w : x;
  ombre(10, 4, 0.4);
  ctx.fillStyle = "rgba(10,12,17,.88)"; rr(x0, y - 22, w, 32, 9); ctx.fill();
  sansOmbre();
  ctx.strokeStyle = coul; ctx.lineWidth = 1.5; ctx.stroke();
  texte(s, x0 + w / 2, y, { taille: 17, gras: 700, couleur: coul, align: "center" });
  ctx.restore();
}

// ================================================================== les scènes
const MATERIEL = [
  ["Raspberry Pi 4 Model B", "La carte : un petit ordinateur avec Wi-Fi.", (x, y) => dessinerPi(x - 220, y - 145, 5.2, {})],
  ["Alimentation USB-C 5 V 3 A", "L'officielle (15 W). Un chargeur de téléphone trop faible fait redémarrer la carte.", (x, y) => dessinerAlim(x - 80, y - 40, 1.3)],
  ["Carte microSD, 16 Go ou plus", "Elle contiendra le système. Elle sera entièrement effacée.", (x, y) => dessinerSD(x, y, 1.6)],
  ["Lecteur de microSD", "Pour écrire la carte depuis le PC.", (x, y) => dessinerLecteur(x + 40, y, 1.7)],
  ["LED 5 mm", "Notre « lampe ». La patte longue est le +.", (x, y) => {
    dessinerLED(x, y - 90, 4, false, { longue: 190, courte: 130 });
    etiquette(x - 40, y + 150, "longue (+)", "#FFB547", 1, "right");
    etiquette(x + 40, y + 90, "courte (-)", "#7AB4FF", 1, "left");
  }],
  ["Résistance 220 Ω", "Rouge, rouge, marron. Obligatoire : elle protège la LED et la carte.", (x, y) => dessinerResistance(x - 190, y + 70, x + 190, y + 70, 4)],
  ["Plaque d'essai", "Pour brancher sans souder.", (x, y) => { const b = plaque(x - 260, y - 130, 17, 28); dessinerPlaque(b); }],
  ["2 fils « dupont » femelle-mâle", "Côté femelle sur la carte, côté mâle sur la plaque.", (x, y) => dessinerFils(x, y, 1.6)],
  ["Le PC du projet", "Micro, écran de contrôle et reconnaissance vocale.", (x, y) => dessinerPortable(x - 190, y - 130, 380, ecranControleMini)],
  ["Un téléphone", "Son partage de connexion servira de Wi-Fi, en 2,4 GHz.", (x, y) => dessinerTelephone(x, y, 1.6)],
];

function ecranControleMini(w, h, allume = true) {
  ctx.fillStyle = "#0A0C11"; ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#11151C"; ctx.fillRect(0, 0, w, 26);
  ctx.fillStyle = "#FFB547"; rr(8, 5, 16, 16, 4); ctx.fill();
  texte("Lampe vocale", 30, 18, { taille: 11, gras: 700 });
  ampoule(w / 2, h / 2 + 4, Math.min(w, h) * 0.13, allume);
  texte(allume ? "takkal" : "fayal", w / 2, h - 18, { taille: 16, gras: 800, align: "center" });
}

const SCENES = [
  { d: 7, fond: "nuit", st: [[1.2, "Ce guide montre, dans l'ordre, tout ce qu'on fera au fablab."]],
    dessin(t) {
      ampoule(W / 2, 250, 56, t > 1.5 && !(t > 1.5 && t < 1.9 && Math.floor(t * 20) % 2));
      texte("Relier une vraie lampe", W / 2, 420, { taille: 56, gras: 800, align: "center", alpha: seg(t, 0.2, 1) });
      texte("Étape 15 · Raspberry Pi 4 Model B et LED", W / 2, 468, { taille: 26, gras: 600, couleur: "#FFB547", align: "center", alpha: seg(t, 0.6, 1.4) });
      texte("Projet matière · Traitement du signal · DIC1 GIT, EPT", W / 2, 506, { taille: 18, couleur: "#A4AAB7", align: "center", alpha: seg(t, 1, 1.8) });
    } },

  { d: 4.6 * MATERIEL.length + 6, fond: "bois", partie: "1", titre: "Le matériel",
    st: [[0, "D'abord, le matériel à réunir sur la table."]].concat(MATERIEL.map((m, k) => [0.6 + 4.6 * k, m[1]]))
      .concat([[0.6 + 4.6 * MATERIEL.length, "Tout est là ? On peut commencer."]]),
    dessin(t) {
      const k = Math.floor((t - 0.6) / 4.6);
      const fin = k >= MATERIEL.length;
      // barre d'inventaire en haut à droite
      const n = Math.min(MATERIEL.length, Math.max(0, fin ? MATERIEL.length : k));
      if (!fin) {
        const tk = (t - 0.6) - 4.6 * k;
        const a = seg(tk, 0, 0.5) * (1 - seg(tk, 4.1, 4.6));
        if (k >= 0) {
          ctx.save();
          ctx.globalAlpha = a;
          const z = mix(0.9, 1, doux(seg(tk, 0, 0.6)));
          ctx.translate(400, 330); ctx.scale(z, z); ctx.translate(-400, -330);
          MATERIEL[k][2](400, 330);
          ctx.restore();
          ctx.save(); ctx.globalAlpha = a;
          texte(`${k + 1} / ${MATERIEL.length}`, 760, 250, { taille: 18, gras: 700, couleur: "#FFE2B0" });
          lignes(MATERIEL[k][0], 470, 40, 800).forEach((l, i) =>
            texte(l, 760, 300 + i * 48, { taille: 40, gras: 800, couleur: "#fff" }));
          ctx.restore();
        }
      } else {
        // récapitulatif : 10 vignettes
        const tf = t - 0.6 - 4.6 * MATERIEL.length;
        MATERIEL.forEach((m, i) => {
          const c = i % 5, r = Math.floor(i / 5);
          const cx = 150 + c * 245, cy = 235 + r * 215;
          const a = seg(tf, i * 0.08, i * 0.08 + 0.4);
          ctx.save(); ctx.globalAlpha = a;
          ctx.fillStyle = "rgba(10,12,17,.45)"; rr(cx - 112, cy - 95, 224, 190, 16); ctx.fill();
          ctx.save(); ctx.translate(cx, cy - 15); ctx.scale(0.36, 0.36); ctx.translate(-400, -330);
          m[2](400, 330);
          ctx.restore();
          texte(m[0].replace(", 16 Go ou plus", "").replace(" USB-C 5 V 3 A", " USB-C"), cx, cy + 82, { taille: 14, gras: 700, align: "center" });
          ctx.restore();
        });
      }
      void n;
    } },

  { d: 13, fond: "nuit", partie: "", etiquette: "VUE D'ENSEMBLE", titre: "Comment tout se parle",
    st: [[0.3, "Le PC reconnaît le mot prononcé, comme dans l'écran de contrôle."],
         [4.5, "Il envoie seulement « on » ou « off » à la carte, par le Wi-Fi du téléphone."],
         [8.8, "La carte allume ou éteint la LED. Si elle tombe en panne, l'écran continue de marcher."]],
    dessin(t) {
      dessinerPortable(80, 200, 330, (w, h) => ecranControleMini(w, h, t > 8.5));
      dessinerPi(560, 230, 2.6, { pwr: true, act: Math.floor(t * 4) % 3 === 0 });
      dessinerTelephone(640, 470, 0.55);
      const b = plaque(930, 250, 11, 14);
      dessinerPlaque(b);
      dessinerLED(b.X + b.w / 2, b.Y + 70, 1.3, t > 8.5, { longue: 40, courte: 40 });
      // paquet « on » qui voyage
      const p = seg(t, 5, 7.5);
      if (p > 0 && p < 1) {
        const x = mix(420, 560, p), y = 300 - Math.sin(p * Math.PI) * 60;
        etiquette(x, y, "on", "#FFB547");
      }
      const q = seg(t, 7.6, 8.5);
      if (q > 0 && q < 1) {
        ctx.strokeStyle = "#FFB547"; ctx.lineWidth = 4; ctx.setLineDash([8, 8]);
        ctx.beginPath(); ctx.moveTo(790, 300); ctx.lineTo(mix(790, 990, q), 300); ctx.stroke(); ctx.setLineDash([]);
      }
      texte("PC", 245, 470, { taille: 22, gras: 800, align: "center", couleur: "#7AB4FF" });
      texte("Raspberry Pi 4", 670, 210, { taille: 22, gras: 800, align: "center", couleur: "#FFB547" });
      texte("LED", b.X + b.w / 2, 230, { taille: 22, gras: 800, align: "center", couleur: "#4ADE80" });
    } },

  { d: 16, fond: "nuit", partie: "0", titre: "Avant de partir, chez soi",
    st: [[0.3, "Avant d'aller au fablab, quatre choses à faire chez soi, avec Internet."],
         [8, "Si le test avec la carte simulée marche chez vous, il ne restera que le matériel."]],
    dessin(t) {
      encadreTexte(170, 150, 940, "Chez soi", [
        "Installer Raspberry Pi Imager sur le PC",
        "Tester l'écran avec la carte simulée (--simulation)",
        "Régler le partage de connexion du téléphone en 2,4 GHz",
        "Charger PC et téléphone, imprimer le guide PDF",
      ], t, 0.4, "#FFB547");
    } },

  { d: 42, fond: "nuit", partie: "2", titre: "Préparer la carte microSD",
    st: [[0, "On écrit le système sur la carte microSD avec Raspberry Pi Imager."],
         [3.5, "Modèle : Raspberry Pi 4."],
         [7.2, "Système : Raspberry Pi OS (other), puis Raspberry Pi OS Lite (64-bit)."],
         [11.5, "Stockage : la carte microSD. Vérifiez sa taille pour ne rien effacer d'autre."],
         [14.5, "Suivant, puis « Modifier réglages »."],
         [17, "Nom d'hôte : lampe. Utilisateur : ept, avec un mot de passe noté sur papier."],
         [21, "Wi-Fi : le partage de connexion du téléphone, nom et mot de passe exacts, pays SN."],
         [26, "Onglet Services : activez SSH avec mot de passe, puis enregistrez."],
         [29.5, "Confirmez : la carte sera entièrement effacée."],
         [31.5, "Écriture puis vérification. En vrai, comptez 5 à 10 minutes."],
         [38.5, "Terminé : retirez la carte microSD du PC."]],
    dessin(t) { sceneImager(t); } },

  { d: 32, fond: "bois", partie: "3", titre: "Premier démarrage",
    st: [[0.2, "Carte débranchée, glissez la microSD dans son lecteur, sous la carte, côté gauche."],
         [6, "Branchez l'alimentation USB-C. Rouge allumé, vert qui clignote : la carte démarre."],
         [10.5, "Attendez 3 minutes : au premier démarrage, elle applique les réglages et redémarre une fois."],
         [14, "Sur le PC : ping vérifie que la carte est sur le réseau, puis ssh ouvre son terminal."],
         [21, "Tapez yes, puis le mot de passe. Rien ne s'affiche pendant la frappe : c'est normal."],
         [26, "L'invite devient ept@lampe : vous êtes dans le terminal de la carte."]],
    dessin(t) {
      const enLigne = t > 13;
      ctx.save();
      if (enLigne) { ctx.globalAlpha = 1 - 0.5 * seg(t, 13, 13.6); }
      dessinerPi(300, 110, 7.4, { sd: seg(t, 1.2, 4.5), usbc: seg(t, 6.2, 7.6), pwr: t > 7.6,
                                  act: t > 7.6 && (Math.floor(t * 5) % 3 !== 0), nomsVoyants: t > 7.6 && t < 13 });
      ctx.restore();
      if (t > 1.2 && t < 5) etiquette(290, 360, "microSD, contacts vers la carte", "#7AB4FF", seg(t, 1.2, 1.6), "right");
      if (t > 10.5 && t < 13.5) {
        const p = seg(t, 10.8, 13.2);
        ctx.save(); ctx.globalAlpha = seg(t, 10.5, 10.9) * (1 - seg(t, 13.2, 13.5));
        ctx.fillStyle = "rgba(10,12,17,.85)"; rr(W / 2 - 110, 250, 220, 120, 18); ctx.fill();
        ctx.strokeStyle = "#FFB547"; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.arc(W / 2 - 50, 310, 32, -Math.PI / 2, -Math.PI / 2 + p * Math.PI * 2); ctx.stroke();
        texte(`${Math.ceil(p * 3) || 0} min`, W / 2 + 40, 320, { taille: 30, gras: 800, align: "center" });
        ctx.restore();
      }
      if (enLigne) {
        ctx.save(); ctx.globalAlpha = seg(t, 13, 13.6);
        terminal(140, 110, 1000, 450, "Terminal du PC", [
          { t: 14, cmd: "ping -c 3 lampe.local" },
          { t: 15.2, out: "64 bytes from lampe.local (10.42.0.88): icmp_seq=1 ttl=64 time=8.1 ms" },
          { t: 15.8, out: "64 bytes from lampe.local (10.42.0.88): icmp_seq=2 ttl=64 time=6.4 ms" },
          { t: 16.4, out: "64 bytes from lampe.local (10.42.0.88): icmp_seq=3 ttl=64 time=7.0 ms", couleur: "#4ADE80" },
          { t: 17.6, cmd: "ssh ept@lampe.local" },
          { t: 19, out: "Are you sure you want to continue connecting (yes/no)? yes" },
          { t: 21.2, out: "ept@lampe.local's password:" },
          { t: 23.5, out: "Linux lampe 6.6.51+rpt-rpi-v8 aarch64" },
          { t: 24, cmd: "cat /proc/device-tree/model", prompt: PROMPT_PI },
          { t: 25.4, out: "Raspberry Pi 4 Model B Rev 1.5", couleur: "#4ADE80" },
          { t: 26.5, cmd: "python3 -c \"import gpiozero; print('gpiozero OK')\"", prompt: PROMPT_PI },
          { t: 29, out: "gpiozero OK", couleur: "#4ADE80" },
        ], t, { taille: 17 });
        ctx.restore();
      }
    } },

  { d: 12, fond: "nuit", partie: "4", titre: "Copier les programmes",
    st: [[0.2, "Dans un deuxième terminal du PC, copiez le dossier raspberry sur la carte avec scp."],
         [6.5, "Sur la carte, ls doit montrer les trois fichiers."]],
    dessin(t) {
      terminal(70, 110, 600, 360, "Terminal du PC", [
        { t: 0.6, cmd: "scp -r raspberry ept@lampe.local:~/" },
        { t: 3, out: "lampe.service      100%  743   92.1KB/s" },
        { t: 3.3, out: "serveur_lampe.py   100% 3812  410.3KB/s" },
        { t: 3.6, out: "test_led.py        100%  842  105.0KB/s", couleur: "#4ADE80" },
      ], t, { taille: 15 });
      terminal(700, 250, 520, 220, "Terminal de la carte", [
        { t: 6.5, cmd: "ls ~/raspberry", prompt: PROMPT_PI },
        { t: 7.6, out: "lampe.service  serveur_lampe.py  test_led.py", couleur: "#4ADE80" },
      ], t, { taille: 15, carte: true });
    } },

  { d: 62, fond: "bois", partie: "5", titre: "Câbler la LED",
    st: [[0.2, "On câble toujours carte éteinte : sudo shutdown -h now, puis on débranche."],
         [6.5, "Rangée de broches en haut, la broche 1 est à gauche, avec une pastille carrée."],
         [10.5, "Impaires sur la rangée intérieure, paires sur le bord. Les broches 2 et 4 sont du 5 V : jamais de fil dessus."],
         [15, "On utilisera la broche 9 (GND, la masse) et la broche 11 (GPIO 17)."],
         [19, "La LED sur la plaque, chaque patte dans une colonne. La patte longue (+) à gauche."],
         [25, "La résistance relie la colonne de la patte longue à une colonne libre."],
         [31.5, "Fil orange : de la broche 11 à la colonne libre de la résistance."],
         [41.5, "Fil noir : de la broche 9 à la colonne de la patte courte."],
         [51, "Faites vérifier le câblage par une autre personne avant de rebrancher."]],
    dessin(t) { sceneCablage(t); } },

  { d: 17, fond: "bois", partie: "6", titre: "Tester la LED",
    st: [[0.2, "Rebranchez l'alimentation, reconnectez-vous en ssh, puis lancez test_led.py."],
         [6, "La LED clignote 5 fois : le câblage est bon."],
         [12.5, "Sinon : LED à l'envers ? Fil sur la broche 11 et pas « 17 » ? Voir le tableau de pannes du guide."]],
    dessin(t) {
      const debut = 4.8;
      const k = t - debut;
      const allume = k > 0 && k < 5 && (k % 1) < 0.5;
      dessinerMontage({ led: 1, res: 1, orange: 1, noir: 1, allume, pi: { usbc: 1, pwr: true, act: Math.floor(t * 5) % 4 === 0 } });
      terminal(700, 90, 520, 200, "Terminal de la carte", [
        { t: 0.8, cmd: "cd ~/raspberry", prompt: PROMPT_PI },
        { t: 2.2, cmd: "python3 test_led.py", prompt: PROMPT_PI },
      ].concat([1, 2, 3, 4, 5].flatMap((i) => [{ t: debut + i - 1, out: `${i}/5 allumée` }, { t: debut + i - 0.5, out: `${i}/5 éteinte` }]))
        .concat([{ t: debut + 5, out: "Test terminé. Si la LED a clignoté 5 fois, le câblage est bon.", couleur: "#4ADE80" }]), t, { taille: 14, carte: true });
    } },

  { d: 20, fond: "nuit", partie: "7", titre: "Le serveur de la lampe",
    st: [[0.2, "Sur la carte, lancez le serveur : il attend les ordres du PC."],
         [4.5, "Dans le navigateur du PC, l'adresse /on allume la LED..."],
         [11, "... et /off l'éteint. Chaque ordre s'affiche dans le terminal de la carte."],
         [16.5, "Laissez le serveur tourner pour la suite."]],
    dessin(t) {
      terminal(50, 100, 640, 230, "Terminal de la carte", [
        { t: 0.6, cmd: "python3 ~/raspberry/serveur_lampe.py", prompt: PROMPT_PI },
        { t: 2.6, out: "Serveur de la lampe prêt sur le port 8000, GPIO 17.", couleur: "#4ADE80" },
        { t: 7.6, out: "14:32:07  lampe ALLUMÉE  (demande de 10.42.0.57)", couleur: "#FFB547" },
        { t: 13.6, out: "14:32:13  lampe éteinte  (demande de 10.42.0.57)" },
      ], t, { taille: 15, carte: true });
      const off = t > 11;
      const url = off ? "http://lampe.local:8000/off" : "http://lampe.local:8000/on";
      const n = Math.floor((t - (off ? 11.5 : 4.8)) * 22);
      navigateur(50, 360, 640, 210, url, Math.max(0, n), (x, y) => {
        const pret = t > (off ? 13.5 : 7.5);
        if (pret) texte(off ? '{"etat": "off", "broche": 17, ...}' : '{"etat": "on", "broche": 17, ...}', x, y, { taille: 17, police: "M", couleur: "#202124", gras: 500 });
      });
      const b = plaque(760, 230, 14, 22);
      dessinerPlaque(b);
      dessinerLED(b.X + b.w / 2, b.Y + 100, 2.2, t > 7.6 && t < 13.6, { longue: 60, courte: 60 });
      texte("La vraie LED", b.X + b.w / 2, 205, { taille: 20, gras: 800, align: "center", couleur: "#FFB547" });
    } },

  { d: 27, fond: "nuit", partie: "8", titre: "Relier l'écran de contrôle",
    st: [[0.2, "Sur le PC, lancez l'écran avec l'option --lampe et l'adresse de la carte."],
         [5, "Ouvrez localhost:5000. Le voyant « Lampe réelle » doit être vert."],
         [9, "« takkal » : la lampe dessinée et la vraie LED s'allument ensemble."],
         [15, "« fayal » : les deux s'éteignent."],
         [20.5, "Un mot inconnu : ni l'une ni l'autre ne bouge. C'est ce qu'on veut."]],
    dessin(t) {
      if (t < 5) {
        terminal(140, 140, 1000, 300, "Terminal du PC", [
          { t: 0.6, cmd: "cd interface" },
          { t: 1.6, cmd: "python app.py --lampe http://lampe.local:8000" },
          { t: 3.6, out: "381 références prêtes. Ouvrez http://localhost:5000" },
          { t: 3.9, out: "Vraie lampe : http://lampe.local:8000 joignable (14 ms)", couleur: "#4ADE80" },
        ], t, { taille: 17 });
        return;
      }
      const etat = t < 9.6 ? null : t < 15.6 ? "on" : t < 21 ? "off" : "rien";
      const allume = etat === "on";
      const mot = etat === null ? "En attente d'un ordre" : etat === "on" ? "takkal" : etat === "off" ? "fayal" : "Je n'ai pas compris";
      ctx.save(); ctx.globalAlpha = seg(t, 5, 5.5);
      // écran de contrôle simplifié
      ombre(30, 14, 0.55);
      ctx.fillStyle = "#0A0C11"; rr(50, 100, 760, 480, 16); ctx.fill(); sansOmbre();
      ctx.fillStyle = "#11151C"; rr(50, 100, 760, 56, [16, 16, 0, 0]); ctx.fill();
      ctx.fillStyle = "#FFB547"; rr(68, 112, 32, 32, 9); ctx.fill();
      texte("Lampe vocale", 112, 135, { taille: 18, gras: 800 });
      const puce = (x, txt, coul) => {
        const w = largeur(txt, 13, 600) + 34;
        ctx.fillStyle = "#181D27"; rr(x, 114, w, 28, 14); ctx.fill();
        ctx.fillStyle = coul; ctx.beginPath(); ctx.arc(x + 14, 128, 4, 0, 7); ctx.fill();
        texte(txt, x + 24, 133, { taille: 13, couleur: "#A4AAB7" });
        return w;
      };
      const w1 = puce(380, "Micro prêt", "#4ADE80");
      puce(390 + w1, `Lampe réelle ${allume ? "allumée" : "éteinte"}`, "#4ADE80");
      if (allume) {
        const g = ctx.createRadialGradient(430, 300, 10, 430, 300, 300);
        g.addColorStop(0, "rgba(255,170,70,.25)"); g.addColorStop(1, "rgba(255,170,70,0)");
        ctx.fillStyle = g; ctx.fillRect(50, 156, 760, 424);
      }
      ampoule(430, 300, 58, allume);
      texte(etat === "on" ? "LA LAMPE EST ALLUMÉE" : etat === "rien" ? "LA LAMPE NE BOUGE PAS" : "LA LAMPE EST ÉTEINTE", 430, 420,
            { taille: 13, gras: 800, align: "center", couleur: allume ? "#FFB547" : "#6E7583" });
      texte(mot, 430, 470, { taille: etat === null ? 26 : 44, gras: 800, align: "center", couleur: etat === "rien" ? "#A4AAB7" : "#fff" });
      // boutons cliqués
      const boutons = [["takkal", 9], ["fayal", 15], ["Mot inconnu", 20.5]];
      boutons.forEach(([b, tb], i) => {
        const x = 150 + i * 200, y = 520;
        const actif = t > tb && t < tb + 0.6;
        ctx.fillStyle = actif ? "#212835" : "#181D27"; rr(x, y, 170, 40, 10); ctx.fill();
        ctx.strokeStyle = actif ? "#FFB547" : "rgba(255,255,255,.08)"; ctx.lineWidth = 1.5; ctx.stroke();
        texte(b, x + 85, y + 26, { taille: 15, gras: 700, align: "center" });
      });
      ctx.restore();
      const b = plaque(860, 230, 12, 25);
      dessinerPlaque(b);
      dessinerLED(b.X + b.w / 2, b.Y + 100, 2.2, allume, { longue: 60, courte: 60 });
      texte("La vraie LED", b.X + b.w / 2, 205, { taille: 20, gras: 800, align: "center", couleur: "#FFB547" });
      const c = suivre([[5.5, 700, 650], [8.4, 235, 540], [9, 235, 540, true], [14.4, 435, 540], [15, 435, 540, true],
                        [19.9, 635, 540], [20.5, 635, 540, true], [24, 700, 650]], t);
      curseur(c.x, c.y, c.clic);
    } },

  { d: 19, fond: "nuit", partie: "9", titre: "Démarrage automatique",
    st: [[0.2, "Pour la soutenance : on installe le serveur comme service, il démarre tout seul."],
         [10, "Test : sudo reboot. Une minute plus tard, la carte répond sans rien relancer."],
         [15.5, "Le jour J, on branche la carte et tout est prêt."]],
    dessin(t) {
      terminal(60, 100, 1160, 360, "Terminal de la carte", [
        { t: 0.5, cmd: "cd ~/raspberry", prompt: PROMPT_PI, vitesse: 40 },
        { t: 1.3, cmd: "sed -i \"s/UTILISATEUR/$USER/g\" lampe.service", prompt: PROMPT_PI, vitesse: 40 },
        { t: 2.9, cmd: "sudo cp lampe.service /etc/systemd/system/", prompt: PROMPT_PI, vitesse: 40 },
        { t: 4.3, cmd: "sudo systemctl daemon-reload", prompt: PROMPT_PI, vitesse: 40 },
        { t: 5.3, cmd: "sudo systemctl enable --now lampe", prompt: PROMPT_PI, vitesse: 40 },
        { t: 6.6, cmd: "systemctl status lampe", prompt: PROMPT_PI, vitesse: 40 },
        { t: 7.4, out: "● lampe.service - Serveur de la lampe vocale (projet matière, étape 15)" },
        { t: 7.5, out: "     Active: active (running)", couleur: "#4ADE80" },
        { t: 10.2, cmd: "sudo reboot", prompt: PROMPT_PI, vitesse: 40 },
      ], t, { taille: 16, carte: true });
      if (t > 12) {
        navigateur(360, 400, 560, 160, "http://lampe.local:8000/etat", Math.floor((t - 12.3) * 24), (x, y) => {
          if (t > 14) texte('{"etat": "off", "broche": 17, ...}', x, y, { taille: 17, police: "M", couleur: "#1e7a46" });
        });
      }
    } },

  { d: 14, fond: "bois", partie: "10", titre: "Mesures, photos et vidéo",
    st: [[0.2, "Pour le rapport : 10 ordres au micro, notés dans le tableau du guide."],
         [6, "Le temps de réponse de la carte se lit dans « Détails », ligne « Lampe réelle »."],
         [10, "Photos du montage de près et vidéo de 30 secondes : écran et LED dans le même cadre."]],
    dessin(t) {
      ctx.save();
      ombre(30, 12, 0.5);
      ctx.fillStyle = "#fbfaf6"; rr(150, 110, 640, 430, 10); ctx.fill(); sansOmbre();
      const cols = ["Essai", "Mot dit", "Reconnu", "LED", "ms"];
      const xs = [175, 260, 420, 580, 680];
      cols.forEach((c, i) => texte(c, xs[i], 160, { taille: 18, gras: 800, couleur: "#1f3a5f" }));
      ctx.strokeStyle = "#c8d3de"; ctx.lineWidth = 1;
      for (let r = 0; r < 7; r++) { ctx.beginPath(); ctx.moveTo(165, 175 + r * 50); ctx.lineTo(775, 175 + r * 50); ctx.stroke(); }
      const donnees = [["1", "takkal", "takkal", "oui", "12"], ["2", "fayal", "fayal", "oui", "15"], ["3", "houbbu", "houbbu", "oui", "11"], ["4", "gnif", "gnif", "oui", "13"]];
      donnees.forEach((l, r) => l.forEach((v, i) => {
        if (t > 1 + r * 1.6 + i * 0.25) texte(v, xs[i], 210 + r * 50, { taille: 19, gras: 600, couleur: i === 3 ? "#1e7a46" : "#333", police: i === 4 ? "M" : "J" });
      }));
      ctx.restore();
      // appareil photo : flash
      const f = seg(t, 10.5, 11.2);
      if (f > 0 && f < 1) { ctx.fillStyle = `rgba(255,255,255,${(1 - f) * 0.8})`; ctx.fillRect(0, 0, W, H); }
      dessinerTelephone(1000, 330, 1.2, false);
      ctx.fillStyle = "#2a2f38"; ctx.beginPath(); ctx.arc(1000, 270, 16, 0, 7); ctx.fill();
      ctx.fillStyle = "#4a5568"; ctx.beginPath(); ctx.arc(1000, 270, 9, 0, 7); ctx.fill();
      texte("Photo et vidéo", 1000, 520, { taille: 20, gras: 800, align: "center", couleur: "#fff" });
    } },

  { d: 12, fond: "bois", partie: "11", titre: "Éteindre et ranger",
    st: [[0.2, "Toujours éteindre proprement : sudo shutdown -h now."],
         [4.5, "Attendez que le voyant vert ne clignote plus, puis débranchez."],
         [8.5, "Notez sur le guide : modèle, utilisateur, Wi-Fi. Rangez LED, résistance et fils."]],
    dessin(t) {
      const eteint = t > 5.5;
      dessinerMontage({ led: 1, res: 1, orange: 1, noir: 1, allume: false,
                        pi: { usbc: 1 - seg(t, 7, 8.4), pwr: t < 8.4, act: !eteint && Math.floor(t * 6) % 2 === 0, nomsVoyants: t > 4 && t < 8.4 } });
      terminal(760, 90, 460, 130, "Terminal de la carte", [{ t: 0.8, cmd: "sudo shutdown -h now", prompt: PROMPT_PI }], t, { taille: 15, carte: true });
    } },

  { d: 9, fond: "nuit", st: [[0.5, "Chaque étape, avec les pannes possibles et leurs solutions, est détaillée dans le guide PDF."]],
    dessin(t) {
      ampoule(W / 2, 230, 50, true);
      texte("Prêts pour le fablab", W / 2, 400, { taille: 52, gras: 800, align: "center", alpha: seg(t, 0.2, 1) });
      texte("guide_fablab_raspberry.pdf", W / 2, 450, { taille: 24, gras: 600, couleur: "#FFB547", align: "center", police: "M", alpha: seg(t, 0.6, 1.4) });
    } },
];

// ------------------------------------------------------------------ scène Imager
function sceneImager(t) {
  const X = 140, Y = 86, Wd = 1000, Hd = 470;
  ctx.save();
  ombre(40, 18, 0.6);
  ctx.fillStyle = "#c51a4a"; rr(X, Y, Wd, Hd, 14); ctx.fill();
  sansOmbre();
  ctx.fillStyle = "#e9e9ee"; rr(X, Y, Wd, 38, [14, 14, 0, 0]); ctx.fill();
  texte("Raspberry Pi Imager v1.9", X + Wd / 2, Y + 25, { taille: 15, gras: 600, couleur: "#333", align: "center" });
  // logo framboise simplifié
  ctx.fillStyle = "#fff";
  for (const [dx, dy] of [[0, 0], [-12, -8], [12, -8], [-8, 10], [8, 10], [0, -18]]) { ctx.beginPath(); ctx.arc(X + Wd / 2 + dx, Y + 110 + dy, 9, 0, 7); ctx.fill(); }
  texte("Raspberry Pi", X + Wd / 2, Y + 175, { taille: 30, gras: 800, align: "center" });
  const val = [t > 6.4 ? "RASPBERRY PI 4" : "CHOISIR LE MODÈLE",
               t > 10.9 ? "RASPBERRY PI OS LITE (64-BIT)" : "CHOISIR L'OS",
               t > 13.6 ? "CARTE SD 15,9 GO" : "CHOISIR LE STOCKAGE"];
  const titres = ["Modèle Raspberry Pi", "Système d'exploitation", "Stockage"];
  val.forEach((v, i) => {
    const bx = X + 80 + i * 290;
    texte(titres[i], bx + 130, Y + 250, { taille: 15, gras: 700, align: "center" });
    ctx.fillStyle = "#fff"; rr(bx, Y + 265, 260, 46, 6); ctx.fill();
    texte(v, bx + 130, Y + 294, { taille: v.length > 22 ? 13 : 15, gras: 800, couleur: "#c51a4a", align: "center" });
  });
  ctx.fillStyle = t > 14 ? "#fff" : "rgba(255,255,255,.4)"; rr(X + Wd - 210, Y + Hd - 80, 150, 46, 6); ctx.fill();
  texte("SUIVANT", X + Wd - 135, Y + Hd - 50, { taille: 16, gras: 800, couleur: "#c51a4a", align: "center" });

  const liste = (titre, items, choisi, t0, t1) => {
    if (t < t0 || t > t1) return;
    ctx.save(); ctx.globalAlpha = seg(t, t0, t0 + 0.25) * (1 - seg(t, t1 - 0.2, t1));
    ctx.fillStyle = "rgba(0,0,0,.4)"; rr(X, Y, Wd, Hd, 14); ctx.fill();
    ctx.fillStyle = "#fff"; rr(X + 200, Y + 60, 600, 80 + items.length * 64, 12); ctx.fill();
    texte(titre, X + 230, Y + 104, { taille: 20, gras: 800, couleur: "#333" });
    items.forEach((it, i) => {
      const y = Y + 130 + i * 64;
      if (i === choisi && t > t1 - 0.9) { ctx.fillStyle = "#fde7ee"; ctx.fillRect(X + 210, y, 580, 58); }
      texte(it[0], X + 240, y + 28, { taille: 18, gras: 700, couleur: "#222" });
      if (it[1]) texte(it[1], X + 240, y + 49, { taille: 13, couleur: "#777" });
    });
    ctx.restore();
  };
  liste("Modèle", [["Raspberry Pi 5"], ["Raspberry Pi 4", "Models B, 400, et Compute Modules 4"], ["Raspberry Pi 3"], ["Raspberry Pi Zero 2 W"]], 1, 4, 6.5);
  liste("Système d'exploitation", [["Raspberry Pi OS (64-bit)"], ["Raspberry Pi OS (32-bit)"], ["Raspberry Pi OS (other)", "Autres versions de Raspberry Pi OS"]], 2, 7.5, 9.3);
  liste("Raspberry Pi OS (other)", [["Raspberry Pi OS Lite (64-bit)", "Sans bureau graphique"], ["Raspberry Pi OS Full (64-bit)", "Avec bureau et logiciels"]], 0, 9.3, 11);
  liste("Stockage", [["Generic Mass-Storage Device", "Carte SD 15,9 Go, montée sur /media/aziz/bootfs"]], 0, 12, 13.7);

  // dialogue de personnalisation
  if (t > 14.7 && t < 16.6) {
    ctx.fillStyle = "rgba(0,0,0,.45)"; rr(X, Y, Wd, Hd, 14); ctx.fill();
    ctx.fillStyle = "#fff"; rr(X + 230, Y + 150, 540, 190, 12); ctx.fill();
    texte("Utiliser la personnalisation de l'OS ?", X + 500, Y + 200, { taille: 20, gras: 800, couleur: "#222", align: "center" });
    ["MODIFIER RÉGLAGES", "NON", "ANNULER"].forEach((b, i) => {
      ctx.fillStyle = i === 0 ? "#c51a4a" : "#eee"; rr(X + 260 + i * 170, Y + 260, 150, 44, 6); ctx.fill();
      texte(b, X + 335 + i * 170, Y + 288, { taille: 13, gras: 800, couleur: i === 0 ? "#fff" : "#444", align: "center" });
    });
  }
  // réglages
  if (t > 16.6 && t < 29.4) {
    ctx.fillStyle = "rgba(0,0,0,.45)"; rr(X, Y, Wd, Hd, 14); ctx.fill();
    ctx.fillStyle = "#fff"; rr(X + 150, Y + 14, 700, 442, 12); ctx.fill();
    texte("Personnalisation de l'OS", X + 500, Y + 56, { taille: 20, gras: 800, couleur: "#222", align: "center" });
    const services = t > 26;
    ["GÉNÉRAL", "SERVICES", "OPTIONS"].forEach((o, i) => {
      const actif = (i === 0 && !services) || (i === 1 && services);
      texte(o, X + 300 + i * 200, Y + 94, { taille: 14, gras: 800, couleur: actif ? "#c51a4a" : "#888", align: "center" });
      if (actif) { ctx.fillStyle = "#c51a4a"; ctx.fillRect(X + 250 + i * 200, Y + 102, 100, 3); }
    });
    const champ = (y, label, valeur, t0, cache) => {
      ctx.fillStyle = "#c51a4a"; rr(X + 190, y - 14, 18, 18, 3); ctx.fill();
      ctx.strokeStyle = "#fff"; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(X + 194, y - 5); ctx.lineTo(X + 198, y); ctx.lineTo(X + 205, y - 10); ctx.stroke();
      texte(label, X + 220, y, { taille: 15, gras: 600, couleur: "#333" });
      ctx.strokeStyle = "#ccc"; ctx.lineWidth = 1; rr(X + 520, y - 20, 290, 30, 4); ctx.stroke();
      const n = Math.floor((t - t0) * 14);
      const v = cache ? "•".repeat(Math.max(0, Math.min(10, n))) : valeur.slice(0, Math.max(0, n));
      texte(v, X + 530, y, { taille: 15, gras: 600, couleur: "#111", police: cache ? "J" : "M" });
    };
    if (!services) {
      champ(Y + 138, "Nom d'hôte (.local)", "lampe", 17.2);
      champ(Y + 180, "Nom d'utilisateur", "ept", 18.5);
      champ(Y + 222, "Mot de passe", "", 19.5, true);
      champ(Y + 264, "Wi-Fi : SSID", "Telephone-groupe", 21.2);
      champ(Y + 306, "Wi-Fi : mot de passe", "", 22.6, true);
      champ(Y + 348, "Pays Wi-Fi", "SN", 23.6);
      champ(Y + 390, "Fuseau horaire / clavier", "Africa/Dakar  fr", 24.4);
    } else {
      champ(Y + 160, "Activer SSH", "", 99);
      texte("● Utiliser un mot de passe pour l'authentification", X + 220, Y + 205, { taille: 15, gras: 600, couleur: "#333" });
      ctx.fillStyle = t > 28 ? "#c51a4a" : "#eee"; rr(X + 650, Y + 396, 170, 42, 6); ctx.fill();
      texte("ENREGISTRER", X + 735, Y + 423, { taille: 14, gras: 800, couleur: t > 28 ? "#fff" : "#444", align: "center" });
    }
  }
  // confirmations
  const confirmation = (msg, t0, t1) => {
    if (t < t0 || t > t1) return;
    ctx.fillStyle = "rgba(0,0,0,.45)"; rr(X, Y, Wd, Hd, 14); ctx.fill();
    ctx.fillStyle = "#fff"; rr(X + 230, Y + 150, 540, 190, 12); ctx.fill();
    lignes(msg, 470, 18, 700).forEach((l, i) => texte(l, X + 500, Y + 200 + i * 26, { taille: 18, gras: 700, couleur: "#222", align: "center" }));
    ctx.fillStyle = "#c51a4a"; rr(X + 520, Y + 278, 120, 42, 6); ctx.fill();
    texte("OUI", X + 580, Y + 305, { taille: 15, gras: 800, couleur: "#fff", align: "center" });
  };
  confirmation("Appliquer les réglages de personnalisation ?", 29.4, 30.4);
  confirmation("Toutes les données de la carte SD seront effacées. Continuer ?", 30.4, 31.4);
  // écriture
  if (t > 31.4) {
    ctx.fillStyle = "rgba(0,0,0,.45)"; rr(X, Y, Wd, Hd, 14); ctx.fill();
    const ecr = seg(t, 31.6, 35.6), ver = seg(t, 35.6, 38.3);
    const fini = t > 38.3;
    ctx.fillStyle = "#fff"; rr(X + 230, Y + 170, 540, 160, 12); ctx.fill();
    texte(fini ? "Écriture réussie" : ecr < 1 ? `Écriture... ${Math.round(ecr * 100)} %` : `Vérification... ${Math.round(ver * 100)} %`,
          X + 500, Y + 222, { taille: 20, gras: 800, couleur: fini ? "#1e7a46" : "#222", align: "center" });
    ctx.fillStyle = "#eee"; rr(X + 280, Y + 250, 440, 16, 8); ctx.fill();
    ctx.fillStyle = fini ? "#1e7a46" : ecr < 1 ? "#c51a4a" : "#2563eb";
    rr(X + 280, Y + 250, 440 * (ecr < 1 ? ecr : fini ? 1 : ver), 16, 8); ctx.fill();
    if (fini) texte("Vous pouvez retirer la carte SD du lecteur.", X + 500, Y + 300, { taille: 15, couleur: "#555", align: "center" });
  }
  ctx.restore();
  const c = suivre([[2.5, 900, 650], [3.8, X + 210, Y + 288], [4.0, X + 210, Y + 288, true], [5.6, X + 400, Y + 222], [6.0, X + 400, Y + 222, true],
                    [7.2, X + 500, Y + 288], [7.5, X + 500, Y + 288, true], [8.7, X + 420, Y + 286], [9.0, X + 420, Y + 286, true],
                    [10.2, X + 420, Y + 158], [10.5, X + 420, Y + 158, true], [11.7, X + 790, Y + 288], [12, X + 790, Y + 288, true],
                    [12.9, X + 450, Y + 158], [13.2, X + 450, Y + 158, true], [14.2, X + Wd - 135, Y + Hd - 57], [14.5, X + Wd - 135, Y + Hd - 57, true],
                    [15.6, X + 335, Y + 282], [16, X + 335, Y + 282, true], [17, X + 660, Y + 140],
                    [25.6, X + 500, Y + 92], [26, X + 500, Y + 92, true], [27.6, X + 735, Y + 417], [28, X + 735, Y + 417, true],
                    [29.6, X + 580, Y + 300], [29.9, X + 580, Y + 300, true], [30.6, X + 580, Y + 300], [30.9, X + 580, Y + 300, true], [32.5, 1000, 660]], t);
  curseur(c.x, c.y, c.clic);
}

// ------------------------------------------------------------------ scène câblage
function sceneCablage(t) {
  // 0-6 : extinction ; 6-16 : zoom sur les broches ; 16-50 : pose ; 50-62 : contrôle
  const z = doux(seg(t, 6, 7.5)) * (1 - doux(seg(t, 15.2, 16.6)));
  const [cx, cy] = piBroche(PI.X, PI.Y, PI.s, 11);
  ctx.save();
  const zoom = 1 + z * 2.3;
  ctx.translate(mix(cx, W / 2 + 60, z), mix(cy, 300, z)); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);
  const surbrillance = {};
  if (t > 10.5 && t < 16) { surbrillance[2] = "#ff3b30"; surbrillance[4] = "#ff3b30"; }
  if (t > 15) { surbrillance[9] = "#7AB4FF"; surbrillance[11] = "#FFB547"; }
  dessinerMontage({
    led: seg(t, 19.2, 20.6), res: seg(t, 25.2, 26.6), orange: seg(t, 32, 39), noir: seg(t, 42, 49), allume: false,
    pi: { usbc: 1 - seg(t, 3.8, 5.2), pwr: t < 5.2, act: t < 3 && Math.floor(t * 6) % 2 === 0, couleurBroche: surbrillance },
  });
  // numéros des broches pendant le zoom
  if (z > 0.05) {
    ctx.globalAlpha = z;
    for (let n = 1; n <= 14; n++) {
      const [x, y] = piBroche(PI.X, PI.Y, PI.s, n);
      const pair = n % 2 === 0;
      const c = n === 2 || n === 4 ? "#ff6b61" : n === 9 ? "#7AB4FF" : n === 11 ? "#FFB547" : "#fff";
      const a = seg(t, 7.5 + n * 0.18, 7.8 + n * 0.18);
      ctx.save(); ctx.globalAlpha = z * a;
      texte(String(n), x, pair ? y - 8 : y + 15, { taille: 6.5, gras: 800, couleur: c, align: "center" });
      ctx.restore();
    }
    if (t > 7) {
      const [x1, y1] = piBroche(PI.X, PI.Y, PI.s, 1);
      ctx.strokeStyle = `rgba(255,255,255,${z})`; ctx.lineWidth = 1;
      ctx.strokeRect(x1 - 4, y1 - 4, 8, 8);
    }
    for (const n of [9, 11]) {
      if (t < 15) continue;
      const [x, y] = piBroche(PI.X, PI.Y, PI.s, n);
      ctx.strokeStyle = n === 9 ? "#7AB4FF" : "#FFB547"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.arc(x, y, 6, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
  ctx.restore();

  // terminal d'extinction
  if (t < 6.3) {
    ctx.save(); ctx.globalAlpha = 1 - seg(t, 5.8, 6.3);
    terminal(760, 90, 460, 130, "Terminal de la carte", [{ t: 0.6, cmd: "sudo shutdown -h now", prompt: PROMPT_PI }], t, { taille: 15, carte: true });
    ctx.restore();
  }
  // bulles explicatives pendant le zoom
  if (z > 0.6) {
    ctx.save(); ctx.globalAlpha = (z - 0.6) / 0.4;
    if (t > 7 && t < 10.5) etiquette(W / 2, 470, "Broche 1 : pastille carrée, à gauche", "#fff");
    if (t > 10.5 && t < 15) etiquette(W / 2, 470, "Broches 2 et 4 = 5 V : jamais de fil", "#ff6b61");
    if (t > 15) etiquette(W / 2, 470, "Broche 9 = GND        Broche 11 = GPIO 17", "#FFB547");
    ctx.restore();
  }
  // étiquettes de la pose
  const [lx, ly] = posLED();
  if (t > 20.6 && t < 31) {
    etiquette(lx - 36, ly + 8, "patte longue (+)", "#FFB547", seg(t, 20.6, 21.2), "right");
    etiquette(lx + 36, ly + 8, "patte courte (-)", "#7AB4FF", seg(t, 21.2, 21.8), "left");
  }
  if (t > 26.6 && t < 31.5) {
    const [rx] = BB.trou((RES_COL + LED_COL) / 2, 1);
    etiquette(rx, BB.Y + 26, "220 Ω : rouge, rouge, marron", "#FFE2B0", seg(t, 26.6, 27.2));
  }
  if (t > 38 && t < 42) {
    const [x, y] = BB.trou(RES_COL, 0);
    etiquette(x, y - 26, "broche 11 → résistance", "#f08a24", seg(t, 38, 38.6));
  }
  if (t > 48 && t < 51) {
    const [x, y] = BB.trou(LED_COL + 1, 0);
    etiquette(x + 30, y - 26, "broche 9 → patte courte", "#cfcfcf", seg(t, 48, 48.6));
  }
  if (t > 50.5) {
    ctx.fillStyle = `rgba(5,6,9,${0.55 * seg(t, 50.5, 51)})`; ctx.fillRect(0, 0, W, H);
  }
  if (t > 50.5) encadreTexte(W / 2 - 290, 140, 580, "Contrôle avant de rebrancher", [
    "Aucun fil sur les broches 2 et 4",
    "Fils sur 9 et 11, comptés depuis la 1",
    "Résistance avant la patte longue",
  ], t, 50.7);
}

// ------------------------------------------------------------------ moteur
// Chaque sous-titre est lu par la voix. Si la phrase dure plus longtemps que prévu, l'animation
// s'arrête un instant (0,6 s avant le sous-titre suivant) le temps que la voix finisse.
// tau = temps de l'animation (celui des scènes) ; v = temps de la vidéo.
let DUREES = {};                    // "scène-sous-titre" -> durée de la voix (s), lu dans voix/durees.json
let TOTAL = 0;

function preparerTemps() {
  TOTAL = 0;
  SCENES.forEach((sc, k) => {
    const ancres = (sc.st || []).map((x) => x[0]);
    const bornes = [...new Set([0, ...ancres, sc.d])].sort((x, y) => x - y);
    const segs = [];
    let v0 = 0;
    for (let i = 0; i < bornes.length - 1; i++) {
      const a = bornes[i], b = bornes[i + 1], g = b - a;
      const iSt = ancres.indexOf(a);
      const voix = iSt >= 0 ? DUREES[`${k}-${iSt}`] || 0 : 0;
      const L = Math.max(g, voix ? voix + 0.45 : 0);
      segs.push({ a, b, v0, L, h: a + Math.max(0, g - 0.6), iSt });
      v0 += L;
    }
    sc.segs = segs;
    sc.D = v0;
    sc.debut = TOTAL;
    TOTAL += v0;
  });
}

function tauDe(sc, v) {
  const s = sc.segs.find((x) => v < x.v0 + x.L) || sc.segs[sc.segs.length - 1];
  const u = v - s.v0, g = s.b - s.a;
  if (s.L <= g + 1e-6) return s.a + u;
  const avant = s.h - s.a, apres = s.b - s.h;
  if (u < avant) return s.a + u;
  if (u < s.L - apres) return s.h;
  return s.h + (u - (s.L - apres));
}

function dessinerA(T) {
  let k = 0;
  while (k < SCENES.length - 1 && T >= SCENES[k].debut + SCENES[k].D) k++;
  const sc = SCENES[k];
  const t = tauDe(sc, T - sc.debut);
  ctx.save();
  sc.fond === "bois" ? fondBois() : fondNuit();
  sc.dessin(t);
  entete(sc, t);
  sousTitre(sc, t);
  const f = Math.max(1 - seg(t, 0, 0.45), seg(t, sc.d - 0.45, sc.d));
  if (f > 0) { ctx.fillStyle = `rgba(0,0,0,${f})`; ctx.fillRect(0, 0, W, H); }
  progression(T, TOTAL);
  ctx.restore();
}

// sous-titres à faire lire (texte affiché, et texte à prononcer s'il est donné en 3e position)
function sousTitres() {
  return SCENES.flatMap((sc, k) => (sc.st || []).map(([t0, texte, voix], i) => ({ cle: `${k}-${i}`, texte, voix: voix || texte })));
}
// moment où chaque voix doit commencer dans la vidéo
function calendrier() {
  return SCENES.flatMap((sc, k) => sc.segs.filter((s) => s.iSt >= 0).map((s) => ({ cle: `${k}-${s.iSt}`, debut: +(sc.debut + s.v0 + 0.1).toFixed(3) })));
}

const minsec = (x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;
let depart = null, enLecture = false;
function boucle(now) {
  if (!enLecture) return;
  if (depart === null) depart = now;
  const T = (now - depart) / 1000;
  dessinerA(Math.min(T, TOTAL - 0.01));
  document.getElementById("etat").textContent = `${minsec(T)} / ${minsec(TOTAL)} (aperçu sans son)`;
  if (T < TOTAL) requestAnimationFrame(boucle); else enLecture = false;
}
function lire() { depart = null; enLecture = true; requestAnimationFrame(boucle); }

// fabrication image par image : chaque image est envoyée au serveur, qui la passe à ffmpeg
async function fabriquer(fps = 30) {
  const etat = document.getElementById("etat");
  enLecture = false;
  const n = Math.ceil(TOTAL * fps);
  await fetch("/calendrier", { method: "POST", body: JSON.stringify({ fps, total: TOTAL, voix: calendrier() }) });
  for (let i = 0; i < n; i++) {
    dessinerA(i / fps);
    const blob = await new Promise((r) => cv.toBlob(r, "image/jpeg", 0.93));
    await fetch("/image", { method: "POST", body: blob });
    if (i % 30 === 0) etat.textContent = `Fabrication : image ${i} / ${n} (${Math.round(100 * i / n)} %)`;
  }
  etat.textContent = "Assemblage de l'image et de la voix...";
  const r = await fetch("/fin", { method: "POST" });
  etat.textContent = r.ok ? `Vidéo prête : ${await r.text()}` : "Échec de l'assemblage";
  window.VIDEO_FINIE = r.ok;
}

document.getElementById("lire").onclick = lire;
document.getElementById("enregistrer").onclick = () => fabriquer();

const polices = [new FontFace("J", "url(/interface/static/fonts/plus-jakarta-sans.woff2)", { weight: "200 800" }),
                 new FontFace("M", "url(/interface/static/fonts/jetbrains-mono.woff2)", { weight: "100 800" })];
Promise.all([
  ...polices.map((f) => f.load().then((ff) => document.fonts.add(ff))),
  fetch("voix/durees.json", { cache: "no-store" }).then((r) => (r.ok ? r.json() : {})).catch(() => ({})).then((d) => { DUREES = d; }),
]).then(() => {
  preparerTemps();
  const p = new URLSearchParams(location.search);
  dessinerA(p.has("t") ? Number(p.get("t")) : 0.6);
  document.getElementById("etat").textContent = `Durée : ${minsec(TOTAL)}${Object.keys(DUREES).length ? " (avec voix)" : " (voix pas encore générée)"}`;
  window.PRET = true;
  window.DUREE = TOTAL;
  if (p.has("auto")) fabriquer();
  if (p.has("montage")) {                 // image fixe du montage, LED allumée (pour la présentation)
    document.body.style.padding = "0"; document.querySelector(".barre").style.display = "none";
    cv.style.width = "1280px"; cv.style.borderRadius = "0";
    fondBois();
    dessinerMontage({ led: 1, res: 1, orange: 1, noir: 1, allume: true, pi: { usbc: 1, pwr: true, act: true } });
  }          // utilisé par Chrome sans fenêtre (voir fabriquer_video.sh)
});
window.dessinerA = dessinerA;
window.sousTitres = sousTitres;
window.fabriquer = fabriquer;
