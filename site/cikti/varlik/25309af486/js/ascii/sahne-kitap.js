// The bookcase. Three views: the book that is being read (its cover, how far, how long it still takes, a clock to read by), what
// waits its turn in the owner's order, and the year (its goal, the days in a row, the pages of the week).
import { KISA_GUN, dugme, el, gunAy, haftaGunu, kapat, kutu, say, secenek, sinirla } from "./sahne-kit.js";
import { cbar, degistiyse, eser, kapakResmi, oynak, puanSor, rakam, sekmeler } from "./raflar.js";

const iki = (x) => String(x).padStart(2, "0"), saatli = (sn) => (sn >= 3600 ? `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}` : `${Math.floor(sn / 60)}:${iki(Math.floor(sn) % 60)}`);
/** Minutes as words, no finer than anybody reads. */
const okumaSuresi = (dk) => { const d = dk < 60 ? Math.max(5, Math.round(dk / 5) * 5) : Math.round(dk / 10) * 10, s = Math.floor(d / 60); return s ? `${s} sa${d % 60 && s < 10 ? ` ${d % 60} dk` : ""}` : `${d} dk`; };
const KITAP = ["  ______ ______\n /      Y      \\\n | ~~~~ | ~~~~ |\n | ~~~~ | ~~~~ |\n |______|______|"];
const SAYFA = [" ___ ___\n|~~ |~~ |\n|~~ |~~ |\n|___|___|", " ___ ___\n|~~ |\\~ |\n|~~ | \\ |\n|___|__\\|", " ___ ___\n|~~ |   |\n|~~ |   |\n|___|___|", " ___ ___\n|~ /|~~ |\n| / |~~ |\n|/__|___|"];

