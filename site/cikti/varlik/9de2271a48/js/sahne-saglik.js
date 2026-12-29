// Health: the last weight on the cover, the earlier ones as a line chart, the other measures beside it. The numbers get no goal,
// praise or blame.
import { bosKapak, buyuk, cizim, dugme, el, gunAy, gunParca, kutu, on, sinirla, svg } from "./sahne-kit.js";

export const yaz1 = (v) => v.toFixed(1).replace(".", ",");
const EN = 340, BOY = 120;

/** Points of a line chart: x by the day, y between the least and the most with some air around them. */
export function noktalar(olcum) {
  const g = olcum.map((o) => Date.UTC(...gunParca(o.date)) / 86400000), v = olcum.map((o) => o.value), a = Math.min(...v), b = Math.max(...v), pay = Math.max(1, (b - a) * 0.25), ilk = g[0], son = g.at(-1);
  return olcum.map((o, i) => [son === ilk ? EN / 2 : 6 + (g[i] - ilk) / (son - ilk) * (EN - 12), BOY - 6 - (o.value - a + pay) / (b - a + 2 * pay) * (BOY - 12)]);
}

export function sahne({ bas, soyle }) {
  const n = buyuk(), alt = el("div", "alt"), graf = el("div", "cizgigraf"), kilo = kutu("Kilo", "decimal"), yaz = dugme("dg", "Yaz");
  async function yazdir() {
    const x = Number(kilo.value.trim().replace(",", "."));
    if (!(x >= 20 && x <= 400)) return soyle("Kiloyu 82,4 gibi yaz.", true);
    if (await bas(yaz, "weight", { value: Math.round(x * 10) / 10 })) kilo.value = "";
  }
  yaz.addEventListener("click", yazdir);
  kilo.addEventListener("keydown", (e) => { if (e.key === "Enter") yazdir(); });
  const kok = el("div", "sahne saglik", on("pembe", cizim("saglik"), n.kok, alt), graf, el("div", "tuslar", kilo, yaz));
  return {
    kok,
    ver(d) {
      const o = d.weight, son = o.at(-1);
      if (!bosKapak(kok, n, !son, "Henüz ölçüm yok")) n.yaz(yaz1(son.value), "kg");
      alt.replaceChildren(...[son && gunAy(son.date), ...d.others.slice(0, 2).map((x) => `${x.name} ${String(x.value).replace(".", ",")}${x.unit ? ` ${x.unit}` : ""}`)].filter(Boolean).map((x) => el("div", "tek", x)));
      if (!o.length) graf.replaceChildren();
      else {
        const p = noktalar(o), yol = p.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("");
        graf.replaceChildren(svg("svg", { viewBox: `0 0 ${EN} ${BOY}`, preserveAspectRatio: "none", role: "img", "aria-label": `Son ${o.length} ölçüm, en yenisi ${yaz1(son.value)} kg` }, ...[0.25, 0.5, 0.75].map((k) => svg("path", { class: "izgara", d: `M0 ${BOY * k}H${EN}` })), svg("path", { class: "dolgu", d: `${yol}L${p.at(-1)[0].toFixed(1)} ${BOY}L${p[0][0].toFixed(1)} ${BOY}Z` }), svg("path", { class: "cizgi", d: yol })),
          ...p.map(([x, y], i) => { const s = el("i", i === p.length - 1 ? "son" : ""); s.style.left = `${sinirla(x / EN) * 100}%`; s.style.top = `${sinirla(y / BOY) * 100}%`; s.title = `${gunAy(o[i].date)}: ${yaz1(o[i].value)} kg`; return s; }));
      }
    },
  };
}
