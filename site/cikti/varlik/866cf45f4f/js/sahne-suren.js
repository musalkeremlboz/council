// What is under way: how many are in the air, and a row for each with a button that ends it.
import { bosKapak, buyuk, dugme, el, etiket, ikili, on, simge } from "./sahne-kit.js";
import { kalan } from "./sahne-bekleyen.js";

export function sahne({ bas }) {
  const n = buyuk(), resim = ikili("suren", "bos"), liste = el("ul", "liste"), kok = el("div", "sahne", on("mavi", resim.kok, n.kok), liste);
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop;
      if (!bosKapak(kok, n, !d.tasks.length, "Süren iş yok")) n.yaz(d.tasks.length, "iş sürüyor"); resim.v(!d.tasks.length);
      liste.replaceChildren(...d.tasks.map((t) => {
        const b = dugme("bitir", simge("tik"), `${t.name} bitti`);
        b.append("Bitti");
        b.addEventListener("click", () => bas(b, "done", { task: t.id }));
        return el("li", "satir", el("div", "isyazi", el("div", "adet", el("span", "isad tek", t.name), t.area && etiket(t.area), kalan(t.days)), (t.still >= 7 || t.next) && el("span", "soluk", t.still >= 7 && el("b", "durdu", `${t.still} gündür duruyor`), t.still >= 7 && t.next ? ", " : "", t.next)), b);
      }));
      liste.scrollTop = kay;
    },
  };
}
