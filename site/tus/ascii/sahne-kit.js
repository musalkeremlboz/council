// What the drawn panels share: characters as ink on one canvas behind a panel's buttons, a grid that runs of equal ink are
// written into, particles that fly in depth, shock waves, the weight of a press, and a loop that rests when nothing is seen.
export const TAU = Math.PI * 2;
export const RAMPA = " .:-=+*#%@";
export const GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];
export const KISA_GUN = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
export const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const RAKAM = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717", ":": "02020", "-": "00700", ",": "00024", S: "74717", B: "65656", " ": "00000" };
const AILE = '"DM Mono", ui-monospace, Menlo, monospace';

export const sinirla = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const yumusak = (x) => { x = sinirla(x); return x * x * (3 - 2 * x); };
export const ara = (a, b, t) => a + (b - a) * t;
/** Closer to a goal by the same share in the same time, however long a picture took. */
export const yakla = (v, hedef, hiz, dt) => hedef + (v - hedef) * Math.exp(-hiz * dt);

/** A number in blocks, five lines high. */
export function bloklar(n) {
  return [0, 1, 2, 3, 4].map((r) => [...String(n)].map((c) => [4, 2, 1].map((b) => (RAKAM[c][r] & b ? "##" : "  ")).join("")).join(" ")).join("\n");
}

const para = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 });
export const say = (n) => para.format(Math.round(n));
export const tl = (n) => `${say(n)} TL`;
export const gunYazi = (d) => (d === 0 ? "bugün" : d === 1 ? "yarın" : d > 0 ? `${d} gün` : `${-d} gün geçti`);
export const kisalt = (yazi, n) => (yazi.length > n ? `${yazi.slice(0, Math.max(1, n - 1)).trimEnd()}…` : yazi);
/** "2026-12-25" as [year, month 0-11, day]; only for words and grids, never to know what today is. */
export const gunParca = (iso) => { const [y, a, g] = iso.split("-").map(Number); return [y, a - 1, g]; };
export const gunAy = (iso) => { const [, a, g] = gunParca(iso); return `${g} ${AYLAR[a]}`; };
export const haftaGunu = (iso) => (new Date(Date.UTC(...gunParca(iso))).getUTCDay() + 6) % 7;
/** Seconds or minutes as 7:40. */
export const saatDk = (dk) => `${Math.floor(dk / 60)}:${String(Math.floor(dk) % 60).padStart(2, "0")}`;
/** "1.250,50" as 1250.5, or null. */
export const sayiOku = (yazi) => { const s = yazi.trim(); return /^(\d{1,3}(\.\d{3})+|\d+)([.,]\d{1,3})?$/.test(s) ? Number(s.replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", ".")) : null; };
/** A share as a bar of characters. */
export const cubukYazi = (pay, n = 10, c = "#") => { const dolu = Math.round(sinirla(pay) * n); return c.repeat(dolu) + "·".repeat(n - dolu); };

// ---------------------------------------------------------------- noise

export function karma(x, y, z = 0) {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 1274126177);
  n = Math.imul(n ^ (n >>> 13), 1103515245);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

export function gurultu(x, y, z = 0) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), u = yumusak(x - i), v = yumusak(y - j), w = yumusak(z - k);
  const kat = (c) => ara(ara(karma(i, j, c), karma(i + 1, j, c), u), ara(karma(i, j + 1, c), karma(i + 1, j + 1, c), u), v);
  return ara(kat(k), kat(k + 1), w);
}

export const dokular = (x, y, z = 0) => gurultu(x, y, z) * 0.56 + gurultu(x * 2.1 + 7, y * 2.1, z * 2.1) * 0.29 + gurultu(x * 4.3, y * 4.3 + 3, z * 4.3) * 0.15;

export function tohum(yazi) {
  let n = 7;
  for (const c of yazi) n = (Math.imul(n, 31) + c.codePointAt(0)) | 0;
  return (n >>> 0) % 9973 / 13;
}

// ---------------------------------------------------------------- elements

export const el = (etiket, sinif, ...ic) => {
  const e = document.createElement(etiket);
  if (sinif) e.className = sinif;
  e.append(...ic.filter((x) => x !== null && x !== undefined && x !== false));
  return e;
};
export const dugme = (sinif, yazi, ad) => {
  const b = el("button", sinif, yazi);
  b.type = "button";
  if (ad) b.setAttribute("aria-label", ad);
  return b;
};
/** A button that stays off, also after the page has let the others go again. */
export const kapat = (b, kapali) => { b.dataset.kapali = kapali ? "1" : ""; b.disabled = Boolean(kapali); };
export function kutu(ipucu, tur = "text") {
  const i = el("input");
  i.placeholder = ipucu;
  i.setAttribute("aria-label", ipucu);
  i.inputMode = tur;
  i.autocomplete = "off";
  return i;
}

