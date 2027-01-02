// The shopping list: what is to be bought are words; a touch turns one into a thing that falls into the basket.
import { RAMPA, dugme, el, karma, kutu, sayiOku, sinirla, tohum, tuval, yanDugme } from "./sahne-kit.js";

const TON = { ekmek: 30, süt: 210, elma: 2, domates: 4, limon: 52, muz: 50, yumurta: 38, peynir: 48, su: 200, çay: 20, kahve: 24, salatalık: 130, biber: 120, patates: 34, portakal: 28, üzüm: 280, tavuk: 32, et: 356, balık: 205 };

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne market"), raf = el("div", "raf"), ad = kutu("ne alınacak"), ekle = dugme("dar", "ekle"), geri = dugme("cip dar", "geri al"), giris = el("div", "dizi", ad, ekle, geri), bosluk = el("div");
  kok.style.setProperty("--ton", 128);
  const sik = el("div", "dizi orta sarar"), tutar = kutu("fişin toplamı", "decimal"), dus = dugme("dar", "bütçeden düş"), fis = el("div", "dizi", tutar, dus);
  fis.hidden = true; tutar.dataset.delik = dus.dataset.delik = 1;
  const yan = el("div", "", yanDugme("Fiş", (v) => { fis.hidden = !v; giris.hidden = v; k.yenile(); if (v) tutar.focus(); }));
  const fisle = async () => { const v = sayiOku(tutar.value); if (!v) return soyle("Tutarı yaz.", true); if (await k.vur(() => bas(dus, "receipt", { amount: v }), { h: 128, bekle: 260, oldu: () => k.sars(6) })) tutar.value = ""; };
  dus.addEventListener("click", fisle);
  tutar.addEventListener("keydown", (e) => { if (e.key === "Enter" && !dus.disabled) fisle(); });
  bosluk.style.flex = "1 1 90px";
  for (const e of [ad, ekle, geri]) e.dataset.delik = 1;
  kok.append(raf, bosluk, sik, giris, fis);
  let d = null, salla = 0;
  const top = [];   // the things in the basket: { id, x, y, vx, vy, r, h, don }

  const sepet = () => { const x = k.en / 2, y1 = (sik.hidden ? giris.offsetHeight ? giris : fis : sik).offsetTop - 8, boy = Math.min(92, Math.max(56, (y1 - raf.offsetTop - raf.offsetHeight) * 0.72)); return { x: x + Math.sin(k.saat * 16) * salla * 5, y0: y1 - boy, y1, ust: Math.min(k.en * 0.3, 92), alt: Math.min(k.en * 0.23, 68) }; };
  const ton = (ad_) => { const n = ad_.toLocaleLowerCase("tr"), v = Object.keys(TON).find((a) => n.split(/\s+/).some((x) => x.startsWith(a))); return v ? TON[v] : Math.floor(tohum(n) * 13) % 360; };
  const koyTop = (i, x, y, vy = 0) => top.push({ id: i.id, x, y, vx: (karma(top.length, 3) - 0.5) * 40, vy, r: 10 + karma(top.length, 5) * 4, h: ton(i.name), don: 0 });

  const ekleme = async () => { const n = ad.value.trim(); if (!n) return soyle("Önce adını yaz.", true); if (await bas(ekle, "add", { name: n })) { ad.value = ""; k.yenile(); } };
  ekle.addEventListener("click", ekleme);
  ad.addEventListener("keydown", (e) => { if (e.key === "Enter") ekleme(); });
  geri.addEventListener("click", () => bas(geri, "undo"));

  function al(i, b) {
    const r = b.getBoundingClientRect(), o = kok.getBoundingClientRect(), x = r.x - o.x + r.width / 2, y = r.y - o.y + r.height / 2;
    return k.vur(() => bas(b, "take", { item: i.id }), { h: ton(i.name), bekle: 180, oldu: () => {
      koyTop(i, x, y, -120);
      const t = top.at(-1), s = sepet(), T = 0.75; t.vx = (s.x + (karma(top.length, 9) - 0.5) * 40 - x) / T;
      k.patlat(x, y, { kac: 26, guc: 0.4, h: t.h, harf: "*+.=" });
    } });
  }
  const k = tuval(kok, {
    hucre: 7.2, fps: 24,
    hareketli: () => top.some((t) => Math.abs(t.vx) + Math.abs(t.vy) > 14) || salla > 0.05,
    dur() { const s = sepet(); top.forEach((t, i) => { t.x = s.x + (i % 5 - 2) * 20; t.y = s.y1 - 14 - Math.floor(i / 5) * 20; }); },
    tikla(x, y) { const s = sepet(); if (y > s.y0 - 30 && Math.abs(x - s.x) < s.ust + 20) { salla = 1; for (const t of top) { t.vy -= 160 + Math.random() * 120; t.vx += (Math.random() - 0.5) * 160; } } },
    adim(dt) {
      if (!d) return;
      salla *= Math.exp(-4 * dt);
      const s = sepet();
      for (let n = 0; n < 3; n++) {
        const q = dt / 3;
        for (const t of top) {
          t.vy += 900 * q; t.x += t.vx * q; t.y += t.vy * q; t.don += t.vx * q * 0.08;
          if (t.y + t.r > s.y1 - 3) { if (t.vy > 170) { salla = Math.max(salla, 0.5); k.sars(2.5); } t.y = s.y1 - 3 - t.r; t.vy *= -0.32; t.vx *= 0.7; }
          if (t.y > s.y0 - 4) { const u = sinirla((t.y - s.y0) / (s.y1 - s.y0)), w = s.ust + (s.alt - s.ust) * u - t.r - 4; if (t.x > s.x + w) { t.x = s.x + w; t.vx *= -0.4; } if (t.x < s.x - w) { t.x = s.x - w; t.vx *= -0.4; } }
        }
        for (let i = 0; i < top.length; i++) for (let j = i + 1; j < top.length; j++) {
          const a = top[i], b = top[j], ux = b.x - a.x, uy = b.y - a.y, u = Math.hypot(ux, uy) || 0.1, ic = a.r + b.r - u;
          if (ic > 0) { const nx = ux / u, ny = uy / u, v = ((b.vx - a.vx) * nx + (b.vy - a.vy) * ny) * 0.55; a.x -= nx * ic / 2; a.y -= ny * ic / 2; b.x += nx * ic / 2; b.y += ny * ic / 2; if (v < 0) { a.vx += v * nx; a.vy += v * ny; b.vx -= v * nx; b.vy -= v * ny; } }
        }
        for (const t of top) { t.vx *= Math.exp(-0.9 * q); t.vy *= Math.exp(-0.5 * q); }
      }
    },
    ciz() {
      if (!d) return;
      const s = sepet();
      for (let i = 0; i <= 40; i++) { const a = Math.PI * i / 40; k.koy(i % 4 ? "=" : "#", s.x - Math.cos(a) * s.ust * 0.94, s.y0 - Math.sin(a) * 30, k.renk(28, 0.5, 45)); }
      for (let y = s.y0; y <= s.y1; y += k.hh) { const u = (y - s.y0) / (s.y1 - s.y0), w = s.ust + (s.alt - s.ust) * u; for (let x = -w; x <= w; x += k.hw) { const j = Math.round(y / k.hh), i = Math.round(x / k.hw); if ((i + j) % 4 === 0 || (i - j) % 4 === 0) k.koy("x", s.x + x, y, k.renk(28, 0.24, 40)); } }
      for (const t of top) for (let y = -t.r; y <= t.r; y += k.hh * 0.98) for (let x = -t.r; x <= t.r; x += k.hw * 0.98) {
        const nx = x / t.r, ny = y / t.r, q = nx * nx + ny * ny;
        if (q > 1) continue;
        const v = sinirla(0.25 + (nx * -0.5 + ny * -0.6 + Math.sqrt(1 - q) * 0.6) * 0.8);
        k.koy(RAMPA[sinirla(Math.round(v * 9), 2, 9)], t.x + x, t.y + y, k.renk(t.h, 0.25 + v * 0.75, 78));
      }
      for (let y = s.y0; y <= s.y1 + 1; y += k.hh) { const u = (y - s.y0) / (s.y1 - s.y0), w = s.ust + (s.alt - s.ust) * u; k.koy("\\", s.x - w, y, k.renk(28, 0.9, 60)); k.koy("/", s.x + w, y, k.renk(28, 0.9, 60)); }
      for (let x = -s.ust - 4; x <= s.ust + 4; x += k.hw) k.koy("#", s.x + x, s.y0 - k.hh * 0.4, k.renk(28, 0.95, 60));
      for (let x = -s.alt; x <= s.alt; x += k.hw) k.koy("=", s.x + x, s.y1, k.renk(28, 0.8, 60));
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d;
    d = yeni;
    geri.hidden = !d.undo;
    raf.replaceChildren(...d.items.map((i) => { const b = dugme("cip", i.count > 1 ? `${i.count} ${i.name}` : i.name, `${i.name} alındı`); b.dataset.delik = 1; b.addEventListener("click", () => al(i, b)); return b; }));
    if (!d.items.length) raf.append(el("div", "soz", d.basket.length ? "Liste bitti." : "Alınacak bir şey yok."));
    sik.hidden = !d.often?.length || d.items.length + d.basket.length > 2;   // a long list needs the room itself
    sik.replaceChildren(...(d.often || []).slice(0, 4).map((n) => { const b = dugme("cip", `+ ${n}`, `${n} ekle`); b.dataset.delik = 1; b.addEventListener("click", () => bas(b, "add", { name: n })); return b; }));
    const var_ = new Set(d.basket.map((i) => i.id));
    for (let i = top.length - 1; i >= 0; i--) if (!var_.has(top[i].id)) top.splice(i, 1);
    d.basket.slice(0, 26).forEach((i, n) => { if (!top.some((t) => t.id === i.id)) koyTop(i, (k.en || 300) / 2 + (n % 5 - 2) * 16, ilk ? -20 - n * 26 : 40); });
  });
  return { kok, yan, ver };
}
