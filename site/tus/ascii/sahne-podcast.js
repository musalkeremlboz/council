// Listening. Three views: the episode that is on, the queue with what the followed podcasts have put out since under it, and
// the podcasts with their stars and whether they are followed.
import { dugme, el, kapat } from "./sahne-kit.js";
import { cbar, degistiyse, eser, kapakResmi, oynak, puan, rakam, sekmeler } from "./raflar.js";

const PLAK = ["    .----.\n  /  .--.  \\\n |  ( () )  |\n  \\  '--'  /\n    '----'"];
const DONUS = ["(|)  ▁▃▅▃▁▂", "(/)  ▂▅▃▁▃▅", "(-)  ▃▂▁▅▃▁", "(\\)  ▅▁▃▂▅▃"];

export function sahne({ bas }) {
  let d = null, sekme = "simdi", secti = false;
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["takip", "Takip"]], (x) => { sekme = x; secti = true; ver(d); });
  const e = eser(288, PLAK), n = rakam(), donus = oynak(DONUS, "donus", 260), ileri = dugme("cip", "+10 dk"), bitti = dugme("", "Dinledim"), sira = el("ul", "raflist"), takip = el("ul", "raflist"), geri = dugme("cip geri", "geri al"), dip = el("div", "rafdip", geri), simdi = () => d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) bas(ileri, "forward", { episode: s.id, by }); });
  bitti.addEventListener("click", () => bas(bitti, "heard", { episode: simdi().id }));
  geri.addEventListener("click", () => bas(geri, "undo"));
  e.geri.addEventListener("click", () => bas(e.geri, "undo"));
  e.tuslar.append(bitti, ileri);
  const liste = el("div", "sahne duz rafsayfa", sira, takip, dip), kok = el("div", "raflik", e.dis, liste);
  kok.style.setProperty("--ton", 288); liste.style.setProperty("--ton", 288);
  function bolum(x) {
    const b = dugme("cip", "Dinle", `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => bas(b, "start", { episode: x.id }).then((o) => { if (o) { sekme = "simdi"; ver(d); } }));
    return el("li", "rafsat", kapakResmi(x.name, x.cover, "kare"), el("div", "rafyazi", el("span", "ink", x.name), x.minutes && el("span", "soluk", `${x.minutes} dk`)), el("div", "rafyan", b));
  }
  function taze(x) {
    const b = dugme("cip", "Sıraya", `${x.name}: sıraya ekle`);
    b.addEventListener("click", () => bas(b, "queue", { item: x.id, episode: x.episode }));
    return el("li", "rafsat", kapakResmi(x.name, x.cover, "kare"), el("div", "rafyazi", el("span", "ink", x.name), el("span", "soluk", [x.cast, x.minutes && `${x.minutes} dk`].filter(Boolean).join(" · "))), el("div", "rafyan", b));
  }
  function yayin(x) {
    const b = dugme(`cip${x.follow ? " secili" : ""}`, x.follow ? "Takipte" : "Takip et", `${x.name}: ${x.follow ? "takibi bırak" : "takip et"}`);
    b.setAttribute("aria-pressed", String(Boolean(x.follow)));
    b.addEventListener("click", () => bas(b, "follow", { cast: x.id }));
    return el("li", "rafsat", kapakResmi(x.name, x.cover, "kare"), el("div", "rafyazi", el("span", "ink", x.name), puan(x.stars, (s, y) => bas(y, "rate", { item: x.id, stars: s }), x.name)), el("div", "rafyan", b));
  }
  function ver(durum) {
    d = durum;
    if (!secti) sekme = d.now[0] || !(d.queue?.length || d.fresh?.length) ? "simdi" : "sira";   // with nothing on, it opens on what there is to hear
    if (sekme === "takip" && !d.casts) sekme = "simdi";
    const s = simdi(), bu = sekme === "simdi", sirali = d.queue.length;
    ust.ver(sekme, { sira: sirali }); ust.kok.lastElementChild.hidden = !d.casts;
    e.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); e.secenek([], "", null); e.geri.hidden = !d.undo; e.yonCiz();
    if (s) { n.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk"); e.durum.replaceChildren(...[n.kok, s.minutes && cbar(s.minute / s.minutes), s.minutes > s.minute && el("div", "soluk", `${s.minutes - s.minute} dk kaldı`), donus].filter(Boolean)); } else e.durum.replaceChildren();
    kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
    e.dis.hidden = !bu; e.tuslar.hidden = !s; liste.hidden = bu; sira.hidden = sekme !== "sira"; takip.hidden = sekme !== "takip";
    geri.hidden = dip.hidden = !d.undo;
    degistiyse(sira, [d.queue, d.fresh], () => [...(sirali ? d.queue.map(bolum) : d.fresh?.length ? [] : [el("li", "bosyazi", "Sırada bölüm yok")]), ...(d.fresh?.length ? [el("li", "rafara", "Bölümler"), ...d.fresh.map(taze)] : [])]);
    if (d.casts) degistiyse(takip, d.casts, () => (d.casts.length ? d.casts.map(yayin) : [el("li", "bosyazi", "Podcast listesi boş")]));
  }
  return { kok, yan: ust.kok, ver };
}
