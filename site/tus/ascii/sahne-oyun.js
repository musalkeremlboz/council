// Playing: a fire in the ruins. It smoulders while nobody plays, burns high while the clock runs, and every half hour written
// down is a log thrown on it.
import { RAMPA, dugme, el, eserli, karma, kutu, secenek, sinirla, tuval, yakla, zemin } from "./sahne-kit.js";

const iki = (x) => String(x).padStart(2, "0");

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), eser = eserli(kok, 24), secim = el("div", "dizi"), ana = dugme("", "Başla"), dk = kutu("kaç dakika", "numeric"), geri = dugme("cip", "geri al"), hafta = dugme("yanlik", ""), yan = el("div", "", hafta), kose = el("div", "kose", geri), sinir = el("div", "dizi sinir");
  const ekler = [[30, "+30 dk"], [60, "+1 sa"], [120, "+2 sa"]].map(([n, y]) => { const b = dugme("cip", y); b.addEventListener("click", () => oyunla((g) => k.vur(() => bas(b, "add", { game: g, minutes: n }), { h: 28, bekle: 300, oldu: () => at(n / 60 + 1) }))); return b; });
  for (const b of [ana, dk, geri, ...ekler]) b.dataset.delik = 1;
  const artilar = el("div", "dizi", ...ekler), sira = [secim, el("div", "dizi", dk, ana), artilar, sinir];
  kok.append(kose, ...sira);
  let d = null, sec = "", ates = 0.4, alindi = 0, isi = new Float32Array(0), kor = 0, odun = [];
  const oyunla = (is) => (sec ? is(sec) : soyle("Önce oyunu seç.", true));
  const at = (n) => { kor = 1; for (let i = 0; i < n; i++) odun.push({ x: k.en / 2 + (Math.random() - 0.5) * 120, y: -20 - i * 34, vy: 0, t: 0 }); };
  ana.addEventListener("click", () => {
    if (!d.running) return oyunla((g) => k.vur(() => bas(ana, "start", { game: g }), { h: 28, bekle: 450, oldu: () => parla(110) }));
    const n = Number(dk.value);
    if (unutuldu() && !(Number.isInteger(n) && n >= 5 && n <= 720)) return soyle("Kaç dakika oynadın? (5-720)", true);
    return k.vur(() => bas(ana, "stop", unutuldu() ? { minutes: n } : {}), { h: 28, oldu: () => { parla(60); dk.value = ""; } });
  });
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 24 }));
  // the week, and how much of it the owner wants to play; touched, it offers the hours
  let seciyor = false;
  hafta.addEventListener("click", () => { seciyor = !seciyor; ver(d); });
  const saatYazi = (s) => String(Math.round(s * 10) / 10).replace(".", ",");
  const parla = (n) => { kor = 1.3; k.sars(9); k.patlat(k.en / 2, taban() - 14, { kac: n, guc: 0.8, h: 30, harf: "*+.°'", yukari: 260, ag: 60 }); k.dalga(k.en / 2, taban(), { h: 30, guc: 1.4, basik: 0.2 }); };
  const saniye = () => (d?.running ? d.running.seconds + (performance.now() - alindi) / 1000 : 0);
  const unutuldu = () => d.running && (d.unutuldu || saniye() > 43200);
  const taban = () => zemin(kok, ...sira) - 12;

  const k = tuval(kok, {
    hucre: 7, fps: 24,
    olc() { isi = new Float32Array(k.W * k.H); },
    adim(dt) {
      if (!d) return;
      kor = yakla(kor, 0, 0.9, dt);
      ates = yakla(ates, (d.running ? 0.86 : 0.42) + kor * 0.5 + (k.sarj ? 0.3 : 0), 3, dt);
      const J = Math.floor(taban() / k.hh), W = k.W, m = k.en / 2 / k.hw, gen = 17 * (0.6 + ates * 0.5);
      if (isi.length !== W * k.H || J >= k.H) return;
      for (let i = 0; i < W; i++) { const u = Math.abs(i - m) / gen; isi[J * W + i] = u < 1 ? sinirla((1 - u * u) * (0.7 + ates * 0.75) * (0.72 + Math.random() * 0.5), 0, 1.5) : 0; }
      for (let j = 0; j < J; j++) for (let i = 1; i < W - 1; i++) {   // heat climbs, drifts and is lost
        const r = Math.floor(Math.random() * 3) - 1, ruzgar = k.imlec.var ? Math.sign(k.en / 2 - k.imlec.x) * (Math.random() < 0.3 ? 1 : 0) : 0, n = (j + 1) * W + sinirla(i + r + ruzgar, 0, W - 1);
        isi[j * W + i] = Math.max(0, (isi[n] * 0.62 + isi[(j + 1) * W + i] * 0.38) - Math.random() * (0.135 - ates * 0.052));
      }
      if (Math.random() < dt * (3 + ates * 16)) k.parca({ x: k.en / 2 + (Math.random() - 0.5) * 60, y: taban() - 20, vx: (Math.random() - 0.5) * 40, vy: -60 - Math.random() * 90, omur: 1 + Math.random(), sakin: true, boy: 6, g: "·*'"[Math.floor(Math.random() * 3)], h: 34, v: 1 });
      for (let i = odun.length - 1; i >= 0; i--) { const o = odun[i]; o.vy += 900 * dt; o.y += o.vy * dt; if (o.y > taban() - 16) { odun.splice(i, 1); kor = 1; k.sars(5); k.patlat(o.x, taban() - 14, { kac: 34, guc: 0.5, h: 32, harf: "*+.'", yukari: 190, ag: 160 }); } }
    },
    ciz() {
      if (!d) return;
      const Y = taban(), J = Math.floor(Y / k.hh), m = k.en / 2, S = k.saat, W = k.W;
      for (const [x, b] of [[0.07, 0.95], [0.2, 0.62], [0.81, 0.74], [0.94, 0.5]]) {   // broken columns, lit from the middle
        const sx = Math.floor(x * k.en / k.hw), isik = (1 - Math.abs(x - 0.5)) * (0.2 + ates * 0.42 + Math.sin(S * 9 + x * 20) * 0.03);
        for (let j = Math.floor(J * (1 - b * 0.8)); j <= J; j++) for (let i = -2; i <= 2; i++) { const kirik = j < Math.floor(J * (1 - b * 0.8)) + 2 && karma(sx + i, j) < 0.5; if (!kirik) k.nokta(sx + i, j, i === -2 || i === 2 ? "|" : (i + j) % 3 ? ":" : ".", k.renk(26, isik * (x < 0.5 ? 0.6 + i * 0.14 : 0.6 - i * 0.14), 30)); }
      }
      for (let i = 0; i < W; i++) { const u = Math.abs((i + 0.5) * k.hw - m) / (k.en / 2); k.nokta(i, J + 1, karma(i, 3) > 0.5 ? "=" : "-", k.renk(26, (1 - u) * (0.25 + ates * 0.4) + 0.06, 40)); }
      for (let j = 0; j <= J; j++) for (let i = 0; i < W; i++) {
        const v = isi[j * W + i];
        if (v > 0.1) k.nokta(i, j, RAMPA[sinirla(Math.round(v * 8.5), 1, 9)], k.renk(sinirla(4 + v * 44, 4, 52), 0.22 + v * 0.78, 95));
      }
      for (let i = -9; i <= 9; i++) { k.nokta(Math.floor(m / k.hw) + i, J - (Math.abs(i) > 5 ? 0 : 1), i < 0 ? "\\" : "/", k.renk(18, 0.35 + ates * 0.3, 50)); k.nokta(Math.floor(m / k.hw) + i, J, "#", k.renk(14, 0.45 + Math.sin(S * 6 + i) * 0.12 + kor * 0.3, 80)); }
      const kx = Math.floor(m / k.hw), kb = Math.max(2, J - 15);   // the sword that stands in it
      for (let j = kb; j < J - 1; j++) k.nokta(kx, j, "|", k.renk(40, 0.95, 30));
      for (let i = -3; i <= 3; i++) k.nokta(kx + i, kb + 3, i ? "=" : "+", k.renk(40, 0.9, 40));
      k.nokta(kx, kb - 1, "o", k.renk(40, 1, 40));
      for (const o of odun) k.satir("=###=", o.x, o.y, k.renk(24, 0.8, 50), true);
      if (d.running) {
        const s = Math.floor(saniye());
        k.rakam(`${Math.floor(s / 3600)}:${iki(Math.floor(s / 60) % 60)}`, 5, 5, k.renk(40, 1, 80), { bos: true });
        k.yaz(`${iki(s % 60)} sn · ${d.running.since} başladı`, 6, 5 + 6.5 * k.hh, 11, k.renk(40, 0.85, 35));
      } else { const n = Math.round(d.today * 60); k.rakam(n >= 60 ? `${Math.floor(n / 60)}:${iki(n % 60)}` : n, 5, 5, k.renk(28, 0.95, 60), { bos: true }); k.yaz(n >= 60 ? "saat, bugün" : "dakika, bugün", 6, 5 + 6.5 * k.hh, 11, k.renk(28, 0.75, 30)); }
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni; alindi = performance.now();
    if (!d.games.some((g) => g.id === sec)) sec = d.games[0]?.id || "";
    geri.hidden = !d.undo; yan.hidden = d.week === undefined; kose.hidden = geri.hidden;
    if (d.week === undefined) seciyor = false;
    else {
      hafta.textContent = d.limit ? `Hafta ${saatYazi(d.week)} / ${d.limit} sa` : `Bu hafta ${saatYazi(d.week)} sa`;
      hafta.setAttribute("aria-expanded", String(seciyor));
      hafta.classList.toggle("asti", Boolean(d.limit) && d.week > d.limit);
    }
    artilar.hidden = seciyor; sinir.hidden = !seciyor;
    sinir.replaceChildren(...(seciyor ? [0, 5, 8, 12, 20].map((h) => { const b = secenek(h ? `${h} sa` : "yok", (d.limit || 0) === h, (t) => bas(t, "limit", { hours: h }).then(() => { seciyor = false; ver(d); }), h ? `haftada ${h} saat` : "sınır yok"); b.dataset.delik = 1; return b; }) : []));
    eser.yaz(d.running?.name || d.games.find((g) => g.id === sec)?.name || (d.games.length ? "Oyununu seç" : ""), "Oynadığın oyun yok", d.running && !d.running.id ? "" : d.games.find((g) => g.id === (d.running?.id || sec))?.cover);
    secim.hidden = d.games.length < 2 || Boolean(d.running);
    secim.replaceChildren(...d.games.map((g) => { const b = dugme("cip tek", g.name); b.dataset.delik = 1; b.classList.toggle("secili", g.id === sec); b.setAttribute("aria-pressed", String(g.id === sec)); b.addEventListener("click", () => { sec = g.id; ver(d); }); return b; }));
    ana.textContent = d.running ? "Bitir" : "Başla";
    ana.hidden = !d.games.length && !d.running;
    dk.hidden = !unutuldu();
    for (const b of ekler) b.hidden = !d.games.length;
  });
  return { kok: eser.dis, yan, ver };
}
