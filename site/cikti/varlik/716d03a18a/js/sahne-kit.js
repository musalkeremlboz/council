// What the panels share. They speak Notion's visual language: its type sizes, tags, checkboxes and charts under a flat
// cover, on which one number stands large beside a drawing (notion/ek.js, or the files of a look in ../resim).
import { TEMALAR, tema } from "./tema.js";

/** What the chosen look draws in its own way (its ek.js, see kabuk.js): cizim, simge, on, bardak, gece, kalem, soz. */
export const EK = {};
export const TAU = Math.PI * 2;
export const GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];
export const KISA_GUN = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
export const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

export const sinirla = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));

const para = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 });
export const say = (n) => para.format(Math.round(n));
export const tl = (n) => `${say(n)} TL`;
export const gunYazi = (d) => (d === 0 ? "Bugün" : d === 1 ? "Yarın" : d > 0 ? `${d} gün` : `${-d} gün geçti`);
/** "2026-12-25" as [year, month 0-11, day]; only for words and grids, never to know what today is. */
export const gunParca = (iso) => { const [y, a, g] = iso.split("-").map(Number); return [y, a - 1, g]; };
export const gunAy = (iso) => { const [, a, g] = gunParca(iso); return `${g} ${AYLAR[a]}`; };
/** Monday is 0. */
export const haftaGunu = (iso) => (new Date(Date.UTC(...gunParca(iso))).getUTCDay() + 6) % 7;
const iki = (n) => String(n).padStart(2, "0");
/** Minutes as 7:40. */
export const saatDk = (dk) => `${Math.floor(dk / 60)}:${iki(Math.floor(dk) % 60)}`;

