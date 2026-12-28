// The memory: how many notes each project holds, as a bar chart, and what changed lately as a table.
import { bar, el, etiket, gunAy, renkNo, say } from "./sahne-kit.js";

export function sahne() {
  const sayilar = el("div", "sayilar"), projeler = el("div", "projeler"), liste = el("div", "satirlar notlar"), kok = el("div", "sahne hafiza", el("div", "hafsol", sayilar, projeler), liste);
  return {
    kok,
    ver(d) {
      const enc = Math.max(1, ...d.projects.map((p) => p.count));
      sayilar.replaceChildren(...[[d.total, "not"], [d.skills, "beceri"], [d.rules, "kural"]].map(([n, y]) => el("div", "", el("b", "", say(n)), el("span", "soluk", y))));
      projeler.replaceChildren(...d.projects.slice(0, 6).map((p) => { const b = bar(p.count / enc, `e${renkNo(p.name)}`); return el("div", "proje", el("span", "tek", p.name), b, el("span", "soluk", String(p.count))); }));
      liste.replaceChildren(...d.notes.slice(0, 18).map((n) => { const s = el("div", "satir", el("span", "tek ad", n.name), n.project && etiket(n.project), el("span", "soluk", gunAy(n.date))); s.title = n.name; return s; }));
    },
  };
}
