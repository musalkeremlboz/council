// Listening: a record on the table. The arm stands where the episode was left; the sleeves beside it are what comes next.
import { RAMPA, TAU, ara, dugme, el, eserli, kapat, kutu, sinirla, tuval, yakla, yanDugme, zemin } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), alt = el("div", "soz tek kucukyazi"), eser = eserli(kok, 288, alt), sira = el("div", "dizi"), ileri = dugme("", "+10 dk"), bitti = dugme("", "Dinledim"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri);
  for (const b of [ileri, bitti, geri]) b.dataset.delik = 1;
  const tuslar = el("div", "dizi", ileri, bitti);
  const ad = kutu("bölümün adı"), sure = kutu("dk", "numeric"), ekle = dugme("dar", "ekle"), yeni = el("div", "dizi sar ekleme", ad, sure, ekle);
  ad.maxLength = 80; yeni.hidden = true;
  for (const e of [ad, sure, ekle]) e.dataset.delik = 1;
  kok.append(kose, sira, tuslar, yeni);
  let ekliyor = false;
  const yan = el("div", "", yanDugme("Ekle", (v) => { ekliyor = v; yerlesim(); k.yenile(); if (v) ad.focus(); }));
  const yerlesim = () => { yeni.hidden = !ekliyor; sira.hidden = ekliyor || !d?.queue.length; tuslar.hidden = ekliyor || !d?.now[0]; };
  const ekleme = async () => {
    const m = sure.value.trim(), isim = ad.value.trim();
    if (!isim) return soyle("Bölümün adını yaz.", true);
    if (m && !/^\d{1,3}$/.test(m)) return soyle("Dakikayı sayı yaz.", true);
    if (await k.vur(() => bas(ekle, "add", { name: isim, ...(Number(m) ? { minutes: Number(m) } : {}) }), { h: 288, bekle: 240 })) ad.value = sure.value = "";
  };
  ekle.addEventListener("click", ekleme);
  for (const i of [ad, sure]) i.addEventListener("keydown", (e) => { if (e.key === "Enter" && !ekle.disabled) ekleme(); });
  let d = null, don = 0, hiz = 0, kol = 1.1, kalk = 0;
  const simdi = () => d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) k.vur(() => bas(ileri, "forward", { episode: s.id, by }), { h: 288, bekle: 240, oldu: () => { hiz = 14; k.dalga(yer().x, yer().y, { h: 288, guc: 0.8 }); } }); });
  bitti.addEventListener("click", () => { const s = simdi(); k.vur(() => bas(bitti, "heard", { episode: s.id }), { h: 288, bekle: 500, oldu: () => { const m = yer(); k.patlat(m.x, m.y, { kac: 90, guc: 0.95, h: 288, harf: "♪~*+@°", r: 30 }); k.dalga(m.x, m.y, { h: 320, guc: 1.3 }); k.sars(8); } }); });
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 288 }));
  const yer = () => { const Y = zemin(kok, sira, tuslar, yeni); return !simdi() ? { x: k.en / 2, y: Y / 2, r: Math.min(k.en * 0.37, Y * 0.86) } : { x: k.en * 0.42, y: Y * 0.53, r: Math.min(k.en * 0.29, Y * 0.86) }; };
  const k = tuval(kok, {
    hucre: 6.8, fps: 26,
    hareketli: () => hiz > 4,
    adim(dt) {
      const s = simdi();
      hiz = yakla(hiz, k.sarj ? 12 : s ? 2.4 : 0, 2.5, dt); don += hiz * dt;
      kalk = yakla(kalk, s && !k.sarj ? 0 : 1, 4, dt);
      kol = yakla(kol, s ? ara(0.94, 0.4, s.minutes ? s.minute / s.minutes : 0) : 1.3, 2.6, dt);
    },
    ciz() {
      if (!d) return;
      const s = simdi(), { x: mx, y: my, r } = yer(), S = k.saat, B = 0.52;
      if (s) for (let n = 0; n < 3; n++) { const u = (S * 0.28 + n / 3) % 1, q = r * (1.06 + u * 0.7); for (let i = 0; i < 110; i++) { const a = i / 110 * TAU, g = Math.sin(a * 9 + S * 5 + n) * 3 * (1 - u); k.koy("·", mx + Math.cos(a) * (q + g), my + Math.sin(a) * (q + g) * B, k.renk(288 + u * 40, (1 - u) * 0.5, 50)); } }
      for (let y = -r * B; y <= r * B + 6; y += k.hh * 0.98) for (let x = -r; x <= r; x += k.hw * 0.98) {
        const u = Math.hypot(x, y / B) / r;
        if (u > 1) { if (Math.hypot(x, (y - 6) / B) / r <= 1) k.koy("=", mx + x, my + y, k.renk(270, 0.28, 25)); continue; }
        const a = Math.atan2(y / B, x), parla = Math.pow(Math.abs(Math.cos(a - 0.7)), 14) + Math.pow(Math.abs(Math.cos(a - 2.2)), 30) * 0.5;
        if (u < 0.05) { k.koy("o", mx + x, my + y, k.renk(48, 1)); continue; }
        if (u < 0.34) { const q = Math.floor((a + don) / TAU * 8 + 80) % 2; k.koy(q ? "%" : "=", mx + x, my + y, k.renk(q ? 320 : 288, 0.85, 70)); continue; }
        const yiv = Math.sin(u * 62) * 0.5 + 0.5, iz = Math.pow(Math.max(0, Math.cos((a + don) * 1)), 40) * 0.25, v = 0.12 + yiv * 0.14 + parla * 0.6 + iz + (u > 0.965 ? 0.25 : 0);
        k.koy(RAMPA[sinirla(Math.round(v * 9), 1, 8)], mx + x, my + y, k.renk(270 + parla * 40, v, 35));
      }
      const px = mx + r * 1.2, py = my - r * B * 0.92, u = kol, ux = mx + Math.cos(-0.12) * r * u, uy = my + Math.sin(-0.12) * r * u * B - kalk * 12;   // the arm
      for (let i = -2; i <= 2; i++) for (let j = -1; j <= 1; j++) k.koy(j || i ? "#" : "@", px + i * k.hw, py + j * k.hh, k.renk(212, 0.7, 25));
      k.cizgi(px, py, px - 2, ara(py, uy, 0.62), k.renk(48, 0.95, 25), "#"); k.cizgi(px - 2, ara(py, uy, 0.62), ux, uy, k.renk(48, 0.95, 25), "="); k.koy("V", ux, uy + k.hh * 0.6, k.renk(48, 1, 60));
      if (s) { k.rakam(s.minute, 5, 5, k.renk(288, 1, 50), { bos: true }); k.yaz(s.minutes ? `/ ${s.minutes} dk` : "dk", 6, 5 + 6.4 * k.hh, 11, k.renk(288, 0.8, 25)); }
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    const s = simdi();
    geri.hidden = kose.hidden = !d.undo;
    eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover);
    alt.textContent = s ? (s.minutes ? `${Math.max(0, s.minutes - s.minute)} dk kaldı` : "") : "";
    alt.hidden = !alt.textContent;
    kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
    yerlesim();
    sira.replaceChildren(...d.queue.slice(0, 2).map((x) => { const b = dugme("cip tek", `› ${x.name}`, `${x.name}, başla`); b.title = x.name; b.dataset.delik = 1; b.addEventListener("click", () => k.vur(() => bas(b, "start", { episode: x.id }), { h: 288, oldu: () => { hiz = 16; } })); return b; }));
  });
  return { kok: eser.dis, yan, ver };
}
