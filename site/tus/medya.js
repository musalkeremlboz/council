// Everything the owner reads, watches, plays and listens to, on one page (council/panels_library.py). Its front has what is open
// now, what comes soon and a fan of covers for each kind; a kind opens as all its covers by where they stand; a cover opens as
// the work itself: its episodes, achievements, pages. One field looks through the lists and, asked to, outside them, and what is
// found there is added with one press. What the owner thinks of a work is written on it here and kept on its page in Notion
// (council/panels_work.py); games come from the accounts connected under "Hesaplar" (council/panels_accounts.py). The looks
// share this file (each gives it its own elements) and medya.css.
import { stil } from "./tema.js";

const TUR = { series: ["Diziler", "Dizi", "watch", "r-mavi"], film: ["Filmler", "Film", "watch", "r-mercan"], game: ["Oyunlar", "Oyun", "game", "r-sari"], book: ["Kitaplar", "Kitap", "book", "r-mor"], podcast: ["Podcastler", "Podcast", "podcast", "r-yesil"] };
const HAL = {
  watch: { now: "İzliyorum", next: "Sırada", wish: "İzleyeceğim", paused: "Ara verdim", done: "İzledim", dropped: "Bıraktım" },
  film: { wish: "İzleyeceğim", done: "İzledim", dropped: "Bıraktım" },   // seen in one sitting: never "now"
  game: { now: "Oynuyorum", next: "Kütüphanemde", wish: "İstek", paused: "Ara verdim", done: "Bitirdim", dropped: "Bıraktım" },
  online: { now: "Oynuyorum", paused: "Ara verdim", dropped: "Bıraktım" },   // it has no end
  book: { now: "Okuyorum", next: "Sırada", wish: "Okuyacağım", paused: "Ara verdim", done: "Okudum", dropped: "Bıraktım" },
  podcast: { now: "Takipte", done: "Takip dışı" },
};
const SIRA = ["now", "next", "wish", "paused", "done", "dropped"], EKLE = ["wish", "next", "now"];
/** Which words tell where a work stands. */
const soz = (w) => (w.online ? "online" : w.kind === "film" ? "film" : TUR[w.kind][2]), halAdi = (w) => HAL[soz(w)][w.is] || HAL[TUR[w.kind][2]][w.is];
const HESAP = { steam: "Profil sayfanın adresi", riot: "Riot adın, örnek: Ad#TR1" };
const SES = [["good", "Beğendiklerim"], ["bad", "Beğenmediklerim"], ["text", "Yorumum"]], ODUL_ON = 12, ENBUYUK = 1600;
/** A picture of the owner made small enough to send: no side longer than ENBUYUK, as JPEG, without where it was taken. */
async function kucult(dosya) {
  const r = await createImageBitmap(dosya), o = Math.min(1, ENBUYUK / Math.max(r.width, r.height)), c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(r.width * o)); c.height = Math.max(1, Math.round(r.height * o)); c.getContext("2d").drawImage(r, 0, 0, c.width, c.height); r.close();
  return c.toDataURL("image/jpeg", 0.86).split(",")[1];
}
const ust_ = (x) => x.toLocaleUpperCase("tr"), kucuk = (x) => x.toLocaleLowerCase("tr").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replaceAll("ı", "i");
const sayi = (x) => String(Math.round(x * 10) / 10).replace(".", ",");
const gunFarki = (bugun, gun) => Math.round((Date.parse(gun) - Date.parse(bugun)) / 86400000);
/** The episode after the last one seen, or null when all are. */
export function siradaki({ season: s, episode: b, counts: c }) {
  return !c?.length || b < (c[s - 1] ?? 0) ? [s, b + 1] : s < c.length ? [s + 1, 1] : null;
}
/** How much of a work is behind, 0-1, or null when that cannot be said. */
export function pay(w) {
  if (w.kind === "book") return w.pages ? Math.min(1, w.page / w.pages) : null;
  if (w.kind === "game") return w.prizes ? (w.won || 0) / w.prizes : null;
  const hepsi = (w.counts || []).reduce((a, b) => a + b, 0);
  return hepsi ? Math.min(1, (w.counts.slice(0, w.season - 1).reduce((a, b) => a + b, 0) + w.episode) / hepsi) : null;
}

