// What is under way: one column of a board, a card for each.
import { bos, dugme, el, etiket, simge } from "./sahne-kit.js";
import { kalan } from "./sahne-bekleyen.js";

export function sahne({ bas }) {
  const say = el("span", "soluk"), kartlar = el("div", "kartlar"), kok = el("div", "sahne sutun e5z", el("div", "sutbas", el("span", "et durum e5", "Sürüyor"), say), kartlar);
  return {
    kok,
    ver(d) {
      const kay = kartlar.scrollTop;
      say.textContent = d.tasks.length || "";
      kartlar.replaceChildren(...d.tasks.map((t) => {
        const b = dugme("bitir", simge("tik"), `${t.name} bitti`), k = el("div", "iskart", el("div", "isad", t.name), t.next && el("div", "soluk", t.next), el("div", "isyan", t.area && etiket(t.area), kalan(t.days), t.still >= 7 && etiket(`${t.still} gündür duruyor`, 2)), b);
        b.title = "Bitti"; b.append("Bitti");
        b.addEventListener("click", () => bas(b, "done", { task: t.id }));
        return k;
      }));
      if (!d.tasks.length) kartlar.append(bos("oynat", "Süren iş yok"));
      kartlar.scrollTop = kay;
    },
  };
}
