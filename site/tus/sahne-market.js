// The shopping list: how much is still to be taken, and to-dos; what is ticked today stays at the end, crossed out.
import { bosKapak, buyuk, cizim, dugme, el, kutu, on, sayiOku, tik, yanDugme, yazmaSatiri, yeniSatir } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const sik = el("div", "secimler sik_"), tutar = kutu("Fişin toplamı", "decimal"), fis = yazmaSatiri([tutar], "Bütçeden düş", (b) => { const v = sayiOku(tutar.value); return v ? bas(b, "receipt", { amount: v }) : soyle("Tutarı yaz.", true); });
  const yan = el("div", "", yanDugme("Fiş", (v) => { fis.hidden = !v; yeni.hidden = v; if (v) tutar.focus(); }));
  fis.hidden = true;
  const n = buyuk(), alt = el("div", "alt"), liste = el("div", "satirlar market"), yeni = yeniSatir("Ne alınacak", (ad, b) => bas(b, "add", { name: ad })), kok = el("div", "sahne", on("yesil", cizim("market"), n.kok, alt), liste, sik, yeni, fis);
  return {
    kok, yan,
    ver(d) {
      const kay = liste.scrollTop;
      if (!bosKapak(kok, n, !d.items.length && !d.basket.length, "Alınacak bir şey yok")) n.yaz(d.items.length || "Tamam", d.items.length ? "ürün" : ""); alt.textContent = d.basket.length ? `${d.basket.length} alındı` : "";
      liste.replaceChildren(...d.items.map((i) => el("label", "satir", tik(false, `${i.name} alındı`, (b) => bas(b, "take", { item: i.id })), el("span", "isad tek", i.name), i.count > 1 && el("span", "soluk", `${i.count} adet`))),
        ...d.basket.map((i) => el("div", "satir bitti", tik(true), el("span", "isad tek", i.name))));
      liste.scrollTop = kay;
      sik.hidden = !d.often?.length || d.items.length + d.basket.length > 2;   // a long list needs the room itself
      sik.replaceChildren(...(d.often || []).slice(0, 5).map((ad) => { const b = dugme("sec", ad, `${ad} ekle`); b.addEventListener("click", () => bas(b, "add", { name: ad })); return b; }));
    },
  };
}
