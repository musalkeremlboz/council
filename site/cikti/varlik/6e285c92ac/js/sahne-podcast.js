// Listening. Three views: the episode that is on, the queue with what the followed podcasts have put out since under it, and
// the podcasts with their stars and whether they are followed.
import { bar, buyuk, degistiyse, dugme, el, eserli, kapakResmi, kapat, puan, sekmeler } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, sekme = "simdi", secti = false;
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["takip", "Takip"]], (x) => { sekme = x; secti = true; ver(d); });
  const eser = eserli("yesil", "podcast"), n = buyuk(), ileri = dugme("dg acik", "+10 dk"), bitti = dugme("dg", "Dinledim"), sira = el("ul", "liste raflist"), takip = el("ul", "liste raflist"), simdi = () => d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) bas(ileri, "forward", { episode: s.id, by }); });
  bitti.addEventListener("click", () => bas(bitti, "heard", { episode: simdi().id }));
  eser.tuslar.append(bitti, ileri);
  eser.kok.classList.add("rafli"); eser.kok.append(sira, takip);
  function bolum(x) {
    const b = dugme("bitir ana_", "Dinle", `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => bas(b, "start", { episode: x.id }).then((o) => { if (o) { sekme = "simdi"; ver(d); } }));
    return el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik kare_"), el("div", "isyazi", el("span", "isad", x.name), x.minutes && el("span", "soluk", `${x.minutes} dk`)), el("div", "isyan", b));
  }
  function taze(x) {
    const b = dugme("bitir", "Sıraya", `${x.name}: sıraya ekle`);
    b.addEventListener("click", () => bas(b, "queue", { item: x.id, episode: x.episode }));
    return el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik kare_"), el("div", "isyazi", el("span", "isad", x.name), el("span", "soluk", [x.cast, x.minutes && `${x.minutes} dk`].filter(Boolean).join(" · "))), el("div", "isyan", b));
  }
  function yayin(x) {
    const b = dugme(`bitir${x.follow ? " on" : ""}`, x.follow ? "Takipte" : "Takip et", `${x.name}: ${x.follow ? "takibi bırak" : "takip et"}`);
    b.addEventListener("click", () => bas(b, "follow", { cast: x.id }));
    return el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik kare_"), el("div", "isyazi", el("span", "isad", x.name), puan(x.stars, (s, y) => bas(y, "rate", { item: x.id, stars: s }), x.name)), el("div", "isyan", b));
  }
  function ver(durum) {
    d = durum;
    if (!secti) sekme = d.now[0] || !(d.queue?.length || d.fresh?.length) ? "simdi" : "sira";   // with nothing on, it opens on what there is to hear
    const s = simdi(), bu = sekme === "simdi", sirali = d.queue.length;
    ust.ver(sekme, { sira: sirali }); ust.kok.lastElementChild.hidden = !d.casts; eser.kok.dataset.sekme = sekme;
    eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); eser.secenek([], "", null);
    if (s) { n.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk"); eser.durum.replaceChildren(...[n.kok, s.minutes && bar(s.minute / s.minutes), s.minutes > s.minute && el("div", "alt", `${s.minutes - s.minute} dk kaldı`)].filter(Boolean)); } else eser.durum.replaceChildren();
    kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
    eser.durum.parentElement.parentElement.hidden = !bu; eser.tuslar.hidden = !bu || !s; sira.hidden = sekme !== "sira"; takip.hidden = sekme !== "takip";
    degistiyse(sira, [d.queue, d.fresh], () => [...(sirali ? d.queue.map(bolum) : d.fresh?.length ? [] : [el("li", "bosyazi", "Sırada bölüm yok")]), ...(d.fresh?.length ? [el("li", "rafara", "Bölümler"), ...d.fresh.map(taze)] : [])]);
    if (d.casts) degistiyse(takip, d.casts, () => (d.casts.length ? d.casts.map(yayin) : [el("li", "bosyazi", "Podcast listesi boş")]));
  }
  return { kok: eser.kok, yan: ust.kok, ver };
}
