// Water: a glass as tall as the person beside it, which fills up as the day's water is drunk.
import { EK, buyuk, cizim, dugme, el, kutu, on, say, secenek, sinirla, soz, sutunlar, svg } from "./sahne-kit.js";

const TURLER = { water: ["Su", 5], tea: ["Çay", 2], coffee: ["Kahve", 1] };
/** The glass; the water is in the drawing's own measures and shows only where the glass is (su-cam.webp). */
function camBardak() {
  const icilen = svg("g", { class: "icilen" }, svg("g", { class: "yalpa" }, svg("rect", { x: 40, y: 0, width: 420, height: 620 }), svg("ellipse", { cx: 248, cy: 0, rx: 116, ry: 12 }))), kok = el("div", "fig bardak", cizim("su-bos"), svg("svg", { viewBox: "0 0 376 536", class: "sucam", "aria-hidden": "true" }, icilen));
  return { kok, ver(oran, kuru) { icilen.style.setProperty("--s", oran.toFixed(3)); icilen.classList.toggle("kuru", kuru); } };
}
export function sahne({ bas, soyle }) {
  let d = null, tur = "water", once = null;
  const cam = (EK.bardak || camBardak)(), bardak = cam.kok;   // what fills up as the day's water is drunk
  const n = buyuk(), hedef = el("div", "alt"), hafta = el("div", "sutunlar kisa");
  const miktar = [200, 330, 500].map((ml, i) => { const b = dugme("dg", `${ml} ml`); b.addEventListener("click", () => ic(d?.amounts?.[i] || ml, b)); return b; });
  const turler = el("div", "secimler dar"), baska = kutu("ml", "numeric"), ekle = dugme("dg acik", "Ekle");
  const ic = (ml, b) => bas(b, "add", { ml, kind: tur });
  const elle = () => (/^\s*\d{1,4}\s*$/.test(baska.value) ? ic(Number(baska.value), ekle).then((o) => { if (o) baska.value = ""; }) : soyle("Kutuya bir sayı yaz.", true));
  ekle.addEventListener("click", elle);
  baska.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  const kok = on("mavi", null, el("div", "ortasi", el("div", "sol", n.kok, hedef, hafta), bardak), el("div", "tuslar", ...miktar), el("div", "tuslar alttus", turler, baska, ekle));
  kok.classList.add("sahne", "tam", "su");
  const turCiz = () => turler.replaceChildren(...d.kinds.filter((t) => TURLER[t]).map((t) => secenek(TURLER[t][0], t === tur, () => { tur = t; turCiz(); })));
  return {
    kok,
    ver(yeni) {
      d = yeni;
      const oran = d.goal ? d.total / d.goal : sinirla(d.total / 2500), enc = Math.max(d.goal || 0, ...(d.week || []).map((g) => g.ml), 1);
      if (!d.kinds.includes(tur)) tur = d.kinds[0];
      miktar.forEach((b, i) => { if (d.amounts?.[i]) b.textContent = `${d.amounts[i]} ml`; });
      cam.ver(sinirla(oran), !d.total);
      if (once !== null && d.total > once) { bardak.classList.remove("salla"); void bardak.offsetWidth; bardak.classList.add("salla"); }
      once = d.total;
      n.yaz(say(d.total), "ml"); hedef.textContent = d.goal ? soz(`Hedef ${say(d.goal)} ml`) : "";
      sutunlar(hafta, (d.week || []).map((g, i, l) => ({ yazi: "", pay: g.ml / enc, sinif: i === l.length - 1 ? "on" : "", ad: `${g.date.slice(8)}.${g.date.slice(5, 7)}: ${say(g.ml)} ml` })));
      turCiz();
    },
  };
}
