// Dates on their way: the chosen one stands on the cover with its days, the others follow as rows.
import { bosKapak, buyuk, cizim, dugme, el, gunAy, gunYazi, on } from "./sahne-kit.js";

export function sahne() {
  let d = null, sec = "";
  const n = buyuk(), ad = el("div", "alt guclu iki_"), alt = el("div", "alt tek"), liste = el("div", "satirlar"), kok = el("div", "sahne tarihler", on("mor", cizim("tarihler"), n.kok, ad, alt), liste);
  function secil(id) {
    const t = d.dates.find((x) => x.id === id) || d.dates.find((x) => x.days >= 0) || d.dates[0];
    if (bosKapak(kok, n, !t, "Yaklaşan tarih yok")) { ad.textContent = alt.textContent = ""; return liste.replaceChildren(); }
    sec = t.id;
    n.yaz(t.days < 0 ? -t.days : t.days || "Bugün", t.days < 0 ? "gün geçti" : t.days ? "gün" : "");
    ad.textContent = t.name; alt.textContent = [gunAy(t.date), t.note].filter(Boolean).join(", ");
    liste.replaceChildren(...d.dates.map((x) => {
      const b = dugme(`satir${x.id === t.id ? " secili" : ""}`, "", `${x.name}, ${gunYazi(x.days)}`);
      b.append(el("span", "tek ad", x.name), el("span", "soluk", gunAy(x.date)), el("span", "sag", gunYazi(x.days)));
      b.addEventListener("click", () => secil(x.id));
      return b;
    }));
  }
  return { kok, ver(yeni) { d = yeni; secil(sec); } };
}
