// Small widgets for a Notion page (an embed), in Notion's visual language.
// ?w=saat | gezegen | ay | yil | geri-sayim&tarih=YYYY-AA-GG&ad=... | telefon&tarih=...&ad=...
// Everything is worked out in the visitor's browser: nothing is sent, nothing is stored. Now and then the page asks
// whether there is a newer version of itself (tazele.js).
import { alan, bar, el, simge, svg } from "./sahne-kit.js";   // of the button panels; the site puts both in one folder
import { hava, havaBak } from "../hava.js";
import { ay, aydinlik, kalanGun, yil, yildizlar } from "./zaman.js";

const iki = (x) => String(x).padStart(2, "0");
const uzun = (d) => d.toLocaleDateString("tr-TR", { day: "numeric", month: "long", weekday: "long" });
const yazi = (sinif, ...ic) => el("div", sinif, ...ic);

const CIZ = {
  gezegen(kok, simdi, secim, ilk) {
    const en = innerWidth, boy = innerHeight, no = `${en}x${boy}`;
    if (!ilk && kok.dataset.no === no) return;
    kok.dataset.no = no;
    const r = Math.min(boy * 0.29, en * 0.14), halka = (sinif, k, d) => svg("path", { class: sinif, "stroke-width": r * 0.13 * (d || 1), d: k ? `M${-r * 1.72} 0A${r * 1.72} ${r * 0.5} 0 0 0 ${r * 1.72} 0` : `M${-r * 1.72} 0A${r * 1.72} ${r * 0.5} 0 0 1 ${r * 1.72} 0` });
    const ince = (sinif, k) => svg("path", { class: sinif, "stroke-width": r * 0.045, d: `M${-r * 1.96} 0A${r * 1.96} ${r * 0.57} 0 0 ${k ? 0 : 1} ${r * 1.96} 0` });
    const serit = (y, h, sinif) => svg("path", { class: sinif, d: `M${-r * 4} ${y * r}${Array.from({ length: 8 }, (_, i) => `q${r / 4} ${(i % 2 ? 1 : -1) * h * r} ${r / 2} 0t${r / 2} 0`).join("")}V${(y + 0.21) * r}${Array.from({ length: 8 }, (_, i) => `q${-r / 4} ${(i % 2 ? 1 : -1) * h * r} ${-r / 2} 0t${-r / 2} 0`).join("")}Z` });
    const govde = svg("g", { "clip-path": "url(#kure)" }, svg("circle", { r, class: "kure" }), svg("g", { class: "donen", style: `--r:${r}px` }, serit(-0.62, 0.05, "acik"), serit(-0.2, 0.07, "koyu"), serit(0.3, 0.06, "acik"), serit(0.66, 0.04, "koyu")), svg("path", { class: "golge", d: `M0 ${-r}A${r} ${r} 0 0 1 0 ${r}A${r * 1.25} ${r * 1.25} 0 0 0 ${r * 0.62} ${-r * 0.79}A${r} ${r} 0 0 0 0 ${-r}Z` }));
    const ay_ = svg("circle", { r: r * 0.12, class: "uydu" });
    ay_.append(svg("animateMotion", { dur: "26s", repeatCount: "indefinite", path: `M${-r * 2.5} 0A${r * 2.5} ${r * 0.74} 0 0 1 ${r * 2.5} 0A${r * 2.5} ${r * 0.74} 0 0 1 ${-r * 2.5} 0` }));
    const s = svg("svg", { viewBox: `${-en / 2} ${-boy / 2} ${en} ${boy}`, role: "img", "aria-label": "Halkalı gezegen" }, svg("defs", {}, svg("clipPath", { id: "kure" }, svg("circle", { r }))),
      ...yildizlar(en < 500 ? 20 : 34, r, en).map(([x, y, q, g]) => svg("path", { class: "yildiz", style: `animation-delay:${-g}s`, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${q})`, d: "M0-3.200C.3-.7.7-.3 3.200 0 .7.3.3.7 0 3.200-.3.7-.7.3-3.200 0-.7-.3-.3-.7 0-3.200Z" })),
      svg("g", { transform: "rotate(-17)" }, ay_, halka("halka arka", false), ince("ince arka", false)), svg("g", { transform: "rotate(-17)" }, govde), svg("g", { transform: "rotate(-17)" }, halka("halka", true), ince("ince", true)));
    kok.replaceChildren(s);
  },
  saat(kok, simdi) {
    kok.classList.toggle("havali", Boolean(hava.yazi));
    kok.replaceChildren(yazi("dev", `${iki(simdi.getHours())}:${iki(simdi.getMinutes())}`), yazi("soluk", uzun(simdi)), ...(hava.yazi ? [yazi("hava", el("span", "", hava.yazi), hava.yuruyus ? el("span", "soluk", hava.yuruyus) : "")] : []));
  },
  ay(kok, simdi) {
    const a = ay(simdi), s = svg("svg", { viewBox: "-52 -52 104 104", class: "ay", "aria-hidden": "true" }, svg("defs", {}, svg("clipPath", { id: "isik" }, svg("path", { d: aydinlik(a.p, 48) }))), svg("circle", { r: 48, class: "karanlik" }),
      svg("g", { "clip-path": "url(#isik)" }, svg("circle", { r: 48, class: "aydinlik" }), ...[[-16, -18, 11], [14, -26, 6], [20, 4, 14], [-22, 16, 8], [-2, 28, 10], [2, -2, 5], [32, -18, 4]].map(([cx, cy, r]) => svg("circle", { cx, cy, r, class: "krater" }))));
    kok.replaceChildren(s, el("div", "", yazi("ad", a.ad), yazi("soluk", a.dolunay ? `Dolunaya ${a.dolunay} gün` : "Bu gece dolunay")));
  },
  yil(kok, simdi) {
    const p = yil(simdi), n = kalanGun(simdi, `${simdi.getFullYear() + 1}-01-01`);
    kok.replaceChildren(yazi("ikiuc", el("b", "", String(simdi.getFullYear())), el("span", "", `%${Math.floor(p * 100)}`)), el("div", "aylar", ...Array.from({ length: 12 }, (_, i) => bar(p * 12 - i))), yazi("soluk", `Yeni yıla ${n} gün`));
  },
  "geri-sayim"(kok, simdi, secim) {
    const n = kalanGun(simdi, secim.tarih), ad = (secim.ad || "").slice(0, 40);
    if (n === null) return kok.replaceChildren(yazi("soluk", "Tarih yok: &tarih=2030-01-31"));
    const [y, a, g] = secim.tarih.split("-").map(Number);
    kok.replaceChildren(el("div", "bilgi", el("div", "ad", simge("bayrak"), el("span", "", ad)), el("div", "dev", n > 0 ? String(n) : n === 0 ? "Bugün" : "Geçti", n > 0 ? el("small", "", "gün kaldı") : ""), yazi("soluk", uzun(new Date(y, a - 1, g, 12)))));
  },
  telefon(kok, simdi, secim) {   // clock, date, countdown, moon and year in one block, for a narrow page
    const n = kalanGun(simdi, secim.tarih), p = yil(simdi), a = ay(simdi);
    kok.replaceChildren(yazi("ikiuc", el("span", "dev", `${iki(simdi.getHours())}:${iki(simdi.getMinutes())}`), el("span", "soluk", uzun(simdi))),
      el("div", "alanlar", n !== null && n >= 0 && alan("bayrak", (secim.ad || "Kalan").slice(0, 24), n ? `${n} gün` : "Bugün"), hava.yazi ? alan("gunes", hava.yuruyus || "Hava", hava.yazi) : null, alan("ay", "Ay", a.ad, el("span", "soluk", a.dolunay ? `dolunaya ${a.dolunay} gün` : "")), hava.yazi ? null : alan("takvim", String(simdi.getFullYear()), bar(p), el("span", "", `%${Math.floor(p * 100)}`))));
  },
};

function baslat(kok) {
  const secim = Object.fromEntries(new URLSearchParams(location.search)), w = Object.hasOwn(CIZ, secim.w || "") ? secim.w : "saat";
  let son = "";
  kok.dataset.ad = w;
  function ciz() {
    const simdi = new Date(), no = `${Math.floor(simdi / 60000)}|${innerWidth}|${innerHeight}`;   // nothing here changes within a minute
    if (no === son) return;
    CIZ[w](kok, simdi, secim, !son);
    son = no;
  }
  ciz();
  addEventListener("resize", ciz);
  if (["saat", "telefon"].includes(w)) havaBak(() => { son = ""; ciz(); });
  import("../tazele.js").then((m) => m.tazele());
  document.addEventListener("visibilitychange", ciz);
  setInterval(() => { if (!document.hidden) ciz(); }, 1000);
}

baslat(document.getElementById("widget"));
