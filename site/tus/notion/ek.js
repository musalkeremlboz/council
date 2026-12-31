// What the two Notion looks draw: one plain thing for each panel, a line and one accent, with a small movement that says what it
// is for (a page turns, sand runs, a cap is thrown). Nobody is in them. Colours and movement are in cizim.css; the purple look
// (mor.css) and the colourful one give the same drawings other colours.
//   l: a line, o: paper, a: the accent pale, b: the accent, k: ink; the other words are movements
import { el, sinirla, svg } from "../sahne-kit.js";

const KUM = '<path class="o" d="M34 18h52v10c0 16-12 22-20 32 8 10 20 16 20 32v10H34V92c0-16 12-22 20-32-8-10-20-16-20-32Z"/><path class="m kumust" d="M42 34h36c-3 9-11 14-18 22-7-8-15-13-18-22Z"/><path class="l kumak" d="M60 56v34"/><path class="m kumalt" d="M42 98c2-10 10-14 18-14s16 4 18 14Z"/><path class="l" d="M28 18h64M28 102h64"/>';
const FINCAN = '<path class="l buhar" d="M46 40c-6-7 6-11 0-20"/><path class="l buhar iki" d="M62 40c-6-7 6-11 0-20"/><path class="a" d="M26 50h58v22c0 16-10 26-29 26S26 88 26 72Z"/><path class="l" d="M84 56h6c8 0 12 5 12 11s-5 12-13 12h-6"/><path class="l" d="M18 106h76"/>';
const KOL = '<g class="kol"><path class="a" d="M37 42h46c16 0 23 13 26 29 2 13-3 23-12 23-8 0-12-9-18-15H41c-6 6-10 15-18 15-9 0-14-10-12-23 3-16 10-29 26-29Z"/><path class="l" d="M38 53v16M30 61h16M54 54h12"/><circle class="b tus1" cx="80" cy="56" r="5"/><circle class="b tus2" cx="91" cy="66" r="5"/></g><path class="l" d="M60 42V32c0-6 5-8 10-8h6"/>';
const HALTER = '<path class="l" d="M22 104h76"/><g class="kaldir"><path class="l" d="M34 60h52"/><rect class="a" x="22" y="40" width="13" height="40" rx="5"/><rect class="a" x="85" y="40" width="13" height="40" rx="5"/><rect class="b" x="12" y="48" width="10" height="24" rx="4"/><rect class="b" x="98" y="48" width="10" height="24" rx="4"/></g>';
const YAPRAK = (d, s) => `<path class="${s}" d="${d}"/>`;

