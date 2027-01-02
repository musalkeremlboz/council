// Listening. Three views: the episode each podcast was left at, the podcasts waiting for their turn (a tap shows their
// episodes), and all podcasts with their stars and whether they are followed.
import { dugme, el, gunAy, kapat } from "./sahne-kit.js";
import { cbar, degistiyse, eser, kapakResmi, oynak, puan, rakam, sekmeler } from "./raflar.js";

const PLAK = ["    .----.\n  /  .--.  \\\n |  ( () )  |\n  \\  '--'  /\n    '----'"];
const DONUS = ["(|)  ▁▃▅▃▁▂", "(/)  ▂▅▃▁▃▅", "(-)  ▃▂▁▅▃▁", "(\\)  ▅▁▃▂▅▃"];

export function sahne({ bas }) {
  let d = null, sekme = "simdi", secti = false, sec = "", acik = "", dinlenen = "";
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["takip", "Takip"]], (x) => { sekme = x; secti = true; ver(d); });
  const e = eser(288, PLAK), n = rakam(), donus = oynak(DONUS, "donus", 260), ileri = dugme("cip", "+10 dk"), bitti = dugme("", "Dinledim"), sira = el("ul", "raflist"), takip = el("ul", "raflist"), geri = dugme("cip geri", "geri al"), dip = el("div", "rafdip", geri), simdi = () => d?.now.find((e) => e.id === sec) || d?.now[0];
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
  const bekler = () => (d.casts || []).filter((x) => x.episodes);   // those that are followed, or have something waiting
  const git = (cast) => { acik = ""; sec = ""; dinlenen = cast; sekme = "simdi"; secti = true; ver(d); };
  const ac = (b, ne) => bas(b, "listen", ne).then((o) => { if (o) git(ne.cast); });
  function sirada(x) {
    const b = dugme("cip", x.on ? "Devam" : "Dinle", x.on ? `${x.name}: kaldığın bölüme git` : `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => { if (x.on) git(x.id); else ac(b, { cast: x.id }); }); b.hidden = !x.on && !x.next;
    const s = dugme("rafsec", x.episodes.length ? "Bölüm seç" : "Yeni bölüm yok", `${x.name}: bölümleri`);
    s.disabled = !x.episodes.length; s.setAttribute("aria-expanded", String(acik === x.id)); s.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; ver(d); });
    return [el("li", "rafsat", kapakResmi(x.name, x.cover, "kare"), el("div", "rafyazi", el("span", "ink", x.name), s), el("div", "rafyan", b)), ...(acik === x.id ? x.episodes.map((e) => birBolum(x, e)) : [])];
  }
  function birBolum(x, e) {
    const b = dugme("cip", "Dinle", `${e.name}: dinlemeye başla`);
    b.addEventListener("click", () => ac(b, { cast: x.id, episode: e.episode }));
    const s = el("li", "rafsat", el("div", "rafyazi", el("span", "ink", e.name), el("span", "soluk", [e.date && gunAy(e.date), e.minutes && `${e.minutes} dk`].filter(Boolean).join(" · "))), el("div", "rafyan", b));
    s.classList.add("rafic"); return s;
  }
  function yayin(x) {
    const b = dugme(`cip${x.follow ? " secili" : ""}`, x.follow ? "Takipte" : "Takip et", `${x.name}: ${x.follow ? "takibi bırak" : "takip et"}`);
    b.setAttribute("aria-pressed", String(Boolean(x.follow)));
    b.addEventListener("click", () => bas(b, "follow", { cast: x.id }));
    return el("li", "rafsat", kapakResmi(x.name, x.cover, "kare"), el("div", "rafyazi", el("span", "ink", x.name), puan(x.stars, (s, y) => bas(y, "rate", { item: x.id, stars: s }), x.name)), el("div", "rafyan", b));
  }
  function ver(durum) {
    d = durum;
    if (!secti) sekme = d.now[0] || !(d.queue?.length || bekler().length) ? "simdi" : "sira";   // with nothing on, it opens on what there is to hear
    if (!d.now.some((e) => e.id === sec)) sec = (d.now.find((e) => e.cast && e.cast === dinlenen) || d.now[0])?.id;   // the next episode of the same podcast
    dinlenen = simdi()?.cast;
    if (sekme === "takip" && !d.casts) sekme = "simdi";
    const s = simdi(), bu = sekme === "simdi", sirali = bekler().length + d.queue.length;
    ust.ver(sekme, { sira: sirali }); ust.kok.lastElementChild.hidden = !d.casts;
    e.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); e.secenek(d.now.map((x) => x.id), sec, (id) => { sec = id; ver(d); }); e.geri.hidden = !d.undo; e.yonCiz();
    if (s) { n.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk"); e.durum.replaceChildren(...[n.kok, s.minutes && cbar(s.minute / s.minutes), s.minutes > s.minute && el("div", "soluk", `${s.minutes - s.minute} dk kaldı`), donus].filter(Boolean)); } else e.durum.replaceChildren();
    kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
    e.dis.hidden = !bu; e.tuslar.hidden = !s; liste.hidden = bu; sira.hidden = sekme !== "sira"; takip.hidden = sekme !== "takip";
    geri.hidden = dip.hidden = !d.undo;
    degistiyse(sira, [d.queue, bekler(), acik], () => (sirali ? [...bekler().flatMap(sirada), ...d.queue.map(bolum)] : [el("li", "bosyazi", "Sırada podcast yok")]));
    if (d.casts) degistiyse(takip, d.casts, () => (d.casts.length ? d.casts.map(yayin) : [el("li", "bosyazi", "Podcast listesi boş")]));
  }
  return { kok, yan: ust.kok, ver };
}
