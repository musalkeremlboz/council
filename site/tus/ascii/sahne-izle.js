// Watching: a projector in a dark room. The screen says where the series was left; the next episode comes with its leader.
// With nothing to watch only the screen is there, dark.
import { TAU, ara, dugme, el, eserli, gunAy, kapat, karma, tuval, yakla, zemin } from "./sahne-kit.js";

export function sahne({ bas }) {
  const kok = el("div", "sahne"), alt = el("div", "soz tek kucukyazi"), eser = eserli(kok, 200, alt), secim = el("div", "dizi"), ileri = dugme("", "+1 bölüm"), geri = dugme("cip dar", "geri al");
  for (const b of [ileri, geri]) b.dataset.delik = 1;
  const sira = [secim, el("div", "dizi", ileri, geri)];
  kok.append(...sira);
  let d = null, sec = "", makara = 0, hiz = 1, serit = 0, yaz_ = "";
  const dizi = () => d?.shows.find((s) => s.id === sec);
  const etiket = (s) => (!s ? "" : s.counts.length || !/film/i.test(s.kind) ? `S${s.season || 1} B${s.episode || 0}` : "");
  ileri.addEventListener("click", () => { const s = dizi(); k.vur(() => bas(ileri, "next", { show: s.id }), { h: 200, bekle: 350, oldu: () => { serit = 1.05; k.sars(5); } }); });
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 200, oldu: () => { serit = 0.5; } }));
  const k = tuval(kok, {
    hucre: 6.8, fps: 24,
    hareketli: () => serit > 0,
    adim(dt) { serit = Math.max(0, serit - dt); hiz = yakla(hiz, serit || k.sarj ? 9 : d?.shows.length ? 1 : 0, 4, dt); makara += dt * hiz; },
    dur() { serit = 0; },
    ciz() {
      if (!d) return;
      const s = dizi(), Y = zemin(kok, ...sira) - 6, S = k.saat, px = 44, py = Y * 0.62, kat = (n, b) => Math.round(n / b) * b,
        x0 = kat(s ? k.en * 0.42 : Math.max(8, (k.en - Y * 2.1) / 2), k.hw), x1 = kat(s ? k.en - 8 : k.en - x0, k.hw), y0 = k.hh, y1 = kat(s ? Y * 0.82 : Y - 6, k.hh), titre = s ? 0.86 + 0.14 * karma(Math.floor(S * 18), 3) : 0.12;
      if (s) for (let i = Math.floor(px / k.hw) + 5; i * k.hw < x0; i++) {   // the beam and the dust in it
        const u = (i * k.hw - px) / (x0 - px), a = ara(py - 14, y0, u), b = ara(py - 10, y1, u);
        for (let j = Math.floor(a / k.hh); j * k.hh < b; j++) { const n = karma(i + Math.floor(S * 5), j, Math.floor(S * 3)); if (n > 0.74) k.nokta(i, j, n > 0.97 ? "*" : n > 0.9 ? "·" : ".", k.renk(200, (0.24 + n * 0.3) * titre, 35)); }
      }
      const sayan = serit > 0.3 ? Math.ceil((serit - 0.3) / 0.25) : 0, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      for (let j = Math.round(y0 / k.hh); (j + 0.5) * k.hh < y1; j++) for (let i = Math.round(x0 / k.hw); (i + 0.5) * k.hw < x1; i++) {
        const x = (i + 0.5) * k.hw, y = (j + 0.5) * k.hh, kenar = x - x0 < k.hw || x1 - x < k.hw || y - y0 < k.hh || y1 - y < k.hh, n = karma(i, j, Math.floor(S * 14)), ux = (x - cx) / (x1 - x0), uy = (y - cy) / (y1 - y0), parla = (1 - (ux * ux + uy * uy) * 1.5) * titre;
        if (kenar) { k.nokta(i, j, "#", k.renk(200, 0.55, 20)); continue; }
        if (sayan) { const u = Math.hypot(x - cx, y - cy), a = (Math.atan2(y - cy, x - cx) + TAU * 1.25) % TAU / TAU, q = 1 - ((serit - 0.3) / 0.25 % 1), halka = Math.abs(u - (y1 - y0) * 0.4) < 4 || Math.abs(u - (y1 - y0) * 0.33) < 3 || Math.abs(x - cx) < 2.5 || Math.abs(y - cy) < 4; k.nokta(i, j, halka ? "+" : a < q ? ":" : "=", k.renk(48, (halka ? 0.85 : a < q ? 0.34 : 0.58) * titre, 25)); continue; }
        const cizik = karma(i, 1, Math.floor(S * 6)) > 0.985;
        if (cizik || n > 0.8) k.nokta(i, j, cizik ? "|" : n > 0.95 ? "+" : "·", k.renk(200, (cizik ? 0.5 : 0.16 + n * 0.16) * parla, 25));
      }
      if (sayan) k.rakam(sayan, cx, cy - 2.5 * k.hh, k.renk(48, 1, 40), { orta: true, bos: true });
      else if (s) { const t = serit > 0 && serit < 0.3 ? yaz_ : etiket(s); if (t) k.rakam(t, cx, cy - 2.5 * k.hh, k.renk(200, 0.92 * titre + 0.08, 45), { orta: true, bos: true }); else k.satir("FİLM", cx, cy, k.renk(200, 1), true); }
      if (!s) return;
      for (const [mx, my, r] of [[px - 18, py - 40, 17], [px + 14, py - 44, 20]]) for (let y = -r; y <= r; y += k.hh * 0.98) for (let x = -r; x <= r; x += k.hw * 0.98) {   // reels
        const u = Math.hypot(x, y) / r; if (u > 1) continue;
        const a = Math.atan2(y, x) + makara * 1.6, delik = u > 0.34 && u < 0.78 && Math.cos(a * 3) > 0.35;
        if (!delik) k.koy(u > 0.84 ? "#" : u < 0.2 ? "@" : "=", mx + x, my + y, k.renk(212, u > 0.84 ? 0.85 : 0.5, 30));
      }
      for (let y = py - 22; y < py + 14; y += k.hh * 0.98) for (let x = px - 30; x < px + 26; x += k.hw * 0.98) k.koy(y < py - 14 || x < px - 26 ? "#" : (Math.round(x / k.hw) + Math.round(y / k.hh)) % 3 ? "=" : "-", x, y, k.renk(212, 0.62, 28));
      k.satir("=D", px + 28, py - 8, k.renk(48, 1, 60));
      k.cizgi(px - 4, py + 14, px - 26, Y, k.renk(212, 0.5, 20)); k.cizgi(px - 2, py + 14, px + 20, Y, k.renk(212, 0.5, 20)); k.cizgi(px - 3, py + 14, px - 3, Y, k.renk(212, 0.4, 20));
    },
  });
  const ver = k.durum((yeni) => {
    yaz_ = etiket(dizi());
    d = yeni;
    if (!dizi()) sec = d.shows[0]?.id || "";
    const s = dizi();
    geri.hidden = !d.undo;
    eser.yaz(s?.name || "", "İzlediğin bir şey yok", s?.cover);
    alt.textContent = s ? [s.kind, s.next ? `Yeni bölüm ${gunAy(s.next.date)}` : s.left ? `${s.left} bölüm kaldı` : "", s.minutes ? `${s.minutes} dk` : ""].filter(Boolean).join(" · ") : "";
    alt.hidden = !alt.textContent;
    ileri.hidden = !s; ileri.textContent = s && !etiket(s) ? "İzledim" : "+1 bölüm"; kapat(ileri, !s);
    secim.hidden = d.shows.length < 2;
    secim.replaceChildren(...d.shows.slice(0, 4).map((x) => { const b = dugme("cip tek", x.name); b.dataset.delik = 1; b.classList.toggle("secili", x.id === sec); b.setAttribute("aria-pressed", String(x.id === sec)); b.addEventListener("click", () => { sec = x.id; serit = 0.3; ver(d); }); return b; }));
  });
  return { kok: eser.dis, ver };
}