/** Everything on a square of 120. */
const C = {
  kitap: '<path class="o" d="M60 34C48 24 30 22 14 26v66c16-4 34-2 46 8 12-10 30-12 46-8V26c-16-4-34-2-46 8Z"/><path class="l ince" d="M24 42c10-1 18 1 26 5M24 56c10-1 18 1 26 5M24 70c10-1 18 1 26 5"/><path class="l ince" d="M96 42c-10-1-18 1-26 5M96 56c-10-1-18 1-26 5M96 70c-10-1-18 1-26 5"/><path class="a cevir" d="M60 34c12-10 30-12 46-8v66c-16-4-34-2-46 8Z"/><path class="l" d="M60 34v66"/><path class="b" d="M82 23v25l6-5 6 5V24"/>',
  "bos-raf": '<path class="l" d="M12 98h96M20 98v8M100 98v8"/><rect class="a" x="20" y="44" width="16" height="54" rx="3"/><rect class="o" x="36" y="36" width="14" height="62" rx="3"/><path class="l ince" d="M25 56h6M40 48h6"/><g class="yaslan"><path class="b" d="m62 98 14-52 14 4-13 48Z"/></g>',
  oyun: KOL, "bos-oyun": KOL,
  izle: '<path class="l" d="m44 14 16 16 16-16"/><rect class="o" x="12" y="30" width="96" height="66" rx="12"/><rect class="a" x="22" y="40" width="60" height="46" rx="7"/><path class="b nabiz" d="m46 52 18 11-18 11Z"/><path class="l" d="M95 50v.1M95 62v.1M38 96l-6 10M82 96l6 10"/>',
  podcast: '<path class="l" d="M22 72V60a38 38 0 0 1 76 0v12"/><rect class="b" x="14" y="66" width="18" height="32" rx="8"/><rect class="b" x="88" y="66" width="18" height="32" rx="8"/><path class="l ses1" d="M46 66v28"/><path class="l ses2" d="M55.500 58v44"/><path class="l ses3" d="M65 62v36"/><path class="l ses1" d="M74.500 68v24"/>',
  bekleyen: '<path class="l" d="M60 12v8"/><g class="cingirak"><path class="a" d="M60 20c-20 0-28 14-28 32 0 22-6 26-14 34h84c-8-8-14-12-14-34 0-18-8-32-28-32Z"/></g><path class="b tokmak" d="M48 90a12 12 0 0 0 24 0Z"/>',
  bos: FINCAN,
  bugun: '<rect class="o" x="24" y="18" width="72" height="88" rx="10"/><rect class="b" x="44" y="10" width="32" height="16" rx="6"/><path class="l ince" d="M58 46h26M58 66h26M58 86h18"/><path class="l tiklan" d="m34 46 5 5 9-10"/><path class="l tiklan iki" d="m34 66 5 5 9-10"/><rect class="a" x="34" y="80" width="12" height="12" rx="3"/>',
  "bugun-bos": '<g class="batan"><g class="don"><path class="l" d="M60 26v-10M60 104v10M22 65H12M108 65H98M33 38l-7-7M87 38l7-7"/></g><circle class="b" cx="60" cy="65" r="25"/></g><path class="o kenarsiz" d="M4 82h112v34H4Z"/><path class="l" d="M10 82h100M26 94h68M42 106h36"/>',
  butce: '<g class="para"><circle class="b" cx="54" cy="20" r="10"/><path class="l ince" d="M54 15v10"/></g><path class="a" d="M22 66c0-17 15-27 35-27 7 0 13 1 18 3l13-7-1 16c4 4 7 8 8 12h9v17h-9c-3 5-7 9-12 12v12H70v-7H48v7H35V90c-8-6-13-14-13-24Z"/><path class="l" d="M46 48c7-2 13-2 19 0M22 62c-8 0-12-5-10-12"/><circle class="k" cx="83" cy="60" r="2.800"/>',
  odeme: '<rect class="a" x="14" y="24" width="92" height="22" rx="9"/><path class="l" d="M26 35h68"/><g class="fis"><path class="o" d="M34 35h52v66l-9-6-8.500 6-8.500-6-8.500 6-8.500-6-9 6Z"/><path class="l ince" d="M44 52h32M44 64h22"/><path class="l" d="M44 78h10M68 78h8"/></g>',
  borc: '<g class="zincir1"><rect class="a" x="14" y="46" width="46" height="28" rx="14"/><rect class="o" x="24" y="55" width="26" height="10" rx="5"/></g><g class="zincir2"><rect class="b" x="60" y="46" width="46" height="28" rx="14"/><rect class="o" x="70" y="55" width="26" height="10" rx="5"/></g><path class="l" d="M60 34V22M48 36l-6-10M72 36l6-10"/>',
  market: '<path class="l" d="M42 46V36a18 18 0 0 1 36 0v10"/><g class="yukselen"><path class="b" d="M52 54c-11 0-15-9-12-17 2-6 8-7 12-4 4-3 10-2 12 4 3 8-1 17-12 17Z"/><path class="l" d="M52 33c0-5 2-8 6-10"/></g><path class="a" d="M22 46h76l6 60H16Z"/><path class="l" d="M42 60v2a18 18 0 0 0 36 0v-2"/>',
  antrenman: HALTER, spor: HALTER,
  planlar: '<path class="o" d="m14 32 30-12 32 12 30-12v70l-30 12-32-12-30 12Z"/><path class="l ince" d="M44 20v70M76 32v70"/><path class="l rota" d="M26 82c8-16 20-2 28-16s20 2 32-14"/><path class="b zipla" d="M86 50c-9-11-12-15-12-21a12 12 0 0 1 24 0c0 6-3 10-12 21Z"/>',
  saglik: '<path class="a kalpat" d="M60 102C34 84 14 68 14 46c0-15 11-26 25-26 9 0 16 4 21 11 5-7 12-11 21-11 14 0 25 11 25 26 0 22-20 38-46 56Z"/><path class="l atim" d="M20 58h22l7-14 11 30 8-16h32"/>',
  hafiza: '<path class="a kat3" d="m60 62 44 20-44 20-44-20Z"/><path class="o kat2" d="m60 42 44 20-44 20-44-20Z"/><path class="b kat1" d="m60 20 44 20-44 20-44-20Z"/>',
  kisiler: '<path class="b alev" d="M60 12c6 7 8 10 8 14a8 8 0 0 1-16 0c0-4 2-7 8-14Z"/><path class="l" d="M60 36v14"/><path class="a" d="M22 66a16 16 0 0 1 16-16h44a16 16 0 0 1 16 16v36H22Z"/><path class="l" d="M22 70c7 9 13 9 19 0 6 9 13 9 19 0 6 9 13 9 19 0 6 9 12 9 19 0M12 102h96"/>',
  suren: '<g class="don"><path class="a" d="m43 26 9 0 2 10 8 4 9-5 6 7-5 9 3 8 10 3v9l-10 2-3 9 5 8-6 7-9-5-8 3-2 10h-9l-3-10-8-3-9 5-6-7 5-8-3-9-10-2v-9l10-3 3-8-5-9 6-7 9 5 8-4Z" transform="translate(4 -2)"/><circle class="o" cx="51.500" cy="62" r="11"/></g><g class="ters"><path class="b" d="m91 16 5 0 1 6 5 2 5-3 4 4-3 5 2 5 6 1v5l-6 1-2 5 3 5-4 4-5-3-5 2-1 6h-5l-1-6-5-2-5 3-4-4 3-5-2-5-6-1v-5l6-1 2-5-3-5 4-4 5 3 5-2Z" transform="translate(-3 -2)"/><circle class="o" cx="90.500" cy="36.500" r="6"/></g>',
  tarihler: '<path class="o" d="m8 102 34-52 18 24 14-20 38 48Z"/><path class="a" d="m42 50 14 18-8 6-7-5-9-3Z"/><path class="l" d="M74 54V16"/><path class="b dalgalan" d="M74 17c10-6 16 5 28-1v20c-12 6-18-5-28 1Z"/>',
  takvim: '<rect class="o" x="16" y="24" width="88" height="80" rx="11"/><path class="a" d="M16 46V35a11 11 0 0 1 11-11h66a11 11 0 0 1 11 11v11Z"/><path class="l" d="M38 14v18M82 14v18"/><path class="l ince" d="M34 62h.1M51 62h.1M68 62h.1M85 62h.1M34 76h.1M85 76h.1M34 90h.1M51 90h.1"/><rect class="b nabiz" x="51" y="68" width="24" height="24" rx="7"/>',
  gecmis: '<rect class="o" x="16" y="24" width="88" height="80" rx="11"/><path class="a" d="M16 46V35a11 11 0 0 1 11-11h66a11 11 0 0 1 11 11v11Z"/><path class="l" d="M38 14v18M82 14v18"/><path class="l ince" d="M34 62h.1M51 62h.1M68 62h.1M85 62h.1M34 76h.1M51 76h.1M68 76h.1M85 76h.1M34 90h.1M51 90h.1M68 90h.1M85 90h.1"/>',
  sabah: '<g class="don"><path class="l" d="M60 20V8M60 112v-12M20 60H8M112 60h-12M31.700 31.700l-8.500-8.500M96.800 96.800l-8.500-8.500M31.700 88.300l-8.500 8.500M96.800 23.200l-8.500 8.500"/></g><circle class="b" cx="60" cy="60" r="25"/><path class="l ince" d="M50 62c4 7 16 7 20 0"/>',
  gunluk: '<rect class="o" x="20" y="16" width="68" height="90" rx="9"/><path class="a" d="M20 25a9 9 0 0 1 9-9h7v90h-7a9 9 0 0 1-9-9Z"/><path class="l ince yazan" d="M46 40h30M46 54h30M46 68h18"/><g class="yazar"><path class="b" d="m66 84 28-30 10 9-28 30-14 5Z"/><path class="l ince" d="m66 84 10 9"/></g>',
  karne: '<path class="l" d="M14 104h92"/><rect class="a buyur" x="24" y="66" width="18" height="38" rx="4"/><rect class="o buyur iki" x="51" y="44" width="18" height="60" rx="4"/><rect class="b buyur uc" x="78" y="20" width="18" height="84" rx="4"/>',
  sayac: '<path class="l" d="M50 12h20M60 12v12M92 30l7-7"/><circle class="o" cx="60" cy="66" r="42"/><path class="a" d="M60 34a32 32 0 0 1 32 32H60Z"/><path class="l ibre" d="M60 66V38"/><circle class="k" cx="60" cy="66" r="4"/>',
  "geri-sayim": KUM,
  saat: '<circle class="o" cx="60" cy="60" r="46"/><path class="l ince" d="M60 22v6M60 92v6M22 60h6M92 60h6"/><path class="l akrep" d="M60 60V40"/><path class="l yelkovan" d="M60 60V30"/><circle class="b" cx="60" cy="60" r="5"/>',
  sinav: '<path class="b firlat" d="M60 26 8 50l52 24 52-24Z"/><path class="a" d="M30 62v24c0 9 13 16 30 16s30-7 30-16V62L60 76Z"/><path class="l puskul" d="M104 54v30M104 84l-4 10M104 84l4 10"/>',
  "sinav-dogru": '<circle class="a nabiz" cx="60" cy="60" r="44"/><path class="l kalin tiklan" d="m38 61 15 16 30-34"/>',
  "sinav-yanlis": '<path class="a" d="M60 14c-21 0-36 15-36 34 0 13 7 20 13 27 4 5 5 9 5 13h36c0-4 1-8 5-13 6-7 13-14 13-27 0-19-15-34-36-34Z"/><path class="l" d="M46 98h28M52 108h16"/><path class="l" d="M50 40c1-8 20-9 20 2 0 7-10 7-10 15M60 68v.1"/>',
  "sinav-bitti": '<path class="l" d="M36 28H18c0 20 8 30 22 31M84 28h18c0 20-8 30-22 31"/><path class="b" d="M34 16h52v26c0 18-11 28-26 28S34 60 34 42Z"/><path class="l" d="M60 70v18"/><path class="a" d="M40 88h40v16H40Z"/><path class="o nabiz" d="m60 28 4 9 9 1-7 6 2 9-8-5-8 5 2-9-7-6 9-1Z"/>',
  meditasyon: '<circle class="n nefesal" cx="60" cy="58" r="44"/><path class="a" d="M60 100c-20 0-38-8-46-26 12-4 24-2 32 6Z"/><path class="a" d="M60 100c20 0 38-8 46-26-12-4-24-2-32 6Z"/><path class="o" d="M60 100C38 92 28 74 32 50c13 4 23 13 28 26 5-13 15-22 28-26 4 24-6 42-28 50Z"/><path class="b" d="M60 100C44 82 44 54 60 34c16 20 16 48 0 66Z"/>',
  planlama: '<rect class="o" x="14" y="20" width="26" height="80" rx="6"/><rect class="o" x="47" y="20" width="26" height="80" rx="6"/><rect class="o" x="80" y="20" width="26" height="80" rx="6"/><rect class="a" x="19" y="27" width="16" height="18" rx="4"/><rect class="a" x="52" y="50" width="16" height="18" rx="4"/><rect class="a" x="19" y="50" width="16" height="18" rx="4"/><rect class="b kart_" x="52" y="27" width="16" height="18" rx="4"/>',
  gitar: '<path class="l" d="M74 46 100 20M94 14l12 12"/><path class="a" d="M66 38c-9-4-17 0-20 7-3 6-5 8-12 10-13 3-21 13-18 26 3 14 13 24 27 27 13 3 23-5 26-18 2-7 4-9 10-12 7-3 11-11 7-20Z"/><circle class="b" cx="52" cy="70" r="10"/><path class="l ince tel" d="m38 84 46-48"/><path class="l nota" d="M22 34V18l12-4v16"/><circle class="k nota" cx="18" cy="34" r="4.500"/><circle class="k nota" cx="30" cy="30" r="4.500"/>',
  is: '<circle class="o" cx="60" cy="60" r="44"/><circle class="a" cx="60" cy="60" r="29"/><circle class="b nabiz" cx="60" cy="60" r="13"/><g class="ok_"><path class="l" d="M60 60 98 22M98 22v-12M98 22h12"/></g>',
  ay: '<g class="bakan"><path class="a" d="m24 62 60-30 9 18-60 30Z"/><path class="b" d="m84 26 9-4 14 28-9 4Z"/><path class="o" d="m16 68 9-5 7 15-9 5Z"/></g><path class="l" d="M60 62v14M60 76l-18 32M60 76l18 32M60 76v30"/>',
  yil: '<path class="l" d="M60 78V40"/>' + YAPRAK("M60 58c-22 2-32-8-32-26 20-2 32 6 32 26Z", "a yaprak1") + YAPRAK("M60 46c0-20 12-30 32-28 0 20-12 30-32 28Z", "b yaprak2") + '<path class="o" d="M34 78h52l-6 30H40Z"/><path class="l" d="M28 78h64"/>',
  kopuk: '<g class="fis1"><path class="a" d="M12 60h14M26 44h22v32H26Z"/><path class="l" d="M48 52h10M48 68h10"/></g><g class="fis2"><path class="b" d="M74 42h20v36H74Z"/><path class="l" d="M94 60h16"/></g>',
};

