// The shopping list: to-dos; what is ticked today stays at the end, crossed out.
import { bos, el, tik, yeniSatir } from "./sahne-kit.js";

export function sahne({ bas }) {
  const liste = el("div", "satirlar market"), yeni = yeniSatir("Ne alınacak", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne", liste, yeni);
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop;
      liste.replaceChildren(...d.items.map((i) => { const s = el("label", "satir", tik(false, `${i.name} alındı`, (b) => bas(b, "take", { item: i.id })), el("span", "isad tek", i.name), i.count > 1 && el("span", "soluk", `${i.count} adet`)); return s; }),
        ...d.basket.map((i) => el("div", "satir bitti", tik(true), el("span", "isad tek", i.name))));
      if (!d.items.length && !d.basket.length) liste.append(bos("sepet", "Alınacak bir şey yok"));
      liste.scrollTop = kay;
    },
  };
}
