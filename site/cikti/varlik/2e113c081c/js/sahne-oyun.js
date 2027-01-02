// The games. Two views: the one that is being played (its cover, its hours as the accounts count them) and the whole collection as covers with
// what became of each and its stars; a cover touched there opens what can be done with it.
import { bar, buyuk, degistiyse, dugme, el, eserli, kapakResmi, puan, puanSor, secenek, sekmeler, simge } from "./sahne-kit.js";

const iki = (x) => String(x).padStart(2, "0"), sayi = (x) => String(Math.round(x * 10) / 10).replace(".", ",");
/** Hours as words. */
export const sureYazi = (saat) => { const dk = Math.round(saat * 60), s = Math.floor(dk / 60); return s ? `${s} sa${dk % 60 ? ` ${dk % 60} dk` : ""}` : `${dk} dk`; };
/** What can become of a game: its name in a list, its sign on a cover. */
const HAL = { playing: ["Oynuyorum", "oynat"], paused: ["Ara verdim", "saat"], wish: ["İstek", "kalp"], owned: ["Kütüphanemde", "raf"], done: ["Bitirdim", "tik"], dropped: ["Bıraktım", "carpi"] };

export function sahne({ bas }) {
  let d = null, sec = "", sekme = "simdi", suzgec = "", acik = "";
  const eser = eserli("sari", "oyun", "bos-oyun"), n = buyuk(), alt = el("div", "alt"), ana = dugme("dg", "Bitirdim");
  const ust = sekmeler([["simdi", "Şimdi"], ["raf", "Raf"]], (x) => { sekme = x; ver(d); });
  ana.addEventListener("click", () => bas(ana, "status", { game: sec, to: "done" }));
  // the week, and how much of it the owner wants to play; touched, it offers the hours
  const hafta = dugme("haftasi", ""), sinir = el("div", "secimler sinir"), raf = el("div", "raf"), suz = el("div", "secimler suz"), ayrinti = el("div", "rafayr"), soru = el("div", "puansor");
  let seciyor = false;
  hafta.addEventListener("click", () => { seciyor = !seciyor; ver(d); });
  eser.tuslar.append(ana); eser.durum.append(n.kok, alt, hafta); eser.kok.append(sinir, suz, raf, ayrinti, soru); eser.kok.classList.add("rafli");
  const hepsi = () => [...d.games.map((g) => ({ ...g, is: "playing", stars: 0 })), ...(d.shelf || [])];

  function rafCiz() {
    const l = hepsi().filter((g) => !suzgec || g.is === suzgec), x = l.find((g) => g.id === acik);
    if (!x) acik = "";
    suz.replaceChildren(...[["", "Hepsi", hepsi().length], ...Object.entries(HAL).map(([k, [ad]]) => [k, ad, k === "playing" ? d.games.length : d.counts?.[k] || 0])].filter(([k, , c]) => !k || c).map(([k, ad, c]) => secenek(`${ad} ${c}`, suzgec === k, () => { suzgec = k; ver(d); })));
    suz.hidden = Boolean(acik);
    degistiyse(raf, [l, acik], () => (l.length ? l.map((g) => {
      const b = dugme(`rafkap${g.id === acik ? " acik" : ""}`, "", `${g.name}: ${HAL[g.is][0]}`), rozet = el("span", `rozet h-${g.is}`, simge(HAL[g.is][1]));
      b.title = g.name; b.append(kapakResmi(g.name, g.cover), rozet, ...(g.stars ? [el("span", "rafyildiz", simge("yildiz"), String(g.stars))] : []));
      b.addEventListener("click", () => { acik = acik === g.id ? "" : g.id; ver(d); });
      return b;
    }) : [el("div", "bosyazi", "Rafta oyun yok")]));
    ayrinti.hidden = !acik;
    if (x) ayrinti.replaceChildren(el("div", "ayrust", el("b", "tek", x.name), ...(x.is === "playing" ? [] : [puan(x.stars, (s, b) => bas(b, "rate", { item: x.id, stars: s }), x.name)])),
      el("div", "secimler", ...Object.entries(HAL).map(([k, [ad]]) => secenek(ad, x.is === k, (b) => (x.is === k ? null : bas(b, "status", { game: x.id, to: k }))))));
  }
  function ver(yeni) {
    d = yeni;
    if (!d.games.some((g) => g.id === sec)) sec = d.games[0]?.id || "";
    const oyun = d.games.find((g) => g.id === sec), simdi = sekme === "simdi";
    ust.kok.hidden = !d.shelf; ust.ver(sekme, { raf: hepsi().length }); eser.kok.dataset.sekme = sekme;
    eser.yaz(oyun?.name || "", "Oynadığın oyun yok", oyun?.cover);
    eser.secenek(d.games.map((g) => g.id), sec, (id) => { sec = id; ver(d); });
    ana.hidden = !oyun;
    eser.tuslar.hidden = seciyor || !simdi || ana.hidden; sinir.hidden = !seciyor || !simdi; hafta.hidden = d.week === undefined;
    eser.durum.parentElement.parentElement.hidden = !simdi; raf.hidden = simdi; suz.hidden = simdi; ayrinti.hidden = simdi;
    if (!simdi) rafCiz();
    if (d.week !== undefined) {
      hafta.replaceChildren(el("span", "", d.limit ? `Hafta ${sayi(d.week)} / ${d.limit} sa` : `Bu hafta ${sureYazi(d.week)}`), ...(d.limit ? [bar(d.week / d.limit, d.week > d.limit ? "asti" : "")] : []));
      sinir.replaceChildren(...[0, 5, 8, 12, 20].map((h) => secenek(h ? `${h} sa` : "Sınırsız", (d.limit || 0) === h, (b) => bas(b, "limit", { hours: h }).then(() => { seciyor = false; ver(d); }))));
    }
    const m = Math.round((oyun?.hours || 0) * 60);   // the accounts count: all of it large, the week beside it
    n.yaz(m >= 600 || !(m % 60) ? Math.round(m / 60) : m >= 60 ? `${Math.floor(m / 60)}:${iki(m % 60)}` : m, m && m < 60 ? "dk" : "sa");
    alt.textContent = !oyun ? "" : [oyun.today ? `Bugün ${sureYazi(oyun.today)}` : oyun.week ? `Bu hafta ${sureYazi(oyun.week)}` : "Toplam", oyun.prizes && `${oyun.won} / ${oyun.prizes} başarım`].filter(Boolean).join(", ");
    n.kok.hidden = !oyun; if (!d.accounts && !m) alt.textContent = "Hesap bağlı değil";
    puanSor(soru, d, bas);
  }
  return { kok: eser.kok, yan: ust.kok, ver };
}
