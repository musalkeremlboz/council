// Reading: the book's page made small, with how far it was read as a bar.
import { alan, bar, dugme, el, eserli, gunAy, kapat, kutu, yanDugme, yazmaSatiri } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  let d = null, sec = "";
  const eser = eserli("kitapAcik", 2), sayfa = kutu("sayfa", "numeric"), yaz = dugme("mavi", "Kaydet"), kitap = () => d?.books.find((b) => b.id === sec);
  function git(n, b) {
    const x = kitap();
    if (!Number.isInteger(n) || n < 0 || n > x.pages) { soyle(`0 ile ${x.pages} arasında yaz.`, true); return Promise.resolve(false); }
    return bas(b, "page", { book: x.id, page: n });
  }
  const artilar = [5, 10, 25].map((n) => { const b = dugme("duz", `+${n}`, `${n} sayfa okudum`); b.addEventListener("click", () => git(Math.min(kitap().pages, kitap().page + n), b)); return b; });
  const elle = () => (/^\s*\d{1,5}\s*$/.test(sayfa.value) ? git(Number(sayfa.value), yaz).then((o) => { if (o) sayfa.value = ""; }) : soyle("Kutuya sayfa numarasını yaz.", true));
  yaz.addEventListener("click", elle);
  sayfa.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  eser.tuslar.append(...artilar, sayfa, yaz);
  const cumle = kutu("Beğendiğin cümle"), alinti = yazmaSatiri([cumle], "Yaz", (b) => (cumle.value.trim() ? bas(b, "quote", { book: kitap().id, text: cumle.value.trim() }) : soyle("Cümleyi yaz.", true)));
  let yaziyor = false;
  const yan = el("div", "", yanDugme("Cümle", (v) => { yaziyor = v; ver(d); if (v) cumle.focus(); }));
  cumle.maxLength = 500; alinti.hidden = true; eser.tuslar.after(alinti);
  function ver(yeni) {
    d = yeni;
    if (!kitap()) sec = d.books[0]?.id || "";
    const x = kitap();
    eser.yaz(x?.name || "", "Okuduğun kitap yok", x?.cover);
    eser.sec(d.books, sec, (id) => { sec = id; ver(d); });
    eser.tuslar.hidden = !x?.pages || yaziyor; alinti.hidden = !x || !yaziyor; yan.hidden = !x;
    if (!x) return;
    const oran = x.pages ? [bar(x.page / x.pages), el("span", "", `%${Math.round(x.page / x.pages * 100)}`)] : [];
    eser.alanlar.replaceChildren(alan("yazi", "Sayfa", x.pages ? `${x.page} / ${x.pages}` : "Sayfa sayısı yazılı değil", ...(x.end ? oran : [])),
      ...(x.end ? [alan("takvim", "Bitiş", gunAy(x.end), el("span", "soluk", "bu hızla"))] : x.pages ? [alan("sayi", "Okunan", ...oran)] : []));
    for (const b of artilar) kapat(b, x.page >= x.pages);
  }
  return { kok: eser.kok, yan, ver };
}
