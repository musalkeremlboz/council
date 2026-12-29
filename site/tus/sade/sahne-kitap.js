// Reading: the book's page made small, with how far it was read as a bar.
import { alan, bar, dugme, el, eserli, kapat, kutu } from "./sahne-kit.js";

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
  function ver(yeni) {
    d = yeni;
    if (!kitap()) sec = d.books[0]?.id || "";
    const x = kitap();
    eser.yaz(x?.name || "", "Okuduğun kitap yok", x?.cover);
    eser.sec(d.books, sec, (id) => { sec = id; ver(d); });
    eser.tuslar.hidden = !x?.pages;
    if (!x) return;
    eser.alanlar.replaceChildren(alan("yazi", "Sayfa", x.pages ? `${x.page} / ${x.pages}` : "Sayfa sayısı yazılı değil"), ...(x.pages ? [alan("sayi", "Okunan", bar(x.page / x.pages), el("span", "", `%${Math.round(x.page / x.pages * 100)}`))] : []));
    for (const b of artilar) kapat(b, x.page >= x.pages);
  }
  return { kok: eser.kok, ver };
}
