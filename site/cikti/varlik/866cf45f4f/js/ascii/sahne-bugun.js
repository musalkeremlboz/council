// Today: what is left of the day from every other panel, on a board. Its boxes are ticked as the list is.
import { dugme, el, sahnecik } from "./sahne-kit.js";

const TUR = { task: ["İş", 28], pay: ["Ödeme", 4], train: ["Spor", 146], habit: ["Alışkanlık", 268], exam: ["Sınav", 214], book: ["Kitap", 36] };
const SATIR = 4;

export function sahne({ bas }) {
  const kok = el("div", "sahne bugunlu"), fig = el("div", "fig bugunfig"), n = el("div", "sayi ink"), alt = el("div", "soz kucukyazi"), liste = el("ul", "sirali");
  kok.style.setProperty("--ton", 8);
  kok.append(el("div", "ust", fig, el("div", "ustyazi", n, alt)), liste);
  let d = null, once = -1;
  const k = sahnecik(kok, fig, [16, 8], (k, x, y, an) => {
    if (!d) return;
    const biten = d.items.filter((i) => i.done).length, dolu = d.items.length ? Math.round(biten / d.items.length * SATIR) : SATIR, hepsi = biten === d.items.length;
    k.resim([" .----[==]----. ", ...Array(SATIR + 1).fill(" |            | "), " |            | ", " '------------' "], x, y, k.renk(28, 0.75, 45));
    for (let i = 0; i < SATIR; i++) {
      const isaretli = i < dolu, gec = an > i * 0.18, yy = y + (i + 2) * k.hh;
      k.satir(`[${isaretli && gec ? "x" : " "}]`, x + 3 * k.hw, yy, k.renk(isaretli ? 146 : 8, 0.95, 70));
      k.satir(isaretli && gec ? "------" : ["~~~~~~", "~~~~", "~~~~~", "~~~"][i], x + 7 * k.hw, yy, k.renk(8, isaretli && gec ? 0.4 : 0.75, 35));
    }
    if (hepsi) k.satir("\\o/", x + 8 * k.hw, y + 6 * k.hh - (an < 1.4 && Math.sin(an * 12) > 0 ? k.hh * 0.4 : 0), k.renk(44, 1, 90), true);
  });
  function satir(x) {
    const [tur, h] = TUR[x.kind], sabit = x.fixed || (x.kind === "exam" && !x.done);
    const kutu = sabit ? el("span", "isaret", x.done ? "[x]" : "[-]") : dugme("yalin isaret", x.done ? "[x]" : "[ ]", `${x.name} bitti`);
    if (!sabit) { kutu.setAttribute("aria-pressed", String(x.done)); kutu.addEventListener("click", () => bas(kutu, x.done ? "undone" : "done", { item: x.id })); }
    const sonra = x.kind === "task" && !x.done && dugme("cip", "yarın", `${x.name} yarına kalsın`), et = el("span", "etiket", tur);
    if (sonra) sonra.addEventListener("click", () => bas(sonra, "later", { item: x.id }));
    et.style.color = `hsl(${h} 55% 48%)`;
    return el("li", `sat${x.done ? " bitti" : ""}`, kutu, el("div", "satyazi", el("div", "ink", x.name), el("div", "soz kucukyazi", et, x.note && !x.done ? ` ${x.note}` : "")), sonra);
  }
  function ver(d_) {
    d = d_;
    const kay = liste.scrollTop, kalan = d.items.filter((x) => !x.done), biten = d.items.length - kalan.length;
    n.textContent = kalan.length ? `${kalan.length} şey kaldı` : "Bugünlük bu kadar";
    alt.textContent = biten ? `${biten} tanesi bitti` : "";
    liste.replaceChildren(...kalan.map(satir), ...d.items.filter((x) => x.done).map(satir));
    liste.scrollTop = kay;
    if (once !== biten) { once = biten; k.oyna(); }
  }
  return { kok, ver: k.durum(ver) };
}
