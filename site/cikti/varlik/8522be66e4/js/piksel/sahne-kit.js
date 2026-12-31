// What the drawn panels share besides their pictures (piksel.js): numbers, words, noise, elements, and how time is cut.
import { simge } from "./simge.js";

export const TAU = Math.PI * 2;
export const GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];
export const KISA_GUN = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
export const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

export const sinirla = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const yumusak = (x) => { x = sinirla(x); return x * x * (3 - 2 * x); };
export const ara = (a, b, t) => a + (b - a) * t;
/** Closer to a goal by the same share in the same time, however long a picture took. */
export const yakla = (v, hedef, hiz, dt) => hedef + (v - hedef) * Math.exp(-hiz * dt);

const para = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 });
export const say = (n) => para.format(Math.round(n));
export const tl = (n) => `${say(n)} TL`;
export const gunYazi = (d) => (d === 0 ? "bugün" : d === 1 ? "yarın" : d > 0 ? `${d} gün` : `${-d} gün geçti`);
export const kisalt = (yazi, n) => (yazi.length > n ? `${yazi.slice(0, Math.max(1, n - 1)).trimEnd()}…` : yazi);
/** "2026-12-25" as [year, month 0-11, day]; only for words and grids, never to know what today is. */
export const gunParca = (iso) => { const [y, a, g] = iso.split("-").map(Number); return [y, a - 1, g]; };
export const gunAy = (iso) => { const [, a, g] = gunParca(iso); return `${g} ${AYLAR[a]}`; };

