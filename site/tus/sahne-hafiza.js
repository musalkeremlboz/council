// The memory: how much it holds on the cover, how many notes each project has as bars, and what changed lately as rows.
import { bar, buyuk, cizim, el, etiket, gunAy, on, renkNo, say } from "./sahne-kit.js";

export function sahne() {
  const n = buyuk(), alt = el("div", "alt"), projeler = el("div", "projeler"), liste = el("div", "satirlar notlar"), kok = el("div", "sahne genis hafiza", on("mor", cizim("hafiza"), n.kok, alt), el("div", "govde", projeler, liste));
  return {
    kok,
    ver(d) {
      const enc = Math.max(1, ...d.projects.map((p) => p.count));
      n.yaz(say(d.total), "not"); alt.textContent = `${say(d.skills)} beceri, ${say(d.rules)} kural`;
      projeler.replaceChildren(...d.projects.slice(0, 7).map((p) => el("div", `proje e${renkNo(p.name)}`, el("span", "tek", p.name), bar(p.count / enc), el("span", "sayi", String(p.count)))));
      liste.replaceChildren(...d.notes.slice(0, 18).map((x) => { const s = el("div", "satir", el("span", "tek ad", x.name), x.project && etiket(x.project), el("span", "soluk", gunAy(x.date))); s.title = x.name; return s; }));
    },
  };
}
