// Debts: what is left in all, and how much of each is behind. Paid ones stay in the list as long as the others do.
import { bar, buyuk, cizim, el, gunYazi, on, say, tik } from "./sahne-kit.js";

export function sahne() {
  const n = buyuk(), alt = el("div", "alt"), liste = el("div", "satirlar"), kok = el("div", "sahne borclu", on("yesil", cizim("borc"), n.kok, alt), liste);
  return {
    kok,
    ver(d) {
      n.yaz(say(d.total), "TL kaldı"); alt.textContent = d.gone > 0 ? `Bir ayda ${say(d.gone)} TL azaldı` : "";
      liste.replaceChildren(...d.debts.map((b, i) => el("div", `satir borcsat e${1 + (i * 3) % 8}${b.left ? "" : " bitti"}`, el("div", "borcust", !b.left && tik(true), el("span", "isad", b.name), el("b", "", b.left ? say(b.left) : "Bitti")), bar(1 - b.left / b.first), b.left > 0 && el("div", "borcalt soluk", el("span", "tek", b.next === null ? "" : `${say(b.next)} TL${b.days === null ? "" : `, ${gunYazi(b.days).toLocaleLowerCase("tr")}`}`), el("span", "", `yüzde ${Math.floor((1 - b.left / b.first) * 100)}`)))));
    },
  };
}
