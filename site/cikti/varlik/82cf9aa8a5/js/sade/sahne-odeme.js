// Payments on their way: a table with a "paid" checkbox, and what they add up to in its last row.
import { bos, dugme, el, gunAy, gunYazi, say, simge, tik, tl } from "./sahne-kit.js";

export function sahne({ bas }) {
  const liste = el("div", "satirlar"), toplam = el("div", "toplam"), kok = el("div", "sahne odeme", liste, toplam);
  let acik = "";
  /** The words of a payment open with a button that says whether it comes every month. */
  function yazi(p, ciz) {
    const y = el("div", "isyazi acilir", el("span", "isad", p.name, p.repeat && simge("tekrar")), el("span", "soluk", [gunAy(p.date), p.to].filter(Boolean).join(", ")));
    y.addEventListener("click", () => { acik = acik === p.id ? "" : p.id; ciz(); });
    if (acik === p.id) {
      const b = dugme(`bitir${p.repeat ? " on" : ""}`, simge("tekrar"), `${p.name}: her ay`);
      b.append("Her ay"); b.setAttribute("aria-pressed", String(Boolean(p.repeat)));
      b.addEventListener("click", (o) => { o.stopPropagation(); bas(b, "repeat", { pay: p.id, on: !p.repeat }); });
      y.append(el("div", "satirek", b));
    }
    return y;
  }
  return {
    kok,
    ver(d) {
      const kay = liste.scrollTop;
      liste.replaceChildren(...d.pays.map((p) => el("div", `satir${p.days < 0 ? " gecti" : p.days <= 3 ? " yakin" : ""}`, tik(false, `${p.name} ödendi`, (b) => bas(b, "paid", { pay: p.id })),
        yazi(p, () => this.ver(d)), el("div", "tutar", el("b", "", say(p.amount)), el("span", "soluk", gunYazi(p.days))))));
      if (!d.pays.length) liste.append(bos("kart", "Bekleyen ödeme yok"));
      toplam.hidden = !d.pays.length;
      toplam.replaceChildren(el("span", "", `${d.pays.length} ödeme`), el("b", "", tl(d.due)));
      liste.scrollTop = kay;
    },
  };
}
