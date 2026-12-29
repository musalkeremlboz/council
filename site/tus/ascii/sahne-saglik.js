// Health: a heart that beats, turned slowly so all of it is seen. What is measured is written under it; the numbers get no
// goal, praise or blame.
import { RAMPA, ara, dugme, el, gunAy, kutu, sayiOku, sinirla, tuval, yakla, yanDugme } from "./sahne-kit.js";

const yaz1 = (v) => v.toFixed(1).replace(".", ",");
const f = (x, y, z) => { const a = x * x + 2.25 * y * y + z * z - 1, z3 = z * z * z; return a * a * a - x * x * z3 - 0.1125 * y * y * z3; };

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), alt = el("div", "soz tek kucukyazi"), kilo = kutu("kilo (82,4)", "decimal"), yaz = dugme("dar", "yaz"), geri = dugme("cip dar", "geri al"), giris = el("div", "dizi", kilo, yaz, geri);
  kok.style.setProperty("--ton", 350);
  alt.style.textAlign = "center"; alt.dataset.delik = 0;
  for (const e of [kilo, yaz, geri]) e.dataset.delik = 1;
  // results of a laboratory: each beside the one before it
  const liste = el("div", "sirali"), neyi = kutu("tahlil"), kac = kutu("sonuç", "decimal"), birim = kutu("birim"), ekle = dugme("dar", "yaz", "tahlili yaz"), tahlil = el("div", "dizi sar ekleme", neyi, kac, birim, ekle);
  liste.hidden = tahlil.hidden = true; neyi.maxLength = 40; birim.maxLength = 12;
  kok.append(liste, alt, giris, tahlil);
  let tahlilde = false;
  const yan = el("div", "", yanDugme("Tahliller", (v) => { tahlilde = v; liste.hidden = tahlil.hidden = !v; alt.hidden = giris.hidden = v; kok.classList.toggle("sonda", v); k.yenile(); }));
  const yazdir = async () => {
    const v = sayiOku(kac.value), ad = neyi.value.trim();
    if (!ad) return soyle("Tahlilin adını yaz.", true);
    if (v === null) return soyle("Sonucu 12,5 gibi yaz.", true);
    if (await bas(ekle, "lab", { name: ad, value: v, ...(birim.value.trim() ? { unit: birim.value.trim() } : {}) })) neyi.value = kac.value = birim.value = "";
  };
  ekle.addEventListener("click", yazdir);
  for (const i of [neyi, kac, birim]) i.addEventListener("keydown", (e) => { if (e.key === "Enter" && !ekle.disabled) yazdir(); });
  let d = null, a = 0.4, nabiz = 0, sayi = 0, heyecan = 0;
  const kaydet = async () => {
    const n = Number(kilo.value.trim().replace(",", "."));
    if (!(n >= 20 && n <= 400)) return soyle("Kiloyu 82,4 gibi yaz.", true);
    if (await k.vur(() => bas(yaz, "weight", { value: Math.round(n * 10) / 10 }), { h: 350, oldu: () => { const m = yer(); heyecan = 1; nabiz = 0; k.dalga(m.x, m.y, { h: 350, guc: 1.1, basik: 1 }); k.patlat(m.x, m.y, { kac: 60, guc: 0.8, h: 350, r: 20 }); k.sars(8); } })) kilo.value = "";
  };
  yaz.addEventListener("click", kaydet);
  kilo.addEventListener("keydown", (e) => { if (e.key === "Enter") kaydet(); });
  geri.addEventListener("click", () => bas(geri, "undo"));
  const yer = () => { const alan = alt.offsetTop; return { x: k.en * 0.33, y: alan * 0.47, r: Math.min(k.en * 0.21, alan * 0.32) }; };
  const vurus = (t) => { t %= 1; return Math.exp(-Math.pow((t - 0.12) / 0.055, 2)) + 0.6 * Math.exp(-Math.pow((t - 0.34) / 0.07, 2)); };

  const k = tuval(kok, {
    hucre: 6.6, fps: 26,
    hareketli: () => heyecan > 0.1,
    dur() { sayi = d?.weight.at(-1)?.value || 0; },
    tikla(x) { if (x < k.en * 0.6) { nabiz = 0.02; heyecan = 0.7; const m = yer(); k.dalga(m.x, m.y, { h: 350, guc: 0.6, basik: 1 }); } },
    adim(dt) {
      heyecan = yakla(heyecan, 0, 0.7, dt);
      nabiz += dt * (1 + heyecan * 0.9 + (k.sarj ? 1.2 : 0)); a += dt * 0.5;
      const v = d?.weight.at(-1)?.value;
      if (v) sayi = yakla(sayi || v, v, 5, dt);
    },
    ciz() {
      if (!d || tahlilde) return;
      const { x: mx, y: my, r } = yer(), b = vurus(nabiz), s = r * (1 + b * 0.13), don = Math.sin(a) * 0.75 + (k.imlec.var ? (k.imlec.x - mx) / k.en : 0), c = Math.cos(don), q = Math.sin(don), R = 1.3;
      for (let y = -R * s; y <= R * s; y += k.hh * 0.99) for (let x = -R * s; x <= R * s; x += k.hw * 0.99) {
        const u = x / s, w = -y / s + 0.12;
        for (let t = 0.95, once = 1; t > -0.7; t -= 0.09) {   // from the front to the first point inside
          const px = u * c - t * q, py = u * q + t * c, v = f(px, py, w);
          if (v > 0) { once = v; continue; }
          const e = 0.03, g = [f(px + e, py, w) - v, f(px, py + e, w) - v, f(px, py, w + e) - v], L = Math.hypot(...g) || 1, nx = (g[0] * c + g[1] * q) / L, ny = (-g[0] * q + g[1] * c) / L, nz = g[2] / L;
          const l = sinirla(0.14 + (nx * -0.45 + nz * 0.55 + ny * 0.62) * 0.85), par = Math.pow(sinirla(nx * -0.4 + nz * 0.5 + ny * 0.75), 22);
          k.koy(par > 0.4 ? "@" : RAMPA[sinirla(Math.round(l * 9), 1, 9)], mx + x, my + y, k.renk(par > 0.4 ? 20 : ara(350, 338, l), 0.16 + l * 0.72 + b * 0.16 + par * 0.4, 82));
          break;
        }
      }
      const Y = my + r * 1.62;   // the line the beat draws
      for (let i = 0; i < k.W; i++) { const x = (i + 0.5) * k.hw, t = nabiz - (k.en - x) / k.en * 2.6, v = t < 0 ? 0 : vurus(t) * 1.1 - 0.35 * Math.exp(-Math.pow(((t % 1) - 0.2) / 0.03, 2)); k.koy(Math.abs(v) > 0.25 ? "|" : "-", x, Y - v * 11, k.renk(350, 0.2 + 0.7 * x / k.en, 70)); }
      const X = k.en * 0.62, son = d.weight.at(-1);
      if (son) {
        k.rakam(yaz1(sayi), X, 10, k.renk(350, 1, 40)); k.yaz(`kg · ${gunAy(son.date)}`, X + 1, 10 + 6.3 * k.hh, 11, k.renk(350, 0.8, 20));
        const w = d.weight.slice(-24), az = Math.min(...w.map((p) => p.value)), cok = Math.max(...w.map((p) => p.value)), en = k.en - X - 8, boy = 44, y0 = 10 + 8.2 * k.hh, nokta = w.map((p, i) => [X + (w.length > 1 ? i / (w.length - 1) : 1) * en, y0 + (cok > az ? 1 - (p.value - az) / (cok - az) : 0.5) * boy]);
        nokta.forEach((p, i) => { if (i) k.cizgi(...nokta[i - 1], ...p, k.renk(350, 0.35, 30), "·"); });
        nokta.forEach((p, i) => k.koy(i === nokta.length - 1 ? "@" : "o", ...p, k.renk(350, i === nokta.length - 1 ? 1 : 0.6, 60)));
      } else k.yaz("henüz ölçüm yok", X - 6, 26, 11, k.renk(350, 0.75, 20));
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    geri.hidden = !d.undo;
    const ondalik = (v) => String(v).replace(".", ",");
    liste.replaceChildren(...(d.others.length ? d.others.map((x) => el("div", "tahlil", el("span", "ink tek", x.name), el("b", "ink", `${ondalik(x.value)}${x.unit ? ` ${x.unit}` : ""}`), el("span", "soz kucukyazi", x.before ? `önce ${ondalik(x.before.value)}, ${gunAy(x.before.date)}` : gunAy(x.date)))) : [el("div", "soz", "Henüz tahlil yok.")]));
    alt.textContent = d.others.map((o) => `${o.name} ${String(o.value).replace(".", ",")}${o.unit ? ` ${o.unit}` : ""}`).join(" · ") || "";
  });
  return { kok, yan, ver };
}