export function sahne({ bas, soyle }) {
  let d = null, sec = "", sekme = "simdi", yaziyor = false, kalkiyor = false, hedefte = false, alindi = 0, saat = 0;
  const e = eser(34, KITAP), kitap = () => d?.books.find((b) => b.id === sec), n = rakam(), okunan = () => d.sitting && d.books.find((b) => b.id === d.sitting.id);
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["yil", "Bu yıl"]], (x) => { sekme = x; ver(d); });
  const okuyor = el("div", "okuyor", oynak(SAYFA, "", 650));
  // the book of now
  const oku = dugme("", "Oku"), basla = dugme("", "Okumaya başla"), arti = dugme("cip", "+10", "10 sayfa okudum"), sayfa = kutu("sayfa", "numeric"), yaz = dugme("", "Kaydet"), bitir = dugme("", "Bitir"), bitti = dugme("", "Bitirdim"), cumleac = dugme("cip", "Cümle", "Beğendiğin cümleyi yaz");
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
  sayfa.addEventListener("keydown", (k) => { if (k.key === "Enter") kaydet(); }); sayfa.addEventListener("input", () => tuslar());
  cumleac.addEventListener("click", () => { yaziyor = !yaziyor; ver(d); if (yaziyor) cumle.focus(); });
  e.tuslar.append(basla, oku, bitir, bitti, arti, sayfa, yaz, cumleac);
  const cumle = kutu("Beğendiğin cümle"), sakla = dugme("dar", "Yaz"), vazgec = dugme("cip dar", "×", "Vazgeç"), alinti = el("div", "dizi alinti", cumle, sakla, vazgec);
  const alintila = async () => { const t = cumle.value.trim(); if (!t) return soyle("Cümleyi yaz.", true); if (await bas(sakla, "quote", { book: kitap().id, text: t })) { yaziyor = false; cumle.value = ""; ver(d); } };
  sakla.addEventListener("click", alintila); cumle.addEventListener("keydown", (k) => { if (k.key === "Enter" && !sakla.disabled) alintila(); });
  vazgec.addEventListener("click", () => { yaziyor = false; ver(d); });
  cumle.maxLength = 500;
  e.geri.addEventListener("click", () => bas(e.geri, "undo"));
  // the ones that wait, and the year
  const sira = el("ul", "raflist"), hedefac = dugme("hedefac", ""), bugun = el("div", "ink"), hafta = el("div", "haftagraf"), seri = el("div", "soluk"), yil = el("div", "yili", hedefac, el("div", "yilsag", bugun, hafta, seri)), hedef = el("div", "secimler"), soru = el("div", "puansor");
  hedefac.addEventListener("click", () => { hedefte = !hedefte; ver(d); });
  e.kok.append(alinti);
  const kok = el("div", "raflik", e.dis, sira, yil, hedef, soru);
  kok.style.setProperty("--ton", 34);
  hedef.classList.add("sahne", "duz"); sira.classList.add("sahne", "duz"); yil.classList.add("sahne", "duz"); soru.classList.add("sahne", "duz");

  function satir(x, i) {
    const s = el("li", "rafsat"), ilk = i > 0 && dugme("cip", "Öne al", `${x.name}: ilk sıraya al`), al = dugme("cip", "Başla", `${x.name}: okumaya başla`);
    if (ilk) ilk.addEventListener("click", () => bas(ilk, "first", { book: x.id }));
    al.addEventListener("click", () => bas(al, "start", { book: x.id }).then((o) => { if (o) { sec = x.id; sekme = "simdi"; ver(d); } }));
    s.append(el("b", "sirano", String(i + 1)), kapakResmi(x.name, x.cover), el("div", "rafyazi", el("span", "ink", x.name), el("span", "soluk", [x.author, x.pages && `${say(x.pages)} sayfa`].filter(Boolean).join(", "))), el("div", "rafyan", ilk, al));
    return s;
  }
  function tuslar() {
    const x = kitap(), okur = okunan(), yazili = Boolean(sayfa.value.trim()), yeni = Boolean(d.queue);   // an older server has no clock and no queue
    basla.hidden = Boolean(x) || !d.queue?.length; oku.hidden = !x || !yeni || Boolean(okur) || yazili; bitir.hidden = !okur || kalkiyor;
    bitti.hidden = !x || !yeni || Boolean(okur) || yazili || !x.pages || x.page < x.pages * 0.9; arti.hidden = !x?.pages || Boolean(okur) || yazili || !bitti.hidden;
    sayfa.hidden = !x?.pages || (Boolean(okur) && !kalkiyor); sayfa.placeholder = kalkiyor ? "Kaçıncı sayfadasın?" : "sayfa"; sayfa.classList.toggle("genis", kalkiyor); yaz.hidden = sayfa.hidden || !(yazili || kalkiyor); cumleac.hidden = !x || yazili || kalkiyor;
    kapat(arti, x && x.page >= x.pages);
    e.tuslar.hidden = yaziyor || (!x && basla.hidden);
  }
  function simdiCiz() {
    const x = kitap(), okur = okunan(), bekler = !x && d.queue?.[0];
    if (okur && sec !== okur.id) { sec = okur.id; return simdiCiz(); }
    if (!okur) kalkiyor = false;
    e.yaz((x || bekler)?.name || "", "Okuduğun kitap yok", (x || bekler)?.cover);
    e.secenek(okur ? [] : d.books.map((b) => b.id), sec, (id) => { sec = id; yaziyor = false; ver(d); });
    clearInterval(saat);
    if (bekler) return e.durum.replaceChildren(el("div", "soluk", [bekler.author, bekler.pages && `${say(bekler.pages)} sayfa`].filter(Boolean).join(", ")), el("div", "ink", "Sırada ilk"));
    if (!x) return e.durum.replaceChildren();
    const yazar = x.author && el("div", "soluk tek", x.author);
    if (okur) {
      const goster = () => n.yaz(saatli(d.sitting.seconds + (performance.now() - alindi) / 1000));
      goster(); saat = setInterval(() => { if (!document.hidden) goster(); }, 1000);
      okuyor.append(n.kok);
      return e.durum.replaceChildren(okuyor, el("div", "soluk", `${say(x.page)}. sayfadan başladın`));
    }
    if (!x.pages) return e.durum.replaceChildren(...[yazar, el("div", "soluk", "Sayfa sayısı yazılı değil")].filter(Boolean));
    n.yaz(Math.floor(x.page / x.pages * 100), `${say(x.page)} / ${say(x.pages)}`, "%");
    const kalan = [x.left && `${okumaSuresi(x.left)} kaldı`, x.end && `${gunAy(x.end)} biter`].filter(Boolean).join(", ");
    e.durum.replaceChildren(...[yazar, n.kok, cbar(x.page / x.pages), kalan && el("div", "soluk", kalan)].filter(Boolean));
  }
  function yilCiz() {
    const biten = d.finished || 0, enc = Math.max(20, ...(d.week || []).map((g) => g.pages));
    const sayi = rakam();
    sayi.yaz(biten, d.goal ? `/ ${d.goal} kitap` : "kitap");
    hedefac.replaceChildren(sayi.kok, d.goal ? cbar(biten / d.goal) : el("span", "ink", "hedef seç")); hedefac.setAttribute("aria-label", "Yıllık hedefi değiştir"); hedefac.setAttribute("aria-expanded", String(hedefte));
    bugun.textContent = d.today ? `Bugün ${say(d.today)} sayfa` : "Bugün henüz yok"; seri.textContent = d.streak > 1 ? `${d.streak} gün üst üste` : "";
    hafta.replaceChildren(...(d.week || []).map((g, i, l) => {
      const dolu = g.pages ? Math.max(1, Math.round(sinirla(g.pages / enc) * 4)) : 0, s = el("span", i === l.length - 1 ? "on" : "", el("em", "", g.pages ? say(g.pages) : ""), el("pre", "", [3, 2, 1, 0].map((j) => (j < dolu ? "##" : "··")).join("\n")), el("small", "", KISA_GUN[haftaGunu(g.date)]));
      s.title = `${gunAy(g.date)}: ${say(g.pages)} sayfa`; s.setAttribute("role", "img"); s.setAttribute("aria-label", s.title);
      return s;
    }));
    hedef.replaceChildren(...[0, 6, 12, 24, 36, 52].map((h) => secenek(h ? `${h} kitap` : "Yok", (d.goal || 0) === h, (b) => bas(b, "goal", { books: h }).then(() => { hedefte = false; ver(d); }))));
  }
  function ver(yeni) {
    d = yeni; alindi = performance.now();
    if (!kitap()) sec = d.books[0]?.id || "";
    ust.kok.hidden = !d.queue; if (!d.queue) sekme = "simdi";
    ust.ver(sekme, { sira: d.waiting });
    const simdi = sekme === "simdi";
    e.geri.hidden = !d.undo;
    simdiCiz(); tuslar(); e.yonCiz();
    e.dis.hidden = !simdi; alinti.hidden = !yaziyor || !kitap(); e.durum.hidden = !alinti.hidden;
    sira.hidden = sekme !== "sira"; yil.hidden = sekme !== "yil" || hedefte; hedef.hidden = sekme !== "yil" || !hedefte;
    if (d.queue) { degistiyse(sira, d.queue, () => (d.queue.length ? d.queue.map(satir) : [el("li", "bosyazi", "Sırada kitap yok")])); yilCiz(); }
    puanSor(soru, d, bas);
  }
  return { kok, yan: ust.kok, ver };
}
