// The cult look: a small devil in a crimson robe (drawn for this), wobbly black ink, bone, soot and crimson, candles, chalk marks,
// and habits as cards of fate that lie face down until the day is done.
import { TAU, el, resim, sinirla, svg } from "../sahne-kit.js";

const MURREK = "#1c1114";
/** Chalk marks; made up, they mean nothing. */
const ISARET = ["M0-11V11M-7-4H7M-5 4H5", "M-9 0A9 9 0 1 0 9 0A9 9 0 1 0-9 0M-7 7L8-8", "M-8 9L0-10 8 9M-5 2H5", "M-8-8L8 8M8-8L-8 8", "M0-10Q9 0 0 10Q-9 0 0-10M0-2V2", "M-9 6Q0-12 9 6M0-3V9M-4 9H4"];
export const isaret = (i, x, y, k = 1) => svg("path", { class: "isaret", d: ISARET[i % ISARET.length], transform: `translate(${x} ${y}) scale(${k})` });
/** Rays behind somebody. */
function isin(r0, r1, r2, n = 16) {
  let d = "";
  for (let i = 0; i < n; i++) { const a = i / n * TAU, e = TAU / n * 0.27, r = i % 2 ? r1 : r2, p = (q, u) => `${(Math.cos(u) * q).toFixed(1)} ${(Math.sin(u) * q).toFixed(1)}`; d += `M${p(r0, a - e)}L${p(r, a)}L${p(r0, a + e)}Z`; }
  return d;
}
const hale = () => svg("svg", { viewBox: "-100 -100 200 200", class: "hale", "aria-hidden": "true" }, svg("path", { class: "isin", d: isin(64, 80, 97) }), svg("circle", { class: "kure_", r: 66 }));

/** The two sides of a habit's card. */
const sirt = (sinif) => el("span", `fig sirt ${sinif}`, svg("svg", { viewBox: "-60 -75 120 150", preserveAspectRatio: "xMidYMid slice", "aria-hidden": "true" }, ...[[-42, -57], [0, -62], [42, -57], [-46, 0], [46, 0], [-42, 57], [0, 62], [42, 57]].map(([x, y], i) => isaret(i, x, y, 0.62))), resim("arka", "amblem"));
const yuz = (ad, sinif) => el("span", `fig yuzu ${sinif}`, hale(), resim(ad, "kisi"));

function kuyu() {   // the devil in the well: it comes up with the water
  const dalga = (y, sinif, k = 0) => svg("path", { class: sinif, d: `M${-90 - k} ${y}${Array.from({ length: 9 }, () => "q16-15 32 0t32 0").join("")}V700H-90Z` });
  const arka = svg("svg", { viewBox: "0 0 400 300", preserveAspectRatio: "xMidYMin slice", class: "dalgalar arkada", "aria-hidden": "true" }, dalga(9, "suarka", 31)), on_ = svg("svg", { viewBox: "0 0 400 300", preserveAspectRatio: "xMidYMin slice", class: "dalgalar onde", "aria-hidden": "true" }, dalga(20, "suon"), dalga(46, "sudip", 12));
  const kok = el("div", "fig bardak kuyu", el("div", "seviye", arka, resim("su", "yuzen"), on_));
  return { kok, ver(oran, kuru) { kok.style.setProperty("--s", sinirla(oran).toFixed(3)); kok.classList.toggle("kuru", kuru); } };
}

const KULAK = ["M-30-22Q-46-50-30-62Q-24-42-8-34ZM30-22Q46-50 30-62Q24-42 8-34Z", "M-24-28Q-38-76-20-80Q-5-76-9-34ZM24-28Q38-76 20-80Q5-76 9-34Z", "M-38-22A15 15 0 1 1-13-36ZM38-22A15 15 0 1 0 13-36Z", "M-20-32Q-34-60-52-56M20-32Q34-60 52-56M-36-51-45-67M36-51 45-67", "M-44-4Q-74-10-66 14Q-50 14-42 6ZM44-4Q74-10 66 14Q50 14 42 6Z", "M-14-36Q0-62 14-36Z"], POST = ["#5a4a4d", "#fff1dc", "#b9615a", "#a88f7c", "#8b7f86", "#3b2c31"];
/** A follower for each kind of spending: its eyelids sink as the money runs out. */
function murit(i, p) {
  const r = POST[i % 6], goz = (x) => svg("g", {}, svg("circle", { cx: x, cy: 2, r: 14, fill: "#fff6e8" }), svg("circle", { cx: x, cy: 4, r: 6, fill: MURREK, stroke: "none" }), svg("g", { "clip-path": `url(#kz${x})` }, svg("rect", { x: x - 18, y: -46 + 30 * sinirla(p), width: 36, height: 33, fill: r })));
  return el("span", "murit", svg("svg", { viewBox: "-64 -84 128 130", "aria-hidden": "true" }, svg("defs", {}, ...[-18, 18].map((x) => svg("clipPath", { id: `kz${x}` }, svg("circle", { cx: x, cy: 2, r: 14 })))),
    svg("path", { d: KULAK[i % 6], fill: i % 6 === 3 ? "none" : r }), svg("ellipse", { rx: 44, ry: 38, fill: r }), goz(-18), goz(18), svg("path", { d: p > 1 ? "M-8 28Q0 20 8 28" : "M-7 24Q0 30 7 24", fill: "none" })));
}

export const EK = {
  cizim: (ad, sinif) => (ad.endsWith("-once") ? sirt(sinif) : sinif === "iki" && document.body.dataset.w === "habit" ? yuz(ad, sinif) : null),
  bardak: kuyu, kalem: murit,
  on(k) {   // what lies behind the words and the devil: chalk marks, and rays around him
    const son = k.lastElementChild, var_ = son?.matches(".fig");
    k.prepend(el("div", "arkasi", svg("svg", { viewBox: "0 0 400 130", preserveAspectRatio: "xMaxYMid slice", class: "tebesir", "aria-hidden": "true" }, ...[[232, 26, 0, .9], [264, 92, 3, .7], [384, 30, 1, .8], [380, 100, 2, .8], [206, 62, 4, .6]].map(([x, y, i, q]) => isaret(i, x, y, q))), var_ && hale()));
  },
};
export function kur() {   // the hand that shakes a little: three ways, for edges that move when they are touched
  const f = (no, tohum) => svg("filter", { id: `kuzu-${no}`, x: "-4%", y: "-4%", width: "108%", height: "108%" }, svg("feTurbulence", { type: "fractalNoise", baseFrequency: 0.021, numOctaves: 2, seed: tohum }), svg("feDisplacementMap", { in: "SourceGraphic", scale: 6.5 }));
  const s = svg("svg", { width: 0, height: 0, style: "position:absolute", "aria-hidden": "true" }, f(1, 3), f(2, 11), f(3, 24));
  document.body.append(s);
}
