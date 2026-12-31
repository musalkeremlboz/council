// Today: what is left of the day from every other panel, in one list. Ticked here it is ticked there; a task can wait for tomorrow.
import { buyuk, dugme, el, etiket, ikili, on, simge, soz, tik } from "./sahne-kit.js";

const TUR = { task: ["İş", 2], pay: ["Ödeme", 8], train: ["Spor", 4], habit: ["Alışkanlık", 6], exam: ["Sınav", 5], book: ["Kitap", 3] };
export function sahne({ bas }) {
  const n = buyuk(), alt = el("div", "alt"), resim = ikili("bugun", "bugun-bos"), liste = el("ul", "liste"), kok = el("div", "sahne bugunlu", on("mercan", resim.kok, n.kok, alt), liste);
  function satir(x) {
    const s = el("li", `satir${x.done ? " bitti" : ""}`), sonra = x.kind === "task" && !x.done && dugme("bitir", simge("sag"), `${x.name} yarına kalsın`);
    if (sonra) { sonra.append("Yarın"); sonra.addEventListener("click", () => bas(sonra, "later", { item: x.id })); }
    s.append(x.fixed || (x.kind === "exam" && !x.done) ? tik(x.done) : tik(x.done, `${x.name} bitti`, (b) => bas(b, x.done ? "undone" : "done", { item: x.id })), el("div", "isyazi", el("span", "isad", x.name), x.note && !x.done && el("span", "soluk", x.note)), el("div", "isyan", sonra, etiket(...TUR[x.kind])));
    return s;
  }
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop, kalan = d.items.filter((x) => !x.done), biten = d.items.length - kalan.length;
      kok.classList.toggle("bittik", !kalan.length); n.kok.classList.toggle("soz", !kalan.length);
      if (kalan.length) n.yaz(kalan.length, "şey kaldı"); else n.yaz("Bugünlük bu kadar");
      alt.textContent = biten ? soz(`${biten} tanesi bitti`) : ""; resim.v(!kalan.length);
      liste.replaceChildren(...kalan.map(satir), ...d.items.filter((x) => x.done).map(satir)); liste.scrollTop = kay;
    },
  };
}
