// The memory: how many notes each project holds, as a bar chart, and what changed lately as a table.
import { bar, bos, dugme, el, etiket, gunAy, kutu, renkNo, say, simge } from "./sahne-kit.js";

export function sahne({ bas }) {
  const soru = kutu("Hafızada ara"), sil = dugme("hayalet simgeli", simge("carpi"), "aramayı kapat"), arama = el("div", "yeni arama", simge("ara"), soru, sil);
  let son = null, ariyor = false;
  soru.type = "search"; soru.maxLength = 80; sil.hidden = true;
  soru.addEventListener("keydown", async (e) => { if (e.key !== "Enter" || soru.value.trim().length < 2) return; ariyor = true; await bas(sil, "search", { query: soru.value.trim() }); });
  sil.addEventListener("click", () => { ariyor = false; soru.value = ""; ciz(son); });
  const sayilar = el("div", "sayilar"), projeler = el("div", "projeler"), liste = el("div", "satirlar notlar"), kok = el("div", "sahne hafiza", el("div", "hafsol", sayilar, projeler), el("div", "notsutun", arama, liste));
  function ciz(d) {
    sil.hidden = !ariyor; kok.classList.toggle("bulundu", ariyor);
    if (ariyor && d.hits) return liste.replaceChildren(...(d.hits.length ? d.hits.map((x) => el("div", "satir bulgu", el("div", "isyazi", el("span", "adet", el("span", "isad tek", x.name), x.project && etiket(x.project)), el("span", "soluk", x.text)))) : [bos("ara", "Bulunamadı")]));
    if (ariyor) return;   // a look in between leaves what was found where it is
    son = d;
    const enc = Math.max(1, ...d.projects.map((p) => p.count));
    sayilar.replaceChildren(...[[d.total, "not"], [d.skills, "beceri"], [d.rules, "kural"]].map(([n, y]) => el("div", "", el("b", "", say(n)), el("span", "soluk", y))));
    projeler.replaceChildren(...d.projects.slice(0, 6).map((p) => { const b = bar(p.count / enc, `e${renkNo(p.name)}`); return el("div", "proje", el("span", "tek", p.name), b, el("span", "soluk", String(p.count))); }));
    liste.replaceChildren(...d.notes.slice(0, 18).map((n) => { const s = el("div", "satir", el("span", "tek ad", n.name), n.project && etiket(n.project), el("span", "soluk", gunAy(n.date))); s.title = n.name; return s; }));
  }
  return { kok, ver(d) { if (!d.hits) son = d; ciz(d); } };
}
