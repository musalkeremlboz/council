// The shopping list: to-dos; what is ticked today stays at the end, crossed out.
import { bos, dugme, el, kutu, sayiOku, tik, yanDugme, yazmaSatiri, yeniSatir } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const sik = el("div", "secimler sik"), tutar = kutu("Fişin toplamı", "decimal"), fis = yazmaSatiri([tutar], "Bütçeden düş", (b) => { const v = sayiOku(tutar.value); return v ? bas(b, "receipt", { amount: v }) : soyle("Tutarı yaz.", true); });
  const yan = el("div", "", yanDugme("Fiş", (v) => { fis.hidden = !v; yeni.hidden = v; if (v) tutar.focus(); }));
  fis.hidden = true;
  const liste = el("div", "satirlar market"), yeni = yeniSatir("Ne alınacak", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne", liste, sik, yeni, fis);
  return {
    kok, yan,
    ver(d) {
      const kay = liste.scrollTop;
      liste.replaceChildren(...d.items.map((i) => { const s = el("label", "satir", tik(false, `${i.name} alındı`, (b) => bas(b, "take", { item: i.id })), el("span", "isad tek", i.name), i.count > 1 && el("span", "soluk", `${i.count} adet`)); return s; }),
        ...d.basket.map((i) => el("div", "satir bitti", tik(true), el("span", "isad tek", i.name))));
      if (!d.items.length && !d.basket.length) liste.append(bos("sepet", "Alınacak bir şey yok"));
      liste.scrollTop = kay;
      sik.hidden = !d.often?.length || d.items.length + d.basket.length > 2;   // a long list needs the room itself
      sik.replaceChildren(...(d.often || []).slice(0, 5).map((ad) => { const b = dugme("sec", ad, `${ad} ekle`); b.addEventListener("click", () => bas(b, "add", { name: ad })); return b; }));
    },
  };
}
