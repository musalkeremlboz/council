// Payments on their way: a table with a "paid" checkbox, and what they add up to in its last row.
import { bos, el, gunAy, gunYazi, say, tik, tl } from "./sahne-kit.js";

export function sahne({ bas }) {
  const liste = el("div", "satirlar"), toplam = el("div", "toplam"), kok = el("div", "sahne odeme", liste, toplam);
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop;
      liste.replaceChildren(...d.pays.map((p) => el("div", `satir${p.days < 0 ? " gecti" : p.days <= 3 ? " yakin" : ""}`, tik(false, `${p.name} ödendi`, (b) => bas(b, "paid", { pay: p.id })),
        el("div", "isyazi", el("span", "isad", p.name), el("span", "soluk", [gunAy(p.date), p.to].filter(Boolean).join(", "))), el("div", "tutar", el("b", "", say(p.amount)), el("span", "soluk", gunYazi(p.days))))));
      if (!d.pays.length) liste.append(bos("kart", "Bekleyen ödeme yok"));
      toplam.hidden = !d.pays.length;
      toplam.replaceChildren(el("span", "", `${d.pays.length} ödeme`), el("b", "", tl(d.due)));
      liste.scrollTop = kay;
    },
  };
}
