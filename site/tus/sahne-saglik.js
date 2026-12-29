// Health: the last weight on the cover, the earlier ones as a line chart, the other measures beside it. The numbers get no goal,
// praise or blame.
import { bosKapak, buyuk, cizim, dugme, el, gunAy, gunParca, kutu, on, sayiOku, sinirla, svg, yanDugme, yazmaSatiri } from "./sahne-kit.js";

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
  // results of a laboratory: each beside the one before it
  const liste = el("div", "satirlar tahliller"), neyi = kutu("Tahlil"), kac = kutu("Sonuç", "decimal"), birim = kutu("Birim"), kiloSatir = el("div", "tuslar", kilo, yaz);
  const tahlil = yazmaSatiri([neyi, kac, birim], "Yaz", (b) => { const v = sayiOku(kac.value), ad = neyi.value.trim(); return !ad ? soyle("Tahlilin adını yaz.", true) : v === null ? soyle("Sonucu 12,5 gibi yaz.", true) : bas(b, "lab", { name: ad, value: v, ...(birim.value.trim() ? { unit: birim.value.trim() } : {}) }); });
  const yan = el("div", "", yanDugme("Tahliller", (v) => { liste.hidden = tahlil.hidden = !v; graf.hidden = kiloSatir.hidden = v; kok.classList.toggle("tahlilde", v); }));
  liste.hidden = tahlil.hidden = true; neyi.maxLength = 40; birim.maxLength = 12;
  const kok = el("div", "sahne saglik", on("pembe", cizim("saglik"), n.kok, alt), graf, liste, kiloSatir, tahlil), ondalik = (v) => String(v).replace(".", ",");
  return {
    kok, yan,
    ver(d) {
      liste.replaceChildren(...(d.others.length ? d.others.map((x) => el("div", "satir", el("div", "isyazi", el("span", "isad", x.name), el("span", "soluk", x.before ? `${gunAy(x.before.date)}: ${ondalik(x.before.value)}` : gunAy(x.date))), el("div", "tutar", el("b", "", ondalik(x.value)), el("span", "soluk", x.unit || "")))) : [el("div", "bosyazi", "Henüz tahlil yok")]));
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
