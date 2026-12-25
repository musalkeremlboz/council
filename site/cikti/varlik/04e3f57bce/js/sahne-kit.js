// What the drawn panels share besides their pictures (piksel.js): numbers, words, noise, elements, and how time is cut.
export const TAU = Math.PI * 2;
export const GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];
export const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const RAKAM = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717", ":": "02020", "-": "00700", ",": "00024", S: "74717", B: "65656", " ": "00000" };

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
export const tl = (n) => `${para.format(Math.round(n))} TL`;
export const gunYazi = (d) => (d === 0 ? "bugün" : d === 1 ? "yarın" : d > 0 ? `${d} gün` : `${-d} gün geçti`);
export const kisalt = (yazi, n) => (yazi.length > n ? `${yazi.slice(0, Math.max(1, n - 1)).trimEnd()}…` : yazi);
/** "2026-12-25" as [year, month 0-11, day]; only for words and grids, never to know what today is. */
export const gunParca = (iso) => { const [y, a, g] = iso.split("-").map(Number); return [y, a - 1, g]; };
export const gunAy = (iso) => { const [, a, g] = gunParca(iso); return `${g} ${AYLAR[a]}`; };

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

/** A panel about one work: its name large over the picture; and when there is none, that in the middle of the picture. */
export function eserli(kok, ton, ...ust) {
  const ad = el("div", "eserad ink"), orta = el("div", "ink"), bos = el("div", "eserbos", orta), dis = el("div", "eserli", ad, ...ust, kok);
  for (const e of [dis, kok]) e.style.setProperty("--ton", ton);
  kok.append(bos);
  return { dis, yaz(isim, yoksa) { ad.textContent = isim; ad.hidden = !isim; orta.textContent = yoksa; bos.hidden = Boolean(isim); } };
}

// ---------------------------------------------------------------- time

/** How often a scene is drawn: quick while something happens or the pointer is on it, slow once it is only looked at. */
export const kareAra = (hareketli, ilgiSn, fps = 24) => (hareketli ? 0.012 : 1 / (ilgiSn < 5 ? fps : ilgiSn < 60 ? 11 : 8) - 0.004);
/** Passes `gecen` seconds in steps no longer than the motion can bear. */
export function adimla(gecen, is) { const n = Math.max(1, Math.ceil(gecen / 0.034)); for (let i = 0; i < n; i++) is(gecen / n); }