export const medya = ({ el, dugme, kutu, kapakResmi, degistiyse, puan, gunAy, isaret }) => ({ bas, bak, soyle }) => {
  let d = null, tur = "", suz = "", acik = "", acilan = null, bolme = 0, bulunan = null, ariyor = "", yer = [], yazilan = null, hepOdul = false, geriAlindi = false, ayrilan = "";
  const taslak = new Map();   // what is being written and not saved yet, by its field
  const kutucuk = kutu("Ara ya da ekle"), sil = dugme("medsil", isaret("carpi"), "Aramayı temizle"), govde = el("div", "medgovde"), sekme = el("div", "medsekme");
  const kok = el("div", "med r-mor", el("div", "medust", el("div", "medara", isaret("ara"), kutucuk, sil), sekme), govde);
  const adlar = [["", "Hepsi"], ...Object.entries(TUR).map(([k, [ad]]) => [k, ad]), ["hesap", "Hesaplar"]].map(([k, ad]) => {
    const b = dugme("medsek", ad); b.dataset.k = `tur-${k}`; b.addEventListener("click", () => { kutucuk.value = ""; bulunan = null; acik = ""; suz = ""; tur = k; git(); }); return [k, b];
  }), eserTuru = () => (TUR[tur] ? tur : "");
  sekme.append(...adlar.map((x) => x[1]));
  const kim = (id) => d.works.find((w) => w.id === id), yazili = () => kutucuk.value.trim();
  kutucuk.type = "search"; kutucuk.maxLength = 80; kutucuk.enterKeyHint = "search"; kutucuk.dataset.k = "ara";
  kutucuk.addEventListener("input", () => { if (bulunan && bulunan.text !== yazili()) bulunan = null; acik = ""; ciz(); });
  kutucuk.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); disarida(); } if (e.key === "Escape" && kutucuk.value) { kutucuk.value = ""; bulunan = null; ciz(); } });
  sil.addEventListener("click", () => { kutucuk.value = ""; bulunan = null; ciz(); kutucuk.focus({ preventScroll: true }); });
  kok.addEventListener("keydown", (e) => { if (e.key === "Escape" && acik) geri(); });

  // ---------- from one view to another
  function git() { govde.dataset.no = ""; govde.classList.remove("medgelir"); void govde.offsetWidth; govde.classList.add("medgelir"); ciz(); govde.scrollTop = 0; }
  function ac(id) { yer.push([acik, govde.scrollTop]); acik = id; acilan = yazilan = null; hepOdul = false; bolme = 0; git(); govde.querySelector(".medgeri")?.focus({ preventScroll: true }); getir(id); }
  function geri() { const [once, kay] = yer.pop() || ["", 0]; acik = once; acilan = yazilan = null; hepOdul = false; govde.dataset.no = ""; ciz(); govde.scrollTop = kay; if (once) getir(once); }
  async function getir(id) { const s = await bak("show", { item: id }); if (acik !== id) return; acilan = s?.open || { eksik: true }; ciz(); oku(id); }
  /** The words and pictures on its page in Notion: read after the rest, for they take longer. */
  async function oku(id) { const s = await bak("words", { item: id }); if (acik !== id) return; yazilan = s?.words || yazilan || { eksik: true }; ciz(); }
  async function disarida() {
    const text = yazili();
    if (text.length < 2) return soyle("En az iki harf yaz.", true);
    ariyor = text; ciz();
    const s = await bak("find", { text, ...(eserTuru() ? { kind: tur } : {}) });
    ariyor = ""; if (yazili() === text) bulunan = s?.found || null;
    ciz();
  }
  const yap = (b, eylem, w, ek = {}) => bas(b, eylem, { item: w.id, ...ek });
  /** Something goes onto the page of a work; when it is there, its fields are emptied and the page is read again. */
  const yazdir = (b, eylem, w, ek, alanlar = []) => yap(b, eylem, w, ek).then((o) => { if (o) { for (const a of alanlar) taslak.delete(a); oku(w.id); } return o; });

  // ---------- parts
  const seri = (sinif, ...ic) => el("div", `medseri ${sinif}`, ...ic);
  const bolum = (ad, ...ic) => el("section", "medbolum", el("h2", "", ad), ...ic);
  const cubuk = (p) => { const b = el("i", "medbar", el("i")); b.firstChild.style.width = `${(p * 100).toFixed(1)}%`; return b; };
  const kapak = (w, sinif = "") => { const k = kapakResmi(w.name, w.cover, `${w.kind === "podcast" ? "medkare" : ""} ${sinif}`), i = k.querySelector("img"); if (i) i.loading = "lazy"; return k; };
  /** What stands behind a work, one scheme for all: a wide scene without words on it, cut and darkened alike; where there is
   *  none, its cover so large and soft that nothing on it can be read. The cover itself stands before it in its colours. */
  function arka(w, genis = w.wide) {
    const r = kapakResmi("", genis || w.cover, "medsahne"), a = el("span", `medarka${genis ? "" : " medpus"}`, r); a.setAttribute("aria-hidden", "true");
    if (genis) r.querySelector("img")?.addEventListener("error", () => a.replaceWith(arka(w, "")));
    return a;
  }
  /** A field whose words outlive a redraw. */
  function alan(no, ipucu, ilk = "", cok = false) {
    const i = cok ? el("textarea") : kutu(ipucu);
    if (cok) { i.placeholder = ipucu; i.setAttribute("aria-label", ipucu); i.rows = 3; i.maxLength = 4000; }
    i.dataset.k = no; i.value = taslak.get(no) ?? ilk;
    i.addEventListener("input", () => (i.value === ilk ? taslak.delete(no) : taslak.set(no, i.value)));
    return i;
  }
  const girince = (i, is) => i.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); is(); } });
  function nerede(w) {
    if (w.kind === "series") { const s = siradaki(w); return !s ? "Bitti" : `${s[0]}. sezon ${s[1]}. bölüm`; }
    if (w.kind === "book") return w.pages ? `Sayfa ${w.page} / ${w.pages}` : `Sayfa ${w.page}`;
    if (w.kind === "game") return [w.hours && `${sayi(w.hours)} saat`, w.prizes && w.won && `${w.won} / ${w.prizes} başarım`].filter(Boolean).join(", ") || halAdi(w);
    return [w.year, w.minutes && `${w.minutes} dk`].filter(Boolean).join(", ");
  }
  function simdiKart(w) {
    const p = pay(w), a = dugme("medac", "", w.name), s = w.kind === "series" && siradaki(w), k = el("article", `medkart ${TUR[w.kind][3]}`, arka(w), kapak(w, "medon"), a);
    a.dataset.k = `ac-${w.id}`; a.addEventListener("click", () => ac(w.id));
    k.append(el("div", "medkartyazi", el("span", "medtur", ust_(TUR[w.kind][1])), el("b", "", w.name), el("span", "", [nerede(w), s && w.called].filter(Boolean).join(" · ")), p !== null && cubuk(p)));
    if (s) {
      const b = dugme("medtamam", isaret("tik"), `${w.name}: ${s[0]}. sezon ${s[1]}. bölümü izledim`);
      b.title = "İzledim"; b.addEventListener("click", () => yap(b, "seen", w, { season: s[0], number: s[1] })); k.append(b);
    }
    return k;
  }
  function afis(w, alt, rozet, ad = w.name) {
    const b = dugme("medafis", "", [w.name, halAdi(w), alt].filter(Boolean).join(", "));
    b.dataset.k = `af-${w.id}`; b.title = w.name; b.append(el("span", "medyuz", kapak(w), rozet && el("span", "medrozet", rozet)), el("b", "", ad), alt && el("span", "", alt)); b.addEventListener("click", () => ac(w.id));
    return b;
  }
  const altYazi = (w) => (w.stars ? "★".repeat(w.stars) : ["now", "paused"].includes(w.is) && w.kind !== "podcast" ? nerede(w) : w.by || (w.year ? String(w.year) : ""));
  function yakin(s) {
    const w = kim(s.id), n = gunFarki(d.today, s.date);
    return w && afis(w, [gunAy(s.date), s.season && `S${s.season} B${s.episode}`].filter(Boolean).join(" · "), n <= 0 ? "Bugün" : n === 1 ? "Yarın" : `${n} gün`);
  }
  function turKart(k) {
    const l = d.works.filter((w) => w.kind === k), b = dugme(`medturkart ${TUR[k][3]}`, "", `${TUR[k][0]}: ${l.length}`), yuzler = [...l].sort((a, z) => Boolean(z.cover) - Boolean(a.cover) || SIRA.indexOf(a.is) - SIRA.indexOf(z.is)).slice(0, 3);
    b.dataset.k = `kart-${k}`; b.append(el("span", "medyelpaze", ...(yuzler.length ? yuzler.map((w) => kapak(w)) : [isaret(k)])), el("b", "", TUR[k][0]), el("span", "", String(l.length)));
    b.addEventListener("click", () => { tur = k; git(); });
    return b;
  }
  function yeniBolum(e) {
    const w = kim(e.id); if (!w) return null;
    const b = dugme("medekle", "Sıraya", `${e.name}: sıraya ekle`); b.addEventListener("click", () => bas(b, "queue", { item: e.id, episode: e.episode }));
    return el("li", "medsat", kapak(w, "medkucuk"), el("div", "medyazi", el("b", "", e.name), el("span", "", [w.name, gunAy(e.date), e.minutes && `${e.minutes} dk`].filter(Boolean).join(" · "))), b);
  }

  // ---------- works that belong together
  const seriAdi = (w) => kucuk(w.saga || "").replace(/[^\p{L}\p{N}]/gu, "");
  const serideki = (a, z) => (a.part || 1e3) - (z.part || 1e3) || (a.year || 1e4) - (z.year || 1e4) || a.name.localeCompare(z.name, "tr");
  /** Among its own a work goes without the name they all begin with: "Harry Potter ve Ateş Kadehi" is "Ateş Kadehi". */
  function kendiAdi(w) {
    if (!kucuk(w.name).startsWith(kucuk(w.saga))) return w.name;
    const m = w.name.slice(w.saga.length).match(/^(?:\s*[:–—-]\s*|\s+(?:ve|and the|and)\s+)(.{3,})$/iu);
    return m ? m[1] : w.name;
  }
  /** The series of which the lists hold more than one work: [[its name, its works in their order]]. */
  function seriler(l) {
    const m = new Map();
    for (const w of l) { const s = seriAdi(w); if (s) m.set(s, [...(m.get(s) || []), w]); }
    return [...m.values()].filter((x) => x.length > 1).map((x) => [x[0].saga, x.sort(serideki)]).sort((a, z) => a[0].localeCompare(z[0], "tr"));
  }
  /** All of the series on the page of one of them: first those of its own kind, the open one marked, then the others. */
  function ayniSeri(w) {
    const s = seriAdi(w), l = s ? d.works.filter((x) => seriAdi(x) === s) : [], tur_ = Object.keys(TUR), yer_ = (x) => (x.kind === w.kind ? -1 : tur_.indexOf(x.kind));
    return l.length > 1 && bolum("Aynı seriden", seri("medayni", ...l.sort((a, z) => yer_(a) - yer_(z) || serideki(a, z)).map((x) => {
      const b = afis(x, x.kind === w.kind ? halAdi(x) : TUR[x.kind][1], x.part && x.kind === w.kind ? String(x.part) : "", kendiAdi(x));
      if (x.id === w.id) { b.classList.add("medburada"); b.setAttribute("aria-current", "true"); b.disabled = true; b.dataset.kapali = "1"; }
      return b;
    })));
  }

  // ---------- the front, a kind, what was looked for
  function on() {
    const l = d.works, simdi = l.filter((w) => w.is === "now" && w.kind !== "podcast" && !w.online), sira = [...l.filter((w) => w.is === "next" && w.kind !== "game"), ...l.filter((w) => w.is === "wish")].slice(0, 14);
    return [
      simdi.length > 0 && bolum("Şu an", seri("medgenis", ...simdi.map(simdiKart))),
      d.soon.length + d.fresh.length > 0 && el("div", "medikili", d.soon.length > 0 && bolum("Yakında", seri("", ...d.soon.map(yakin))),
        d.fresh.length > 0 && bolum("Yeni bölümler", el("ul", "medliste", ...d.fresh.slice(0, 4).map(yeniBolum).filter(Boolean)))),
      el("div", "medturler", ...Object.keys(TUR).map(turKart)),
      sira.length > 0 && bolum("Sırada", seri("", ...sira.map((w) => afis(w, altYazi(w))))),
    ];
  }
  function birTur() {
    const l = d.works.filter((w) => w.kind === tur), hal = { ...HAL[TUR[tur][2]], ...HAL[tur], online: "Online" }, yeri = (w) => (w.online ? "online" : w.is), dizi = seriler(l);
    const var_ = ["now", "online", ...SIRA.slice(1)].filter((h) => l.some((w) => yeri(w) === h)), gor = suz && var_.includes(suz) ? [suz] : var_;
    const hap = (h, ad, n) => { const b = dugme("medhap", ad); b.append(el("i", "", String(n))); b.dataset.k = `hap-${h}`; b.setAttribute("aria-pressed", String((suz || "") === h)); b.addEventListener("click", () => { suz = h; ciz(); }); return b; };
    const son = (a, z) => (z.finished || "").localeCompare(a.finished || "");
    if (!l.length) return [el("div", "medbos", isaret(tur), el("b", "", "Burası boş"), el("span", "", "Yukarıya adını yaz, ekle"))];
    const ust = var_.length + dizi.length > 1 && el("div", "medhaplar", hap("", "Hepsi", l.length), ...var_.map((h) => hap(h, hal[h], l.filter((w) => yeri(w) === h).length)), dizi.length > 0 && hap("seri", "Seriler", dizi.length));
    if (suz === "seri" && dizi.length) return [ust, ...dizi.map(([ad, x]) => bolum(ad, seri("", ...x.map((w) => afis(w, halAdi(w), w.part ? String(w.part) : "", kendiAdi(w))))))];
    return [ust,
      ...gor.map((h) => bolum(hal[h], (h === "now" || h === "online") && tur !== "podcast" ? seri("medgenis", ...l.filter((w) => yeri(w) === h).map(simdiKart)) : el("div", "medizgara", ...l.filter((w) => yeri(w) === h).sort(h === "done" ? son : () => 0).map((w) => afis(w, altYazi(w))))))];
  }
  function sonuc(x) {
    const b = dugme("medekle", x.have ? "Listende" : "Ekle", `${x.name}: ${x.have ? "listende" : "ekle"}`);
    b.dataset.kapali = x.have ? "1" : ""; b.disabled = Boolean(x.have);
    b.addEventListener("click", () => bas(b, "bring", { kind: x.kind, ref: x.ref, ...(x.kind === "podcast" ? {} : { to: "wish" }) }).then((o) => { if (o) { x.have = true; govde.dataset.no = ""; ciz(); } }));
    return el("li", "medsat", kapak(x, "medkucuk"), el("div", "medyazi", el("b", "", x.name), el("span", "", [TUR[x.kind][1], x.year, x.by].filter(Boolean).join(" · "))), b);
  }
  function aranan() {
    const q = kucuk(yazili()), l = d.works.filter((w) => (!eserTuru() || w.kind === tur) && (kucuk(w.name).includes(q) || kucuk(w.by || "").includes(q))).slice(0, 12), dis = dugme("meddis", ariyor ? "Aranıyor" : `Dışarıda ara: ${yazili()}`);
    dis.classList.toggle("medbekler", Boolean(ariyor)); dis.dataset.kapali = ariyor ? "1" : ""; dis.disabled = Boolean(ariyor); dis.addEventListener("click", disarida);
    return [l.length > 0 && bolum("Listende", el("div", "medizgara", ...l.map((w) => afis(w, halAdi(w))))),
      bulunan ? bolum("Eklenebilir", bulunan.works.length ? el("ul", "medliste", ...bulunan.works.map(sonuc)) : el("div", "medbos", el("b", "", "Bulunamadı"))) : dis];
  }

  const gunYil = (g) => gunAy(g) + (g.slice(0, 4) === d.today.slice(0, 4) ? "" : ` ${g.slice(0, 4)}`);

  // ---------- the accounts the games come from
  function hesap(h) {
    const ipucu = HESAP[h.place] || "Adın", no = `hesap-${h.place}`, yeni = !h.on || Boolean(h.wrong);
    const saat = h.at && (h.at.slice(0, 10) === d.today ? h.at.slice(11, 16) : gunYil(h.at.slice(0, 10)));
    const k = el("section", "medhesap", el("div", "medhesapust", el("h2", "", h.name), h.on && el("span", "medgun", [h.who, h.games && `${h.games} oyun`, h.left ? `${h.left} sırada` : saat && `son bakış ${saat}`].filter(Boolean).join(" · "))));
    if (h.wrong) k.append(el("p", "medyanlis", h.wrong));
    if (yeni) {
      const kim_ = alan(`${no}-who`, ipucu, h.who || ""), key = alan(`${no}-key`, "Anahtar"), b = dugme("medana", h.on ? "Yenile" : "Bağla"), al = el("a", "medbag", "Anahtarı buradan al");
      key.type = "password"; key.autocomplete = "new-password"; kim_.autocapitalize = key.autocapitalize = "off"; kim_.spellcheck = false; al.href = h.keys_at || ""; al.target = "_blank"; al.rel = "noopener noreferrer";
      const is = () => (!kim_.value.trim() || !key.value.trim() && !h.on ? soyle("İki alanı da doldur.", true) : bas(b, "connect", { place: h.place, who: kim_.value.trim(), key: key.value.trim() }).then((o) => { if (o) { taslak.delete(`${no}-who`); taslak.delete(`${no}-key`); govde.dataset.no = ""; ciz(); } }));
      b.addEventListener("click", is); girince(kim_, () => key.focus()); girince(key, is);
      k.append(el("div", "medform", kim_, key, b), h.keys_at && al);
    }
    if (h.on) {
      const emin = ayrilan === h.place, x = dugme("medekle", emin ? "Evet, ayır" : "Ayır", `${h.name} hesabını ayır`);
      x.dataset.k = `${no}-ayir`; x.addEventListener("click", () => { if (!emin) { ayrilan = h.place; return ciz(); } ayrilan = ""; return bas(x, "disconnect", { place: h.place }); });
      k.append(el("div", "medhaplar", x));
    }
    return k;
  }
  const hesaplar = () => (d.accounts || []).map(hesap);

  // ---------- what the owner writes on a work
  function secimler(w, a) {
    const koy = (b, c, v) => yap(b, "set", w, { cell: c.name, value: v }).then((o) => { if (o) { c.value = v; ciz(); } });
    const hap = (c, ad, acik_, v) => { const b = dugme("medhap", ad); b.dataset.k = `s-${c.name}-${ad}`; b.setAttribute("aria-pressed", String(acik_)); b.addEventListener("click", () => koy(b, c, v())); return b; };
    const satir = (c) => {
      if (c.as === "checkbox") return hap(c, c.label, Boolean(c.value), () => !c.value);
      if (c.as === "date") {
        const i = el("input"); i.type = "date"; i.max = d.today; i.value = c.value || ""; i.dataset.k = `s-${c.name}`; i.setAttribute("aria-label", c.label);
        i.addEventListener("change", () => { if (i.value !== (c.value || "") && (!i.value || i.value >= "1950-01-01" && i.value <= d.today)) koy(i, c, i.value || null); });
        return i;
      }
      const cogul = c.as === "multi_select", secili = cogul ? c.value || [] : [c.value];
      return el("div", "medhaplar", ...c.options.map((o) => hap(c, o, secili.includes(o), () => (!cogul ? (c.value === o ? null : o) : secili.includes(o) ? secili.filter((x) => x !== o) : [...secili, o]))));
    };
    const l = (a.cells || []).filter((c) => c.as === "checkbox" || c.as === "date" || c.options?.length);
    return l.length > 0 && el("div", "medsecim", ...l.map((c) => el("div", "medalan", c.as === "checkbox" ? null : el("span", "medetiket", c.label), satir(c))));
  }
  function elestiri(w, y) {
    const b = dugme("medana", "Kaydet"), no = (s) => `${w.id}-${s}`, kirli = () => SES.filter(([s]) => taslak.has(no(s)) && taslak.get(no(s)).trim() !== y.review[s]);
    const bak_ = () => { const n = !kirli().length; b.hidden = n; };
    const alanlar = SES.map(([s, ad]) => { const i = alan(no(s), ad, y.review[s], true); i.addEventListener("input", bak_); i.placeholder = ""; return el("label", `medses m-${s}`, el("span", "medetiket", ad), i); });
    b.addEventListener("click", async () => {
      for (const [s] of kirli()) { const text = taslak.get(no(s)).trim(); if (!await yap(b, "review", w, { voice: s, text })) break; y.review[s] = text; taslak.delete(no(s)); }
      oku(w.id);
    });
    bak_();
    return bolum("Eleştirim", el("div", "medsesler", ...alanlar), el("div", "medhaplar", b));
  }
  function notlar(w, s) {
    const no = `${w.id}-n${s.at}`, b = dugme("medekle", "Ekle", `${s.title}: ekle`), tablo = s.as === "table";
    if (s.as === "text") {
      const i = alan(no, s.title, s.text, true), k = dugme("medana", "Kaydet"), bak_ = () => { k.hidden = !taslak.has(no); }; i.placeholder = ""; i.addEventListener("input", bak_); bak_(); k.addEventListener("click", () => yazdir(k, "note", w, { at: s.at, text: i.value.trim() }, [no]));
      return bolum(s.title, i, el("div", "medhaplar", k));
    }
    const hangi = tablo && alan(`${no}-h`, "Hangi bölüm", w.kind === "series" && w.episode ? `S${w.season} B${w.episode}` : ""), i = alan(no, tablo ? "Notun" : "Ekle");
    const is = () => (i.value.trim() ? yazdir(b, "note", w, { at: s.at, text: i.value.trim(), ...(hangi ? { about: hangi.value.trim() } : {}) }, [no, `${no}-h`]) : i.focus());
    i.maxLength = 500; if (hangi) { hangi.maxLength = 40; hangi.classList.add("medkisa"); } b.addEventListener("click", is); girince(i, is);
    return bolum(s.title, s.items?.length > 0 && el("ul", "mednotlar", ...s.items.map((x, n) => {
      if (s.as !== "todo") return el("li", "", x.about && el("b", "", x.about), el("span", "", x.text));
      const t = dugme(`medtik${x.done ? " on" : ""}`, x.done ? isaret("tik") : "", x.text); t.dataset.k = `${no}-${n}`; t.setAttribute("aria-pressed", String(x.done)); t.addEventListener("click", () => yazdir(t, "tick", w, { at: s.at, item_at: n, text: x.text }));
      return el("li", x.done ? "medgecti" : "", t, el("span", "", x.text));
    })), el("div", "medform", hangi, i, b));
  }
  function alintilar(w, y) {
    const no = `${w.id}-alinti`, i = alan(no, "Beğendiğin cümle"), s = alan(`${no}-s`, "Sayfa"), b = dugme("medekle", "Ekle", "Alıntı ekle"); s.inputMode = "numeric"; s.classList.add("medkisa"); i.maxLength = 500;
    const is = () => { const n = s.value.trim(); if (!i.value.trim()) return i.focus(); return n && !/^\d{1,5}$/.test(n) ? soyle("Sayfayı rakamla yaz.", true) : yazdir(b, "quote", w, { text: i.value.trim(), ...(n ? { page: Number(n) } : {}) }, [no, `${no}-s`]); };
    b.addEventListener("click", is); girince(i, is); girince(s, is);
    return bolum("Alıntılar", y.quotes.length > 0 && el("ul", "mednotlar medsozler", ...y.quotes.map((q) => el("li", "", el("span", "", q.text), q.page ? el("i", "", `s. ${q.page}`) : null))), el("div", "medform", i, s, b));
  }
  function fotograflar(w, y) {
    const sec = el("input"), b = dugme("medekle", "Fotoğraf ekle"); sec.type = "file"; sec.accept = "image/*"; sec.multiple = true; sec.hidden = true;
    b.addEventListener("click", () => sec.click());
    sec.addEventListener("change", async () => {
      for (const f of [...sec.files].slice(0, 10)) {
        let data = ""; try { data = await kucult(f); } catch { soyle("Bu resim açılamadı.", true); break; }
        if (!await yap(b, "photo", w, { data })) break;
      }
      sec.value = ""; oku(w.id);
    });
    return bolum(w.kind === "game" ? "Ekran görüntülerim" : "Fotoğraflarım", y.photos.length > 0 && el("div", "medfotolar", ...y.photos.map((u) => { const a = el("a", "", kapakResmi("", u)); a.href = u; a.target = "_blank"; a.rel = "noopener noreferrer"; a.setAttribute("aria-label", "Fotoğrafı büyük aç"); return a; })), el("div", "medhaplar", b, sec));
  }
  function benim(w) {
    const y = yazilan;
    if (!y) return [el("div", "medbekle", el("i"), el("i"), el("i"))];
    if (y.eksik) { const b = dugme("meddis", "Yazdıklarım açılamadı, yeniden dene"); b.addEventListener("click", () => { yazilan = null; ciz(); oku(w.id); }); return [b]; }
    return [y.review && elestiri(w, y), ...y.sections.map((s) => notlar(w, s)), y.quotes && alintilar(w, y), y.photos && fotograflar(w, y)];
  }

  // ---------- one work
  function bolumler(w, a) {
    const c = w.counts?.length ? w.counts : (a.episodes || []).reduce((n, e) => { n[e.season - 1] = Math.max(n[e.season - 1] || 0, e.number); return n; }, []);
    if (!c.length && !a.episodes?.length) return null;
    const sezonlar = c.length || Math.max(...a.episodes.map((e) => e.season)), s = Math.min(sezonlar, bolme || siradaki(w)?.[0] || w.season || 1), adli = (a.episodes || []).filter((e) => e.season === s);
    const l = adli.length ? adli : Array.from({ length: c[s - 1] || 0 }, (_, i) => ({ season: s, number: i + 1, name: "", date: "" }));
    return bolum("Bölümler", sezonlar > 1 && el("div", "medhaplar", ...Array.from({ length: sezonlar }, (_, i) => { const b = dugme("medhap", `${i + 1}. sezon`); b.dataset.k = `sez-${i}`; b.setAttribute("aria-pressed", String(s === i + 1)); b.addEventListener("click", () => { bolme = i + 1; ciz(); }); return b; })),
      el("ul", "medliste medbolumler", ...l.map((e) => {
        const g = e.season < w.season || (e.season === w.season && e.number <= w.episode), sonra = e.date > d.today, t = dugme(`medtik${g ? " on" : ""}`, g ? isaret("tik") : "", `${e.season}. sezon ${e.number}. bölüm${g ? ", izlendi" : ""}`);
        t.setAttribute("aria-pressed", String(g)); t.dataset.k = `b-${e.season}-${e.number}`; t.dataset.kapali = sonra ? "1" : ""; t.disabled = sonra; t.addEventListener("click", () => { bolme = s; yap(t, "seen", w, { season: e.season, number: e.number }); });
        return el("li", `medsat${g ? " medgecti" : ""}`, el("span", "medno", String(e.number)), el("div", "medyazi", el("b", "", e.name || `${e.number}. bölüm`), e.date && el("span", "", gunYil(e.date))), t);
      })));
  }
  function basarimlar(w, a) {
    const hepsi = [...(a.achievements || [])].sort((x, z) => z.won - x.won || (z.at || "").localeCompare(x.at || "")), l = hepOdul ? hepsi : hepsi.slice(0, ODUL_ON), kac = hepsi.filter((x) => x.won).length;
    const dahasi = l.length < hepsi.length && dugme("meddis", `Hepsini göster: ${hepsi.length}`);
    if (dahasi) { dahasi.dataset.k = "odul-hepsi"; dahasi.addEventListener("click", () => { hepOdul = true; ciz(); }); }
    return l.length > 0 && bolum(`Başarımlar ${kac} / ${hepsi.length}`, cubuk(kac / hepsi.length), el("ul", "medliste medodul", ...l.map((x) => {
      const bilgi = el("div", "medyazi", el("b", "", x.name), el("span", "", [x.text, x.share && `%${sayi(x.share)}`].filter(Boolean).join(" · ")));
      if (a.told) return el("li", `medsat ${x.won ? "medkazan" : "medyok"}`, kapakResmi("", x.icon, "medkucuk medkare"), bilgi, x.won && el("span", "medgun", x.at ? gunYil(x.at) : isaret("tik")));   // the account says it
      const t = dugme(`medtik${x.won ? " on" : ""}`, x.won ? isaret("tik") : "", `${x.name}${x.won ? ", kazanıldı" : ""}`);
      t.setAttribute("aria-pressed", String(x.won)); t.dataset.k = `o-${x.id}`; t.addEventListener("click", () => yap(t, "won", w, { prize: x.id }).then((o) => { if (o) { x.won = !x.won; ciz(); } }));
      return el("li", `medsat${x.won ? " medgecti medkazan" : ""}`, kapakResmi("", x.icon, "medkucuk medkare"), bilgi, t);
    })), dahasi);
  }
  function sayfalar(w) {
    const i = kutu("Sayfa", "numeric"), b = dugme("medana", "Kaydet"), yaz = (n, t) => yap(t, "page", w, { page: Math.min(w.pages || 1e5, n) }).then((o) => { if (o) i.value = ""; });
    const git_ = () => { const n = Number(i.value.trim()); return /^\d{1,5}$/.test(i.value.trim()) && (!w.pages || n <= w.pages) ? yaz(n, b) : soyle("Kaldığın sayfayı yaz.", true); };
    b.addEventListener("click", git_); i.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); git_(); } });
    return bolum("Kaldığın yer", el("div", "medsayfa", el("strong", "", String(w.page)), w.pages > 0 && el("span", "", `/ ${w.pages} sayfa`), w.pages > 0 && cubuk(pay(w))),
      el("div", "medhaplar", i, b, ...[10, 25].map((n) => { const t = dugme("medhap", `+${n}`, `${n} sayfa ileri`); t.addEventListener("click", () => yaz(w.page + n, t)); return t; })));
  }
  const yayin = (w, a) => a.feed?.length > 0 && bolum("Bölümler", el("ul", "medliste", ...a.feed.map((e) => {
    const b = dugme("medekle", e.have ? "Listende" : "Sıraya", `${e.name}: ${e.have ? "listende" : "sıraya ekle"}`); b.dataset.kapali = e.have ? "1" : ""; b.disabled = e.have;
    b.addEventListener("click", () => bas(b, "queue", { item: w.id, episode: e.id }).then((o) => { if (o) { e.have = true; govde.dataset.no = ""; ciz(); } }));
    return el("li", "medsat", el("div", "medyazi", el("b", "", e.name), el("span", "", [gunAy(e.date), e.minutes && `${e.minutes} dk`].filter(Boolean).join(" · "))), b);
  })));
  function eser(w) {
    const a = acilan || {}, g = dugme("medgeri", isaret("geri"), "Geri"), hal = HAL[soz(w)], haller = (d.stands[soz(w)] || Object.keys(hal)).filter((h) => hal[h]);
    g.append("Geri"); g.dataset.k = "geri"; g.addEventListener("click", geri);
    const sure = w.kind === "series" ? w.counts?.length && `${w.counts.length} sezon` : w.kind === "book" ? w.pages && `${w.pages} sayfa` : w.kind === "game" ? w.hours && `${sayi(w.hours)} saat oynadın` : a.minutes && `${a.minutes} dk`;
    const bas_ = el("div", `medgor ${TUR[w.kind][3]}`, arka(w, a.wide || w.wide), g, el("div", "medbilgi", kapak(w), el("div", "medad", el("h1", "", w.name), a.original && a.original !== w.name && el("span", "medasil", a.original),
      el("span", "medmeta", [TUR[w.kind][1], w.year, ...(Array.isArray(a.genres) ? a.genres.slice(0, 3) : []), sure].filter(Boolean).join(" · ")), w.by && el("span", "medmeta", w.by))));
    const halSec = el("div", "medhaplar medhal", ...haller.map((h) => { const b = dugme("medhap", hal[h]); b.dataset.k = `hal-${h}`; b.setAttribute("aria-pressed", String(w.is === h)); b.addEventListener("click", () => (w.is === h ? null : yap(b, "status", w, { to: h }))); return b; }));
    return [bas_, el("div", "medic", el("div", "medkomut", halSec, puan(w.stars || 0, (n, b) => yap(b, "rate", w, { stars: n }), w.name)),
      a.about && el("p", "medozet", a.about), w.kind === "book" && sayfalar(w), ayniSeri(w),
      ...(!acilan ? [el("div", "medbekle", el("i"), el("i"), el("i"))] : [secimler(w, a), w.kind === "series" && bolumler(w, a), ...benim(w), basarimlar(w, a), yayin(w, a)]),
      a.cast && bolum("Oyuncular", el("p", "medozet", a.cast)))];
  }

  function ciz() {
    if (!d) return;
    const w = acik && kim(acik), ara = yazili();
    if (acik && !w) { acik = ""; acilan = null; }
    for (const [k, b] of adlar) b.setAttribute("aria-pressed", String(k === tur));
    adlar.at(-1)[1].hidden = !d.accounts; if (!d.accounts && tur === "hesap") tur = "";
    sil.hidden = !ara; kok.dataset.g = w ? "eser" : ara ? "ara" : tur || "on";
    const ne = w ? ["eser", w, w.saga && d.works.filter((x) => seriAdi(x) === seriAdi(w)), acilan, yazilan, hepOdul, bolme, d.today, d.stands] : ara ? ["ara", ara, tur, ariyor, bulunan, d.works] : tur === "hesap" ? ["hesap", d.accounts, ayrilan, d.today] : tur ? ["tur", tur, suz, d.works, d.today] : ["on", d.works, d.soon, d.fresh, d.today];
    const kaymis = [...govde.querySelectorAll(".medseri")].map((x) => x.scrollLeft), no = govde.dataset.no, odak = document.activeElement, k = govde.contains(odak) && odak.dataset.k, secim = k && /^(INPUT|TEXTAREA)$/.test(odak.tagName) && odak.type !== "date" ? [odak.selectionStart, odak.selectionEnd] : null;
    degistiyse(govde, ne, () => (w ? eser(w) : ara ? aranan() : tur === "hesap" ? hesaplar() : tur ? birTur() : on()).filter(Boolean));
    if (no && no !== govde.dataset.no) govde.querySelectorAll(".medseri").forEach((x, i) => { x.scrollLeft = kaymis[i] || 0; });   // a press leaves the rows where they were
    if (k && !govde.contains(document.activeElement)) { const y = [...govde.querySelectorAll("[data-k]")].find((x) => x.dataset.k === k); y?.focus({ preventScroll: true }); if (y && secim) y.setSelectionRange(...secim); }
  }
  document.getElementById("geri")?.addEventListener("click", () => { geriAlindi = true; });   // what was taken back may be on the open page
  return { kok, ver(yeni) { const eski = d; d = yeni; if (geriAlindi && eski !== yeni) { geriAlindi = false; if (acik) getir(acik); } ciz(); } };
};
/** The sheet of this page; it comes only with it. */
export const giydir = () => stil("medya");
