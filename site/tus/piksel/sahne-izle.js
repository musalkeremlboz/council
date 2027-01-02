// Watching. What goes on: an old theatre turned picture house over a row for each series, with one tick for the next episode,
// which comes with its leader; with nothing to watch the curtain is shut. What waits to be begun is a list of its own; a film only waits, until it is seen.
import { TAU, ara, bolme, bosSatir, degistiyse, dugme, el, gunAy, gurultu, kapakResmi, karma, puanSor, satir, sekmeler, yakla, yumusak } from "./sahne-kit.js";
import { PAL, alev, bay, piksel } from "./piksel.js";
import { simge } from "./simge.js";

const filmMi = (s) => !s.counts?.length && /film/i.test(s.kind);

export function sahne({ bas }) {
  const kok = el("div", "sahne perde"), bosYazi = el("div", "eserbos", el("div", "", "İzlediğin bir şey yok"));
  kok.style.setProperty("--ton", 354); kok.append(bosYazi);
  let d = null, sec = "", sekme = "simdi", serit = 0, yaz_ = "", acik = 0;
  const ust = sekmeler([["simdi", "Devam"], ["sira", "Sırada"]], (x) => { sekme = x; ver(d); });
  const diziler = el("ul", "plist rliste"), sira = el("ul", "plist rliste"), yil = el("div", "soz");
  const devam = bolme("devamlist", 354, diziler), siraBol = bolme("", 354, sira, yil), soru = bolme("puansor", 354);
  const dizi = () => d?.shows.find((s) => s.id === sec);
  const etiket = (s) => (!s || filmMi(s) ? "" : `S${s.season || 1} B${s.episode || 0}`);
  const GRI = PAL.duman, KOLTUK = PAL.kan;
  const k = piksel(kok, {
    yer: () => ({ x: 0, y: 0, en: kok.clientWidth, boy: kok.clientHeight }), fps: 14,
    hareketli: () => serit > 0 || Math.abs(acik - (d?.shows.length ? 1 : 0)) > 0.02,
    adim(dt) { serit = Math.max(0, serit - dt); acik = yakla(acik, d?.shows.length ? 1 : 0, 2.2, dt); },
    dur() { serit = 0; acik = d?.shows.length ? 1 : 0; },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, s = dizi(), cx = W >> 1, kisa = H < 70, ph = Math.round(H * (kisa ? 0.68 : 0.6)), pw = Math.round(Math.min(W * 0.62, ph * (kisa ? 2.8 : 2))), x0 = cx - (pw >> 1), y0 = Math.round(H * (kisa ? 0.2 : 0.13)), y1 = y0 + ph, yer = Math.min(H - 8, y1 + 7), titre = s ? 0.88 + 0.12 * karma(Math.floor(t * 9), 3) : 0.1, sayan = serit > 0.3 ? Math.ceil((serit - 0.3) / 0.25) : 0;
      k.arka(`salon ${s ? 1 : 0}`, (r) => {
        for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
          const u = Math.hypot((x - cx) / (pw * 0.8), (y - (y0 + ph / 2)) / (ph * 0.95)), isik = s ? Math.exp(-Math.max(0, u - 0.6) * 2.2) : 0.2, sut = ((x - cx + W * 4) % 34);
          if (y >= yer) { r.t(x, y, PAL.tahta, 0.12 + 0.34 * isik + (y === yer ? 0.3 : 0) + (x % 9 === 0 ? -0.08 : 0)); continue; }
          r.t(x, y, PAL.tas, (0.18 + (sut < 7 ? 0.22 * Math.sin((sut + 0.5) / 7 * Math.PI) : 0.06 * gurultu(x * 0.2, y * 0.2))) * (0.45 + 0.75 * isik) + (y < 5 ? 0.16 : 0));
        }
        for (let x = 0; x < W; x++) for (let y = 0; y < 13; y++) { const e = (9 + 3.4 * Math.abs(Math.sin((x - cx) * 0.105))) * Math.min(1, H / 80); if (y < e) r.t(x, y, KOLTUK, 0.36 + 0.24 * Math.sin((x - cx) * 0.42) - y * 0.016); else if (y < e + 1.6) r.t(x, y, PAL.altin, 0.72); }   // the valance
        for (let y = y0 - 3; y < y1 + 3; y++) for (let x = x0 - 3; x < x0 + pw + 3; x++) r.t(x, y, PAL.altin, (y < y0 || x < x0 ? 0.62 : 0.36) + (karma(x >> 2, y >> 2) - 0.5) * 0.14);
      });
      for (let y = y0; y < y1; y++) for (let x = x0; x < x0 + pw; x++) {   // the screen
        const ux = (x - cx) / pw, uy = (y - y0) / ph - 0.5, par = (1 - (ux * ux + uy * uy) * 1.5) * titre, n = karma(x, y, Math.floor(t * 12));
        if (sayan) { const u = Math.hypot(x - cx, y - (y0 + ph / 2)), a = (Math.atan2(y - y0 - ph / 2, x - cx) + TAU * 1.25) % TAU / TAU, q = 1 - ((serit - 0.3) / 0.25 % 1), hk = Math.abs(u - ph * 0.4) < 1 || Math.abs(u - ph * 0.34) < 0.8 || Math.abs(x - cx) < 0.6 || Math.abs(y - y0 - ph / 2) < 0.6; p.t(x, y, PAL.kagit, hk ? 0.15 : a < q ? 0.6 : 0.86); continue; }
        p.t(x, y, PAL.kagit, s ? 0.2 + 0.5 * par + (n - 0.5) * 0.1 + 0.07 * gurultu(x * 0.05 + t * 0.6, y * 0.07) : 0.05);
        if (s && karma(x, 1, Math.floor(t * 5)) > 0.994) p.t(x, y, PAL.kagit, 0.95);
      }
      const yazi = sayan ? String(sayan) : s ? (serit > 0 && serit < 0.3 ? yaz_ : etiket(s)) : "", b = Math.max(1, Math.floor(Math.min(ph / 9, pw / (yazi.length * 4 + 3))));
      if (yazi) { const w = yazi.length * 4 * b - b, X = cx - (w >> 1), Y = y0 + ((ph - 5 * b) >> 1); p.rakam(yazi, X + 1, Y + 1, b, PAL.kagit, 0.95); p.rakam(yazi, X, Y, b, PAL.kagit, 0.02); }
      else if (s) for (let i = 0; i < 3; i++) p.kare(cx - 9 + i * 7, y0 + ph / 2 - 2, 4, 4, PAL.kagit, 0.05);
      const ara_ = pw / 2 * yumusak(acik) + 2;   // the curtain
      for (let y = 8; y < yer; y++) for (let x = 0; x < W; x++) {
        const u = Math.abs(x - cx); if (u < ara_ - 1 + Math.sin(y * 0.05 + 2) * 2 * acik) continue; if (u > pw / 2 + 26 + 8 * (1 - acik) + (y > y1 - 8 ? 3 : 0)) continue;
        const sik = 0.36 + 0.4 * acik, kat = 0.5 + 0.5 * Math.sin((u - ara_) * sik + Math.sin(y * 0.045 + (x < cx ? 0 : 2)) * 1.4 + Math.sin(t * 0.7) * 0.25); p.t(x, y, KOLTUK, 0.12 + 0.46 * kat ** 1.5 + (s ? 0.12 * titre * Math.exp(-(u - ara_) / 9) : 0.05) + (y > yer - 4 ? (y > yer - 2 ? -0.3 : 0.4) : 0));
      }
      if (s) for (let i = 0; i < 40; i++) { const u = karma(i, 7), v = (karma(i, 8) + t * 0.03 * (0.5 + karma(i, 9))) % 1; const X = ara(cx, x0 + pw * v, 1 - u), Y = ara(-4, y0 + ph * karma(i, 11), 1 - u); if (bay(Math.floor(X), Math.floor(Y)) < 0.6) p.t(X, Y, PAL.kagit, 0.5 + 0.4 * u); }   // dust in the beam
      for (const y of [-1, 1]) for (let i = 0; i < 2; i++) { const X = cx + y * (pw / 2 + 42 + i * 52); if (X > 5 && X < W - 5) { p.kare(X - 2, H * 0.44, 5, 2, PAL.altin, 0.6); p.kare(X - 1, H * 0.44 + 2, 3, 6, PAL.altin, 0.4); alev(p, X, H * 0.44 - 1, 6, t, X); } }
      for (let g = 0; g < 2; g++) for (let x = -20; x < W + 20; x += 17) {   // the seats, and who sits in them
        const X = x + g * 8, Y = yer + 5 + g * 6; if (Y > H + 6) continue; const bas = karma(x, g, 4) > 0.55;
        if (bas) { p.top(X + 6, Y - 5, 3.4, GRI, { amb: 0.05, guc: 0.12 + 0.3 * titre * (s ? 1 : 0), isik: [0, -0.9, 0.3] }); p.kare(X + 2, Y - 3, 9, 5, GRI, 0.05); }
        for (let j = 0; j < 12; j++) for (let i = 0; i < 13; i++) if (j > 0 || (i > 1 && i < 11)) p.t(X + i, Y - 1 + j, KOLTUK, (j < 1 ? 0.3 : 0.12) + (s ? 0.1 * titre : 0) - g * 0.05);
      }
    },
  });
  function diziSatiri(s) {
    const film = filmMi(s), n = s.counts[(s.season || 1) - 1] || 0, i = s.episode || 0, toplam = s.counts.reduce((a, b) => a + b, 0), izlenen = toplam && toplam - (s.left ?? 0);
    const sonraki = n && i >= n ? `S${(s.season || 1) + 1} B1` : `S${s.season || 1} B${i + 1}`, son = s.left === 0 && toplam > 0;
    const b = dugme("tik", simge("tik"), `${s.name}: ${film ? "izledim" : son ? "bitti" : `${sonraki} izlendi`}`);
    b.addEventListener("click", () => { sec = s.id; yaz_ = etiket(s); k.vur(() => bas(b, "next", { show: s.id }), { bekle: 350, oldu: () => { serit = 1.05; k.sars(4); } }); });
    const alt = film ? [s.kind, s.minutes && `${s.minutes} dk`] : son ? ["Hepsi izlendi"] : [sonraki, s.called || (s.minutes && `${s.minutes} dk`)];
    const bar = !film && toplam ? el("i", "pbar") : null; bar?.style.setProperty("--d", `${(izlenen / toplam * 100).toFixed(1)}%`);
    const kalan = !film && (s.next || s.left) ? el("span", s.next ? "soz yenib" : "soz", s.next ? `Yeni bölüm ${gunAy(s.next.date)}` : `${s.left} bölüm kaldı`) : null;
    return satir(kapakResmi(s.name, s.cover), s.name, [el("span", "soz", alt.filter(Boolean).join(", ")), bar, kalan], b);
  }
  function siradaki(x) {
    const b = dugme("", x.film ? "İzledim" : "Başla", `${x.name}: ${x.film ? "izledim" : "izlemeye başla"}`);
    b.addEventListener("click", () => x.film ? bas(b, "watched", { show: x.id }) : bas(b, "start", { show: x.id }).then((o) => { if (o) { sec = x.id; sekme = "simdi"; ver(d); } }));
    return satir(kapakResmi(x.name, x.cover), x.name, [x.kind, x.minutes && `${x.minutes} dk`].filter(Boolean).join(", "), b);
  }
  const ver = k.durum((yeni) => {
    if (!d) acik = yeni.shows.length ? 1 : 0;
    d = yeni;
    if (!dizi()) sec = d.shows[0]?.id || "";
    ust.kok.hidden = !d.soon; if (!d.soon) sekme = "simdi";
    ust.ver(sekme, { sira: d.waiting });
    const simdi = sekme === "simdi", bos = !d.shows.length;
    kok.hidden = !simdi; devam.hidden = !simdi || bos; siraBol.hidden = simdi; bosYazi.hidden = !bos;
    degistiyse(diziler, d.shows, () => d.shows.map(diziSatiri));
    if (d.soon) degistiyse(sira, d.soon, () => (d.soon.length ? d.soon.map(siradaki) : [bosSatir("Sırada bir şey yok")]));
    yil.hidden = !d.finished; yil.textContent = d.finished ? `Bu yıl ${d.finished} tane bitirdin` : "";
    puanSor(soru, d, bas);
  });
  return { kok: el("div", "rafkok", kok, devam, siraBol, soru), yan: ust.kok, ver };
}
