// Water: a gallery card whose cover fills up as the day's water is drunk.
import { dugme, el, kutu, say, secenek, sinirla, sutunlar, svg } from "./sahne-kit.js";

const TURLER = { water: ["Su", 5], tea: ["Çay", 2], coffee: ["Kahve", 1] };
const dalga = (h) => { let p = "M0 14"; for (let i = 0; i < 8; i++) p += `q50 ${i % 2 ? h : -h} 100 0`; return `${p}V1000H0Z`; };

export function sahne({ bas, soyle }) {
  let d = null, tur = "water";
  const katman = (sinif, h) => svg("svg", { viewBox: "0 0 800 1000", preserveAspectRatio: "none", class: sinif, "aria-hidden": "true" }, svg("path", { d: dalga(h) }));
  const su = el("div", "suyu", katman("arka", 13), katman("on", 10)), n = el("b"), hedef = el("span"), yuzde = el("span"), hafta = el("div", "sutunlar kisa");
  const kapak = el("div", "kapak sukap", su, el("div", "suyazi", el("div", "", n, hedef), yuzde), hafta);
  const miktar = [200, 330, 500].map((ml, i) => { const b = dugme("duz", `${ml} ml`); b.addEventListener("click", () => ic(d?.amounts?.[i] || ml, b)); return b; });
  const turler = el("div", "secimler dar"), baska = kutu("ml", "numeric"), ekle = dugme("duz", "Ekle");
  const ic = (ml, b) => bas(b, "add", { ml, kind: tur });
  const elle = () => (/^\s*\d{1,4}\s*$/.test(baska.value) ? ic(Number(baska.value), ekle).then((o) => { if (o) baska.value = ""; }) : soyle("Kutuya bir sayı yaz.", true));
  ekle.addEventListener("click", elle);
  baska.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  const kok = el("div", "sahne kart su", kapak, el("div", "eseric", el("div", "tuslar", ...miktar), el("div", "tuslar", turler, baska, ekle)));
  const turCiz = () => turler.replaceChildren(...d.kinds.filter((t) => TURLER[t]).map((t) => secenek(TURLER[t][0], t === tur, () => { tur = t; turCiz(); }, TURLER[t][1])));
  return {
    kok,
    ver(yeni) {
      d = yeni;
      const oran = d.goal ? d.total / d.goal : sinirla(d.total / 2500), enc = Math.max(d.goal || 0, ...(d.week || []).map((g) => g.ml), 1);
      if (!d.kinds.includes(tur)) tur = d.kinds[0];
      miktar.forEach((b, i) => { if (d.amounts?.[i]) b.textContent = `${d.amounts[i]} ml`; });
      su.style.setProperty("--s", sinirla(oran).toFixed(3));
      kapak.classList.toggle("tam", oran >= 1);
      n.textContent = say(d.total); hedef.textContent = d.goal ? ` / ${say(d.goal)} ml` : " ml"; yuzde.textContent = d.goal ? `%${Math.round(oran * 100)}` : "";
      sutunlar(hafta, (d.week || []).map((g, i, l) => ({ yazi: "", pay: g.ml / enc, sinif: i === l.length - 1 ? "on" : "", ad: `${g.date.slice(8)}.${g.date.slice(5, 7)}: ${say(g.ml)} ml` })));
      turCiz();
    },
  };
}
