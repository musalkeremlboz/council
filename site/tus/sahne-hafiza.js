// The memory: how much it holds on the cover, how many notes each project has as bars, and what changed lately as rows.
import { bar, buyuk, cizim, dugme, el, etiket, gunAy, kutu, on, renkNo, say, simge } from "./sahne-kit.js";

export function sahne({ bas }) {
  const soru = kutu("Hafızada ara"), sil = dugme("hayalet simgeli", simge("carpi"), "aramayı kapat"), arama = el("div", "yeni arama", simge("ara"), soru, sil);
  let son = null, ariyor = false;
  soru.type = "search"; soru.maxLength = 80; sil.hidden = true;
  soru.addEventListener("keydown", async (e) => { if (e.key !== "Enter" || soru.value.trim().length < 2) return; ariyor = true; await bas(sil, "search", { query: soru.value.trim() }); });
  sil.addEventListener("click", () => { ariyor = false; soru.value = ""; ciz(son); });
  const n = buyuk(), alt = el("div", "alt"), projeler = el("div", "projeler"), liste = el("div", "satirlar notlar"), kok = el("div", "sahne genis hafiza", on("mor", cizim("hafiza"), n.kok, alt), el("div", "govde", projeler, el("div", "notsutun", arama, liste)));
  function ciz(d) {
    sil.hidden = !ariyor; kok.classList.toggle("bulundu", ariyor);
    if (ariyor && d.hits) return liste.replaceChildren(...(d.hits.length ? d.hits.map((x) => el("div", "satir bulgu", el("div", "isyazi", el("span", "isad", x.name, x.project && etiket(x.project)), el("span", "soluk", x.text)))) : [el("div", "bosyazi", "Bulunamadı")]));
    if (ariyor) return;   // a look in between leaves what was found where it is
    son = d;
    const enc = Math.max(1, ...d.projects.map((p) => p.count));
    n.yaz(say(d.total), "not"); alt.textContent = `${say(d.skills)} beceri, ${say(d.rules)} kural`;
    projeler.replaceChildren(...d.projects.slice(0, 7).map((p) => el("div", `proje e${renkNo(p.name)}`, el("span", "tek", p.name), bar(p.count / enc), el("span", "sayi", String(p.count)))));
    liste.replaceChildren(...d.notes.slice(0, 18).map((x) => { const s = el("div", "satir", el("span", "tek ad", x.name), x.project && etiket(x.project), el("span", "soluk", gunAy(x.date))); s.title = x.name; return s; }));
  }
  return { kok, ver(d) { if (!d.hits) son = d; ciz(d); } };
}