/** The picture of a work in `kap`: `.kapakli` on `kok` while there is one. The rest of its address changes with every answer, the picture does not. */
function kapakli(kok, kap) {
  const resim = kap.querySelector("img");
  let kimlik = "";
  resim.alt = ""; resim.decoding = "async"; resim.referrerPolicy = "no-referrer";
  const goster = (v) => { kap.hidden = !v; kok.classList.toggle("kapakli", v); };
  goster(false);
  resim.addEventListener("load", () => { kap.style.setProperty("--oran", sinirla(resim.naturalWidth / (resim.naturalHeight || 1), 0.55, 1.1).toFixed(3)); goster(true); });
  resim.addEventListener("error", () => goster(false));
  return (isim, adres) => {
    let u = null; try { u = new URL(adres); } catch { /* no cover */ }
    const no = u && (u.protocol === "https:" || u.origin === location.origin) ? u.origin + u.pathname : "";
    if (no === kimlik) return;
    kimlik = no; goster(false); resim.alt = `${isim} kapağı`;
    if (no) resim.src = adres; else resim.removeAttribute("src");
  };
}

/** A panel about one work: its name large over the picture; and when there is none, that in the middle of the picture. */
export function eserli(kok, ton, ...ust) {
  const ad = el("div", "eserad ink"), orta = el("div", "ink"), bos = el("div", "eserbos", orta), kap = el("div", "eserkapak", el("img")), dis = el("div", "eserli", ad, ...ust, el("div", "eserorta", kap, kok)), kapak = kapakli(dis, kap);
  for (const e of [dis, kok]) e.style.setProperty("--ton", ton);
  orta.dataset.delik = 8;
  kok.append(bos);
  return { dis, yaz(isim, yoksa, adres = "") { kapak(isim, adres); ad.textContent = isim; ad.hidden = !isim; orta.textContent = yoksa; bos.hidden = Boolean(isim); } };
}
/** Where the picture ends: at the first of the rows under it that is shown. */
export const zemin = (kok, ...sira) => (sira.find((e) => e.offsetHeight)?.offsetTop ?? kok.clientHeight);

