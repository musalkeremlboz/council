// Debts: what is left in all and how much of the whole is behind, then each debt as a row with its own bar. Paid ones stay in the
// list as long as the others do.
import { bar, el, gunYazi, say, tik } from "./sahne-kit.js";

export function sahne() {
  const n = el("b"), alt = el("span", "soluk"), sag = el("span", "soluk sag_"), cubuk = el("div", "sinavcubuk"), liste = el("div", "satirlar"), kok = el("div", "sahne borclu", el("div", "olcum", n, alt, sag), cubuk, liste);
  return {
    kok,
    ver(d) {
      const ilk = d.debts.reduce((t, b) => t + b.first, 0), kalan = d.debts.reduce((t, b) => t + b.left, 0);
      n.textContent = say(d.total); alt.textContent = "TL kaldı"; sag.textContent = d.gone > 0 ? `Bir ayda ${say(d.gone)} TL azaldı` : "";
      cubuk.replaceChildren(bar(ilk ? 1 - kalan / ilk : 0));
      const kay = liste.scrollTop;
      liste.replaceChildren(...d.debts.map((b) => el("div", `satir borcsat${b.left ? "" : " bitti"}`, el("div", "borcust", !b.left && tik(true), el("span", "isad tek", b.name), el("b", "", b.left ? say(b.left) : "Bitti")),
        b.left > 0 && bar(1 - b.left / b.first), b.left > 0 && el("div", "borcalt soluk", el("span", "tek", b.next === null ? "" : `${say(b.next)} TL${b.days === null ? "" : `, ${gunYazi(b.days).toLocaleLowerCase("tr")}`}`), el("span", "", `yüzde ${Math.floor((1 - b.left / b.first) * 100)}`)))));
      liste.scrollTop = kay;
    },
  };
}
