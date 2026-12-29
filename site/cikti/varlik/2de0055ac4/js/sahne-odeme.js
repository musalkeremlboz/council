// Payments on their way: what they add up to on the cover, and a row for each with a "paid" checkbox.
import { bosKapak, buyuk, el, gunAy, gunYazi, ikili, on, say, tik } from "./sahne-kit.js";

export function sahne({ bas }) {
  const n = buyuk(), alt = el("div", "alt"), resim = ikili("odeme", "bos"), liste = el("div", "satirlar"), kok = el("div", "sahne odeme", on("mercan", resim.kok, n.kok, alt), liste);
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop, gecen = d.pays.filter((p) => p.days < 0).length;
      if (!bosKapak(kok, n, !d.pays.length, "Bekleyen ödeme yok")) n.yaz(say(d.due), "TL"); resim.v(!d.pays.length);
      alt.textContent = d.pays.length ? `${d.pays.length} ödeme${gecen ? `, ${gecen} gecikmiş` : ""}` : "";
      liste.replaceChildren(...d.pays.map((p) => el("div", `satir${p.days < 0 ? " gecti" : p.days <= 3 ? " yakin" : ""}`, tik(false, `${p.name} ödendi`, (b) => bas(b, "paid", { pay: p.id })),
        el("div", "isyazi", el("span", "isad", p.name), el("span", "soluk", [gunAy(p.date), p.to].filter(Boolean).join(", "))), el("div", "tutar", el("b", "", say(p.amount)), el("span", "soluk", gunYazi(p.days))))));
      liste.scrollTop = kay;
    },
  };
}
