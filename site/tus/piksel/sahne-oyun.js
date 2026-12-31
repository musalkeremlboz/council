// Playing. Now: a fire in the ruins of a nave, a sword standing in it, and somebody resting beside it; it smoulders while
// nobody plays, burns high while the clock runs, and every half hour written down is a log thrown on it. The shelf: every game
// as a cover with what became of it and its stars; a cover touched there opens what can be done with it.
import { bolme, degistiyse, dugme, el, eserli, gurultu, kapakResmi, karma, kutu, puan, puanSor, secenek, sekmeler, sinirla, yakla } from "./sahne-kit.js";
import { simge } from "./simge.js";
import { Ates, PAL, bulutSeridi, doseme, isikli, kemer, piksel, sayac, tugla, ustu } from "./piksel.js";

const iki = (x) => String(x).padStart(2, "0"), sayiYaz = (x) => String(Math.round(x * 10) / 10).replace(".", ",");
/** What can become of a game: its name in a list, its sign on a cover. */
const HAL = { playing: ["Oynuyorum", "oynat"], paused: ["Ara verdim", "saat"], wish: ["İstek", "kalp"], done: ["Bitirdim", "tik"], dropped: ["Bıraktım", "carpi"] };

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), eser = eserli(kok, 34), ana = dugme("", "Başla"), dk = kutu("Kaç dakika", "numeric"), sayi = sayac();
  const ekler = [[30, "+30 dk"], [60, "+1 sa"], [120, "+2 sa"]].map(([n, y]) => { const b = dugme("cip", y); b.addEventListener("click", () => oyunla((g) => k.vur(() => bas(b, "add", { game: g, minutes: n }), { bekle: 300, oldu: () => at(n / 60 + 1) }))); return b; });
  const sira = [el("div", "dizi", dk, ana), el("div", "dizi", ...ekler)];
  // the week, and how much of it the owner wants to play; touched, it offers the hours
  const hafta = dugme("haftasi", ""), sinir = el("div", "dizi sar sinir");
  let seciyor = false;
  hafta.addEventListener("click", () => { seciyor = !seciyor; ver(d); });
  sinir.hidden = true;
  kok.append(sayi.kutu, hafta, ...sira, sinir);
  let sekme = "simdi", suzgec = "", acik = "", saatci = 0;
  const ust = sekmeler([["simdi", "Şimdi"], ["raf", "Raf"]], (x) => { sekme = x; ver(d); });
  const suz = el("div", "dizi akan suz"), izgara = el("div", "kapaklar"), ayrinti = el("div", "rafayr"), rafBol = bolme("", 34, suz, izgara, ayrinti), soru = bolme("puansor", 34);
  const hepsi = () => [...d.games.map((g) => ({ ...g, is: "playing", stars: 0 })), ...(d.shelf || [])];
  function rafCiz() {
    const l = hepsi().filter((g) => !suzgec || g.is === suzgec), x = l.find((g) => g.id === acik);
    if (!x) acik = "";
    suz.replaceChildren(...[["", "Hepsi", hepsi().length], ...Object.entries(HAL).map(([h, [ad]]) => [h, ad, h === "playing" ? d.games.length : d.counts?.[h] || 0])].filter(([h, , c]) => !h || c).map(([h, ad, c]) => secenek("cip", `${ad} ${c}`, suzgec === h, () => { suzgec = h; ver(d); })));
    suz.hidden = Boolean(acik);
    degistiyse(izgara, [l, acik], () => (l.length ? l.map((g) => {
      const b = dugme(`rafkap${g.id === acik ? " secili" : ""}`, "", `${g.name}: ${HAL[g.is][0]}`);
      b.title = g.name; b.setAttribute("aria-pressed", String(g.id === acik));
      b.append(kapakResmi(g.name, g.cover), el("span", "rozet", simge(HAL[g.is][1])), ...(g.stars ? [el("span", "kacyildiz", simge("yildiz"), String(g.stars))] : []));
      b.addEventListener("click", () => { acik = acik === g.id ? "" : g.id; ver(d); });
      return b;
    }) : [el("div", "soz", "Rafta oyun yok")]));
    ayrinti.hidden = !acik;
    if (x) ayrinti.replaceChildren(el("div", "ayrust", el("span", "ink tek iri", x.name), ...(x.is === "playing" ? [] : [puan(x.stars, (n, b) => bas(b, "rate", { item: x.id, stars: n }), x.name)])),
      el("div", "dizi akan", ...Object.entries(HAL).map(([h, [ad]]) => secenek("cip", ad, x.is === h, (b) => (x.is === h ? null : bas(b, "status", { game: x.id, to: h }))))));
  }
  let d = null, sec = "", ates = 0.4, alindi = 0, kor = 0, odun = [], koz = [];
  const yanan = new Ates(64, 84);
  const oyunla = (is) => (sec ? is(sec) : soyle("Önce oyunu seç.", true));
  const at = (n) => { kor = 1; for (let i = 0; i < n; i++) odun.push({ x: k.W / 2 + (Math.random() - 0.5) * 40, y: -10 - i * 16, vy: 0 }); };
  ana.addEventListener("click", () => {
    if (!d.running) return oyunla((g) => k.vur(() => bas(ana, "start", { game: g }), { bekle: 450, oldu: () => parla(110) }));
    const n = Number(dk.value);
    if (unutuldu() && !(Number.isInteger(n) && n >= 5 && n <= 720)) return soyle("Kaç dakika oynadın? (5-720)", true);
    return k.vur(() => bas(ana, "stop", unutuldu() ? { minutes: n } : {}), { oldu: () => { parla(60); dk.value = ""; } });
  });
  const dip = () => k.H - Math.round(k.H * 0.09);
  const parla = (n) => { kor = 1.3; k.sars(6); k.patlat(k.W / 2, dip() - 8, { kac: n, guc: 0.7, yukari: 90, ag: 40 }); k.dalga(k.W / 2, dip(), { guc: 1.1, basik: 0.16 }); };
  const saniye = () => (d?.running ? d.running.seconds + (performance.now() - alindi) / 1000 : 0);
  const unutuldu = () => d.running && (d.unutuldu || saniye() > 43200);

  /** The ruin: how light each stone is, and where the sky shows through. */
  function kur() {
    const { W, H } = k, cx = W >> 1, yer = H - Math.round(H * 0.16), ARA = 60, alb = new Float32Array(W * H), gok = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const n = y * W + x; if (y >= yer) { alb[n] = doseme(x, (y - yer) / (H - yer), cx); continue; }
      const i = Math.round((x - cx) / ARA), dx = x - cx - i * ARA, hw = i ? 14 : 19, ys = Math.round(H * (i ? 0.5 : 0.42)), alt = yer - (i ? Math.round(H * 0.13) : 0), yikik = i ? H * 0.06 + gurultu(x * 0.07, 3) * H * 0.34 + gurultu(x * 0.5, 8) * 5 : H * 0.02 + gurultu(x * 0.12, 5) * 6;
      if (y < yikik) { gok[n] = 1; continue; }
      if (y < alt && kemer(dx, y, ys, hw)) { const cam = (Math.abs(dx) < 1 && y > ys - hw * 0.4 && i) || Math.abs(Math.hypot(dx, y - (ys - hw * 0.62)) - hw * 0.4) < 0.75; if (cam && (i || y < H * 0.45)) alb[n] = 0.5; else gok[n] = 1; continue; }
      if (y < alt + 2 && kemer(dx, y, ys, hw + 3)) { alb[n] = 0.62 + (dx < 0 ? 0.16 : -0.1) + karma(Math.floor(y / 6), i) * 0.12; continue; }
      const m = ((x - cx + ARA / 2) % ARA + ARA) % ARA, u = Math.min(m, ARA - m) * (m < ARA / 2 ? 1 : -1) / 6;
      alb[n] = Math.abs(u) < 1 ? 0.3 + 0.5 * Math.sqrt(1 - u * u) + (Math.floor(u * 6) & 1 ? -0.12 : 0.05) + (Math.abs(y - ys - 3) < 3 ? 0.2 : 0) - gurultu(x * 0.5, y * 0.2) * 0.18 : tugla(x, y);
    }
    return { alb, gok, yer, cx, bulut: bulutSeridi(W, yer, 0.5, 2) };
  }
  const k = piksel(kok, {
    yer: eser.yer(ustu(kok, hafta, ...sira, sinir)), fps: 14, isin: 26,
    dur() { ates = d?.running ? 0.95 : 0.42; },
    adim(dt) {
      if (!d) return;
      kor = yakla(kor, 0, 0.9, dt); ates = yakla(ates, (d.running ? 0.95 : 0.42) + kor * 0.45 + (k.sarj ? 0.3 : 0), 3, dt);
      if (Math.random() < dt * (3 + ates * 10)) koz.push({ x: k.W / 2 + (Math.random() - 0.5) * 22, y: dip() - 16, v: 14 + Math.random() * 26, t: 0, s: Math.random() * 9 });
      for (let i = koz.length - 1; i >= 0; i--) { const q = koz[i]; q.t += dt; q.y -= q.v * dt; q.x += Math.sin(q.t * 3 + q.s) * 9 * dt; if (q.t > 2.4 || q.y < 2) koz.splice(i, 1); }
      for (let i = odun.length - 1; i >= 0; i--) { const o = odun[i]; o.vy += 420 * dt; o.y += o.vy * dt; if (o.y > dip() - 6) { odun.splice(i, 1); kor = 1; k.sars(4); k.patlat(o.x, dip() - 6, { kac: 34, guc: 0.5, yukari: 60, ag: 70 }); } }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, Z = k.sakla("yapi", kur), { cx, yer } = Z, fy = dip(), F = sinirla(ates * (0.88 + 0.16 * gurultu(t * 7, 1)), 0.2, 1.7), acik = k.acik(), G = acik ? PAL.aksam : PAL.gece, amb = acik ? 0.72 : 0.42, q = Math.round(F * 8);
      k.arka(`tas ${q}`, (r) => { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const n = y * W + x; if (!Z.gok[n]) isikli(r, x, y, Z.alb[n], amb * (y >= yer ? 0.8 : 0.55 + 0.45 * (1 - y / yer)), q / 8 * 1.25 / (1 + (Math.hypot((x - cx) * 0.8, y - fy + 6) / 26) ** 2)); } });
      const ax = Math.round(W * 0.78), ay = Math.round(H * 0.2), kay = Math.floor(t * 1.5);
      for (let y = 0; y < yer; y++) for (let x = 0; x < W; x++) {
        if (!Z.gok[y * W + x]) continue;
        const a = Math.hypot(x - ax, y - ay), c = Z.bulut[y * W * 2 + (x + kay) % (W * 2)];
        if (a < 9) p.t(x, y, G, 0.95 - 0.3 * (gurultu(x * 0.35, y * 0.35) > 0.62)); else if (!acik && c < 0.05 && karma(x, y, 7) > 0.994) p.n(x, y, G[karma(x, y, 9) > 0.4 ? 6 : 3]); else p.t(x, y, G, 0.08 + 0.4 * (y / yer) + 0.5 * Math.exp(-a / 15) + c * 0.7);
      }
      const by = fy - 2, boy = Math.min(58, H * 0.62), ust = Math.round(by - boy);   // the sword
      for (let y = ust + 15; y < by; y++) { p.n(cx - 1, y, PAL.celik[4]); p.n(cx, y, PAL.celik[(y + Math.floor(t * 6)) % 23 ? 3 : 4]); p.n(cx + 1, y, PAL.celik[1]); }
      for (let x = -9; x <= 9; x++) { const e = Math.abs(x) > 6 ? 1 : 0; p.t(cx + x, ust + 13 - e, PAL.altin, 0.8 - Math.abs(x) * 0.03); p.t(cx + x, ust + 14 - e, PAL.altin, 0.35); if (Math.abs(x) === 9) p.t(cx + x, ust + 11, PAL.altin, 0.9); }
      for (let y = ust + 4; y < ust + 13; y++) { p.n(cx - 1, y, PAL.kumas[y & 1 ? 4 : 2]); p.n(cx, y, PAL.kumas[y & 1 ? 3 : 1]); }
      p.top(cx + 0.5, ust + 2.5, 2.5, PAL.altin);
      for (const [x0, y0, x1, y1] of [[-17, 3, 9, -3], [17, 4, -8, -2], [-12, 5, 13, 4]]) for (let i = 0; i <= 26; i++) { const u = i / 26, X = cx + x0 + (x1 - x0) * u, Y = fy + y0 + (y1 - y0) * u; for (let j = -2; j <= 1; j++) p.t(X, Y + j, j < -1 ? PAL.ates : PAL.kumas, j < -1 ? 0.25 + 0.5 * gurultu(X * 0.5, t * 3) : 0.35 + 0.3 * gurultu(X * 0.8, j)); }
      for (let i = 0; i < 2; i++) yanan.adim((8 + ates * 8) * Math.min(1, H / 100), 0.72 + ates * 0.6, (0.108 - Math.min(1.2, ates) * 0.05) * (118 / Math.max(90, H)));
      yanan.ciz(p, cx, fy);
      for (const o of odun) p.kare(o.x - 6, o.y, 12, 3, PAL.tahta, (i, j) => 0.6 - j * 0.15);
      dinlenen(p, cx + 40, Math.min(H - 1, yer + 13), F, Math.sin(t * 1.3) > 0.2 ? 1 : 0, acik);
      for (const q2 of koz) p.n(q2.x, q2.y, PAL.ates[q2.t < 0.8 ? 6 : q2.t < 1.6 ? 4 : 3]);
      yazi();
    },
  });
  function yazi() {
    if (d.running) { const s = Math.floor(saniye()); sayi.yaz(`${Math.floor(s / 3600)}:${iki(Math.floor(s / 60) % 60)}`, `${iki(s % 60)} sn\n${d.running.since} başladı`); }
    else { const n = Math.round(d.today * 60), o = d.games.find((g) => g.id === sec); sayi.yaz(n >= 60 ? `${Math.floor(n / 60)}:${iki(n % 60)}` : n, `${n >= 60 ? "saat" : "dakika"} bugün${o?.hours && k.H >= 62 ? `\ntoplam ${sayiYaz(o.hours)} sa` : ""}`); }
  }
  const PROF = [[0, 0.6, -1], [5, 3, -1], [9, 5.4, -2], [15, 6, -2], [19, 9.5, 0], [30, 12, 1], [40, 16, 1], [47, 21, 1]];
  function dinlenen(p, ox, oy, F, nefes, acik) {   // a hooded cloak, lit from the fire's side
    for (let y = 0; y < 47; y++) {
      const i = PROF.findIndex((q) => q[0] > y) - 1, [y0, h0, c0] = PROF[i], [y1, h1, c1] = PROF[i + 1], q = (y - y0) / (y1 - y0), hw = h0 + (h1 - h0) * q, c = ox + c0 + (c1 - c0) * q, Y = oy - 47 + y + (y < 30 ? nefes : 0);
      for (let x = Math.ceil(c - hw); x <= c + hw; x++) { const u = (x - c) / hw, kat = 0.5 + 0.5 * Math.sin(u * 8 + y * 0.18 + Math.sin(y * 0.3)); if (y > 8 && y < 16 && u > -0.72 && u < 0.2) p.n(x, Y, PAL.kumas[0]); else p.t(x, Y, PAL.kumas, 0.1 + 0.13 * kat + F * (0.16 + 0.78 * Math.max(0, -u) ** 1.6) * (0.55 + 0.45 * kat) + (u > 0.86 ? (acik ? 0.3 : 0.12) : 0)); }
    }
  }
  const ver = k.durum((yeni) => {
    d = yeni; alindi = performance.now();
    if (d.running?.id) sec = d.running.id; else if (!d.games.some((g) => g.id === sec)) sec = d.games[0]?.id || "";
    const oyun = d.games.find((g) => g.id === sec);
    eser.yaz(d.running?.name || oyun?.name || "", "Oynadığın oyun yok", d.running && !d.running.id ? "" : oyun?.cover);
    eser.secenek(d.running ? [] : d.games.map((g) => g.id), sec, (id) => { sec = id; ver(d); });
    ana.textContent = d.running ? "Bitir" : "Başla";
    ana.hidden = !d.games.length && !d.running;
    dk.hidden = !unutuldu();
    for (const b of ekler) b.hidden = Boolean(d.running) || !d.games.length;
    sira[0].hidden = seciyor || (ana.hidden && dk.hidden); sira[1].hidden = seciyor || ekler[0].hidden;
    sinir.hidden = !seciyor; hafta.hidden = d.week === undefined; hafta.setAttribute("aria-expanded", String(seciyor));
    if (d.week !== undefined) {
      const sa = sayiYaz(d.week);
      hafta.textContent = d.limit ? `Hafta ${sa} / ${d.limit} sa` : `Bu hafta ${sa} sa`;
      hafta.style.setProperty("--d", `${d.limit ? Math.min(100, d.week / d.limit * 100) : 0}%`); hafta.classList.toggle("asti", Boolean(d.limit) && d.week > d.limit); hafta.classList.toggle("sinirli", Boolean(d.limit));
      sinir.replaceChildren(...[0, 5, 8, 12, 20].map((h) => secenek("cip", h ? `${h} sa` : "Sınırsız", (d.limit || 0) === h, (b) => bas(b, "limit", { hours: h }).then(() => { seciyor = false; ver(d); }))));
    }
    ust.kok.hidden = !d.shelf; if (!d.shelf) sekme = "simdi";
    ust.ver(sekme, { raf: hepsi().length });
    eser.dis.hidden = sekme !== "simdi"; rafBol.hidden = sekme !== "raf";
    if (sekme === "raf") rafCiz();
    puanSor(soru, d, bas);
    yazi(); clearInterval(saatci);
    if (d.running) saatci = setInterval(() => { if (!document.hidden && d.running) yazi(); }, 1000);
  });
  eser.dis.classList.add("oyunadi"); eser.bagla(k);
  return { kok: el("div", "rafkok", eser.dis, rafBol, soru), yan: ust.kok, ver };
}
