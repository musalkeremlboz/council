// One sentence a day: a ledger open on a desk under a night window, a quill that writes while words are typed, the lines on the
// page growing with them. Days gone by stand under it.
import { dugme, el, gunAy, gurultu, karma, yakla } from "./sahne-kit.js";
import { PAL, bay, gokyuzu, kemer, mum, oda, piksel, sayac } from "./piksel.js";

export function sahne({ bas, soyle }) {
  let d = null, son = null, yazma = 0, uz = 0, muhur = 0;
  const ekran = el("div", "ustekran"), baslik = sayac(), kutu = el("textarea", "cumle"), yaz = dugme("", "Kaydet"), eski = el("div", "eskiler");
  kutu.placeholder = "Tek cümle yeter"; kutu.setAttribute("aria-label", "Bugünün cümlesi"); kutu.maxLength = 400; kutu.rows = 2;
  const kok = el("div", "sahne gunluk", ekran, el("div", "yazma", kutu, yaz), eski);
  ekran.append(baslik.kutu); baslik.kutu.classList.add("soluzun");
  kok.style.setProperty("--ton", 222);
  const kaydet = async () => { const y = kutu.value.trim(); if (!y) return soyle("Kutuya bir cümle yaz.", true); await k.vur(() => bas(yaz, "write", { text: y }), { bekle: 500, oldu: () => { muhur = 1; k.patlat(k.W * 0.68, k.H * 0.66, { kac: 50, guc: 0.45, r: PAL.altin }); k.sars(4); } }); };
  yaz.addEventListener("click", kaydet);
  kutu.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); kaydet(); } });
  kutu.addEventListener("input", () => { yaz.textContent = son && kutu.value.trim() !== son ? "Değiştir" : "Kaydet"; yazma = 1.2; k.calis(); });

  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 13,
    hareketli: () => yazma > 0.05,
    dur() { yazma = 0; uz = kutu.value.length; },
    adim(dt) { yazma = Math.max(0, yazma - dt); muhur = yakla(muhur, d?.today ? 1 : 0, 3, dt); uz = yakla(uz, kutu.value.length, 8, dt); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, o = Math.min(1.3, H / 68), masa = Math.round(H * 0.78), cx = Math.round(W * 0.6), bw = Math.round(Math.min(W * 0.27, 50 * o)), bh = Math.round(Math.min(masa - 8, 30 * o)), ust = masa - bh + 4, q = Math.floor(t * 6) % 3, M = [[cx - bw - 10, masa - 17], [cx + bw + 11, masa - 22], [cx + bw + 21, masa - 12]].filter((m) => m[0] > 5 && m[0] < W - 4).map(([x, y]) => [Math.round(x), Math.round(y)]);
      const G = k.acik() ? PAL.aksam : PAL.gece, pen = (x, y) => y < masa - 8 && kemer(x - cx, y, H * 0.34, Math.min(22, W * 0.14));
      k.arka(`masa ${q}`, (a) => oda(a, masa, M.map((m) => [m[0], m[1] - 5, 0.75 + q * 0.06, 360]), k.acik() ? 0.8 : 0.34, (x, y) => (pen(x, y) ? null : y >= masa ? (y - masa < 2 ? 0.9 - (y - masa) * 0.2 : 0.44 + (gurultu(x * 0.07, y * 0.9) - 0.5) * 0.4) : undefined)));
      gokyuzu(p, masa - 8, t, { r: G, ay: [cx + Math.min(10, W * 0.06), H * 0.2, 5], alttan: 0.32, yer: pen });
      for (let y = 0; y < masa - 8; y++) for (let x = 0; x < W; x++) if (pen(x, y) && ((x - cx + 300) % 11 === 0 || (y + 300) % 13 === 0)) p.t(x, y, PAL.tas, 0.24);
      // the ledger: two pages, their lines
      for (let j = -2; j < bh + 3; j++) for (let x = -bw - 3; x <= bw + 3; x++) p.t(cx + x, ust + j, PAL.kan, 0.34 + (Math.abs(x) > bw + 1 || j > bh ? 0.14 : 0));
      const satirlar = Math.floor((bh - 6) / 4), harf = bw - 8, kalem = { x: cx + 5, y: ust + 5 };
      let kalan = uz * 1.1;
      for (const yon of [-1, 1]) for (let i = 0; i < bw; i++) for (let j = 0; j < bh - 1; j++) p.t(cx + yon * i - (yon < 0 ? 1 : 0), ust + j, PAL.kagit, 0.84 * (1 - 0.5 * Math.exp(-i / 5)) + (gurultu(i * 0.2, j * 0.2) - 0.5) * 0.14 - (i === bw - 1 ? 0.2 : 0));
      for (let s = 0; s < satirlar; s++) for (let j = 3; j < bw - 5; j++) if (karma(j >> 2, s, 21) > 0.2) p.t(cx - bw + j, ust + 5 + s * 4, PAL.kagit, 0.36);   // the days before
      for (let s = 0; s < satirlar && kalan > 0; s++) { const n = Math.min(harf, Math.ceil(kalan)); for (let j = 0; j < n; j++) if (karma(j >> 2, s, 5) > 0.14) p.t(cx + 4 + j, ust + 5 + s * 4 + (karma(j, s) > 0.75 ? -1 : 0), PAL.gece, 0.18); kalem.x = cx + 5 + n; kalem.y = ust + 5 + s * 4; kalan -= harf; }
      p.kare(cx - 1, ust, 2, bh - 1, PAL.kagit, 0.3);
      if (muhur > 0.05) { const r = 6 * muhur, x = cx + bw - 9, y = ust + bh - 9; p.top(x, y, r, PAL.kan); p.top(x, y, r * 0.5, PAL.kan, { amb: 0.5 }); }
      // the quill, over the place it is writing
      const kx = kalem.x + (yazma > 0 ? Math.sin(t * 23) * 1.6 : 0), ky = kalem.y + (yazma > 0 ? Math.cos(t * 31) : -1);
      for (let i = 0; i < 26 * o; i++) { const x = kx + i * 0.55, y = ky - i * 0.8; p.t(x, y, i < 3 ? PAL.tas : PAL.kagit, i < 3 ? 0.1 : 0.62); if (i > 9 * o) { const g = Math.sin((i - 9 * o) / (17 * o) * Math.PI) * 4 * o; for (let e = -g; e <= g; e++) p.t(x + e * 0.8, y + e * 0.55, PAL.kagit, 0.96 - Math.abs(e) * 0.09 - (((i + Math.abs(e)) | 0) % 4 === 0 ? 0.2 : 0)); } }
      const mx = cx - bw - 6; if (mx > 8) { p.top(mx, masa - 3, 5, PAL.tas, { amb: 0.34 }); p.kare(mx - 2, masa - 10, 4, 3, PAL.altin, 0.7); }
      for (const m of M) mum(p, m[0], m[1], masa, t, m[0], true, 6);
      for (let i = 0; i < 7; i++) { const u = (t * (0.03 + karma(i, 1) * 0.04) + karma(i, 2)) % 1, x = cx + (karma(i, 3) - 0.5) * bw * 3, y = masa - u * masa; if (bay(Math.floor(x), Math.floor(y)) < 0.7) p.t(x, y, PAL.sicak, 0.6 + 0.3 * Math.sin(t + i)); }
    },
  });

  const ver = k.durum((yeni) => {
    const ilk = !d; d = yeni;
    baslik.yaz("", d.today ? "Bugün yazıldı" : "Bugünden\nne kaldı?");
    if (son !== d.today) { son = d.today; kutu.value = d.today; }
    if (ilk) { uz = kutu.value.length; muhur = d.today ? 1 : 0; }
    yaz.textContent = "Kaydet";
    eski.replaceChildren(...d.old.map((x) => el("div", "eski", el("div", "soz kucukyazi", x.label || gunAy(x.date)), el("p", "", x.text))));
  });
  return { kok, ver };
}
