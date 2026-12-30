// Today: what is left of the day from every other panel, as one to-do list. Ticked here it is ticked there; a task can wait for
// tomorrow. Over the list, how many are left and how far the day is.
import { bar, dugme, el, etiket, tik } from "./sahne-kit.js";

const TUR = { task: ["İş", 5], pay: ["Ödeme", 8], train: ["Spor", 4], habit: ["Alışkanlık", 6], exam: ["Sınav", 2], book: ["Kitap", 1] };
export function sahne({ bas }) {
  const n = el("b"), alt = el("span", "soluk"), biten_ = el("span", "soluk sag_"), cubuk = el("div", "sinavcubuk"), liste = el("ul", "liste"), kok = el("div", "sahne bugunlu", el("div", "olcum", n, alt, biten_), cubuk, liste);
  function satir(x) {
    const s = el("li", `satir${x.done ? " bitti" : ""}`), sonra = x.kind === "task" && !x.done && dugme("bitir", "Yarın", `${x.name} yarına kalsın`);
    if (sonra) sonra.addEventListener("click", () => bas(sonra, "later", { item: x.id }));
    s.append(x.fixed || (x.kind === "exam" && !x.done) ? tik(x.done) : tik(x.done, `${x.name} bitti`, (b) => bas(b, x.done ? "undone" : "done", { item: x.id })),
      el("div", "isyazi", el("span", "isad", x.name), el("div", "isalt", etiket(...TUR[x.kind]), x.note && !x.done && el("span", "soluk tek", x.note))), sonra || "");
    return s;
  }
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop, kalan = d.items.filter((x) => !x.done), biten = d.items.length - kalan.length;
      n.textContent = kalan.length || "Bugünlük bu kadar"; alt.textContent = kalan.length ? "şey kaldı" : "";
      biten_.textContent = biten ? `${biten} tanesi bitti` : "";
      cubuk.replaceChildren(bar(d.items.length ? biten / d.items.length : 1));
      liste.replaceChildren(...kalan.map(satir), ...d.items.filter((x) => x.done).map(satir)); liste.scrollTop = kay;
    },
  };
}
