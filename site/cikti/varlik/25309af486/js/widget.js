// Small widgets for a Notion page (an embed): flat tiles with the drawings of the button panels.
// ?w=saat | gezegen | ay | yil | geri-sayim&tarih=YYYY-AA-GG&ad=... | telefon&tarih=...&ad=...
// Everything is worked out in the visitor's browser; the page only asks which look it has (tema.js, by giris.js), whether there
// is a newer version of itself (tazele.js) and, for a clock that has a key, how the weather is (hava.js).
import { EK, bar, buyuk, cizim, el, on, svg } from "./sahne-kit.js";   // of the button panels; the site puts both in one folder
import { TEMALAR, tema } from "./tema.js";
import { hava, havaBak } from "./hava.js";
import { ay, aydinlik, kalanGun, yil, yildizlar } from "./zaman.js";

const iki = (x) => String(x).padStart(2, "0");
const uzun = (d) => d.toLocaleDateString("tr-TR", { day: "numeric", month: "long", weekday: "long" });
const saati = (d) => `${iki(d.getHours())}:${iki(d.getMinutes())}`;
const yazi = (sinif, ...ic) => el("div", sinif, ...ic);

/** A tile: its colour, its drawing, its words. */
const kare = (renk, resim, ...ic) => { const k = on(renk, resim, ...ic); k.classList.add("kare"); return k; };

/** A clock that shows the time, when the look draws one with hands. */
function kadran(d) {
  const c = cizim("saat"), dk = d.getMinutes();
  for (const [kol, tur] of [[".akrep", (d.getHours() % 12 + dk / 60) / 12], [".yelkovan", dk / 60]]) { const k = c.querySelector?.(kol); if (k) k.style.transform = `rotate(${tur.toFixed(4)}turn)`; }
  return c;
}

