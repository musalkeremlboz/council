// The bookcase. Three views: the book that is being read (its cover, how far, how long it still takes, a clock to read by), what
// waits its turn in the owner's order, and the year (its goal, the days in a row, the pages of the week).
import { bar, buyuk, degistiyse, dugme, el, eserli, gunAy, haftaGunu, KISA_GUN, kapakResmi, kapat, kutu, puanSor, say, secenek, sekmeler, simge, sutunlar, svg, yay, yazmaSatiri } from "./sahne-kit.js";

const iki = (x) => String(x).padStart(2, "0"), saatli = (sn) => (sn >= 3600 ? `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}` : `${Math.floor(sn / 60)}:${iki(Math.floor(sn) % 60)}`);
/** Minutes as words, no finer than anybody reads. */
export const okumaSuresi = (dk) => { const d = dk < 60 ? Math.max(5, Math.round(dk / 5) * 5) : Math.round(dk / 10) * 10, s = Math.floor(d / 60); return s ? `${s} sa${d % 60 && s < 10 ? ` ${d % 60} dk` : ""}` : `${d} dk`; };

export function sahne({ bas, soyle }) {
  let d = null, sec = "", sekme = "simdi", yaziyor = false, kalkiyor = false, hedefte = false, alindi = 0, saat = 0;
  const eser = eserli("turuncu", "kitap", "bos-raf"), kitap = () => d?.books.find((b) => b.id === sec), n = buyuk(), okunan = () => d.sitting && d.books.find((b) => b.id === d.sitting.id);
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["yil", "Bu yıl"]], (x) => { sekme = x; ver(d); });
  // the book of now
  const oku = dugme("dg", "Oku"), basla = dugme("dg", "Okumaya başla"), arti = dugme("dg acik", "+10", "10 sayfa okudum"), sayfa = kutu("sayfa", "numeric"), yaz = dugme("dg", "Kaydet"), bitir = dugme("dg", "Bitir"), bitti = dugme("dg", "Bitirdim"), cumleac = dugme("dg acik cumleac", simge("kalem"), "Beğendiğin cümleyi yaz");
  function git(m, b) {
    const x = kitap();
    if (!Number.isInteger(m) || m < 0 || m > x.pages) { soyle(`0 ile ${x.pages} arasında yaz.`, true); return Promise.resolve(false); }
    return bas(b, "page", { book: x.id, page: m });
  }
  async function kaydet() {
    const m = /^\s*\d{1,5}\s*$/.test(sayfa.value) ? Number(sayfa.value) : null;
    if (m === null) return soyle("Kutuya sayfa numarasını yaz.", true);
    const x = okunan() || kitap();
    if (kalkiyor ? m > x.pages : false) return soyle(`0 ile ${x.pages} arasında yaz.`, true);
    if (kalkiyor ? await bas(yaz, "rise", { page: m }) : await git(m, yaz)) { sayfa.value = ""; kalkiyor = false; ver(d); }
  }
  oku.addEventListener("click", () => bas(oku, "sit", { book: kitap().id }));
  basla.addEventListener("click", () => bas(basla, "start", { book: d.queue[0].id }));
  arti.addEventListener("click", () => git(Math.min(kitap().pages, kitap().page + 10), arti));
  bitir.addEventListener("click", () => { kalkiyor = true; ver(d); sayfa.focus({ preventScroll: true }); });
  bitti.addEventListener("click", () => bas(bitti, "finish", { book: kitap().id }));
  yaz.addEventListener("click", kaydet);
  sayfa.addEventListener("keydown", (e) => { if (e.key === "Enter") kaydet(); }); sayfa.addEventListener("input", () => tuslar());
  cumleac.addEventListener("click", () => { yaziyor = !yaziyor; ver(d); if (yaziyor) cumle.focus(); });
  eser.tuslar.append(basla, oku, bitir, bitti, arti, sayfa, yaz, cumleac);
  const cumle = kutu("Beğendiğin cümle"), alinti = yazmaSatiri([cumle], "Yaz", async (b) => { if (!cumle.value.trim()) return soyle("Cümleyi yaz.", true); const o = await bas(b, "quote", { book: kitap().id, text: cumle.value.trim() }); if (o) { yaziyor = false; cumle.value = ""; ver(d); } return o; });
  cumle.maxLength = 500;
  // the ones that wait, and the year
  const sira = el("ul", "liste raflist"), yil = el("div", "yili"), halka = el("div", "halka"), hedef = el("div", "secimler hedefsec"), hafta = el("div", "sutunlar yilgraf"), seri = el("div", "alt"), soru = el("div", "puansor");
  const cember = svg("svg", { viewBox: "-50 -50 100 100", "aria-hidden": "true" }, svg("circle", { r: 42, class: "yol" })), dolan = svg("path", { class: "dolan" }), halkayazi = dugme("halkayazi", ""), hafyazi = el("div", "alt guclu");
  cember.append(dolan); halka.append(cember, halkayazi); yil.append(halka, el("div", "yilsag", hafyazi, hafta, seri));
  halkayazi.addEventListener("click", () => { hedefte = !hedefte; ver(d); });
  eser.kok.classList.add("rafli"); eser.kok.append(alinti, sira, yil, hedef, soru);

  function satir(x, i) {
    const s = el("li", "satir rafsat"), ilk = i > 0 && dugme("bitir", "Öne al", `${x.name}: ilk sıraya al`), al = dugme("bitir ana_", "Başla", `${x.name}: okumaya başla`);
    if (ilk) ilk.addEventListener("click", () => bas(ilk, "first", { book: x.id }));
    al.addEventListener("click", () => bas(al, "start", { book: x.id }).then((o) => { if (o) { sec = x.id; sekme = "simdi"; ver(d); } }));
    s.append(el("b", "sirano", String(i + 1)), kapakResmi(x.name, x.cover, "minik"), el("div", "isyazi", el("span", "isad", x.name), el("span", "soluk", [x.author, x.pages && `${say(x.pages)} sayfa`].filter(Boolean).join(", "))), el("div", "isyan", ilk, al));
    return s;
  }
  function tuslar() {
    const x = kitap(), okur = okunan(), yazili = Boolean(sayfa.value.trim()), yeni = Boolean(d.queue);   // an older server has no clock and no queue
    basla.hidden = Boolean(x) || !d.queue?.length; oku.hidden = !x || !yeni || okur || yazili; bitir.hidden = !okur || kalkiyor;
    bitti.hidden = !x || !yeni || okur || yazili || !x.pages || x.page < x.pages * 0.9; arti.hidden = !x?.pages || okur || yazili || !bitti.hidden;
    sayfa.hidden = !x?.pages || (okur && !kalkiyor); sayfa.placeholder = kalkiyor ? "Kaçıncı sayfadasın?" : "sayfa"; yaz.hidden = sayfa.hidden || !(yazili || kalkiyor); cumleac.hidden = !x || yazili || kalkiyor;
    kapat(arti, x && x.page >= x.pages);
    eser.tuslar.hidden = sekme !== "simdi" || yaziyor || (!x && basla.hidden);
  }
  function simdiCiz() {
    const x = kitap(), okur = okunan(), bekler = !x && d.queue?.[0];
    if (okur && sec !== okur.id) { sec = okur.id; return simdiCiz(); }
    if (!okur) kalkiyor = false;
    eser.yaz((x || bekler)?.name || "", "Okuduğun kitap yok", (x || bekler)?.cover);
    eser.secenek(okur ? [] : d.books.map((b) => b.id), sec, (id) => { sec = id; yaziyor = false; ver(d); });
    eser.kok.classList.toggle("canli", Boolean(okur)); n.kok.classList.toggle("saatli", Boolean(okur));
    clearInterval(saat);
    if (bekler) return eser.durum.replaceChildren(el("div", "alt", [bekler.author, bekler.pages && `${say(bekler.pages)} sayfa`].filter(Boolean).join(", ")), el("div", "alt guclu", "Sırada ilk"));
    if (!x) return eser.durum.replaceChildren();
    const yazar = x.author && el("div", "alt tek", x.author);
    if (okur) {
      const goster = () => n.yaz(saatli(d.sitting.seconds + (performance.now() - alindi) / 1000));
      goster(); saat = setInterval(() => { if (!document.hidden) goster(); }, 1000);
      return eser.durum.replaceChildren(...[n.kok, el("div", "alt", `${say(x.page)}. sayfadan başladın`)].filter(Boolean));
    }
    if (!x.pages) return eser.durum.replaceChildren(...[yazar, el("div", "alt", "Sayfa sayısı yazılı değil")].filter(Boolean));
    n.yaz(`%${Math.floor(x.page / x.pages * 100)}`, `${say(x.page)} / ${say(x.pages)}`);
    const kalan = [x.left && `${okumaSuresi(x.left)} kaldı`, x.end && `${gunAy(x.end)} biter`].filter(Boolean).join(", ");
    eser.durum.replaceChildren(...[yazar, n.kok, bar(x.page / x.pages), kalan && el("div", "alt", kalan)].filter(Boolean));
  }
  function yilCiz() {
    const biten = d.finished || 0, enc = Math.max(20, ...(d.week || []).map((g) => g.pages));
    const pay = d.goal ? Math.min(1, biten / d.goal) : 0;
    dolan.setAttribute("d", pay ? yay(42, 0, Math.min(pay, 0.9999)) : ""); halkayazi.replaceChildren(el("b", "", String(biten)), el("span", "", d.goal ? `/ ${d.goal} kitap` : "hedef seç")); halkayazi.setAttribute("aria-label", "Yıllık hedefi değiştir");
    hafyazi.textContent = d.today ? `Bugün ${say(d.today)} sayfa` : "Bugün henüz yok"; seri.textContent = d.streak > 1 ? `${d.streak} gün üst üste` : "";
    sutunlar(hafta, (d.week || []).map((g, i, l) => ({ yazi: KISA_GUN[haftaGunu(g.date)], pay: g.pages / enc, ust: g.pages ? say(g.pages) : "", sinif: i === l.length - 1 ? "on" : "", ad: `${gunAy(g.date)}: ${say(g.pages)} sayfa` })));
    hedef.replaceChildren(...[0, 6, 12, 24, 36, 52].map((h) => secenek(h ? `${h} kitap` : "Yok", (d.goal || 0) === h, (b) => bas(b, "goal", { books: h }).then(() => { hedefte = false; ver(d); }))));
  }
  function ver(yeni) {
    d = yeni; alindi = performance.now();
    if (!kitap()) sec = d.books[0]?.id || "";
    ust.kok.hidden = !d.queue; if (!d.queue) sekme = "simdi";
    ust.ver(sekme, { sira: d.waiting });
    const simdi = sekme === "simdi";
    eser.kok.dataset.sekme = sekme;
    simdiCiz(); tuslar();
    eser.durum.parentElement.parentElement.hidden = !simdi; alinti.hidden = !simdi || !yaziyor || !kitap();
    sira.hidden = sekme !== "sira"; yil.hidden = sekme !== "yil" || hedefte; hedef.hidden = sekme !== "yil" || !hedefte;
    if (d.queue) { degistiyse(sira, d.queue, () => (d.queue.length ? d.queue.map(satir) : [el("li", "bosyazi", "Sırada kitap yok")])); yilCiz(); }
    puanSor(soru, d, bas);
  }
  return { kok: eser.kok, yan: ust.kok, ver };
}