/** One of Notion's colours for a word, always the same one; grey (0) is left for what is not a word of its own. */
export function renkNo(yazi) {
  let n = 7;
  for (const c of yazi || "") n = (Math.imul(n, 31) + c.codePointAt(0)) >>> 0;
  return 1 + n % 8;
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
const SVG = "http://www.w3.org/2000/svg";
export function svg(ad, ozellik = {}, ...ic) {
  const e = document.createElementNS(SVG, ad);
  for (const [k, v] of Object.entries(ozellik)) e.setAttribute(k, v);
  e.append(...ic);
  return e;
}

// Icons on a grid of 20: filled ones for names, drawn ones (with a line) for fields and buttons.
const DOLU = {
  hedef: "M10 1.5a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17Zm0 2.400a6.100 6.100 0 1 1 0 12.200 6.100 6.100 0 0 1 0-12.200Zm0 2.500a3.600 3.600 0 1 0 0 7.200 3.600 3.600 0 0 0 0-7.200Z",
  damla: "M10 1.400c.4 0 .7.2.9.5 2.900 3.800 5.100 6.600 5.100 10a6 6 0 0 1-12 0c0-3.400 2.200-6.200 5.100-10 .2-.3.5-.5.9-.5Z",
  ay: "M8.300 2.100c.6-.1 1 .6.600 1.100a6.300 6.300 0 0 0 8 9.200c.6-.3 1.200.3.900.9A8.300 8.300 0 1 1 8.300 2.100Z",
  pasta: "M9 2.600v7.300c0 .6.5 1.100 1.100 1.100h7.300A8 8 0 1 1 9 2.600ZM11.500 1.500a7.500 7.500 0 0 1 7 7h-7v-7Z",
  saat: "M10 1.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17Zm1 4a1 1 0 1 0-2 0V10c0 .3.1.5.3.700l2.800 2.800a1 1 0 0 0 1.400-1.400L11 9.600V5.500Z",
  oynat: "M10 1.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17ZM8.200 6.600c0-.6.7-1 1.200-.7l4.900 3.300c.5.300.5 1.100 0 1.400l-4.900 3.300c-.5.4-1.200 0-1.200-.700V6.600Z",
  takvim: "M6.200 1.500c.5 0 .9.4.9.9v.9h5.800v-.9a.9.9 0 1 1 1.800 0v.9h.8c1.400 0 2.500 1.100 2.500 2.500v9.700c0 1.400-1.100 2.500-2.500 2.500h-11A2.500 2.500 0 0 1 2 15.500V5.800c0-1.400 1.100-2.500 2.500-2.500h.8v-.9c0-.5.4-.9.9-.9ZM3.800 8v7.500c0 .4.3.7.7.7h11c.4 0 .7-.3.7-.7V8H3.800Z",
  bayrak: "M4 1.800c.5 0 .9.4.9.900v.500c3-1.300 5.300.9 8.200.4.8-.1 1.600-.4 2.300-.700.600-.300 1.300.1 1.300.800v7.900c0 .4-.2.700-.5.800-3.900 2-6.700-.8-10-.1-.5.1-.9.2-1.300.4v4.900a.9.9 0 1 1-1.800 0V2.700c0-.5.4-.9.9-.900Z",
  pastaDogum: "M10 1.200c.9 1 1.500 1.800 1.500 2.600a1.500 1.500 0 0 1-3 0c0-.8.600-1.600 1.500-2.600ZM9.100 6.200h1.800v1.900h3.300c1.500 0 2.700 1.200 2.700 2.700v1.100c-.7.2-1.100.7-1.700.7-1 0-1.200-1-2.600-1s-1.600 1-2.600 1-1.200-1-2.600-1-1.600 1-2.600 1c-.6 0-1-.5-1.700-.700v-1.100c0-1.500 1.200-2.700 2.700-2.700h3.300V6.200ZM3.100 13.800c.500.2 1 .400 1.700.400 1.500 0 1.700-1 2.600-1s1.200 1 2.600 1 1.700-1 2.600-1 1.100 1 2.600 1c.7 0 1.200-.2 1.700-.4V16c0 1-.8 1.800-1.800 1.800H4.900c-1 0-1.800-.8-1.800-1.800v-2.200Z",
  kart: "M4 3.500h12A2.500 2.500 0 0 1 18.500 6v.9h-17V6A2.500 2.500 0 0 1 4 3.500ZM1.500 9.100h17V14a2.500 2.500 0 0 1-2.500 2.500H4A2.500 2.500 0 0 1 1.500 14V9.100ZM4.700 12a.8.8 0 0 0 0 1.700h3.600a.8.8 0 0 0 0-1.700H4.700Z",
  sepet: "M1.800 2.500c0-.5.4-.9.9-.900h1.100c.8 0 1.500.6 1.700 1.400l.2 1.200h11c.9 0 1.600.9 1.300 1.800l-1.500 5a2 2 0 0 1-1.900 1.400H7.500l.2 1.100h7.500a.9.9 0 1 1 0 1.800H7.300c-.7 0-1.300-.5-1.500-1.200L3.800 3.400H2.700a.9.9 0 0 1-.9-.9ZM7.800 16.200a1.300 1.300 0 1 1 0 2.600 1.300 1.300 0 0 1 0-2.600ZM14.500 16.200a1.300 1.300 0 1 1 0 2.600 1.300 1.300 0 0 1 0-2.600Z",
  halter: "M5.500 4.200c.8 0 1.500.7 1.500 1.500v3.400h6V5.700a1.500 1.500 0 0 1 3 0v.8c1 0 1.700.8 1.700 1.700v.900h.4a.9.9 0 1 1 0 1.800h-.4v.9c0 1-.800 1.700-1.700 1.700v.8a1.500 1.500 0 0 1-3 0v-3.400H7v3.400a1.500 1.500 0 0 1-3 0v-.8c-1 0-1.700-.8-1.700-1.700v-.9h-.400a.9.9 0 1 1 0-1.800h.4v-.9c0-1 .8-1.700 1.700-1.700v-.8c0-.8.7-1.500 1.500-1.500Z",
  harita: "M7.300 2.700 2.600 4.300c-.4.1-.6.500-.6.900v11c0 .6.600 1 1.200.9l4.100-1.400V2.700ZM9 2.700v13l2.500 1.300V4L9 2.700ZM13.200 4.200v13l4.200-1.500c.4-.1.600-.5.600-.9v-11c0-.6-.6-1-1.200-.9l-3.600 1.300Z",
  kalp: "M10 17.600c-.3 0-.5-.1-.7-.2C5 14.300 1.700 11.400 1.700 7.600c0-2.700 2-4.700 4.500-4.700 1.500 0 2.900.7 3.800 1.900.9-1.200 2.300-1.900 3.800-1.900 2.500 0 4.500 2 4.500 4.700 0 3.800-3.300 6.700-7.600 9.800-.2.1-.4.200-.7.200Z",
  kitapAcik: "M9.100 4.900C7.500 3.700 5 3.200 2.700 3.300c-.6 0-1 .5-1 1V15c0 .6.500 1 1.100 1 2.300-.1 4.600.4 6.300 1.500V4.900ZM10.900 4.900c1.600-1.200 4.100-1.700 6.400-1.600.6 0 1 .5 1 1V15c0 .6-.5 1-1.100 1-2.300-.1-4.600.4-6.300 1.500V4.900Z",
  oyun: "M6 5h8a4.500 4.500 0 0 1 4.400 3.500l.9 4.200a2.500 2.500 0 0 1-4.300 2.200L13.200 13H6.800L5 14.900a2.500 2.500 0 0 1-4.300-2.200l.9-4.200A4.500 4.500 0 0 1 6 5Zm.200 2.100a.8.8 0 0 0-.8.800v.700h-.7a.8.8 0 1 0 0 1.600h.700v.700a.8.8 0 1 0 1.600 0v-.7h.700a.8.8 0 1 0 0-1.600H7v-.700a.8.8 0 0 0-.8-.8Zm7.600.100a1 1 0 1 0 0 2 1 1 0 0 0 0-2Zm-1.700 2.300a1 1 0 1 0 0 2 1 1 0 0 0 0-2Z",
  film: "M4 3.300h12a2.300 2.300 0 0 1 2.300 2.300v8.800a2.300 2.300 0 0 1-2.300 2.300H4a2.300 2.300 0 0 1-2.300-2.300V5.600A2.300 2.300 0 0 1 4 3.300Zm0 2.200v1.700h1.800V5.500H4Zm0 3.700v1.600h1.800V9.200H4Zm0 3.600v1.700h1.800v-1.700H4Zm10.200-7.300v1.700H16V5.500h-1.800Zm0 3.700v1.600H16V9.200h-1.800Zm0 3.600v1.700H16v-1.700h-1.800ZM7.800 5.500v3.600h4.400V5.500H7.800Zm0 5.400v3.600h4.400v-3.600H7.800Z",
  kulaklik: "M10 2.500a8 8 0 0 0-8 8v4c0 1.400 1.100 2.500 2.500 2.500h.700c.8 0 1.400-.6 1.400-1.400v-3.500c0-.8-.6-1.400-1.400-1.400H3.900v-.2a6.100 6.100 0 1 1 12.200 0v.2h-1.300c-.8 0-1.400.6-1.400 1.400v3.500c0 .8.6 1.400 1.400 1.400h.7c1.400 0 2.500-1.100 2.500-2.500v-4a8 8 0 0 0-8-8Z",
  beyin: "M10 1.700 17.200 5.600c.8.400.8 1.500 0 1.900L10 11.400 2.800 7.500c-.8-.4-.8-1.500 0-1.900L10 1.700ZM2.900 9.700 10 13.500l7.100-3.800.5.300c.6.300.6 1.200 0 1.500L10 15.600l-7.600-4.100c-.6-.3-.6-1.200 0-1.500l.5-.3ZM2.900 13.100 10 16.900l7.100-3.800.3.200c.6.300.6 1.200 0 1.500L10 18.800l-7.400-4c-.6-.3-.6-1.200 0-1.500l.3-.2Z",
};
Object.assign(DOLU, {
  kep: "M10 2.600 1 6.900l9 4.300 9-4.300-9-4.300ZM4.300 10.300v3.500c0 1.500 2.600 2.700 5.700 2.700s5.700-1.200 5.700-2.700v-3.500L10 13 4.300 10.300ZM17.200 8.800v4.600a.8.8 0 0 0 1.600 0V8Z",
  yapilacak: "M4.500 2h11A2.500 2.500 0 0 1 18 4.500v11a2.500 2.500 0 0 1-2.500 2.500h-11A2.500 2.500 0 0 1 2 15.500v-11A2.500 2.500 0 0 1 4.500 2ZM4.300 7l1-1 1.200 1.200 2.400-2.400 1 1-3.400 3.400L4.300 7ZM11 6.400h4.600v1.600H11ZM4.600 12.300h11v1.600h-11Z",
  kumsaati: "M4.500 1.500h11v1.900h-1.100v2.200c0 1.700-1 3.100-2.500 4.400 1.500 1.300 2.500 2.700 2.500 4.400v2.200h1.100v1.900h-11v-1.900h1.100v-2.200c0-1.700 1-3.100 2.500-4.400-1.500-1.300-2.500-2.700-2.500-4.400V3.400H4.500V1.500Z",
  gunes: "M10 6a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM9.100 1.500h1.800v2.600H9.100ZM9.100 15.900h1.800v2.600H9.100ZM1.500 9.100h2.600v1.800H1.500ZM15.900 9.100h2.600v1.800h-2.600ZM4.600 3.300l1.900 1.900-1.300 1.300-1.900-1.900ZM14.800 13.500l1.900 1.900-1.300 1.300-1.900-1.900ZM15.400 3.300l1.300 1.300-1.900 1.900-1.300-1.300ZM5.200 13.500l1.300 1.300-1.900 1.900-1.300-1.300Z",
  defterim: "M5 1.800h9.500A2.500 2.500 0 0 1 17 4.300v11.400a2.500 2.500 0 0 1-2.500 2.500H5ZM2.600 4h1.500v2H2.600ZM2.600 9h1.500v2H2.600ZM2.600 14h1.500v2H2.600ZM7.500 6h6.500v1.600H7.500ZM7.500 9.400h4.500v1.600H7.500Z",
  cubuk: "M3 11h3.600v7H3ZM8.200 6h3.600v12H8.200ZM13.400 2H17v16h-3.600Z",
  yildiz: "M10 1.600 12.500 7l5.900.700-4.400 4 1.200 5.800L10 14.600l-5.200 2.900L6 11.700l-4.400-4L7.500 7 10 1.600Z",
  bardak: "M4 2h12l-1.300 14.200a2 2 0 0 1-2 1.800H7.300a2 2 0 0 1-2-1.800L4 2ZM6 3.900l.3 3.600c1.200-.6 2.400-.5 3.700.1 1.300.6 2.500.700 3.700.1l.3-3.800H6Z",
  cay: "M5 3h10c0 3-1.300 4-1.300 6.200 0 2.200 1 2.800 1 4.800a2.500 2.500 0 0 1-2.500 2.500H7.800A2.500 2.500 0 0 1 5.300 14c0-2 1-2.600 1-4.800C6.300 7 5 6 5 3ZM4 17.300h12v1.500H4Z",
  kahve: "M3 6h11v1.200h1.200a2.900 2.900 0 0 1 0 5.800h-1.500A4.500 4.500 0 0 1 9.500 16h-2A4.500 4.500 0 0 1 3 11.500V6ZM14 8.800v2.600h1.200a1.300 1.300 0 0 0 0-2.600H14ZM3 17.200h11v1.500H3ZM6 1.500h1.500v3H6ZM9.500 1.500H11v3H9.500Z",
  sohbet: "M4.500 2.500h11A2.500 2.500 0 0 1 18 5v7a2.500 2.500 0 0 1-2.500 2.500H10l-4 3.300c-.500.400-1.200 0-1.200-.600v-2.700h-.3A2.500 2.500 0 0 1 2 12V5a2.500 2.500 0 0 1 2.500-2.500Z",
  not: "M4.500 2h11A2.500 2.500 0 0 1 18 4.500V12l-6 6H4.500A2.500 2.500 0 0 1 2 15.500v-11A2.500 2.500 0 0 1 4.500 2ZM5.500 6v1.600h9V6ZM5.500 9.500v1.600h5V9.500Z",
  raf: "M2.500 3H6v11H2.500ZM7.200 3h3.300v11H7.200ZM12 3.700l3-.8 2.800 10.600-3 .800ZM1.500 15.500h17v1.800h-17Z" });
const CIZGI = {
  ara: "M8.800 3.500a5.300 5.300 0 1 0 0 10.600a5.300 5.300 0 0 0 0-10.600M12.700 12.700 16.500 16.500",
  tekrar: "M4 8.500a6.200 6.200 0 0 1 10.800-2.800L16.500 7.500M16.500 3.500v4h-4M16 11.500a6.200 6.200 0 0 1-10.800 2.800L3.500 12.500M3.500 16.500v-4h4",
  zincir: "M8.300 11.700l3.400-3.400M7.300 8.700 4.600 11.400a2.840 2.840 0 0 0 4 4l2.700-2.700M12.700 11.300l2.700-2.700a2.840 2.840 0 0 0-4-4L8.700 7.300",
  firca: "M16.500 3.500 9 11M8.500 11.500c-2-.3-3.600 1-3.800 2.800-.1 1.200-.8 1.900-1.700 2.200 3 1 6.600.300 7.100-2.500.2-1.200-.5-2.300-1.600-2.500Z",
  gonder: "M10 16V4.500M5 9.200l5-5 5 5", tik: "M4.500 10.500 8.200 14.200 15.700 6", arti: "M10 4v12M4 10h12", carpi: "M5 5l10 10M15 5 5 15", geri: "M7.500 4 3.500 8l4 4M3.500 8h8a5 5 0 0 1 0 10H8", sol: "M12 4.500 6.500 10l5.500 5.500", sag: "M8 4.500 13.500 10 8 15.500", ok: "M7 4.500 12.500 10 7 15.500",
  kalem: "M12.500 4.200l3.300 3.300L7 16.300l-4 .700.7-4 8.800-8.800Z", yazi: "M3.500 5.500h13M3.500 10h13M3.500 14.500h8", sayi: "M8 3 6 17M14 3l-2 14M3.500 7.500h13.500M3 12.500h13.500", secim: "M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14ZM7 9l3 3 3-3", gun: "M3 4.500h14v12H3zM3 8.500h14M6.500 2.500v3.500M13.500 2.500v3.500", saatc: "M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14ZM10 6v4.200l2.800 1.800", topla: "M15 5V3.500H5l5.500 6.500L5 16.500h10V15", cubuk: "M4 16V9M10 16V4M16 16v-5", kisi: "M10 10.500a3.300 3.300 0 1 0 0-6.600 3.300 3.300 0 0 0 0 6.600ZM3.500 17c.6-3 3.200-4.500 6.500-4.500s5.900 1.500 6.500 4.500", liste: "M7.500 5h9M7.500 10h9M7.500 15h9M3.500 5h.01M3.500 10h.01M3.500 15h.01",
};
export const bilinenSimge = (ad) => Object.hasOwn(DOLU, ad) || Object.hasOwn(CIZGI, ad);
export function simge(ad) {
  const kendi = EK.simge?.(ad);
  if (kendi) return kendi;
  const dolu = Object.hasOwn(DOLU, ad), s = svg("svg", { viewBox: "0 0 20 20", "aria-hidden": "true", class: dolu ? "sim" : "sim cizgi" });
  s.append(svg("path", { d: dolu ? DOLU[ad] : CIZGI[ad], ...(dolu ? { "fill-rule": "evenodd" } : {}) }));
  return s;
}

// ---------------------------------------------------------------- drawings and covers

/** One of the drawings; it says nothing the words beside it do not say. */
export function cizim(ad, sinif = "") {
  const kendi = EK.cizim?.(ad, sinif);
  return kendi || resim(ad, sinif);
}
/** The file of a drawing, from the folder of the chosen look. */
export const resimYolu = (ad) => new URL(`../resim/${TEMALAR[tema()].resim || ""}${ad}.webp`, import.meta.url).href;
export function resim(ad, sinif = "") {
  const i = el("img", `fig ${sinif}`);
  i.alt = ""; i.decoding = "async"; i.draggable = false; i.src = resimYolu(ad);
  return i;
}
/** Words as the chosen look says them. */
export const soz = (yazi) => (EK.soz ? EK.soz(yazi) : yazi);
/** Two drawings in one place, before and after: `v(true)` turns to the second. */
export function ikili(once, sonra, sinif = "") {
  const k = el("div", `fig ikili ${sinif}`, cizim(once, "bir"), cizim(sonra, "iki"));
  return { kok: k, v(acik) { k.classList.toggle("v", Boolean(acik)); } };
}
/** The pastel cover of a panel: what it says on the left, the drawing on the right. The page's header lies over its top. */
export const on = (renk, resim, ...ic) => { const k = el("section", `yuzey r-${renk}`, el("div", "yuzic", ...ic), resim); EK.on?.(k, renk); return k; };
/** A number with its unit, as large as a cover needs it. */
export function buyuk() {
  const n = el("b"), birim = el("span"), kok = el("div", "buyuk", n, birim);
  return { kok, yaz(sayi, yazi = "") { n.textContent = typeof sayi === "string" ? soz(sayi) : sayi; birim.textContent = soz(yazi); } };
}
/** A panel with nothing in it: its cover takes the room and says so. */
export function bosKapak(kok, n, bosMu, yazi) { kok.classList.toggle("bosken", bosMu); n.kok.classList.toggle("soz", bosMu); if (bosMu) n.yaz(yazi); return bosMu; }

/** A coloured tag, as a select field shows it. */
export const etiket = (yazi, renk = renkNo(yazi)) => el("span", `et e${renk}`, yazi);
/** A checkbox: a button that says whether it is ticked. */
export function tik(acik, ad, is) {
  const b = is ? dugme("ku", simge("tik"), ad) : el("span", "ku", simge("tik"));
  b.classList.toggle("on", Boolean(acik));
  if (is) { b.setAttribute("aria-pressed", String(Boolean(acik))); b.addEventListener("click", () => is(b)); }
  return b;
}
export function bar(pay, sinif = "") {
  const b = el("i", `bar ${sinif}`);
  b.style.setProperty("--d", `${(sinirla(pay || 0) * 100).toFixed(1)}%`);
  return b;
}
/** A field of a page: its icon and name, then what it says. */
export const alan = (sim, ad, ...deger) => el("div", "alan", el("span", "alanad", simge(sim), ad), el("div", "deger", ...deger));
/** Views of one panel, in its header: `ver(which, how many each has)`; `is(which)` when another is touched. */
export function sekmeler(adlar, is) {
  const tuslar = adlar.map(([no, yazi]) => { const b = dugme("sekme", ""); b.dataset.no = no; b.addEventListener("click", () => is(no)); return [no, yazi, b]; }), kok = el("div", "sekmeler", ...tuslar.map((t) => t[2]));
  return { kok, ver(simdi, sayi = {}) { for (const [no, yazi, b] of tuslar) { b.replaceChildren(yazi, ...(sayi[no] ? [el("i", "", String(sayi[no]))] : [])); b.setAttribute("aria-pressed", String(no === simdi)); } } };
}
/** Five stars to touch; `is(n, b)`. */
export function puan(deger, is, ad = "") {
  const kok = el("div", "puan");
  kok.append(...[1, 2, 3, 4, 5].map((n) => { const b = dugme(n <= deger ? "on" : "", simge("yildiz"), `${ad} ${n} yıldız`.trim()); b.addEventListener("click", () => is(n === deger ? 0 : n, b)); return b; }));
  return kok;
}
/** What has just been finished asks for its stars, once. */
export function puanSor(kok, d, bas) {
  kok.hidden = !d.rate;
  if (!d.rate) return kok.replaceChildren();
  const git = (n, b) => bas(b, "rate", { item: d.rate.id, stars: n }), yok = dugme("puanyok", simge("carpi"), "Puan verme");
  yok.addEventListener("click", () => git(0, yok));
  kok.replaceChildren(el("span", "tek", el("b", "", d.rate.name), " nasıldı?"), puan(0, git, d.rate.name), yok);
}
/** A cover: its picture, or its name on a plain one. */
export function kapakResmi(ad, adres, sinif = "") {
  const k = el("span", `kapakr ${sinif}`, el("span", "kapakad", ad));
  let u = null; try { u = new URL(adres); } catch { /* it has none */ }
  if (u && (u.protocol === "https:" || u.origin === location.origin)) {
    const i = el("img"); i.alt = ""; i.decoding = "async"; i.referrerPolicy = "no-referrer"; i.addEventListener("error", () => i.remove()); i.src = adres; k.append(i);
  }
  return k;
}
/** Rows and covers are drawn again only when what they show has changed: a picture's address changes with every answer. */
export function degistiyse(kok, veri, ciz) {
  const no = JSON.stringify(veri, (k, v) => (k === "cover" && typeof v === "string" ? v.split("?")[0] : v));
  if (kok.dataset.no === no) return;
  const kay = kok.scrollTop; kok.dataset.no = no; kok.replaceChildren(...ciz()); kok.scrollTop = kay;
}
/** A row of choices of which one is on. */
export function secenek(yazi, acik, is, renk = null) {
  const b = dugme(renk === null ? "sec" : `sec et e${renk}`, yazi);
  b.setAttribute("aria-pressed", String(Boolean(acik)));
  b.classList.toggle("on", Boolean(acik));
  b.addEventListener("click", () => is(b));
  return b;
}
/** What to show where there is nothing: a drawing and a few words. */
export const bos = (resim, yazi) => el("div", "bos", cizim(resim), el("span", "", yazi));

/** The last row of a list, where a new one is typed: "+ yeni ..." turns into it as soon as it is touched. */
export function yeniSatir(ipucu, ekle) {
  const i = kutu(ipucu), b = dugme("dg", "Ekle"), s = el("div", "yeni", simge("arti"), i, b);
  i.maxLength = 200;
  const git = async () => { const ad = i.value.trim(); if (!ad) return i.focus(); if (await ekle(ad, b)) { i.value = ""; bak(); i.focus({ preventScroll: true }); } };
  const bak = () => { b.hidden = !i.value.trim(); };
  i.addEventListener("input", bak);
  i.addEventListener("keydown", (e) => { if (e.key === "Enter" && !b.disabled) { e.preventDefault(); git(); } });
  b.addEventListener("click", git);
  bak();
  return s;
}

/** Brings the row that has just been opened, and what opened under it, into the view of its list. */
export function goster(liste, satir) {
  if (!satir) return;
  const l = liste.getBoundingClientRect(), s = satir.getBoundingClientRect();
  if (s.top < l.top) liste.scrollTop += s.top - l.top; else if (s.bottom > l.bottom) liste.scrollTop += Math.min(s.top - l.top, s.bottom - l.bottom + 4);
}
/** What stands in the header beside the panel's name and turns something in it on and off. */
export function yanDugme(yazi, is) {
  const b = dugme("hayalet", yazi);
  b.setAttribute("aria-pressed", "false");
  b.addEventListener("click", () => { const acik = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", String(acik)); b.classList.toggle("on", acik); is(acik); });
  return b;
}
/** A box and a button in one row; `oku` turns what was typed into what is sent, or says what is wrong with it. */
export function yazmaSatiri(kutular, yazi, gonder) {
  const b = dugme("dg", yazi), git = async () => { if (await gonder(b)) for (const k of kutular) if (k.localName === "input") k.value = ""; };
  b.addEventListener("click", git);
  for (const k of kutular) k.addEventListener("keydown", (e) => { if (e.key === "Enter" && !b.disabled) { e.preventDefault(); git(); } });
  return el("div", "tuslar yazmasatiri", ...kutular, b);
}
/** "1.250,50" as 1250.5, or null. */
export const sayiOku = (yazi) => { const s = yazi.trim(); return /^(\d{1,3}(\.\d{3})+|\d+)([.,]\d{1,3})?$/.test(s) ? Number(s.replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", ".")) : null; };

/** An arc from a to b, in turns, clockwise from the top. */
export function yay(r, a, b) {
  const n = (t) => `${(r * Math.sin(t * TAU)).toFixed(3)} ${(-r * Math.cos(t * TAU)).toFixed(3)}`, k = `A${r} ${r} 0 0 1 `;
  return `M${n(a)}${k}${n((a + b) / 2)}${k}${n(b)}`;
}
/** Takes a number softly to a goal; the same object keeps the same number. */
const yolda = new WeakMap(), durgun = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
export function gec(kim, hedef, ms, ciz) {
  const k = yolda.get(kim), bas = k ? k.v : hedef, o = k || { v: hedef };
  yolda.set(kim, o);
  cancelAnimationFrame(o.r);
  if (!k || !ms || durgun() || document.hidden || Math.abs(bas - hedef) < 1e-6) { o.v = hedef; return ciz(hedef); }
  const t0 = performance.now(), adim = (t) => { const p = sinirla((t - t0) / ms); o.v = bas + (hedef - bas) * (1 - (1 - p) ** 4); ciz(o.v); if (p < 1) o.r = requestAnimationFrame(adim); };
  o.r = requestAnimationFrame(adim);
}

/** Bars side by side, as a chart of the last days: [{ yazi, pay, ust, sinif, ad }]. */
export function sutunlar(kok, cubuklar) {
  if (kok.childElementCount !== cubuklar.length) kok.replaceChildren(...cubuklar.map(() => el("div", "sut", el("span", "ust"), el("b"), el("span", "gun"))));
  cubuklar.forEach((c, i) => {
    const s = kok.children[i], [ust, b, gun] = s.children;
    s.className = `sut ${c.sinif || ""}`;
    ust.textContent = c.ust || ""; gun.textContent = c.yazi;
    b.style.height = `${(sinirla(c.pay || 0) * 100).toFixed(1)}%`;
    s.title = c.ad || "";
  });
  return kok;
}

/**
 * A panel about one work (a game, a book, a series, an episode): its cover on the left when it has one, its name and where it was
 * left, the drawing on the right, the buttons under them. With several works two arrows beside the name turn from one to the next.
 */
export function eserli(renk, resim, bosResim = resim) {
  const ad = el("div", "eserad"), once = dugme("cevir", simge("sol"), "önceki"), sonra = dugme("cevir", simge("ok"), "sonraki"), yon = el("div", "yon", once, sonra), durum = el("div", "eserdurum"), tuslar = el("div", "tuslar");
  const foto = el("img"), kapak = el("div", "eserkapak", foto), fig = cizim(resim), bosFig = resim === bosResim ? null : cizim(bosResim, "bosfig");
  const kok = el("div", `sahne yuzey tam eser r-${renk}`, el("div", "eserorta", kapak, el("div", "eseric", ad, yon, durum), fig, bosFig), tuslar);
  let sira = [], simdi = "", sec = null, kimlik = "";
  EK.on?.(kok, renk);
  kapak.hidden = true; foto.decoding = "async"; foto.referrerPolicy = "no-referrer";
  for (const [b, y] of [[once, -1], [sonra, 1]]) b.addEventListener("click", () => sec(sira[(sira.indexOf(simdi) + y + sira.length) % sira.length]));
  const goster = (var_) => { kapak.hidden = !var_; kok.classList.toggle("kapakli", var_); sigdir(); };
  foto.addEventListener("load", () => { kapak.style.setProperty("--oran", sinirla(foto.naturalWidth / (foto.naturalHeight || 1), 0.55, 1.1).toFixed(3)); goster(true); });
  foto.addEventListener("error", () => goster(false));
  /** The name as large as fits in three lines without breaking a word. */
  function sigdir() {
    const b = ad.style; b.cssText = "overflow-wrap: normal";
    const asil = parseFloat(getComputedStyle(ad).fontSize);
    for (let n = asil; n > 14; n -= 1) { b.fontSize = `${n}px`; if (ad.scrollWidth <= ad.clientWidth + 1 && ad.scrollHeight <= n * 1.16 * 3 + 2) return; }
    b.overflowWrap = "anywhere";
  }
  new ResizeObserver(sigdir).observe(kok);
  return {
    kok, tuslar, durum,
    yaz(isim, yoksa, adres = "") {
      ad.textContent = isim || soz(yoksa); ad.title = isim || "";
      kok.classList.toggle("bosken", !isim);
      let u = null; try { u = new URL(adres); } catch { /* no cover */ }
      const no = u && (u.protocol === "https:" || u.origin === location.origin) ? u.origin + u.pathname : "";   // the rest of the address changes with every answer, the picture does not
      if (no !== kimlik) { kimlik = no; goster(false); foto.alt = `${isim} kapağı`; if (no) foto.src = adres; else foto.removeAttribute("src"); }
      sigdir();
    },
    /** The works one can turn to: their ids, the one shown, and what a turn does. */
    secenek(yeniSira, yeniSimdi, is) { sira = yeniSira; simdi = yeniSimdi; sec = is; yon.hidden = sira.length < 2; },
  };
}
