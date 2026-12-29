// Dates on their way: the chosen one stands on the cover with its days, the others follow as rows. Touched again, the chosen row
// opens with what has to be ready until then.
import { bosKapak, buyuk, cizim, dugme, el, goster, gunAy, gunYazi, on, simge, tik, yeniSatir } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, sec = "", acik = false;
  const n = buyuk(), ad = el("div", "alt guclu iki_"), alt = el("div", "alt tek"), liste = el("div", "satirlar"), kok = el("div", "sahne tarihler", on("mor", cizim("tarihler"), n.kok, ad, alt), liste);
  const adimlar = (t) => el("div", "adimlar", ...t.steps.map((a, i) => {
    const sil = dugme("adimsil", simge("carpi"), `${a.text}: sil`);
    sil.addEventListener("click", () => bas(sil, "unplan", { item: t.id, step: i }));
    return el("div", `adim${a.done ? " bitti" : ""}`, tik(a.done, a.text, (b) => bas(b, "step", { item: t.id, step: i })), el("span", "isad", a.text), sil);
  }), yeniSatir("Hazırlık ekle", (text, b) => bas(b, "plan", { item: t.id, text })));
  function secil(id) {
    const t = d.dates.find((x) => x.id === id) || d.dates.find((x) => x.days >= 0) || d.dates[0];
    if (bosKapak(kok, n, !t, "Yaklaşan tarih yok")) { ad.textContent = alt.textContent = ""; return liste.replaceChildren(); }
    sec = t.id;
    n.yaz(t.days < 0 ? -t.days : t.days || "Bugün", t.days < 0 ? "gün geçti" : t.days ? "gün" : "");
    ad.textContent = t.name; alt.textContent = [gunAy(t.date), t.note].filter(Boolean).join(", ");
    const kay = liste.scrollTop;
    liste.replaceChildren(...d.dates.flatMap((x) => {
      const b = dugme(`satir${x.id === t.id ? " secili" : ""}`, "", `${x.name}, ${gunYazi(x.days)}`);
      b.append(el("span", "tek ad", x.name), ...(x.steps?.length ? [el("span", "soluk adimsayi", `${x.steps.filter((a) => a.done).length}/${x.steps.length}`)] : []), el("span", "soluk", gunAy(x.date)), el("span", "sag", gunYazi(x.days)));
      b.addEventListener("click", () => { acik = x.id === sec ? !acik : true; secil(x.id); });
      return x.id === t.id && acik && x.steps ? [b, adimlar(x)] : [b];
    }));
    liste.scrollTop = kay;
    if (acik) { goster(liste, liste.querySelector(".adimlar")); goster(liste, liste.querySelector(".satir.secili")); }
  }
  return { kok, ver(yeni) { d = yeni; secil(sec); } };
}
