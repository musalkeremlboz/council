// Dates on their way: the chosen one stands in a callout with its days, the others follow as rows.
import { bos, dugme, el, etiket, gunAy, gunYazi } from "./sahne-kit.js";

export function sahne() {
  let d = null, sec = "";
  const n = el("b"), birim = el("span"), ad = el("div", "isad"), alt = el("div", "soluk"), yan = el("div", "isyan"), kutu = el("div", "bilgi", el("div", "bilgisayi", n, birim), el("div", "bilgiyazi", ad, alt), yan), liste = el("div", "satirlar"), kok = el("div", "sahne tarihler", kutu, liste);
  function secil(id) {
    const t = d.dates.find((x) => x.id === id) || d.dates.find((x) => x.days >= 0) || d.dates[0];
    kutu.hidden = !t;
    if (!t) return liste.replaceChildren(bos("bayrak", "Yaklaşan tarih yok"));
    sec = t.id;
    n.textContent = t.days < 0 ? -t.days : t.days || "Bugün"; birim.textContent = t.days < 0 ? "gün geçti" : t.days ? "gün" : "";
    ad.textContent = t.name; alt.textContent = [gunAy(t.date), t.note].filter(Boolean).join(", "); alt.hidden = !alt.textContent;
    yan.replaceChildren(...(t.area ? [etiket(t.area)] : []));
    liste.replaceChildren(...d.dates.filter((x) => x.id !== t.id).map((x) => {
      const b = dugme("satir", "", `${x.name}, ${gunYazi(x.days)}`);
      b.append(el("span", "tek ad", x.name), el("span", "soluk", gunAy(x.date)), el("span", "sag", gunYazi(x.days)));
      b.addEventListener("click", () => secil(x.id));
      return b;
    }));
  }
  return { kok, ver(yeni) { d = yeni; secil(sec); } };
}
