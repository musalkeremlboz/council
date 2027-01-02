// Listening. Now: a gramophone by the window, the arm where the episode was left, the horn sending its waves out while
// something plays. The podcasts waiting for their turn, a tap shows their episodes; and all with their stars.
import { TAU, ara, bolme, bosSatir, degistiyse, dugme, el, eserli, gunAy, gurultu, kapakResmi, kapat, karma, puan, satir, sekmeler, yakla } from "./sahne-kit.js";
import { PAL, bulutSeridi, gokyuzu, kemer, mum, oda, piksel, sayac, ustu } from "./piksel.js";

export function sahne({ bas }) {
  const kok = el("div", "sahne"), alt = el("div", "soz tek"), eser = eserli(kok, 286, alt), ileri = dugme("", "+10 dk"), bitti = dugme("", "Dinledim"), sayi = sayac();
  const tuslar = el("div", "dizi", ileri, bitti);
  let sekme = "simdi", secti = false, sec = "", acik = "", dinlenen = "";
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["takip", "Takip"]], (x) => { sekme = x; secti = true; ver(d); });
  const sira = el("ul", "plist rliste"), takip = el("ul", "plist rliste"), siraBol = bolme("", 286, sira), takipBol = bolme("", 286, takip);
  kok.append(sayi.kutu, tuslar);
  let d = null, don = 0, hiz = 0, kol = 1.1, kalk = 0, nota = [];
  const simdi = () => d?.now.find((e) => e.id === sec) || d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) k.vur(() => bas(ileri, "forward", { episode: s.id, by }), { bekle: 240, oldu: () => { hiz = 16; for (let i = 0; i < 5; i++) notaAt(); } }); });
  bitti.addEventListener("click", () => { const s = simdi(); k.vur(() => bas(bitti, "heard", { episode: s.id }), { bekle: 500, oldu: () => { const m = yer(); k.patlat(m.hx, m.hy, { kac: 90, guc: 0.9, r: PAL.altin }); k.dalga(m.hx, m.hy, { r: PAL.altin, guc: 1.1, basik: 0.8 }); k.sars(5); for (let i = 0; i < 9; i++) notaAt(); } }); });
  function bolum(x) {
    const b = dugme("", "Dinle", `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => bas(b, "start", { episode: x.id }).then((o) => { if (o) { sekme = "simdi"; ver(d); } }));
    return satir(kapakResmi(x.name, x.cover, "kare"), x.name, x.minutes && `${x.minutes} dk`, b);
  }
  const bekler = () => (d.casts || []).filter((x) => x.episodes);   // those that are followed, or have something waiting
  const git = (cast) => { acik = ""; sec = ""; dinlenen = cast; sekme = "simdi"; secti = true; ver(d); };
  const ac = (b, ne) => bas(b, "listen", ne).then((o) => { if (o) git(ne.cast); });
  function sirada(x) {
    const b = dugme("", x.on ? "Devam" : "Dinle", x.on ? `${x.name}: kaldığın bölüme git` : `${x.name}: dinlemeye başla`);
    b.addEventListener("click", () => { if (x.on) git(x.id); else ac(b, { cast: x.id }); }); b.hidden = !x.on && !x.next;
    const s = dugme("rafsec", x.episodes.length ? "Bölüm seç" : "Yeni bölüm yok", `${x.name}: bölümleri`);
    s.disabled = !x.episodes.length; s.setAttribute("aria-expanded", String(acik === x.id)); s.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; ver(d); });
    return [satir(kapakResmi(x.name, x.cover, "kare"), x.name, [s], b), ...(acik === x.id ? x.episodes.map((e) => birBolum(x, e)) : [])];
  }
  function birBolum(x, e) {
    const b = dugme("", "Dinle", `${e.name}: dinlemeye başla`);
    b.addEventListener("click", () => ac(b, { cast: x.id, episode: e.episode }));
    const s = satir(null, e.name, [e.date && gunAy(e.date), e.minutes && `${e.minutes} dk`].filter(Boolean).join(" · "), b);
    s.classList.add("rafic"); return s;
  }
  function yayin(x) {
    const b = dugme(x.follow ? "secili" : "", x.follow ? "Takipte" : "Takip et", `${x.name}: ${x.follow ? "takibi bırak" : "takip et"}`);
    b.addEventListener("click", () => bas(b, "follow", { cast: x.id }));
    return satir(kapakResmi(x.name, x.cover, "kare"), x.name, [puan(x.stars, (n, y) => bas(y, "rate", { item: x.id, stars: n }), x.name)], b);
  }
  const yer = () => { const { W, H } = k, u = Math.min(1, H / 96), masa = Math.round(H * 0.84), mx = Math.round(W / 2 - 8 * u); return { u, masa, mx, my: masa - Math.round(19 * u), r: Math.round(30 * u), hx: mx + Math.round(42 * u), hy: Math.round(masa - 55 * u) }; };
  const notaAt = () => { const m = yer(); nota.push({ x: m.hx + 8, y: m.hy + (Math.random() - 0.5) * 14, t: 0, s: Math.random() * 9, c: Math.random() < 0.5 }); };
  const NOTA = [["  #", "  #", "  #", "###", "## "], [" ####", " #  #", " #  #", "## ##", "## ##"]];
  const k = piksel(kok, {
    yer: eser.yer(ustu(kok, tuslar)), fps: 15,
    hareketli: () => hiz > 5,
    dur() { const s = simdi(); kol = s ? ara(0.94, 0.4, s.minutes ? s.minute / s.minutes : 0) : 1.3; kalk = s ? 0 : 1; nota = s ? [{ x: yer().hx + 22, y: yer().hy - 8, t: 0.4, s: 1, c: true }] : []; },
    adim(dt) {
      const s = simdi();
      hiz = yakla(hiz, k.sarj ? 12 : s ? 2.6 : 0, 2.5, dt); don += hiz * dt; kalk = yakla(kalk, s && !k.sarj ? 0 : 1, 4, dt);
      kol = yakla(kol, s ? ara(0.94, 0.4, s.minutes ? s.minute / s.minutes : 0) : 1.3, 2.6, dt);
      if (s && Math.random() < dt * 0.9) notaAt();
      for (let i = nota.length - 1; i >= 0; i--) { const n = nota[i]; n.t += dt; n.x += 15 * dt; n.y -= 9 * dt; if (n.t > 3.4) nota.splice(i, 1); }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, s = simdi(), m = yer(), { u, masa, mx, my, r, hx, hy } = m, M = [[mx - r - 24 * u, masa - 22 * u], [mx - r - 38 * u, masa - 13 * u], [hx + 58 * u, masa - 18 * u], [hx + 92 * u, masa - 26 * u]].filter((q) => q[0] > 5 && q[0] < W - 5), q = Math.floor(t * 6) % 3, B2 = 0.34;
      const pen = (x, y) => { const g = Math.round((x - W * 0.14) / 96), dx = x - W * 0.14 - g * 96; return Math.abs(x - mx) > 40 && kemer(dx, y, H * 0.3, 13) && y < H * 0.62 && Math.abs(dx) > 0.8; };
      const bulut = k.sakla("bulut", () => bulutSeridi(W, Math.ceil(H * 0.64), 0.5, 7));
      k.arka(`oda ${q}`, (a) => oda(a, masa, M.map((e) => [e[0], e[1] - 5, 0.72 + q * 0.07, 300]).concat(s ? [[hx, hy + 20, 0.3, 500]] : []), k.acik() ? 0.85 : 0.46, (x, y) => (pen(x, y) ? null : y >= masa ? (y - masa < 3 ? 0.92 - (y - masa) * 0.18 : 0.36 + 0.3 * gurultu(x * 0.08, y * 0.8)) : undefined)));
      gokyuzu(p, Math.ceil(H * 0.64), t, { r: k.acik() ? PAL.aksam : PAL.gece, ay: [W * 0.14 + 4, H * 0.24, 7], bulut, yer: pen });
      for (const e of M) mum(p, Math.round(e[0]), Math.round(e[1]), masa, t, e[0], true, 6);
      // the box
      const bw = Math.round(r * 1.12), bu = my + Math.round(r * B2 * 0.55);
      for (let y = bu; y < masa; y++) for (let x = -bw; x <= bw; x++) { const v = (y - bu) / (masa - bu); p.t(mx + x, y, PAL.tahta, 0.66 - 0.34 * Math.abs(x / bw) ** 2 - v * 0.2 + gurultu((mx + x) * 0.08, y * 0.9) * 0.2 - (y === bu || y === masa - 2 ? -0.2 : 0)); if ((Math.abs(x) > bw - 3 || y > masa - 3) && (x + y) % 2 === 0) p.t(mx + x, y, PAL.altin, 0.55); }
      for (let x = -4; x <= 4; x++) p.t(mx + x, bu + (masa - bu) * 0.5, PAL.altin, 0.8 - Math.abs(x) * 0.09);
      // the record
      for (let y = -Math.ceil(r * B2) - 1; y <= r * B2 + 2; y++) for (let x = -r; x <= r; x++) {
        const a = Math.hypot(x / r, y / (r * B2)); if (a > 1) { if (Math.hypot(x / r, (y - 2) / (r * B2)) <= 1) p.t(mx + x, my + y, PAL.tas, 0.1); continue; }
        const e = Math.atan2(y / B2, x), par = Math.pow(Math.abs(Math.cos(e - 0.7)), 12), iz = Math.pow(Math.max(0, Math.cos(e + don)), 24);
        if (a < 0.07) p.n(mx + x, my + y, PAL.altin[4]); else if (a < 0.36) p.t(mx + x, my + y, PAL.kan, 0.5 + 0.3 * (Math.floor((e + don) / TAU * 6 + 60) % 2)); else p.t(mx + x, my + y, PAL.tas, 0.08 + 0.12 * (Math.floor(a * r) % 2) + par * 0.5 + iz * 0.3);
      }
      // the arm, and the horn it feeds
      const px = mx + r * 1.02, ux = mx + Math.cos(-0.35) * r * kol, uy = my + Math.sin(-0.35) * r * B2 * kol - kalk * 4;
      p.cizgi(px, my - 3, px, my - 9 * u, PAL.altin, 0.6, 2); p.cizgi(px, my - 9 * u, ux, uy - 3, PAL.altin, 0.75); p.cizgi(ux, uy - 3, ux, uy, PAL.celik, 0.9);
      p.cizgi(px, my - 8 * u, px + 4 * u, my - 20 * u, PAL.altin, 0.5, 2); p.cizgi(px + 4 * u, my - 20 * u, hx - 6 * u, hy + 12 * u, PAL.altin, 0.55, 3);
      const R0 = 23 * u, nab = s ? Math.sin(t * 9) * 0.35 : 0;
      for (let i = 0; i < 16 * u; i++) { const v = i / (16 * u), g = 2.4 * u + (R0 * 0.8 - 2.4 * u) * v * v, X = ara(hx - 8 * u, hx + 4 * u, v), Y = ara(hy + 14 * u, hy + 3 * u, v); for (let e = -g; e <= g; e += 0.7) p.t(X + e * 0.62, Y + e * 0.8, PAL.altin, 0.62 - (e / g) * 0.38); }
      for (let y = -R0 - 2; y <= R0 + 2; y++) for (let x = -R0 - 2; x <= R0 + 2; x++) {
        const c = 0.86, sn = 0.5, X = x * c + y * sn, Y = -x * sn + y * c, e = Math.atan2(Y, X * 1.35), yap = 1 + 0.07 * Math.cos(e * 9), a = Math.hypot(X * 1.35, Y) / ((R0 + nab) * yap); if (a > 1) continue;
        const dil = 0.5 + 0.5 * Math.cos(e * 9), l = 0.5 + 0.42 * Math.cos(e + 2.3); p.t(hx + x + 6 * u, hy + y, PAL.altin, a > 0.93 ? 0.98 : a < 0.24 ? 0.03 : 0.12 + (0.32 + 0.4 * a) * l + 0.16 * dil * a);
      }
      if (s) for (let n = 0; n < 3; n++) { const v = (t * 0.45 + n / 3) % 1, a = R0 * (1.1 + v * 1.5); for (let i = 0; i < 40; i++) { const e = -1.1 + i / 40 * 1.9; if (karma(i, n, Math.floor(t * 8)) > v) p.t(hx + 6 * u + Math.cos(e) * a, hy + Math.sin(e) * a, PAL.sicak, 0.95 - v * 0.6); } }
      for (const n of nota) p.desen(NOTA[n.c ? 1 : 0], n.x, n.y + Math.sin(n.t * 3 + n.s) * 3, { "#": [PAL.altin, 0.95 - n.t * 0.2] });
      if (s) sayi.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk");
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    const s = simdi();
    if (!secti) sekme = d.now[0] || !(d.queue?.length || bekler().length) ? "simdi" : "sira";   // with nothing on, it opens on what there is to hear
    if (!d.now.some((e) => e.id === sec)) sec = (d.now.find((e) => e.cast && e.cast === dinlenen) || d.now[0])?.id;   // the next episode of the same podcast
    dinlenen = simdi()?.cast;
    ust.kok.hidden = !d.queue; ust.tus("takip").hidden = !d.casts; if (!d.queue || (sekme === "takip" && !d.casts)) sekme = "simdi";
    ust.ver(sekme, { sira: bekler().length + (d.queue?.length || 0) });
    eser.dis.hidden = sekme !== "simdi"; siraBol.hidden = sekme !== "sira"; takipBol.hidden = sekme !== "takip";
    eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); eser.secenek(d.now.map((e) => e.id), sec, (id) => { sec = id; ver(d); }); sayi.kutu.hidden = !s;
    alt.textContent = s?.minutes > s?.minute ? `${s.minutes - s.minute} dk kaldı` : ""; alt.hidden = !alt.textContent; tuslar.hidden = !s;
    kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
    if (d.queue) degistiyse(sira, [d.queue, bekler(), acik], () => (d.queue.length || bekler().length ? [...bekler().flatMap(sirada), ...d.queue.map(bolum)] : [bosSatir("Sırada podcast yok")]));
    if (d.casts) degistiyse(takip, d.casts, () => (d.casts.length ? d.casts.map(yayin) : [bosSatir("Podcast listesi boş")]));
  });
  eser.bagla(k);
  return { kok: el("div", "rafkok", eser.dis, siraBol, takipBol), yan: ust.kok, ver };
}
