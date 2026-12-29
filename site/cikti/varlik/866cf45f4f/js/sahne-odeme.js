// Payments on their way: what they add up to on the cover, and a row for each with a "paid" checkbox.
import { bosKapak, buyuk, dugme, el, gunAy, gunYazi, ikili, on, say, simge, tik } from "./sahne-kit.js";

export function sahne({ bas }) {
  const n = buyuk(), alt = el("div", "alt"), resim = ikili("odeme", "bos"), liste = el("div", "satirlar"), kok = el("div", "sahne odeme", on("mercan", resim.kok, n.kok, alt), liste);
  let acik = "";
  /** The words of a payment open with a button that says whether it comes every month. */
  function yazi(p, d, ciz) {
    const y = el("div", "isyazi acilir", el("span", "isad", p.name, p.repeat && simge("tekrar")), el("span", "soluk", [gunAy(p.date), p.to].filter(Boolean).join(", ")));
    y.addEventListener("click", () => { acik = acik === p.id ? "" : p.id; ciz(d); });
    if (acik === p.id) { const b = dugme(`bitir${p.repeat ? " on" : ""}`, simge("tekrar"), `${p.name}: her ay`); b.append("Her ay"); b.setAttribute("aria-pressed", String(p.repeat)); b.addEventListener("click", (o) => { o.stopPropagation(); bas(b, "repeat", { pay: p.id, on: !p.repeat }); }); y.append(el("div", "satirek", b)); }
    return y;
  }
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop, gecen = d.pays.filter((p) => p.days < 0).length;
      if (!bosKapak(kok, n, !d.pays.length, "Bekleyen ödeme yok")) n.yaz(say(d.due), "TL"); resim.v(!d.pays.length);
      alt.textContent = d.pays.length ? `${d.pays.length} ödeme${gecen ? `, ${gecen} gecikmiş` : ""}` : "";
      liste.replaceChildren(...d.pays.map((p) => el("div", `satir${p.days < 0 ? " gecti" : p.days <= 3 ? " yakin" : ""}`, tik(false, `${p.name} ödendi`, (b) => bas(b, "paid", { pay: p.id })),
        yazi(p, d, (x) => this.ver(x)), el("div", "tutar", el("b", "", say(p.amount)), el("span", "soluk", gunYazi(p.days))))));
      liste.scrollTop = kay;
    },
  };
}
