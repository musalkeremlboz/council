// Reading: the book with its cover, and how far it was read as a bar.
import { bar, buyuk, dugme, el, eserli, gunAy, kapat, kutu, say, yanDugme, yazmaSatiri } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  let d = null, sec = "";
  const eser = eserli("turuncu", "kitap", "bos-raf"), sayfa = kutu("sayfa", "numeric"), yaz = dugme("dg", "Kaydet"), kitap = () => d?.books.find((b) => b.id === sec), n = buyuk();
  function git(m, b) {
    const x = kitap();
    if (!Number.isInteger(m) || m < 0 || m > x.pages) { soyle(`0 ile ${x.pages} arasında yaz.`, true); return Promise.resolve(false); }
    return bas(b, "page", { book: x.id, page: m });
  }
  const artilar = [5, 10, 25].map((m) => { const b = dugme("dg acik", `+${m}`, `${m} sayfa okudum`); b.addEventListener("click", () => git(Math.min(kitap().pages, kitap().page + m), b)); return b; });
  const elle = () => (/^\s*\d{1,5}\s*$/.test(sayfa.value) ? git(Number(sayfa.value), yaz).then((o) => { if (o) sayfa.value = ""; }) : soyle("Kutuya sayfa numarasını yaz.", true));
  yaz.addEventListener("click", elle);
  sayfa.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  eser.tuslar.append(...artilar, sayfa, yaz);
  const cumle = kutu("Beğendiğin cümle"), alinti = yazmaSatiri([cumle], "Yaz", (b) => (cumle.value.trim() ? bas(b, "quote", { book: kitap().id, text: cumle.value.trim() }) : soyle("Cümleyi yaz.", true)));
  let yaziyor = false;
  const yan = el("div", "", yanDugme("Cümle", (v) => { yaziyor = v; ver(d); if (v) cumle.focus(); }));
  cumle.maxLength = 500; eser.kok.append(alinti);
  function ver(yeni) {
    d = yeni;
    if (!kitap()) sec = d.books[0]?.id || "";
    const x = kitap();
    eser.yaz(x?.name || "", "Okuduğun kitap yok", x?.cover);
    eser.secenek(d.books.map((b) => b.id), sec, (id) => { sec = id; ver(d); });
    eser.tuslar.hidden = !x?.pages || yaziyor; alinti.hidden = !x || !yaziyor; yan.hidden = !x;
    if (!x) return eser.durum.replaceChildren();
    if (!x.pages) return eser.durum.replaceChildren(el("div", "alt", "Sayfa sayısı yazılı değil"));
    n.yaz(say(x.page), `/ ${say(x.pages)} sayfa`);
    eser.durum.replaceChildren(n.kok, bar(x.page / x.pages), ...(x.end ? [el("div", "alt", `Bu hızla ${gunAy(x.end)}`)] : []));
    for (const b of artilar) kapat(b, x.page >= x.pages);
  }
  return { kok: eser.kok, yan, ver };
}