function ciz(ad, sinif, durgun) {
  const s = svg("svg", { viewBox: "0 0 120 120", class: `fig ciz ${sinif}${durgun ? " durgun" : ""}`, "aria-hidden": "true", preserveAspectRatio: sinif.includes("ortala") ? "xMidYMid" : "xMaxYMax" });
  s.append(...new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg">${C[ad]}</svg>`, "image/svg+xml").documentElement.childNodes);   // the strings above, nothing else
  return s;
}

/** A wave as wide as three times the glass, so that it can run on without an end. */
const dalga = (y, h, sinif) => svg("path", { class: sinif, d: `M-120 ${y}${Array.from({ length: 6 }, () => `q15-${h} 30 0t30 0`).join("")}V260H-120Z` });
/** The glass of the day: the water stands as high as what was drunk, its waves run, and a few bubbles rise. */
function bardak() {
  const BIC = "M14 12H106L95 142a12 12 0 0 1-12 11H37a12 12 0 0 1-12-11Z";
  const su = svg("g", { class: "suyu" }, dalga(0, 5, "dalga arka_"), dalga(3, 6, "dalga on__"), ...[[42, 60, 2.6], [70, 84, 3.4], [58, 40, 2]].map(([cx, cy, r], i) => svg("circle", { cx, cy, r, class: `kabarcik k${i}` })));
  const s = svg("svg", { viewBox: "0 0 120 160", "aria-hidden": "true" }, svg("defs", {}, svg("clipPath", { id: "bic" }, svg("path", { d: BIC }))), svg("path", { class: "cam_", d: BIC }), svg("g", { "clip-path": "url(#bic)" }, su), svg("path", { class: "l isilti", d: "M29 30l5 62" }), svg("path", { class: "l", d: BIC }));
  const kok = el("div", "fig bardak cizbardak", s);
  return { kok, ver(oran, kuru) { su.style.transform = `translateY(${(kuru ? 164 : 150 - sinirla(oran) * 124).toFixed(1)}px)`; kok.classList.toggle("dolu_", oran >= 1); } };
}

/** The moon of the night: the longer the sleep, the fuller; while the owner sleeps it breathes and says z. */
function gece() {
  const isik = svg("path", { class: "ayisik" }), z = [[84, 40, 11], [95, 26, 8], [104, 15, 6]].map(([x, y, b], i) => svg("path", { class: `l zzz z${i}`, d: `M${x} ${y}h${b}l-${b} ${b}h${b}` }));
  const s = svg("svg", { viewBox: "0 0 120 120", "aria-hidden": "true" }, svg("circle", { class: "aygolge", cx: 56, cy: 64, r: 44 }), isik, svg("g", { class: "krater_" }, svg("circle", { cx: 42, cy: 54, r: 6 }), svg("circle", { cx: 62, cy: 82, r: 8 }), svg("circle", { cx: 68, cy: 50, r: 4 })), ...z);
  const kok = el("div", "fig aydede_", s);
  return {
    kok,
    /** `oran`: how full, 0 to 1; `uyuyor`: whether the night is going on. */
    ver(oran, uyuyor) {
      const p = sinirla(oran, 0.12, 1), x = 44 * (1 - 2 * p);   // the inner edge of the light is half an ellipse
      isik.setAttribute("d", `M56 20A44 44 0 0 1 56 108A${Math.abs(x).toFixed(1)} 44 0 0 ${x > 0 ? 0 : 1} 56 20Z`);
      kok.classList.toggle("uyuyan", Boolean(uyuyor));
    },
  };
}

export const EK = {
  cizim(ad, sinif) {
    const once = ad.endsWith("-once"), temel = once ? ad.slice(0, -5) : ad;
    return ciz(Object.hasOwn(C, temel) ? temel : "is", sinif, once || ad.startsWith("bos-"));
  },
  bardak, gece,
};
