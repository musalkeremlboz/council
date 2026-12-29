// The budget: a ring of the month's money, the kinds that are closest to their limit as bars, and a row to write a spending in.
import { bar, bos, dugme, el, gec, goster, gunAy, kapat, kutu, say, sayiOku, sinirla, svg, tl, yanDugme, yay } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  let d = null, sonlar = false, acik = "";
  const yan = el("div", "", yanDugme("Harcamalar", (v) => { sonlar = v; acik = ""; if (d) listele(); })), eskiler = el("div", "satirlar sonlar");
  const halka = {}, yol = svg("path", { class: "dolu" }), n = el("b"), alt = el("span"), gunluk = el("div", "soluk ortali"), satirlar = el("div", "butsat");
  const cizim = svg("svg", { viewBox: "-60 -60 120 120", "aria-hidden": "true" }, svg("path", { class: "bosluk", d: yay(50, 0, 0.9999) }), yol);
  const tutar = kutu("Tutar", "decimal"), tur = el("select"), yaz = dugme("mavi", "Yaz");
  tur.setAttribute("aria-label", "Harcamanın türü");
  async function harca() {
    const x = Number(tutar.value.trim().replace(/\./g, "").replace(",", "."));
    if (!(x > 0)) return soyle("Tutarı yaz.", true);
    if (await bas(yaz, "spend", { amount: Math.round(x * 100) / 100, category: tur.value })) tutar.value = "";
  }
  yaz.addEventListener("click", harca);
  tutar.addEventListener("keydown", (e) => { if (e.key === "Enter") harca(); });
  const ust = el("div", "butust", el("div", "halka", el("div", "halkaic", cizim, el("p", "", n, alt)), gunluk), satirlar), alt_ = el("div", "tuslar", tutar, tur, yaz), kok = el("div", "sahne butce", ust, eskiler, alt_);
  eskiler.hidden = true;
  /** One of the last spendings; touched, it opens with its amount and kind to put right. */
  function son(x) {
    const s = el("div", "satir harcama"), y = el("div", "isyazi acilir", el("span", "isad", x.name), el("span", "soluk", [gunAy(x.date), x.category !== x.name && x.category].filter(Boolean).join(", ")));
    y.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; listele(); });
    s.append(y, el("b", "", say(x.amount)));
    if (acik !== x.id) return s;
    const kac = kutu("Tutar", "decimal"), ne = el("select"), tamam = dugme("mavi", "Kaydet"), sil = dugme("duz sil", "Sil", `${x.name}: sil`);
    kac.value = String(x.amount).replace(".", ","); ne.setAttribute("aria-label", "Harcamanın türü");
    ne.append(...[...new Set([x.category, ...d.categories])].filter(Boolean).map((c) => { const o = el("option", "", c); o.value = c; return o; })); ne.value = x.category;
    tamam.addEventListener("click", async () => { const v = sayiOku(kac.value); if (!v) return soyle("Tutarı yaz.", true); if (await bas(tamam, "fix", { item: x.id, amount: v, ...(ne.value !== x.category ? { category: ne.value } : {}) })) { acik = ""; listele(); } });
    sil.addEventListener("click", () => bas(sil, "drop", { item: x.id }));
    return el("div", "harcamaacik", s, el("div", "tuslar", kac, ne, tamam, sil));
  }
  function listele() {
    ust.hidden = alt_.hidden = sonlar; eskiler.hidden = !sonlar;
    if (!sonlar) return;
    const kay = eskiler.scrollTop;
    eskiler.replaceChildren(...(d.recent?.length ? d.recent.map(son) : [bos("kart", "Harcama yok")]));
    eskiler.scrollTop = kay;
    if (acik) goster(eskiler, eskiler.querySelector(".harcamaacik"));
  }
  return {
    kok, yan,
    ver(yeni) {
      const once = tur.value, gun = Math.max(1, yeni.days - yeni.day + 1);
      d = yeni;
      kok.classList.toggle("asti", d.left < 0);
      n.textContent = say(Math.abs(d.left)); alt.textContent = d.left < 0 ? "TL aşıldı" : "TL kaldı";
      gunluk.textContent = d.left > 0 ? `${gun} gün, günde ${tl(d.left / gun)}` : `${gun} gün kaldı`;
      gec(halka, d.limit ? sinirla(d.left / d.limit) : 0, 600, (v) => yol.setAttribute("d", v > 0.004 ? yay(50, 0, Math.min(0.9999, v)) : ""));
      satirlar.replaceChildren(...d.rows.slice(0, 6).map((r) => { const p = r.limit ? r.spent / r.limit : 0, s = el("div", `butkat${p > 1 ? " asti" : ""}`, el("span", "tek", r.name), el("span", "soluk", `%${Math.round(p * 100)}`), bar(p)); s.title = `${tl(r.spent)} / ${tl(r.limit)}`; return s; }));
      listele();
      tur.replaceChildren(...d.categories.map((c) => { const o = el("option", "", c); o.value = c; return o; }));
      if (d.categories.includes(once)) tur.value = once;
      kapat(yaz, !d.categories.length);
    },
  };
}
