// The budget: what is left on the cover with the month's money as one long bar cut into its kinds, the kinds that are closest to
// their limit under it, and a row to write a spending in.
import { EK, bar, buyuk, cizim, dugme, el, goster, gunAy, kapat, kutu, on, say, sayiOku, tl, yanDugme } from "./sahne-kit.js";

const SIRA = [8, 6, 3, 4, 5, 7, 2, 1];

export function sahne({ bas, soyle }) {
  let d = null, sonlar = false, acik = "";
  const yan = el("div", "", yanDugme("Harcamalar", (v) => { sonlar = v; acik = ""; if (d) listele(); }));
  const n = buyuk(), gunluk = el("div", "alt"), serit = el("div", "serit"), satirlar = el("div", "butsat"), tutar = kutu("Tutar", "decimal"), tur = el("select"), yaz = dugme("dg", "Yaz");
  tur.setAttribute("aria-label", "Harcamanın türü"); serit.setAttribute("role", "img");
  async function harca() {
    const x = Number(tutar.value.trim().replace(/\./g, "").replace(",", "."));
    if (!(x > 0)) return soyle("Tutarı yaz.", true);
    if (await bas(yaz, "spend", { amount: Math.round(x * 100) / 100, category: tur.value })) tutar.value = "";
  }
  yaz.addEventListener("click", harca);
  tutar.addEventListener("keydown", (e) => { if (e.key === "Enter") harca(); });
  const kok = el("div", "sahne butce", on("sari", cizim("butce"), n.kok, gunluk, serit), satirlar, el("div", "tuslar", tutar, tur, yaz));
  /** One of the last spendings; touched, it opens with its amount and kind to put right. */
  function son(x) {
    const s = el("div", "satir harcama"), y = el("div", "isyazi acilir", el("span", "isad", x.name), el("span", "soluk", [gunAy(x.date), x.category !== x.name && x.category].filter(Boolean).join(", ")));
    y.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; listele(); });
    s.append(y, el("b", "", say(x.amount)));
    if (acik !== x.id) return s;
    const kac = kutu("Tutar", "decimal"), ne = el("select"), tamam = dugme("dg", "Kaydet"), sil = dugme("dg acik sil", "Sil", `${x.name}: sil`);
    kac.value = String(x.amount).replace(".", ","); ne.setAttribute("aria-label", "Harcamanın türü");
    ne.append(...[...new Set([x.category, ...d.categories])].filter(Boolean).map((c) => { const o = el("option", "", c); o.value = c; return o; })); ne.value = x.category;
    tamam.addEventListener("click", async () => { const v = sayiOku(kac.value); if (!v) return soyle("Tutarı yaz.", true); if (await bas(tamam, "fix", { item: x.id, amount: v, ...(ne.value !== x.category ? { category: ne.value } : {}) })) { acik = ""; listele(); } });
    sil.addEventListener("click", () => bas(sil, "drop", { item: x.id }));
    return el("div", "harcamaacik", s, el("div", "tuslar", kac, ne, tamam, sil));
  }
  const listele = () => { kok.classList.toggle("sonda", sonlar); satirlar.replaceChildren(...(sonlar ? (d.recent || []).map(son) : kalemler())); if (sonlar && acik) goster(satirlar, satirlar.querySelector(".harcamaacik")); };
  const kalemler = () => d.rows.slice(0, 6).map((r, i) => { const p = r.limit ? r.spent / r.limit : 0, s = el("div", `butkat e${SIRA[i % 8]}${p > 1 ? " asti" : ""}`, EK.kalem?.(i, p), el("span", "tek", r.name), bar(p), el("span", "sayi", r.limit ? say(r.limit - r.spent) : say(r.spent))); s.title = `${tl(r.spent)} / ${tl(r.limit)}`; return s; });
  return {
    kok, yan,
    ver(yeni) {
      const once = tur.value, gun = Math.max(1, yeni.days - yeni.day + 1);
      d = yeni;
      const l = d.rows.slice(0, 6), tam = Math.max(d.limit, d.spent, 1), gosterilen = l.reduce((t, r) => t + r.spent, 0);
      kok.classList.toggle("asti", d.left < 0);
      n.yaz(say(Math.abs(d.left)), d.left < 0 ? "TL aşıldı" : "TL kaldı");
      gunluk.textContent = d.left > 0 ? `${gun} gün, günde ${tl(d.left / gun)}` : `${gun} gün kaldı`;
      const parca = [...l.map((r, i) => [r.name, r.spent, SIRA[i % 8]]), ["Diğer", Math.max(0, d.spent - gosterilen), 0]].filter(([, x]) => x > 0);
      serit.replaceChildren(...parca.map(([ad, x, r]) => { const i = el("i", `e${r}`); i.style.width = `${(x / tam * 100).toFixed(2)}%`; i.title = `${ad}: ${tl(x)}`; return i; }));
      serit.setAttribute("aria-label", `Harcanan ${tl(d.spent)}, ay için ${tl(d.limit)}`);
      listele();
      tur.replaceChildren(...d.categories.map((c) => { const o = el("option", "", c); o.value = c; return o; }));
      if (d.categories.includes(once)) tur.value = once;
      kapat(yaz, !d.categories.length);
    },
  };
}
