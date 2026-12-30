// Dates on their way: the chosen one stands in a callout with its days, the others follow as rows.
import { bos, dugme, el, etiket, goster, gunAy, gunYazi, simge, tik, yeniSatir } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, sec = "", acik = false;
  const n = el("b"), birim = el("span"), ad = el("div", "isad"), alt = el("div", "soluk"), yan = el("div", "isyan"), kutu = dugme("bilgi", ""); kutu.append( el("div", "bilgisayi", n, birim), el("div", "bilgiyazi", ad, alt), yan);
  const liste = el("div", "satirlar"), kok = el("div", "sahne tarihler", kutu, liste);
  kutu.addEventListener("click", () => { acik = !acik; secil(sec); });
  /** What has to be ready until then: a to-do list under the chosen date. */
  const adimlar = (t) => el("div", "adimlar", ...t.steps.map((a, i) => {
    const sil = dugme("adimsil", simge("carpi"), `${a.text}: sil`);
    sil.addEventListener("click", () => bas(sil, "unplan", { item: t.id, step: i }));
    return el("div", `adim${a.done ? " bitti" : ""}`, tik(a.done, a.text, (b) => bas(b, "step", { item: t.id, step: i })), el("span", "isad", a.text), sil);
  }), yeniSatir("Hazırlık ekle", (text, b) => bas(b, "plan", { item: t.id, text })));
  function secil(id) {
    const t = d.dates.find((x) => x.id === id) || d.dates.find((x) => x.days >= 0) || d.dates[0];
    kutu.hidden = !t;
    if (!t) return liste.replaceChildren(bos("bayrak", "Yaklaşan tarih yok"));
    sec = t.id;
    n.textContent = t.days < 0 ? -t.days : t.days || "Bugün"; birim.textContent = t.days < 0 ? "gün geçti" : t.days ? "gün" : "";
    ad.textContent = t.name; alt.textContent = [gunAy(t.date), t.note].filter(Boolean).join(", "); alt.hidden = !alt.textContent;
    yan.replaceChildren(...[t.steps?.length ? el("span", "soluk", `${t.steps.filter((a) => a.done).length}/${t.steps.length}`) : null, t.area ? etiket(t.area) : null, t.steps ? simge("ok") : null].filter(Boolean));
    kutu.classList.toggle("acik", acik && Boolean(t.steps)); kutu.setAttribute("aria-expanded", String(acik && Boolean(t.steps)));
    const kay = liste.scrollTop;
    liste.replaceChildren(...d.dates.filter((x) => x.id !== t.id).map((x) => {
      const b = dugme("satir", "", `${x.name}, ${gunYazi(x.days)}`);
      b.append(el("span", "tek ad", x.name), ...(x.steps?.length ? [el("span", "soluk", `${x.steps.filter((a) => a.done).length}/${x.steps.length}`)] : []), el("span", "soluk", gunAy(x.date)), el("span", "sag", gunYazi(x.days)));
      b.addEventListener("click", () => { acik = true; liste.scrollTop = 0; secil(x.id); });
      return b;
    }));
    if (acik && t.steps) liste.prepend(adimlar(t));
    liste.scrollTop = kay;
    if (acik) goster(liste, liste.querySelector(".adimlar"));
  }
  return { kok, ver(yeni) { d = yeni; secil(sec); } };
}