const CIZ = {
  gezegen(kok, simdi, secim, ilk) {   // a planet with a ring and a small moon that goes round it; only the stars around it blink. A look can put somebody on it.
    if (EK.gezegen) return EK.gezegen(kok, simdi, secim, ilk);
    const en = innerWidth, boy = innerHeight, no = `${en}x${boy}`;
    if (!ilk && kok.dataset.no === no) return;
    kok.dataset.no = no;
    const dar = en < 560, r = Math.min(boy * 0.29, en * 0.14), cx = dar ? en * 0.46 : en * 0.48, cy = boy * (TEMALAR[tema()].resim ? 0.66 : 0.54), k = Math.max(2.2, r * 0.045);
    const halka = (sinif, q, onde) => svg("path", { class: sinif, "stroke-width": q, d: `M${-r * 1.78} 0A${r * 1.78} ${r * 0.46} 0 0 ${onde ? 0 : 1} ${r * 1.78} 0` });
    const cift = (onde) => svg("g", { transform: "rotate(-14)" }, halka("kenar", r * 0.2 + k * 2, onde), halka("halka", r * 0.2, onde));
    const serit = (y, h, sinif) => svg("path", { class: sinif, d: `M${-r * 4} ${y * r}${Array.from({ length: 8 }, (_, i) => `q${r / 4} ${(i % 2 ? 1 : -1) * h * r} ${r / 2} 0t${r / 2} 0`).join("")}V${(y + 0.2) * r}${Array.from({ length: 8 }, (_, i) => `q${-r / 4} ${(i % 2 ? 1 : -1) * h * r} ${-r / 2} 0t${-r / 2} 0`).join("")}Z` });
    const kure = svg("g", {}, svg("g", { "clip-path": "url(#kure)" }, svg("circle", { r, class: "kure" }), svg("g", { transform: "rotate(-14)" }, svg("g", { class: "donen", style: `--r:${r}px` }, serit(-0.62, 0.05, "acik"), serit(-0.12, 0.07, "koyu"), serit(0.42, 0.06, "acik")))), svg("circle", { r, class: "cevre", "stroke-width": k }));
    const kisi = TEMALAR[tema()].resim ? cizim("gezegen", "olta") : null, h = kisi ? Math.min(r * 1.7, (cy - r - 5) / 0.63) : 0;   // sits on the top of the planet
    if (kisi) kisi.style.cssText = `height: ${h}px; left: ${cx - h * 0.73}px; top: ${cy - r - h * 0.63}px`;
    const uydu = (sinif) => kisi ? [] : [svg("g", { transform: "rotate(-14)" }, svg("g", { class: `uydu ${sinif}` }, svg("circle", { r: r * 0.17, class: "kure" }), svg("circle", { r: r * 0.17, class: "cevre", "stroke-width": k })))];
    kok.style.setProperty("--ux", `${r * 2.15}px`); kok.style.setProperty("--uy", `${r * 0.56}px`);
    const s = svg("svg", { viewBox: `${-cx} ${-cy} ${en} ${boy}`, role: "img", "aria-label": "Halkalı gezegen" }, svg("defs", {}, svg("clipPath", { id: "kure" }, svg("circle", { r }))),
      ...yildizlar(dar ? 14 : 26, r, en).filter(([x, y]) => y > -cy + 8 && y < boy - cy - 8 && !(Math.abs(x + h * 0.2) < h * 0.62 && y < -r * 0.6)).map(([x, y, q, g], i) => svg("path", { class: `yildiz y${i % 3}`, style: `animation-delay:${-g}s`, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${(q * 1.5).toFixed(2)})`, d: "M0-4.200C.5-1 1-.5 4.200 0 1 .5.5 1 0 4.200-.5 1-1 .5-4.200 0-1-.5-.5-1 0-4.200Z" })),
      ...uydu("geride"), cift(false), kure, cift(true), ...uydu("onde"));
    kok.replaceChildren(...[s, kisi].filter(Boolean));
  },
  saat(kok, simdi) {
    kok.replaceChildren(kare("sari", kadran(simdi), yazi("dev", saati(simdi)), yazi("alt guclu", simdi.toLocaleDateString("tr-TR", { day: "numeric", month: "long", ...(hava.yazi ? { weekday: "short" } : {}) })), yazi("alt", hava.yazi || simdi.toLocaleDateString("tr-TR", { weekday: "long" })), hava.yuruyus && yazi("alt", hava.yuruyus)));
  },
  ay(kok, simdi) {   // the moon as it is tonight, and someone who looks at it
    const a = ay(simdi), s = svg("svg", { viewBox: "-54 -54 108 108", class: "aydede", "aria-hidden": "true" }, svg("defs", {}, svg("clipPath", { id: "isik" }, svg("path", { d: aydinlik(a.p, 48) }))), svg("circle", { r: 48, class: "karanlik" }),
      svg("g", { "clip-path": "url(#isik)" }, svg("circle", { r: 48, class: "aydinlik" }), ...[[-16, -18, 11], [20, 4, 14], [-22, 18, 8], [0, 30, 9], [12, -28, 5]].map(([cx, cy, r]) => svg("circle", { cx, cy, r, class: "krater" }))), svg("circle", { r: 48, class: "cevre" }));
    kok.replaceChildren(kare("gece", EK.kamer ? EK.kamer(simdi) : cizim("ay"), !EK.kamer && s, el("div", "ayyazi", yazi("ad", a.ad), yazi("alt", a.dolunay ? `Dolunaya ${a.dolunay} gün` : "Bu gece dolunay"))));
  },
  yil(kok, simdi) {
    const p = yil(simdi), n = kalanGun(simdi, `${simdi.getFullYear() + 1}-01-01`);
    kok.replaceChildren(kare("yesil", cizim("yil"), yazi("ad", `${simdi.getFullYear()}, %${Math.floor(p * 100)}`), yazi("alt", `Yeni yıla ${n} gün`), el("div", "aylar", ...Array.from({ length: 12 }, (_, i) => bar(p * 12 - i)))));
  },
  "geri-sayim"(kok, simdi, secim) {
    const n = kalanGun(simdi, secim.tarih), ad = (secim.ad || "").slice(0, 40);
    if (n === null) return kok.replaceChildren(yazi("alt", "Tarih yok: &tarih=2030-01-31"));
    const [y, a, g] = secim.tarih.split("-").map(Number), b = buyuk();
    b.yaz(n > 0 ? n : n === 0 ? "Bugün" : "Geçti", n > 0 ? "gün" : "");
    kok.replaceChildren(kare("mor", cizim("geri-sayim"), yazi("ad", ad), b.kok, yazi("alt", uzun(new Date(y, a - 1, g, 12)))));
  },
  telefon(kok, simdi, secim) {   // clock, date, countdown, moon and year in one block, for a narrow page
    const n = kalanGun(simdi, secim.tarih), p = yil(simdi), a = ay(simdi), satir = (ad, deger) => el("div", "tsatir", el("span", "", ad), el("b", "", deger));
    kok.replaceChildren(kare("mavi", kadran(simdi), yazi("dev", saati(simdi)), yazi("alt guclu", uzun(simdi)),
      el("div", "tsatirlar", hava.yazi && satir(hava.yuruyus || "Hava", hava.yazi), n !== null && n >= 0 && satir((secim.ad || "Kalan").slice(0, 24), n ? `${n} gün` : "Bugün"), satir(a.ad, a.dolunay ? `Dolunaya ${a.dolunay} gün` : "Dolunay"), !hava.yazi && satir(String(simdi.getFullYear()), `%${Math.floor(p * 100)}`))));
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
  import("./tazele.js").then((m) => m.tazele());
  document.addEventListener("visibilitychange", ciz);
  setInterval(() => { if (!document.hidden) ciz(); }, 1000);
}

baslat(document.getElementById("widget"));
