// Listening. Three views: the episode each podcast was left at, the podcasts waiting for their turn (a tap shows their
// episodes), and all podcasts with their stars and whether they are followed.
import { bar, buyuk, degistiyse, dugme, el, eserli, gunAy, kapakResmi, kapat, puan, sekmeler } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, sekme = "simdi", secti = false, sec = "", acik = "", dinlenen = "";
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["takip", "Takip"]], (x) => { sekme = x; secti = true; ver(d); });
  const eser = eserli("yesil", "podcast"), n = buyuk(), ileri = dugme("dg acik", "+10 dk"), bitti = dugme("dg", "Dinledim"), sira = el("ul", "liste raflist"), takip = el("ul", "liste raflist"), simdi = () => d?.now.find((e) => e.id === sec) || d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) bas(ileri, "forward", { episode: s.id, by }); });
  bitti.addEventListener("click", () => bas(bitti, "heard", { episode: simdi().id }));
  eser.tuslar.append(bitti, ileri);
  eser.kok.classList.add("rafli"); eser.kok.append(sira, takip);
  function bolum(x) {
    const b = dugme("bitir ana_", "Dinle", `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => bas(b, "start", { episode: x.id }).then((o) => { if (o) { sekme = "simdi"; ver(d); } }));
    return el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik kare_"), el("div", "isyazi", el("span", "isad", x.name), x.minutes && el("span", "soluk", `${x.minutes} dk`)), el("div", "isyan", b));
  }
  const bekler = () => (d.casts || []).filter((x) => x.episodes);   // those that are followed, or have something waiting
  const git = (cast) => { acik = ""; sec = ""; dinlenen = cast; sekme = "simdi"; secti = true; ver(d); };
  const ac = (b, ne) => bas(b, "listen", ne).then((o) => { if (o) git(ne.cast); });
  function sirada(x) {
    const b = dugme("bitir ana_", x.on ? "Devam" : "Dinle", x.on ? `${x.name}: kaldığın bölüme git` : `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => { if (x.on) git(x.id); else ac(b, { cast: x.id }); }); b.hidden = !x.on && !x.next;
    const s = dugme("rafsec", x.episodes.length ? "Bölüm seç" : "Yeni bölüm yok", `${x.name}: bölümleri`);
    s.disabled = !x.episodes.length; s.setAttribute("aria-expanded", String(acik === x.id)); s.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; ver(d); });
    return [el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik kare_"), el("div", "isyazi", el("span", "isad", x.name), s), el("div", "isyan", b)), ...(acik === x.id ? x.episodes.map((e) => birBolum(x, e)) : [])];
  }
  function birBolum(x, e) {
    const b = dugme("bitir", "Dinle", `${e.name}: dinlemeye başla`);
    b.addEventListener("click", () => ac(b, { cast: x.id, episode: e.episode }));
    const s = el("li", "satir rafsat", el("div", "isyazi", el("span", "isad", e.name), el("span", "soluk", [e.date && gunAy(e.date), e.minutes && `${e.minutes} dk`].filter(Boolean).join(" · "))), el("div", "isyan", b));
    s.classList.add("rafic"); return s;
  }
  function yayin(x) {
    const b = dugme(`bitir${x.follow ? " on" : ""}`, x.follow ? "Takipte" : "Takip et", `${x.name}: ${x.follow ? "takibi bırak" : "takip et"}`);
    b.addEventListener("click", () => bas(b, "follow", { cast: x.id }));
    return el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik kare_"), el("div", "isyazi", el("span", "isad", x.name), puan(x.stars, (s, y) => bas(y, "rate", { item: x.id, stars: s }), x.name)), el("div", "isyan", b));
  }
  function ver(durum) {
    d = durum;
    if (!secti) sekme = d.now[0] || !(d.queue?.length || bekler().length) ? "simdi" : "sira";   // with nothing on, it opens on what there is to hear
    if (!d.now.some((e) => e.id === sec)) sec = (d.now.find((e) => e.cast && e.cast === dinlenen) || d.now[0])?.id;   // the next episode of the same podcast
    dinlenen = simdi()?.cast;
    const s = simdi(), bu = sekme === "simdi", sirali = bekler().length + d.queue.length;
    ust.ver(sekme, { sira: sirali }); ust.kok.lastElementChild.hidden = !d.casts; eser.kok.dataset.sekme = sekme;
    eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); eser.secenek(d.now.map((e) => e.id), sec, (id) => { sec = id; ver(d); });
    if (s) { n.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk"); eser.durum.replaceChildren(...[n.kok, s.minutes && bar(s.minute / s.minutes), s.minutes > s.minute && el("div", "alt", `${s.minutes - s.minute} dk kaldı`)].filter(Boolean)); } else eser.durum.replaceChildren();
    kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
    eser.durum.parentElement.parentElement.hidden = !bu; eser.tuslar.hidden = !bu || !s; sira.hidden = sekme !== "sira"; takip.hidden = sekme !== "takip";
    degistiyse(sira, [d.queue, bekler(), acik], () => (sirali ? [...bekler().flatMap(sirada), ...d.queue.map(bolum)] : [el("li", "bosyazi", "Sırada podcast yok")]));
    if (d.casts) degistiyse(takip, d.casts, () => (d.casts.length ? d.casts.map(yayin) : [el("li", "bosyazi", "Podcast listesi boş")]));
  }
  return { kok: eser.kok, yan: ust.kok, ver };
}