/** A chip that is on or off. */
export function secenek(yazi, acik, is, ad) {
  const b = dugme("cip", yazi, ad);
  b.classList.toggle("secili", Boolean(acik));
  b.setAttribute("aria-pressed", String(Boolean(acik)));
  b.addEventListener("click", () => is(b));
  return b;
}
/** What stands in the header beside the panel's name and turns something in it on and off. */
export function yanDugme(yazi, is) {
  const b = secenek(yazi, false, () => { const acik = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", String(acik)); b.classList.toggle("secili", acik); is(acik); });
  b.className = "yanlik";
  return b;
}
/** Brings what has just been opened into the view of its list. */
export function goster(liste, satir) {
  if (!satir) return;
  const l = liste.getBoundingClientRect(), s = satir.getBoundingClientRect();
  if (s.top < l.top) liste.scrollTop += s.top - l.top; else if (s.bottom > l.bottom) liste.scrollTop += Math.min(s.top - l.top, s.bottom - l.bottom + 4);
}

/** A panel's own small drawing, in the room `yer` keeps for it. `ciz(k, x, y, an)` draws it from its top left corner, `an` seconds
    after it was last set going (by a touch on it, or by `oyna`); `boyut` is its [columns, rows]. It rests after `sure` seconds. */
export function sahnecik(kok, yer, boyut, ciz, { sure = 1.6, fps = 20 } = {}) {
  let an = 9;
  const kose = () => { const r = yer.getBoundingClientRect(), o = kok.getBoundingClientRect(); return { x: r.x - o.x, y: r.y - o.y, en: r.width, boy: r.height }; };
  const k = tuval(kok, {
    hucre: 8.6, fps,
    hareketli: () => an < sure,
    adim(dt) { an += dt; },
    dur() { an = sure; },
    tikla(x, y) { const r = kose(); if (x >= r.x && x <= r.x + r.en && y >= r.y && y <= r.y + r.boy) k.oyna(); },
    ciz() {
      const r = kose();
      if (r.en) ciz(k, r.x + Math.max(0, (r.en - boyut[0] * k.hw) / 2), r.y + Math.max(0, (r.boy - boyut[1] * k.hh) / 2), an);
    },
  });
  k.oyna = () => { an = 0; k.calis(); };
  return k;
}

// ---------------------------------------------------------------- the canvas

const satirlar = new Map();
/** Puts a grid of characters on a canvas (font and scale set). Every ink of a row goes out as one string, blanks between:
    a picture costs as many strokes as it has inks, not as many as it has characters. */
export function izgaraBas(cx, C, R, W, H, hw, hh) {
  cx.textBaseline = "middle";
  cx.textAlign = "left";
  for (let j = 0; j < H; j++) {
    const y = (j + 0.5) * hh, bas = j * W;
    satirlar.clear();
    for (let i = 0; i < W; i++) {
      const c = C[bas + i];
      if (c === "" || c === " ") continue;
      const r = R[bas + i], s = satirlar.get(r);
      if (c > "\u00ff") { cx.fillStyle = r; cx.fillText(c, i * hw, y); }   // from another font, maybe of another width
      else if (s) { s.yazi += i - s.son > 1 ? " ".repeat(i - s.son - 1) + c : c; s.son = i; }
      else satirlar.set(r, { ilk: i, son: i, yazi: c });
    }
    for (const [r, s] of satirlar) { cx.fillStyle = r; cx.fillText(s.yazi, s.ilk * hw, y); }
  }
}

/** How often a scene is drawn: quick while something happens or the pointer is on it, slow once it is only looked at. */
export const kareAra = (hareketli, ilgiSn, fps = 24) => (hareketli ? 0.012 : 1 / (ilgiSn < 5 ? fps : ilgiSn < 60 ? 11 : 8) - 0.004);
/** Passes `gecen` seconds in steps no longer than the motion can bear. */
export function adimla(gecen, is) { const n = Math.max(1, Math.ceil(gecen / 0.034)); for (let i = 0; i < n; i++) is(gecen / n); }

/** One canvas over `kok`. `s`: hucre (character size), adim(dt), ciz(), olc(), hareketli(), tikla(x, y), fps at rest. */
export function tuval(kok, s) {
  const t = el("canvas"), cx = t.getContext("2d");
  t.setAttribute("aria-hidden", "true");
  kok.prepend(t);
  const koyu = matchMedia("(prefers-color-scheme: dark)"), durgunluk = matchMedia("(prefers-reduced-motion: reduce)");
  const renkler = new Map(), parcalar = [], dalgalar = [];
  let son = 0, istek = 0, ilgi = performance.now(), gorunur = true, cizildi = false, C = [], R = [], M = null;
  const k = { cx, kok, en: 0, boy: 0, W: 0, H: 0, saat: 0, px: 10, hw: 6, hh: 11, titre: 0, sarj: null, parcalar,
    imlec: { x: 0, y: 0, var: false }, durgun: () => durgunluk.matches, acik: () => !koyu.matches };

  /** Ink: hue, strength 0..1 from faint to strong on either page, fullness of colour, see-through. */
  k.renk = (h, v, doy = 62, saydam = 1) => {
    const q = Math.round(sinirla(v) * 15), a = Math.round(sinirla(saydam) * 10), no = (((h % 360) + 360) % 360 | 0) * 100000 + Math.round(doy) * 1000 + q * 20 + a + (koyu.matches ? 0 : 5e8);
    let c = renkler.get(no);
    if (!c) {
      c = koyu.matches ? `hsla(${h},${doy}%,${22 + q * 4.3}%,${a / 10})` : `hsla(${h},${doy}%,${78 - q * 3.7}%,${a / 10})`;
      if (renkler.size > 4000) renkler.clear();
      renkler.set(no, c);
    }
    return c;
  };
  const font = (boy) => `500 ${boy}px ${AILE}`;

  // ---------- the grid ----------
  k.nokta = (i, j, c, r) => {
    if (i < 0 || j < 0 || i >= k.W || j >= k.H) return;
    const n = j * k.W + i;
    if (M && M[n]) return;
    C[n] = c; R[n] = r;
  };
  k.koy = (c, x, y, r) => k.nokta(Math.floor(x / k.hw), Math.floor(y / k.hh), c, r);
  k.dolu = (i, j) => i >= 0 && j >= 0 && i < k.W && j < k.H && C[j * k.W + i] !== "";
  /** Clears a box (in points) for what is written there next. */
  k.sil = (x, y, en, boy) => { for (let j = Math.floor(y / k.hh); j <= Math.floor((y + boy) / k.hh); j++) for (let i = Math.floor(x / k.hw); i <= Math.floor((x + en) / k.hw); i++) if (i >= 0 && j >= 0 && i < k.W && j < k.H) C[j * k.W + i] = ""; };
  /** Words into the grid, one character a cell. */
  k.satir = (yazi, x, y, r, orta = false) => {
    const j = Math.floor(y / k.hh);
    let i = Math.floor(x / k.hw) - (orta ? Math.floor(yazi.length / 2) : 0);
    for (const c of yazi) k.nokta(i++, j, c, r);
  };
  /** A drawing of several lines; spaces are see-through. */
  k.resim = (satirlar, x, y, r) => {
    const i0 = Math.floor(x / k.hw), j0 = Math.floor(y / k.hh);
    satirlar.forEach((satir, j) => { let i = i0; for (const c of satir) { if (c !== " ") k.nokta(i, j0 + j, c, typeof r === "function" ? r(c, i - i0, j) : r); i++; } });
  };
  /** Block digits in the grid; returns their width in cells. */
  k.rakam = (yazi, x, y, r, { orta = false, c = "#", bos = false } = {}) => {
    const m = [...String(yazi)], en = m.length * 7 - 1, i0 = Math.floor(x / k.hw) - (orta ? Math.floor(en / 2) : 0), j0 = Math.floor(y / k.hh);
    if (bos) for (let j = -1; j <= 5; j++) for (let i = -2; i <= en + 1; i++) k.nokta(i0 + i, j0 + j, "", "");
    m.forEach((ch, n) => { for (let j = 0; j < 5; j++) for (let b = 0; b < 3; b++) if ((RAKAM[ch] || "00000")[j] & (4 >> b)) { k.nokta(i0 + n * 7 + b * 2, j0 + j, c, r); k.nokta(i0 + n * 7 + b * 2 + 1, j0 + j, c, r); } });
    return en;
  };
  /** A straight stroke of characters that lean the way it goes. */
  k.cizgi = (x0, y0, x1, y1, r, c = "") => {
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0) / k.hw, Math.abs(y1 - y0) / k.hh))), e = Math.atan2(y1 - y0, x1 - x0) / Math.PI * 8;
    const yon = c || ["-", "\\", "|", "/", "-"][Math.round((((e % 8) + 8) % 8) / 2)];
    for (let i = 0; i <= n; i++) k.koy(yon, ara(x0, x1, i / n), ara(y0, y1, i / n), r);
  };
  /** Free words over the picture, not bound to the grid. */
  k.yaz = (yazi, x, y, boy, r, hiza = "left") => { ust.push([yazi, x, y, boy, r, hiza]); };
  let ust = [];

  // ---------- particles and waves ----------
  // `sakin` ones belong to the scene at rest (sparks, exhaust) and do not ask for more pictures.
  k.parca = (p) => { if (parcalar.length < 460) parcalar.push({ x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, t: 0, omur: 1, boy: 10, don: 0, dv: 0, sur: 1, ag: 0, g: "#", h: 268, v: 0.9, ...p }); };
  k.patlat = (x, y, { kac = 70, guc = 1, h = 268, r = 0, harf = "#@%*+=/\\|", sap = 40, ag = 0, yukari = 0, boy = 9 } = {}) => {
    if (k.durgun()) return;
    for (let i = 0; i < kac; i++) {
      const a = Math.random() * TAU, u = Math.random() * 2 - 1, q = Math.sqrt(1 - u * u), hiz = (110 + Math.random() * 320) * guc;
      const [X, Y, Z] = [Math.cos(a) * q, u, Math.sin(a) * q];
      k.parca({ x: x + X * r, y: y + Y * r, z: Z * r, vx: X * hiz, vy: Y * hiz - yukari, vz: Z * hiz * 1.1, omur: 0.6 + Math.random() * 0.9, boy: boy + Math.random() * boy,
        don: a, dv: (Math.random() - 0.5) * 14, sur: 0.12, ag, g: harf[Math.floor(Math.random() * harf.length)], h: h + (Math.random() < 0.3 ? -sap : 0), v: 0.7 + Math.random() * 0.3 });
    }
  };
  /** Characters drawn in from around, while a press is waiting for its answer. */
  k.topla = (x, y, dt, { h = 268, r = 60, oran = 100, harf = "*+:.=-" } = {}) => {
    if (k.durgun()) return;
    for (let n = dt * oran; n > Math.random(); n--) {
      const a = Math.random() * TAU, q = r * (0.8 + Math.random() * 0.8), omur = 0.3 + Math.random() * 0.2;
      k.parca({ x: x + Math.cos(a) * q, y: y + Math.sin(a) * q * 0.8, vx: -Math.cos(a) * q / omur, vy: -Math.sin(a) * q * 0.8 / omur, omur, boy: 9, g: harf[Math.floor(Math.random() * harf.length)], h, ice: true });
    }
  };
  k.dalga = (x, y, { h = 268, guc = 1, basik = 0.45, omur = 1 } = {}) => { if (!k.durgun()) dalgalar.push({ x, y, h, guc, basik, omur, t: 0 }); };
  k.sars = (n) => { k.titre = Math.max(k.titre, n); };

  function ilerlet(dt) {
    k.saat += dt;
    k.titre *= Math.exp(-7 * dt);
    if (k.sarj) k.sarj.t += dt;
    s.adim?.(dt);
    for (let i = parcalar.length - 1; i >= 0; i--) {
      const p = parcalar[i], d = p.sur === 1 ? 1 : Math.pow(p.sur, dt);
      if ((p.t += dt) >= p.omur) { parcalar.splice(i, 1); continue; }
      p.vx *= d; p.vy = p.vy * d + p.ag * dt; p.vz *= d;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.don += p.dv * dt;
    }
    for (let i = dalgalar.length - 1; i >= 0; i--) if ((dalgalar[i].t += dt) > dalgalar[i].omur) dalgalar.splice(i, 1);
  }

  function parcaCiz(p) {
    const F = 240, b = Math.min(72, p.boy * F / Math.max(30, F - p.z)), q = p.t / p.omur;
    cx.save();
    cx.translate(p.x, p.y);
    cx.rotate(p.don);
    cx.font = font(b.toFixed(1));
    cx.fillStyle = k.renk(p.h, p.v, p.doy ?? 66, p.ice ? Math.min(1, q * 3) : 1 - q * q);
    cx.fillText(p.g, 0, 0);
    cx.restore();
  }

  function ciz() {
    cizildi = true;
    const o = devicePixelRatio || 1;
    C.fill(""); ust = [];
    for (const d of dalgalar) {
      const q = d.t / d.omur, r = 14 + yumusak(Math.sqrt(q)) * 190 * d.guc, kac = Math.round(50 + r);
      for (let i = 0; i < kac; i++) { const a = i / kac * TAU; k.koy(q < 0.25 ? "#" : q < 0.5 ? "=" : q < 0.75 ? "-" : ".", d.x + Math.cos(a) * r, d.y + Math.sin(a) * r * d.basik, k.renk(d.h, 1 - q, 70, 1 - q)); }
    }
    s.ciz();
    cx.setTransform(o, 0, 0, o, 0, 0);
    cx.clearRect(0, 0, k.en, k.boy);
    if (k.titre > 0.3 && !k.durgun()) cx.translate((Math.random() - 0.5) * k.titre, (Math.random() - 0.5) * k.titre);
    cx.font = font(k.px);
    izgaraBas(cx, C, R, k.W, k.H, k.hw, k.hh);
    for (const [yazi, x, y, boy, r, hiza] of ust) { cx.font = font(boy); cx.textAlign = hiza; cx.fillStyle = r; cx.fillText(yazi, x, y); }
    cx.textAlign = "center";
    for (const p of parcalar) parcaCiz(p);
  }

  k.olc = () => {
    const q = kok.getBoundingClientRect(), o = devicePixelRatio || 1;
    if (!q.width || !q.height) return;
    if (k.en !== q.width || k.boy !== q.height || t.width !== Math.round(q.width * o)) {
      k.en = q.width; k.boy = q.height;
      t.width = Math.round(k.en * o); t.height = Math.round(k.boy * o);
      cizildi = false;   // a canvas given a new size is empty
      t.style.width = `${k.en}px`; t.style.height = `${k.boy}px`;
    }
    k.px = typeof s.hucre === "function" ? s.hucre(k.en, k.boy) : s.hucre || 10;
    cx.font = font(k.px);
    k.hw = cx.measureText("0000000000").width / 10 || k.px * 0.6;
    k.hh = k.px * (s.aralik || 1.08);
    k.W = Math.ceil(k.en / k.hw); k.H = Math.ceil(k.boy / k.hh);
    if (C.length !== k.W * k.H) { C = new Array(k.W * k.H).fill(""); R = new Array(k.W * k.H).fill(""); }
    M = null;
    for (const e of kok.querySelectorAll("[data-delik]")) {   // the picture leaves the words and buttons free
      const r = e.getBoundingClientRect(), pay = Number(e.dataset.delik) || 0;
      if (!r.width) continue;
      M ||= new Uint8Array(k.W * k.H);
      for (let j = Math.max(0, Math.floor((r.top - q.top - pay) / k.hh)); j <= Math.min(k.H - 1, Math.floor((r.bottom - q.top + pay) / k.hh)); j++)
        for (let i = Math.max(0, Math.floor((r.left - q.left - pay) / k.hw)); i <= Math.min(k.W - 1, Math.floor((r.right - q.left + pay) / k.hw)); i++) M[j * k.W + i] = 1;
    }
    s.olc?.();
  };

  function kare(z) {
    istek = 0;
    if (!kok.isConnected || !k.en || ((document.hidden || !gorunur) && cizildi)) { son = 0; return; }
    const gecen = son ? (z - son) / 1000 : 0.05;
    if (k.durgun() || document.hidden || !gorunur) {   // no motion wanted, or nobody looks: one picture, with everything where it was going
      for (let i = 0; i < 60; i++) s.adim?.(0.05);
      s.dur?.();
      parcalar.length = dalgalar.length = 0; k.titre = 0;
      ciz();
      return;
    }
    if (k.imlec.var) ilgi = z;
    if (gecen >= kareAra(parcalar.some((p) => !p.sakin) || dalgalar.length || k.sarj || s.hareketli?.(), (z - ilgi) / 1000, s.fps)) { son = z; adimla(Math.min(0.12, gecen), ilerlet); ciz(); }
    istek = requestAnimationFrame(kare);
  }
  k.calis = () => { if (!istek) istek = requestAnimationFrame(kare); };
  k.yenile = () => { k.olc(); k.calis(); };

  /** A press with weight: something gathers until the answer is here (never shorter than the eye needs), then it lands
      or gives way. `istek` returns true when it was written. The new state waits until it has landed. */
  k.vur = async (istek_, { yer = null, oldu = null, h = 268, bekle = 430 } = {}) => {
    if (k.sarj) return false;
    ilgi = performance.now();
    k.sarj = { t: 0, h, ...(yer || {}) };
    k.calis();
    const bas = performance.now(), iyi = await istek_();
    const kalan = k.durgun() || document.hidden ? 0 : bekle - (performance.now() - bas);
    if (kalan > 0) await new Promise((r) => setTimeout(r, kalan));
    k.sarj = null;
    if (iyi) oldu?.(); else k.sars(8);
    bosalt();
    k.calis();
    return iyi;
  };
  let bekleyen = null, uygula = null;
  const bosalt = () => { if (bekleyen) { const d = bekleyen; bekleyen = null; uygula(d); cizildi = false; ilgi = performance.now(); k.yenile(); } };
  /** The scene's ver(): states that arrive during a press are kept until it has landed. */
  k.durum = (is) => { uygula = is; return (d) => { bekleyen = d; if (!k.sarj) bosalt(); }; };

  const konum = (e) => { const r = kok.getBoundingClientRect(); k.imlec.x = e.clientX - r.x; k.imlec.y = e.clientY - r.y; };
  kok.addEventListener("pointermove", (e) => { konum(e); k.imlec.var = e.pointerType !== "touch"; });
  kok.addEventListener("pointerleave", () => { k.imlec.var = false; });
  if (s.tikla) kok.addEventListener("click", (e) => { if (!e.target.closest("button, input, select, a")) { konum(e); s.tikla(k.imlec.x, k.imlec.y); k.calis(); } });
  new ResizeObserver(k.yenile).observe(kok);
  new IntersectionObserver((g) => { gorunur = g.at(-1).isIntersecting; k.calis(); }).observe(kok);
  document.addEventListener("visibilitychange", k.calis);
  koyu.addEventListener("change", k.calis);
  document.fonts?.ready.then(k.yenile);
  return k;
}
