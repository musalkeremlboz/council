// The shopping list: how much is still to be taken, and to-dos; what is ticked today stays at the end, crossed out.
import { bosKapak, buyuk, cizim, el, on, tik, yeniSatir } from "./sahne-kit.js";

export function sahne({ bas }) {
  const n = buyuk(), alt = el("div", "alt"), liste = el("div", "satirlar market"), yeni = yeniSatir("Ne alınacak", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne", on("yesil", cizim("market"), n.kok, alt), liste, yeni);
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop;
      if (!bosKapak(kok, n, !d.items.length && !d.basket.length, "Alınacak bir şey yok")) n.yaz(d.items.length || "Tamam", d.items.length ? "ürün" : ""); alt.textContent = d.basket.length ? `${d.basket.length} alındı` : "";
      liste.replaceChildren(...d.items.map((i) => el("label", "satir", tik(false, `${i.name} alındı`, (b) => bas(b, "take", { item: i.id })), el("span", "isad tek", i.name), i.count > 1 && el("span", "soluk", `${i.count} adet`))),
        ...d.basket.map((i) => el("div", "satir bitti", tik(true), el("span", "isad tek", i.name))));
      liste.scrollTop = kay;
    },
  };
}