/** Monday is 0. */
export const haftaGunu = (iso) => (new Date(Date.UTC(...gunParca(iso))).getUTCDay() + 6) % 7;
/** "1.250,50" as 1250.5, or null. */
export const sayiOku = (yazi) => { const s = yazi.trim(); return /^(\d{1,3}(\.\d{3})+|\d+)([.,]\d{1,3})?$/.test(s) ? Number(s.replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", ".")) : null; };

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

/** A chip that says whether it is the chosen one. */
export function secenek(sinif, yazi, acik, is, ad) {
  const b = dugme(sinif, yazi, ad);
  b.classList.toggle("secili", Boolean(acik));
  b.setAttribute("aria-pressed", String(Boolean(acik)));
  b.addEventListener("click", () => is(b));
  return b;
}
/** What stands in the header beside the panel's name and turns something in it on and off; hand it to the page as `yan`. */
export function yanDugme(yazi, is) {
  const b = dugme("hayalet", yazi);
  b.setAttribute("aria-pressed", "false");
  b.addEventListener("click", () => { const acik = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", String(acik)); is(acik); });
  return el("div", "", b);
}
/** Boxes and a button in one row; Enter in a box sends too, and the boxes are emptied once it was written. */
export function yazmaSatiri(kutular, yazi, gonder) {
  const b = dugme("dar", yazi), git = async () => { if (await gonder(b)) for (const k of kutular) if (k.localName === "input") k.value = ""; };
  b.addEventListener("click", git);
  for (const k of kutular) k.addEventListener("keydown", (e) => { if (e.key === "Enter" && !b.disabled) { e.preventDefault(); git(); } });
  return el("div", "dizi yazmasatiri", ...kutular, b);
}
/** Brings what has just opened into the view of its list. */
export function goster(liste, satir) {
  if (!satir) return;
  const l = liste.getBoundingClientRect(), s = satir.getBoundingClientRect();
  if (s.top < l.top) liste.scrollTop += s.top - l.top; else if (s.bottom > l.bottom) liste.scrollTop += Math.min(s.top - l.top, s.bottom - l.bottom + 4);
}

/** A panel about one work: its own cover in a gilded frame beside the picture, its name large over it; and when there is none,
    that in the middle of the picture. With several works two arrows beside the name turn from one to the next. */
export function eserli(kok, ton, ...ust) {
  const ad = el("div", "eserad ink"), once = dugme("cevir", "‹", "önceki"), sonra = dugme("cevir", "›", "sonraki"), bas = el("div", "eserbas", once, ad, sonra);
  const orta = el("div", "ink"), bos = el("div", "eserbos", orta), resim = el("img"), kapak = el("div", "kapak", resim), dis = el("div", "eserli", bas, ...ust, kok, kapak);
  let sira = [], simdi = "", sec = null, k = null, oran = 0, kimlik = "";
  for (const e of [dis, kok]) e.style.setProperty("--ton", ton);
  kok.append(bos); kapak.hidden = true; resim.decoding = "async"; resim.referrerPolicy = "no-referrer";
  for (const [b, y] of [[once, -1], [sonra, 1]]) b.addEventListener("click", () => sec(sira[(sira.indexOf(simdi) + y + sira.length) % sira.length]));
  const kaldir = () => { oran = 0; kapak.hidden = true; dis.classList.remove("kapakli"); };
  resim.addEventListener("load", () => { oran = sinirla(resim.naturalWidth / (resim.naturalHeight || 1), 0.55, 1.1); k?.yenile(); });
  resim.addEventListener("error", () => { kaldir(); k?.yenile(); });
  /** The name as large as fits in two lines without breaking a word. */
  function sigdir() {
    const bicim = ad.style; bicim.cssText = "overflow-wrap: normal";
    const asil = parseFloat(getComputedStyle(ad).fontSize);
    for (let n = asil; n > 19; n -= 2) { bicim.fontSize = `${n}px`; if (ad.scrollWidth <= ad.clientWidth + 1 && ad.scrollHeight <= ad.clientHeight + 1) return; }
    bicim.overflowWrap = "anywhere";
  }
  return {
    dis,
    /** The picture of the scene, once it is made: it gives way to the cover. */
    bagla(yeni) { k = yeni; },
    yaz(isim, yoksa, adres = "") {
      ad.textContent = isim; bas.hidden = !isim; orta.textContent = yoksa; bos.hidden = Boolean(isim);
      let u = null; try { u = new URL(adres); } catch { /* no cover */ }
      const no = u && (u.protocol === "https:" || u.origin === location.origin) ? u.origin + u.pathname : "";   // the rest of the address changes with every answer, the picture does not
      if (no === kimlik) return;
      kimlik = no; kaldir(); resim.alt = `${isim} kapağı`;
      if (no) resim.src = adres; else resim.removeAttribute("src");
    },
    /** The works one can turn to: their ids, the one shown, and what a turn does. */
    secenek(yeniSira, yeniSimdi, is) { sira = yeniSira; simdi = yeniSimdi; sec = is; once.hidden = sonra.hidden = sira.length < 2; },
    /** `yer` of the scene (piksel.js) with the room of the cover taken off its left side. */
    yer: (asil) => () => {
      const y = asil(), hh = kok.offsetTop + y.boy;
      if (!oran || y.en < 250 || hh < 90) { kapak.hidden = true; dis.classList.remove("kapakli"); sigdir(); return y; }
      const en = Math.round(Math.min((hh - 8) * oran, y.en * 0.37)), boy = Math.round(en / oran), bosluk = en + 22;
      kapak.hidden = false; dis.classList.add("kapakli"); dis.style.setProperty("--kapak", `${bosluk}px`);
      kapak.style.cssText = `width: ${en}px; height: ${boy}px; top: ${Math.round((hh - boy) / 2)}px`;
      sigdir();
      return { ...asil(), x: bosluk, en: y.en - bosluk };
    },
  };
}

// ---------------------------------------------------------------- shelves

/** Views of one panel, in its header: `ver(which, how many each has)`; `is(which)` when another is touched. */
export function sekmeler(adlar, is) {
  const tuslar = adlar.map(([no, yazi]) => { const b = dugme("sekme", ""); b.dataset.no = no; b.addEventListener("click", () => is(no)); return [no, yazi, b]; }), kok = el("div", "sekmeler", ...tuslar.map((t) => t[2]));
  return { kok, tus: (no) => tuslar.find((t) => t[0] === no)[2], ver(simdi, sayi = {}) { for (const [no, yazi, b] of tuslar) { b.replaceChildren(yazi, ...(sayi[no] ? [el("i", "", String(sayi[no]))] : [])); b.setAttribute("aria-pressed", String(no === simdi)); } } };
}
/** Five stars to touch; `is(n, b)`. */
export function puan(deger, is, ad = "") {
  return el("div", "puan", ...[1, 2, 3, 4, 5].map((n) => { const b = dugme(n <= deger ? "yildiz on" : "yildiz", simge("yildiz"), `${ad} ${n} yıldız`.trim()); b.addEventListener("click", () => is(n === deger ? 0 : n, b)); return b; }));
}
/** What has just been finished asks for its stars, once. */
export function puanSor(kok, d, bas) {
  kok.hidden = !d.rate;
  if (!d.rate) return kok.replaceChildren();
  const git = (n, b) => bas(b, "rate", { item: d.rate.id, stars: n }), yok = dugme("yildiz", simge("carpi"), "Puan verme");
  yok.addEventListener("click", () => git(0, yok));
  kok.replaceChildren(el("span", "tek", `${d.rate.name} nasıldı?`), puan(0, git, d.rate.name), yok);
}
/** A small framed cover: its picture, or its name on a plain one. */
export function kapakResmi(ad, adres, sinif = "") {
  const k = el("span", `kapakr ${sinif}`, el("span", "kapakad", ad));
  let u = null; try { u = new URL(adres); } catch { /* it has none */ }
  if (u && (u.protocol === "https:" || u.origin === location.origin)) {
    const i = el("img"); i.alt = ""; i.decoding = "async"; i.referrerPolicy = "no-referrer"; i.addEventListener("error", () => i.remove()); i.src = adres; k.append(i);
  }
  return k;
}
/** Rows are drawn again only when what they show has changed: a picture's address changes with every answer. */
export function degistiyse(kok, veri, ciz) {
  const no = JSON.stringify(veri, (k, v) => (k === "cover" && typeof v === "string" ? v.split("?")[0] : v));
  if (kok.dataset.no === no) return;
  const kay = kok.scrollTop; kok.dataset.no = no; kok.replaceChildren(...ciz()); kok.scrollTop = kay;
}
/** A part of a panel with its own buttons and no picture: a list, a form. */
export function bolme(sinif, ton, ...ic) { const e = el("div", `sahne bolme ${sinif}`, ...ic); e.style.setProperty("--ton", ton); return e; }
/** A row of a list: a cover, a name with what is under it, and what can be done. */
export const satir = (kapak, ad, alt, ...yan) => el("li", "rsat", kapak, el("div", "ryazi", el("span", "rad", ad), ...(Array.isArray(alt) ? alt : [alt && el("span", "soz", alt)])), ...yan);
export const bosSatir = (yazi) => el("li", "soz rbos", yazi);

// ---------------------------------------------------------------- time

/** How often a scene is drawn: quick while something happens or the pointer is on it, slow once it is only looked at. */
export const kareAra = (hareketli, ilgiSn, fps = 24) => (hareketli ? 0.012 : 1 / (ilgiSn < 5 ? fps : ilgiSn < 60 ? 11 : 8) - 0.004);
/** Passes `gecen` seconds in steps no longer than the motion can bear. */
export function adimla(gecen, is) { const n = Math.max(1, Math.ceil(gecen / 0.034)); for (let i = 0; i < n; i++) is(gecen / n); }
