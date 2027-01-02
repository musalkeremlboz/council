// Everything the owner reads, watches, plays and listens to, on one page (council/panels_library.py). Its front has what is open
// now, what comes soon and a fan of covers for each kind; a kind opens as all its covers by where they stand; a cover opens as
// the work itself: its episodes, achievements, pages. One field looks through the lists and, asked to, outside them, and what is
// found there is added with one press. The five looks share this file (each gives it its own elements) and medya.css.
import { stil } from "./tema.js";

const TUR = { series: ["Diziler", "Dizi", "watch", "r-mavi"], film: ["Filmler", "Film", "watch", "r-mercan"], game: ["Oyunlar", "Oyun", "game", "r-sari"], book: ["Kitaplar", "Kitap", "book", "r-mor"], podcast: ["Podcastler", "Podcast", "podcast", "r-yesil"] };
const HAL = {
  watch: { now: "İzliyorum", next: "Sırada", wish: "İzleyeceğim", paused: "Ara verdim", done: "İzledim", dropped: "Bıraktım" },
  game: { now: "Oynuyorum", next: "Sırada", wish: "İstek", paused: "Ara verdim", done: "Bitirdim", dropped: "Bıraktım" },
  book: { now: "Okuyorum", next: "Sırada", wish: "Okuyacağım", paused: "Ara verdim", done: "Okudum", dropped: "Bıraktım" },
  podcast: { now: "Takipte", done: "Takip dışı" },
};
const SIRA = ["now", "next", "wish", "paused", "done", "dropped"], EKLE = ["wish", "next", "now"];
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
  let d = null, tur = "", suz = "", acik = "", acilan = null, bolme = 0, bulunan = null, ariyor = "", yer = [];
  const kutucuk = kutu("Ara ya da ekle"), sil = dugme("medsil", isaret("carpi"), "Aramayı temizle"), govde = el("div", "medgovde"), sekme = el("div", "medsekme");
  const kok = el("div", "med r-mor", el("div", "medust", el("div", "medara", isaret("ara"), kutucuk, sil), sekme), govde);
  const adlar = [["", "Hepsi"], ...Object.entries(TUR).map(([k, [ad]]) => [k, ad])].map(([k, ad]) => {
    const b = dugme("medsek", ad); b.dataset.k = `tur-${k}`; b.addEventListener("click", () => { kutucuk.value = ""; bulunan = null; acik = ""; suz = ""; tur = k; git(); }); return [k, b];
  });
  sekme.append(...adlar.map((x) => x[1]));
  const kim = (id) => d.works.find((w) => w.id === id), yazili = () => kutucuk.value.trim();
  kutucuk.type = "search"; kutucuk.maxLength = 80; kutucuk.enterKeyHint = "search"; kutucuk.dataset.k = "ara";
  kutucuk.addEventListener("input", () => { if (bulunan && bulunan.text !== yazili()) bulunan = null; acik = ""; ciz(); });
  kutucuk.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); disarida(); } if (e.key === "Escape" && kutucuk.value) { kutucuk.value = ""; bulunan = null; ciz(); } });
  sil.addEventListener("click", () => { kutucuk.value = ""; bulunan = null; ciz(); kutucuk.focus({ preventScroll: true }); });
  kok.addEventListener("keydown", (e) => { if (e.key === "Escape" && acik) geri(); });

  // ---------- from one view to another
  function git() { govde.dataset.no = ""; govde.classList.remove("medgelir"); void govde.offsetWidth; govde.classList.add("medgelir"); ciz(); govde.scrollTop = 0; }
  function ac(id) { yer.push([acik, govde.scrollTop]); acik = id; acilan = null; bolme = 0; git(); govde.querySelector(".medgeri")?.focus({ preventScroll: true }); getir(id); }
  function geri() { const [once, kay] = yer.pop() || ["", 0]; acik = once; acilan = null; govde.dataset.no = ""; ciz(); govde.scrollTop = kay; if (once) getir(once); }
  async function getir(id) { const s = await bak("show", { item: id }); if (acik !== id) return; acilan = s?.open || { eksik: true }; ciz(); }
  async function disarida() {
    const text = yazili();
    if (text.length < 2) return soyle("En az iki harf yaz.", true);
    ariyor = text; ciz();
    const s = await bak("find", { text, ...(tur ? { kind: tur } : {}) });
    ariyor = ""; if (yazili() === text) bulunan = s?.found || null;
    ciz();
  }
  const yap = (b, eylem, w, ek = {}) => bas(b, eylem, { item: w.id, ...ek });
  const bitir = (b, w) => yap(b, "status", w, { to: "done" }).then((o) => { if (o && acik !== w.id) ac(w.id); });   // it asks for its stars there

  // ---------- parts
  const seri = (sinif, ...ic) => el("div", `medseri ${sinif}`, ...ic);
  const bolum = (ad, ...ic) => el("section", "medbolum", el("h2", "", ad), ...ic);
  const cubuk = (p) => { const b = el("i", "medbar", el("i")); b.firstChild.style.width = `${(p * 100).toFixed(1)}%`; return b; };
  const kapak = (w, sinif = "") => { const k = kapakResmi(w.name, w.cover, `${w.kind === "podcast" ? "medkare" : ""} ${sinif}`), i = k.querySelector("img"); if (i) i.loading = "lazy"; return k; };
  /** The wide picture of a work, or its cover out of focus. */
  function arka(w, genis = w.wide) {
    const a = kapakResmi("", genis || w.cover, `medarka${genis ? "" : " medpus"}`); a.setAttribute("aria-hidden", "true"); return a;
  }
  function nerede(w) {
    if (w.kind === "series") { const s = siradaki(w); return !s ? "Bitti" : `${s[0]}. sezon ${s[1]}. bölüm`; }
    if (w.kind === "book") return w.pages ? `Sayfa ${w.page} / ${w.pages}` : `Sayfa ${w.page}`;
    if (w.kind === "game") return [w.hours && `${sayi(w.hours)} saat`, w.prizes && w.won && `${w.won} / ${w.prizes} başarım`].filter(Boolean).join(", ") || HAL.game.now;
    return [w.year, w.minutes && `${w.minutes} dk`].filter(Boolean).join(", ");
  }
  function simdiKart(w) {
    const p = pay(w), a = dugme("medac", "", w.name), s = w.kind === "series" && siradaki(w), k = el("article", `medkart ${TUR[w.kind][3]}`, arka(w), !w.wide && kapak(w, "medon"), a);
    a.dataset.k = `ac-${w.id}`; a.addEventListener("click", () => ac(w.id));
    k.append(el("div", "medkartyazi", el("span", "medtur", ust_(TUR[w.kind][1])), el("b", "", w.name), el("span", "", [nerede(w), s && w.called].filter(Boolean).join(" · ")), p !== null && cubuk(p)));
    if (s || w.kind === "film") {
      const b = dugme("medtamam", isaret("tik"), s ? `${w.name}: ${s[0]}. sezon ${s[1]}. bölümü izledim` : `${w.name}: izledim`);
      b.title = "İzledim"; b.addEventListener("click", () => (s ? yap(b, "seen", w, { season: s[0], number: s[1] }) : bitir(b, w))); k.append(b);
    }
    return k;
  }
  function afis(w, alt, rozet) {
    const b = dugme("medafis", "", [w.name, HAL[TUR[w.kind][2]][w.is], alt].filter(Boolean).join(", "));
    b.dataset.k = `af-${w.id}`; b.title = w.name; b.append(el("span", "medyuz", kapak(w), rozet && el("span", "medrozet", rozet)), el("b", "", w.name), alt && el("span", "", alt)); b.addEventListener("click", () => ac(w.id));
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

  // ---------- the front, a kind, what was looked for
  function on() {
    const l = d.works, simdi = l.filter((w) => w.is === "now" && w.kind !== "podcast"), sira = [...l.filter((w) => w.is === "next"), ...l.filter((w) => w.is === "wish")].slice(0, 14);
    return [
      simdi.length > 0 && bolum("Şu an", seri("medgenis", ...simdi.map(simdiKart))),
      d.soon.length + d.fresh.length > 0 && el("div", "medikili", d.soon.length > 0 && bolum("Yakında", seri("", ...d.soon.map(yakin))),
        d.fresh.length > 0 && bolum("Yeni bölümler", el("ul", "medliste", ...d.fresh.slice(0, 4).map(yeniBolum).filter(Boolean)))),
      el("div", "medturler", ...Object.keys(TUR).map(turKart)),
      sira.length > 0 && bolum("Sırada", seri("", ...sira.map((w) => afis(w, altYazi(w))))),
    ];
  }
  function birTur() {
    const l = d.works.filter((w) => w.kind === tur), hal = HAL[TUR[tur][2]], var_ = SIRA.filter((h) => l.some((w) => w.is === h)), gor = suz && var_.includes(suz) ? [suz] : var_;
    const hap = (h, ad, n) => { const b = dugme("medhap", ad); b.append(el("i", "", String(n))); b.dataset.k = `hap-${h}`; b.setAttribute("aria-pressed", String((suz || "") === h)); b.addEventListener("click", () => { suz = h; ciz(); }); return b; };
    const son = (a, z) => (z.finished || "").localeCompare(a.finished || "");
    if (!l.length) return [el("div", "medbos", isaret(tur), el("b", "", "Burası boş"), el("span", "", "Yukarıya adını yaz, ekle"))];
    return [var_.length > 1 && el("div", "medhaplar", hap("", "Hepsi", l.length), ...var_.map((h) => hap(h, hal[h], l.filter((w) => w.is === h).length))),
      ...gor.map((h) => bolum(hal[h], h === "now" && tur !== "podcast" ? seri("medgenis", ...l.filter((w) => w.is === h).map(simdiKart)) : el("div", "medizgara", ...l.filter((w) => w.is === h).sort(h === "done" ? son : () => 0).map((w) => afis(w, altYazi(w))))))];
  }
  function sonuc(x) {
    const b = dugme("medekle", x.have ? "Listende" : "Ekle", `${x.name}: ${x.have ? "listende" : "ekle"}`);
    b.dataset.kapali = x.have ? "1" : ""; b.disabled = Boolean(x.have);
    b.addEventListener("click", () => bas(b, "bring", { kind: x.kind, ref: x.ref, ...(x.kind === "podcast" ? {} : { to: "wish" }) }).then((o) => { if (o) { x.have = true; govde.dataset.no = ""; ciz(); } }));
    return el("li", "medsat", kapak(x, "medkucuk"), el("div", "medyazi", el("b", "", x.name), el("span", "", [TUR[x.kind][1], x.year, x.by].filter(Boolean).join(" · "))), b);
  }
  function aranan() {
    const q = kucuk(yazili()), l = d.works.filter((w) => (!tur || w.kind === tur) && (kucuk(w.name).includes(q) || kucuk(w.by || "").includes(q))).slice(0, 12), dis = dugme("meddis", ariyor ? "Aranıyor" : `Dışarıda ara: ${yazili()}`);
    dis.classList.toggle("medbekler", Boolean(ariyor)); dis.dataset.kapali = ariyor ? "1" : ""; dis.disabled = Boolean(ariyor); dis.addEventListener("click", disarida);
    return [l.length > 0 && bolum("Listende", el("div", "medizgara", ...l.map((w) => afis(w, HAL[TUR[w.kind][2]][w.is])))),
      bulunan ? bolum("Eklenebilir", bulunan.works.length ? el("ul", "medliste", ...bulunan.works.map(sonuc)) : el("div", "medbos", el("b", "", "Bulunamadı"))) : dis];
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
        return el("li", `medsat${g ? " medgecti" : ""}`, el("span", "medno", String(e.number)), el("div", "medyazi", el("b", "", e.name || `${e.number}. bölüm`), e.date && el("span", "", gunAy(e.date) + (e.date.slice(0, 4) === d.today.slice(0, 4) ? "" : ` ${e.date.slice(0, 4)}`))), t);
      })));
  }
  function basarimlar(w, a) {
    const l = a.achievements || [];
    return l.length > 0 && bolum(`Başarımlar ${l.filter((x) => x.won).length} / ${l.length}`, el("ul", "medliste medodul", ...l.map((x) => {
      const t = dugme(`medtik${x.won ? " on" : ""}`, x.won ? isaret("tik") : "", `${x.name}${x.won ? ", kazanıldı" : ""}`);
      t.setAttribute("aria-pressed", String(x.won)); t.dataset.k = `o-${x.id}`; t.addEventListener("click", () => yap(t, "won", w, { prize: x.id }).then((o) => { if (o) { x.won = !x.won; ciz(); } }));
      return el("li", `medsat${x.won ? " medgecti" : ""}`, kapakResmi("", x.icon, "medkucuk medkare"), el("div", "medyazi", el("b", "", x.name), el("span", "", [x.text, x.share && `%${sayi(x.share)}`].filter(Boolean).join(" · "))), t);
    })));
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
    const a = acilan || {}, g = dugme("medgeri", isaret("geri"), "Geri"), hal = HAL[TUR[w.kind][2]], haller = d.stands[TUR[w.kind][2]] || SIRA;
    g.append("Geri"); g.dataset.k = "geri"; g.addEventListener("click", geri);
    const sure = w.kind === "series" ? w.counts?.length && `${w.counts.length} sezon` : w.kind === "book" ? w.pages && `${w.pages} sayfa` : w.kind === "game" ? w.hours && `${sayi(w.hours)} saat oynadın` : a.minutes && `${a.minutes} dk`;
    const bas_ = el("div", `medgor ${TUR[w.kind][3]}`, arka(w, a.wide || w.wide), g, el("div", "medbilgi", kapak(w), el("div", "medad", el("h1", "", w.name), a.original && a.original !== w.name && el("span", "medasil", a.original),
      el("span", "medmeta", [TUR[w.kind][1], w.year, ...(Array.isArray(a.genres) ? a.genres.slice(0, 3) : []), sure].filter(Boolean).join(" · ")), w.by && el("span", "medmeta", w.by))));
    const halSec = el("div", "medhaplar medhal", ...haller.map((h) => { const b = dugme("medhap", hal[h]); b.dataset.k = `hal-${h}`; b.setAttribute("aria-pressed", String(w.is === h)); b.addEventListener("click", () => (w.is === h ? null : yap(b, "status", w, { to: h }))); return b; }));
    return [bas_, el("div", "medic", el("div", "medkomut", halSec, puan(w.stars || 0, (n, b) => yap(b, "rate", w, { stars: n }), w.name)),
      a.about && el("p", "medozet", a.about), w.kind === "book" && sayfalar(w),
      ...(!acilan ? [el("div", "medbekle", el("i"), el("i"), el("i"))] : [w.kind === "series" && bolumler(w, a), basarimlar(w, a), yayin(w, a)]),
      a.cast && bolum("Oyuncular", el("p", "medozet", a.cast)))];
  }

  function ciz() {
    if (!d) return;
    const w = acik && kim(acik), ara = yazili();
    if (acik && !w) { acik = ""; acilan = null; }
    for (const [k, b] of adlar) b.setAttribute("aria-pressed", String(k === tur));
    sil.hidden = !ara; kok.dataset.g = w ? "eser" : ara ? "ara" : tur || "on";
    const ne = w ? ["eser", w, acilan, bolme, d.today, d.stands] : ara ? ["ara", ara, tur, ariyor, bulunan, d.works] : tur ? ["tur", tur, suz, d.works, d.today] : ["on", d.works, d.soon, d.fresh, d.today];
    const kaymis = [...govde.querySelectorAll(".medseri")].map((x) => x.scrollLeft), no = govde.dataset.no, k = govde.contains(document.activeElement) && document.activeElement.dataset.k;
    degistiyse(govde, ne, () => (w ? eser(w) : ara ? aranan() : tur ? birTur() : on()).filter(Boolean));
    if (no && no !== govde.dataset.no) govde.querySelectorAll(".medseri").forEach((x, i) => { x.scrollLeft = kaymis[i] || 0; });   // a press leaves the rows where they were
    if (k && !govde.contains(document.activeElement)) [...govde.querySelectorAll("[data-k]")].find((x) => x.dataset.k === k)?.focus({ preventScroll: true });
  }
  return { kok, ver(yeni) { d = yeni; ciz(); } };
};
/** The sheet of this page; it comes only with it. */
export const giydir = () => stil("medya");
