// Habits as planets, drawn in characters on a canvas (?w=aliskanlik; &gorunum=gecmis for the past half year).
// Every ticked day builds the habit's planet: dust, rock, seas and land, clouds, lights, whole at `goal` days.
// Days in a row are stones on its orbit, seven to a ring; a full week closes the ring. A missed day scatters the rings,
// the planet keeps what it has. Nothing here knows the date: it all comes from the server's answer.
const TAU = Math.PI * 2;
const RAMPA = " .:-=+*#%@";
const TONLAR = [268, 200, 150, 28, 330, 48, 178, 2, 236, 95, 300, 16];   // one colour per habit, in the note's order
const GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];
const RAKAM = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717" };

const sinirla = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const yumusak = (x) => { x = sinirla(x); return x * x * (3 - 2 * x); };

/** How far a planet has come: its radius as a share of a whole one, and how much sea, cloud and light it has. */
export function buyume(toplam, hedef = 60) {
  const s = sinirla(toplam / hedef);
  return { pay: s, yaricap: toplam > 0 ? 0.5 + 0.5 * Math.pow(s, 0.6) : 0,
    deniz: yumusak((s - 0.1) / 0.2), bulut: yumusak((s - 0.35) / 0.25), isik: yumusak((s - 0.65) / 0.3) };
}

/** A streak as rings: whole weeks, and the stones on the ring that is being filled. */
export const halkalar = (seri) => ({ dolu: Math.floor(seri / 7), tas: seri % 7 });

/** A number in blocks, five lines high. */
export function bloklar(n) {
  return [0, 1, 2, 3, 4].map((r) => [...String(n)].map((c) => [4, 2, 1].map((b) => (RAKAM[c][r] & b ? "##" : "  ")).join("")).join(" ")).join("\n");
}

/** The weeks up to today, oldest first: each a Monday-first list of true, false or null (still to come). */
export function haftalar(bugun, gunler, kac = 26) {
  const [y, a, g] = bugun.split("-").map(Number), son = Date.UTC(y, a - 1, g), var_ = new Set(gunler);
  const pazartesi = son - ((new Date(son).getUTCDay() + 6) % 7) * 86400000;
  return Array.from({ length: kac }, (_, i) => Array.from({ length: 7 }, (_, j) => {
    const gun = pazartesi + ((i - kac + 1) * 7 + j) * 86400000;
    return gun > son ? null : var_.has(new Date(gun).toISOString().slice(0, 10));
  }));
}

// ---------------------------------------------------------------- noise on a sphere

function karma(x, y, z) {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 1274126177);
  n = Math.imul(n ^ (n >>> 13), 1103515245);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

function gurultu(x, y, z) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), u = yumusak(x - i), v = yumusak(y - j), w = yumusak(z - k);
  const ara = (a, b, t) => a + (b - a) * t;
  const kat = (c) => ara(ara(karma(i, j, c), karma(i + 1, j, c), u), ara(karma(i, j + 1, c), karma(i + 1, j + 1, c), u), v);
  return ara(kat(k), kat(k + 1), w);
}

const dokular = (x, y, z) => gurultu(x, y, z) * 0.56 + gurultu(x * 2.1 + 7, y * 2.1, z * 2.1) * 0.29 + gurultu(x * 4.3, y * 4.3 + 3, z * 4.3) * 0.15;

function tohum(yazi) {
  let n = 7;
  for (const c of yazi) n = (Math.imul(n, 31) + c.codePointAt(0)) | 0;
  return (n >>> 0) % 9973 / 13;
}

// ---------------------------------------------------------------- the scene

const el = (etiket, sinif, ...ic) => {
  const e = document.createElement(etiket);
  if (sinif) e.className = sinif;
  e.append(...ic.filter((x) => x !== null && x !== undefined));
  return e;
};
const dugme = (sinif, yazi, ad) => {
  const b = el("button", sinif, yazi);
  b.type = "button";
  if (ad) b.setAttribute("aria-label", ad);
  return b;
};

export function sahne({ bas, soyle }) {
  const kok = el("div", "yol"), tuval = el("canvas"), ray = el("div", "ray");
  tuval.setAttribute("aria-hidden", "true");
  kok.append(tuval, ray);
  const cx = tuval.getContext("2d"), koyu = matchMedia("(prefers-color-scheme: dark)"), durgun = matchMedia("(prefers-reduced-motion: reduce)");
  const gezegenler = new Map(), parcalar = [], imlec = { x: 0, y: 0, var: false };
  let durum = null, en = 0, boy = 0, saat = 0, son = 0, istek = 0, gorunur = true, titre = 0, kuyruklu = 0;
  const renkler = new Map();

  /** Ink of a colour: v 0..1 from faint to strong, on either page. */
  function renk(h, v, doy = 62, saydam = 1) {
    const q = Math.round(sinirla(v) * 15), a = Math.round(sinirla(saydam) * 10), no = ((h + 360) % 360 | 0) * 100000 + doy * 1000 + q * 20 + a + (koyu.matches ? 0 : 5e8);
    let c = renkler.get(no);
    if (!c) {
      c = koyu.matches ? `hsla(${h},${doy}%,${24 + q * 4.1}%,${a / 10})` : `hsla(${h},${doy}%,${76 - q * 3.5}%,${a / 10})`;
      renkler.set(no, c);
    }
    return c;
  }

  // ---------- the new habit's column, always the last ----------
  const yeniAd = el("input"), yeniTus = dugme("", "ekle");
  yeniAd.placeholder = "yeni alışkanlık";
  yeniAd.maxLength = 40;
  yeniAd.setAttribute("aria-label", "Yeni alışkanlığın adı");
  const ekle = async () => {
    const ad = yeniAd.value.trim();
    if (!ad) { yeniAd.focus(); return soyle("Önce adını yaz.", true); }
    if (await bas(yeniTus, "add", { name: ad })) {
      yeniAd.value = "";
      ray.scrollTo({ left: ray.scrollWidth, behavior: "smooth" });
    }
  };
  yeniTus.addEventListener("click", ekle);
  yeniAd.addEventListener("keydown", (e) => { if (e.key === "Enter" && !yeniTus.disabled) ekle(); });
  const yeniKol = el("section", "alis yeni", el("div", "alan"), el("div", "yenikutu", yeniAd, yeniTus));

  // ---------- one habit ----------
  function kur(h) {
    const g = { id: h.id, ad: "", h: 268, tohum: 0, toplam: 0, hedef: h.total, seri: h.streak, tamam: h.done, don: Math.random() * TAU, hiz: 0.35,
      olcek: 1, olay: null, flas: 0, dalga: null, tas: null, yanma: 0, ex: 0, ey: 0, x: 0, y: 0, R: 0, gizliTas: false };
    g.alan = dugme("alan gezegen", "", "");
    g.adYazi = el("div", "alisad");
    g.sayi = el("pre", "seri");
    g.sayi.setAttribute("aria-hidden", "true");
    g.alt = el("div", "soz");
    g.gunler = GUNLER.map((gun, i) => {
      const b = dugme("gun", gun[0], "");
      b.addEventListener("click", () => gunBas(g, i, b));
      return b;
    });
    g.yap = dugme("yap", "Bugün yaptım");
    g.alan.addEventListener("click", () => bugun(g, g.alan));
    g.yap.addEventListener("click", () => bugun(g, g.yap));
    g.kol = el("section", "alis", g.adYazi, g.alan, el("div", "ozet", g.sayi, g.alt), el("div", "gunler", ...g.gunler), g.yap);
    return g;
  }

  async function bugun(g, b) {
    if (g.tamam || g.olay) return;
    g.olay = { tur: "sarj", t: 0, sonuc: null };
    calis();
    const oldu = await bas(b, "tick", { habit: g.id, done: true });
    if (g.olay?.tur === "sarj") g.olay.sonuc = oldu ? "oldu" : "olmadi";
    if (durgun.matches) { g.olay = null; yaz(g); }
  }

  async function gunBas(g, i, b) {
    const once = durum.weekday - i, simdi = g.son.week[i];
    if (once < 0) return;
    if (once === 0 && !simdi) return bugun(g, b);
    await bas(b, "tick", { habit: g.id, done: !simdi, ago: once });
  }

  /** Words and numbers of a habit, as the server last said; while its planet is charging they wait for the blast. */
  function yaz(g, karisik = false) {
    const h = g.son;
    g.adYazi.textContent = h.name;
    g.sayi.textContent = bloklar(karisik ? Math.floor(Math.random() * 10 ** String(h.streak).length) : h.streak);
    g.alt.textContent = `gün seri · ${h.total}/${durum.goal}`;
    g.yap.textContent = h.done ? "Tamam" : "Bugün yaptım";
    g.yap.classList.toggle("tamam", h.done);
    g.alan.setAttribute("aria-label", h.done ? `${h.name}: bugün tamam, ${h.streak} gün seri` : `${h.name}: bugün yaptım`);
    g.gunler.forEach((b, i) => {
      const gelecek = i > durum.weekday;
      b.classList.toggle("dolu", h.week[i]);
      b.classList.toggle("bugun", i === durum.weekday);
      b.setAttribute("aria-label", `${h.name}, ${GUNLER[i]}: ${gelecek ? "daha gelmedi" : h.week[i] ? "yapıldı" : "yapılmadı"}`);
      b.setAttribute("aria-pressed", String(h.week[i]));
    });
  }

  function acKapa() {
    for (const g of gezegenler.values()) {
      g.alan.disabled = g.yap.disabled = g.tamam;
      g.gunler.forEach((b, i) => { b.disabled = i > durum.weekday; });
      for (const b of [g.alan, g.yap, ...g.gunler]) b.classList.remove("basili");
    }
    yeniTus.classList.remove("basili");
    yeniTus.disabled = yeniAd.disabled = durum.full;
  }

  function ver(yeni) {
    const ilk = !durum;
    durum = yeni;
    const sira = new Set();
    yeni.habits.forEach((h, i) => {
      let g = gezegenler.get(h.id);
      const dogdu = !g;
      if (dogdu) { g = kur(h); gezegenler.set(h.id, g); if (!ilk) g.dalga = { t: 0, guc: 0.6 }; }
      sira.add(h.id);
      const once = g.son;
      g.son = h;
      g.ad = h.name;
      g.h = TONLAR[i % TONLAR.length];
      g.tohum = tohum(h.id);
      g.kol.style.setProperty("--ton", g.h);
      if (dogdu) { g.toplam = ilk && !durgun.matches ? 0 : h.total; g.hedef = h.total; g.seri = h.streak; g.tamam = h.done; yaz(g); return; }
      if (g.olay?.tur === "sarj") return;   // the blast brings it
      if (h.total > once.total && !durgun.matches) { g.olay = { tur: "sarj", t: 0.35, sonuc: "oldu" }; return; }   // ticked elsewhere, or a past day
      if (h.total < once.total) { g.dalga = { t: 0, guc: 0.35 }; dagit(g, 14, 0.5); }
      g.hedef = h.total; g.seri = h.streak; g.tamam = h.done;
      yaz(g);
    });
    for (const [no, g] of gezegenler) if (!sira.has(no)) { g.kol.remove(); gezegenler.delete(no); }
    const kollar = [...yeni.habits.map((h) => gezegenler.get(h.id).kol), ...(yeni.full ? [] : [yeniKol])];
    if (kollar.length !== ray.children.length || kollar.some((k, i) => ray.children[i] !== k)) ray.replaceChildren(...kollar);
    acKapa();
    olc();
    calis();
  }

  // ---------- particles: they fly in depth, and grow as they come near ----------
  const parca = (p) => { if (parcalar.length < 420) parcalar.push({ x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, t: 0, omur: 1, boy: 10, don: 0, dv: 0, sur: 1, ...p }); };

  function dagit(g, kac, guc) {
    const r = g.R * Math.max(0.3, buyume(g.toplam, durum.goal).yaricap);
    for (let i = 0; i < kac; i++) {
      const a = Math.random() * TAU, u = Math.random() * 2 - 1, k = Math.sqrt(1 - u * u), hiz = (120 + Math.random() * 330) * guc;
      const yon = [Math.cos(a) * k, u, Math.sin(a) * k];
      parca({ x: g.x + yon[0] * r, y: g.y + yon[1] * r, z: yon[2] * r, vx: yon[0] * hiz, vy: yon[1] * hiz, vz: yon[2] * hiz * 1.1,
        omur: 0.7 + Math.random() * 0.9, boy: 9 + Math.random() * 9, don: a, dv: (Math.random() - 0.5) * 14, sur: 0.1,
        g: "#@%*+=/\\|"[Math.floor(Math.random() * 9)], h: g.h + (Math.random() < 0.3 ? -55 : 0), v: 0.7 + Math.random() * 0.3 });
    }
  }

  function cekim(g, dt) {
    for (let n = dt * 110; n > Math.random(); n--) {
      const a = Math.random() * TAU, r = g.R * (1.9 + Math.random() * 1.5), omur = 0.34 + Math.random() * 0.2;
      parca({ x: g.x + Math.cos(a) * r, y: g.y + Math.sin(a) * r * 0.8, vx: -Math.cos(a) * r / omur, vy: -Math.sin(a) * r * 0.8 / omur,
        omur, boy: 9, g: "*+:.=-"[Math.floor(Math.random() * 6)], h: g.h, v: 0.9, ice: true });
    }
  }

  function patla(g) {
    const h = g.son, seriArtti = h.streak > g.seri;
    g.hedef = h.total;
    g.tamam = h.done;
    g.flas = 1;
    g.dalga = { t: 0, guc: 1 };
    titre = 10;
    dagit(g, 90, 1);
    g.olay = { tur: "acil", t: 0 };
    if (seriArtti || h.done) g.tas = { t: -0.3, yeni: h.streak };
    else { g.seri = h.streak; }
    yaz(g);
    g.karisik = 0.55;
    if (durum.habits.length > 1 && durum.habits.every((x) => x.done)) kuyruklu = 1.6;
  }

  // ---------- time ----------
  function ilerlet(dt) {
    saat += dt;
    titre *= Math.exp(-7 * dt);
    for (const g of gezegenler.values()) {
      const hedefEx = imlec.var ? sinirla((imlec.x - g.x) / (g.R * 5 || 1), -1, 1) * 0.35 : 0, hedefEy = imlec.var ? sinirla((imlec.y - g.y) / (g.R * 4 || 1), -1, 1) * 0.3 : 0;
      g.ex += (hedefEx - g.ex) * Math.min(1, dt * 6);
      g.ey += (hedefEy - g.ey) * Math.min(1, dt * 6);
      g.toplam += (g.hedef - g.toplam) * Math.min(1, dt * 4.5);
      if (Math.abs(g.hedef - g.toplam) < 0.01) g.toplam = g.hedef;
      let hiz = 0.35;
      g.olcek += (1 - g.olcek) * Math.min(1, dt * 8);
      if (g.olay) {
        const o = g.olay;
        o.t += dt;
        if (o.tur === "sarj") {
          const k = yumusak(o.t / 0.6);
          g.olcek = 1 - 0.2 * k + Math.sin(saat * 70) * 0.018 * k;
          hiz = 0.35 + 13 * k;
          titre = Math.max(titre, 2.2 * k);
          g.flas = 0.35 * k;
          if (o.t < 1.5 || o.sonuc === null) cekim(g, dt);
          if (o.t > 0.6 && o.sonuc === "oldu") patla(g);
          else if (o.sonuc === "olmadi") { g.olay = null; yaz(g); }
        } else {
          g.olcek = 1 + 0.42 * Math.exp(-4.2 * o.t) * Math.cos(13 * o.t);
          hiz = 0.35 + 9 * Math.exp(-2.2 * o.t);
          if (o.t > 1.8 && !g.tas) g.olay = null;
        }
      }
      g.hiz += (hiz - g.hiz) * Math.min(1, dt * 12);
      g.don += g.hiz * dt;
      g.flas *= g.olay?.tur === "sarj" ? 1 : Math.exp(-6 * dt);
      g.yanma *= Math.exp(-1.6 * dt);
      if (g.karisik > 0) { g.karisik -= dt; yaz(g, g.karisik > 0); }
      if (g.dalga && (g.dalga.t += dt) > 1.1) g.dalga = null;
      if (g.tas && (g.tas.t += dt) >= 0.6) {   // the new stone is in its place
        const yer = tasYeri(g, g.tas.yeni);
        g.seri = g.tas.yeni;
        g.tas = null;
        for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; parca({ x: yer.x, y: yer.y, vx: Math.cos(a) * 70, vy: Math.sin(a) * 45, omur: 0.4, boy: 8, g: "·", h: g.h, v: 1, sur: 0.05 }); }
        if (g.seri % 7 === 0) { g.yanma = 1; g.flas = 0.5; g.dalga = { t: 0, guc: 0.8 }; titre = 6; dagit(g, 46, 0.8); }
      }
    }
    if (kuyruklu > 0) {
      kuyruklu -= dt;
      if (Math.random() < dt * 9) parca({ x: Math.random() * en * 0.9, y: -10, vx: 210 + Math.random() * 130, vy: 130 + Math.random() * 90, omur: 1.7, boy: 13, g: "@", h: TONLAR[Math.floor(Math.random() * 5)], v: 1, kuyruk: true });
    }
    for (let i = parcalar.length - 1; i >= 0; i--) {
      const p = parcalar[i], d = Math.pow(p.sur, dt);
      p.t += dt;
      if (p.t >= p.omur) { parcalar.splice(i, 1); continue; }
      p.vx *= d; p.vy *= d; p.vz *= d;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      p.don += p.dv * dt;
    }
  }

  // ---------- drawing ----------
  let hw = 6, hh = 9;   // a character's cell
  const koy = (c, x, y, r) => { cx.fillStyle = r; cx.fillText(c, (Math.floor(x / hw) + 0.5) * hw, (Math.floor(y / hh) + 0.5) * hh); };

  const halkaR = (g, n) => Math.max(g.R * buyume(g.toplam, durum.goal).yaricap * 1.34, g.R * 0.72) + n * g.R * 0.17;

  /** A point of ring n at angle a; z > 0 is on this side of the planet. */
  function halkaNokta(g, n, a, ek = 1) {
    const r = halkaR(g, n) * ek, basik = 0.3 + g.ey * 0.6, e = -0.3 + g.ex * 0.5, u = Math.cos(a) * r, w = Math.sin(a) * r * basik;
    return { x: g.x + u * Math.cos(e) - w * Math.sin(e), y: g.y + u * Math.sin(e) + w * Math.cos(e), z: Math.sin(a) };
  }

  const EN_COK = 3;   // closed rings that are drawn; more weeks make them brighter. The week being filled has its own.
  function tasAci(g, sira) { return sira / 7 * TAU - Math.PI / 2 + saat * 0.22; }
  function tasYeri(g, seri) {
    const n = Math.min(EN_COK, Math.floor((seri - 1) / 7));
    return { ...halkaNokta(g, n, tasAci(g, (seri - 1) % 7)), n };
  }

  function halkaCiz(g, on) {
    const { dolu, tas } = halkalar(g.seri), cizilen = Math.min(dolu, EN_COK), r0 = g.R * buyume(g.toplam, durum.goal).yaricap * g.olcek;
    const gorunen = (p) => (on ? p.z >= 0 : p.z < 0) && (on || Math.hypot(p.x - g.x, p.y - g.y) > r0 - 2);
    for (let n = 0; n < cizilen; n++) {
      const kac = Math.round(TAU * halkaR(g, n) / hw * 0.7);
      for (let i = 0; i < kac; i++) {
        const a = i / kac * TAU, p = halkaNokta(g, n, a);
        if (!gorunen(p)) continue;
        const dalga = Math.pow(0.5 + 0.5 * Math.sin(a * 2 - saat * 1.6 + n), 6), v = 0.24 + (p.z + 1) * 0.13 + dalga * 0.5 + g.yanma + Math.min(0.2, Math.max(0, dolu - EN_COK) * 0.05);
        koy(v > 0.95 ? "#" : dalga > 0.4 ? "=" : p.z > 0 ? "-" : "·", p.x, p.y, renk(g.h, v));
      }
    }
    for (let i = 0; i < 7; i++) {   // the week being filled
      const p = halkaNokta(g, cizilen, tasAci(g, i));
      if (!gorunen(p)) continue;
      if (i < tas) { cx.font = tasYazi; koy("@", p.x, p.y, renk(g.h, 0.8 + p.z * 0.2)); cx.font = yazi; }
      else koy("·", p.x, p.y, renk(g.h, 0.45));
    }
    const ara = Math.round(TAU * halkaR(g, cizilen) / hw * 0.3);
    for (let i = 0; i < ara; i++) {
      const p = halkaNokta(g, cizilen, i / ara * TAU + saat * 0.22);
      if (gorunen(p)) koy(".", p.x, p.y, renk(g.h, 0.12));
    }
  }

  function govde(g) {
    const b = buyume(g.toplam, durum.goal), r = g.R * b.yaricap * g.olcek, acik = !koyu.matches;
    if (!b.yaricap) {   // dust, before the first day
      for (let i = 0; i < 34; i++) {
        const a = karma(i, 1, 5) * TAU + saat * (0.25 + karma(i, 2, 5) * 0.5), q = g.R * (0.14 + karma(i, 3, 5) * 0.42) * g.olcek;
        koy("..:·*"[i % 5], g.x + Math.cos(a) * q, g.y + Math.sin(a) * q * 0.7, renk(g.h, 0.25 + karma(i, 4, 5) * 0.5 + g.flas));
      }
      return;
    }
    const cs = Math.cos(g.don), sn = Math.sin(g.don), eg = 0.35 + g.ey, ce = Math.cos(eg), se = Math.sin(eg);
    const lx = -0.52 + g.ex, ly = -0.5 + g.ey, lz = 0.69;
    for (let y = (Math.floor((g.y - r) / hh) + 0.5) * hh; y <= g.y + r; y += hh) {
      for (let x = (Math.floor((g.x - r) / hw) + 0.5) * hw; x <= g.x + r; x += hw) {
        const nx = (x - g.x) / r, ny = (y - g.y) / r, d = nx * nx + ny * ny;
        if (d > 1) continue;
        const nz = Math.sqrt(1 - d), ty = ny * ce - nz * se, tz = ny * se + nz * ce;   // tilted, then turned
        const px = nx * cs + tz * sn, pz = -nx * sn + tz * cs, s = g.tohum;
        const yuk = dokular(px * 1.6 + s, ty * 1.6 + 5, pz * 1.6), isik = Math.max(0, nx * lx + ny * ly + nz * lz);
        let v = (0.1 + 0.9 * isik) * (0.62 + (yuk - 0.3) * 1.15), h = g.h, doy = 60, c = "";
        if (b.deniz > 0 && yuk < 0.36 + 0.14 * b.deniz) { h = g.h - 62; doy = 48; v = (0.08 + 0.55 * isik) + Math.pow(isik, 9) * 0.45; c = v > 0.62 ? "" : v > 0.3 ? "~" : ""; }
        if (b.bulut > 0 && dokular(px * 2 + s + saat * 0.03, ty * 3.4, pz * 2 + 40) > 0.68 - 0.09 * b.bulut) { doy = 22; v = 0.2 + isik * 0.95; c = ""; }
        if (b.isik > 0 && isik < 0.1 && yuk > 0.5 && karma(Math.floor(px * 14), Math.floor(ty * 14), Math.floor(pz * 14)) > 0.93 - 0.28 * b.isik) { h = 44; doy = 90; v = 0.95; c = ":"; }
        v += g.flas * 0.9;
        const m = acik ? 1.05 - v * 0.8 : v;
        cx.fillStyle = renk(h, sinirla(m, 0.08), doy);
        cx.fillText(c || RAMPA[Math.max(1, Math.min(9, Math.round(m * 9)))], x, y);
      }
    }
    if (b.pay >= 1) for (let i = 0; i < 40; i++) {   // whole: a quiet halo
      const a = i / 40 * TAU, k = r * (1.1 + 0.04 * Math.sin(a * 5 + saat));
      koy("·", g.x + Math.cos(a) * k, g.y + Math.sin(a) * k, renk(g.h, 0.45 + 0.35 * Math.sin(a * 3 + saat * 0.8)));
    }
  }

  function yildizlar(g) {   // a few still ones around the planet, moving a little with the pointer
    for (let i = 0; i < 16; i++) {
      const a = karma(i, 11, 3 + (g.tohum | 0)) * TAU, q = g.R * (1.55 + karma(i, 12, 3) * 1.1);
      koy(i % 5 ? "." : "+", g.x + Math.cos(a) * q - g.ex * 16, g.y + Math.sin(a) * q * 0.72 - g.ey * 12, renk(g.h, 0.16 + karma(i, 13, 3) * 0.2, 25));
    }
  }

  function dalgaCiz(g) {
    const k = g.dalga.t / 1.1, r = 1 + k * 3.4 * g.dalga.guc, kac = Math.round(60 + 90 * k);
    for (let i = 0; i < kac; i++) {
      const p = halkaNokta(g, 0, i / kac * TAU, r);
      koy(k < 0.25 ? "#" : k < 0.5 ? "=" : k < 0.75 ? "-" : ".", p.x, p.y, renk(g.h, 1 - k, 70, 1 - k));
    }
  }

  function tasCiz(g) {
    const k = yumusak(g.tas.t / 0.6);
    if (g.tas.t < 0) return;
    const n = Math.min(EN_COK, Math.floor((g.tas.yeni - 1) / 7)), a = tasAci(g, (g.tas.yeni - 1) % 7);
    for (let i = 7; i >= 0; i--) {
      const q = Math.max(0, k - i * 0.035), p = halkaNokta(g, n, a - (1 - q) * 4.2, 0.2 + 0.8 * q);
      cx.font = i ? yazi : tasYazi;
      koy("@#*+=-:."[i], p.x, p.y, renk(g.h, 1 - i * 0.1));
    }
    cx.font = yazi;
  }

  function parcaCiz(p) {
    const F = 240, olcu = F / Math.max(30, F - p.z), k = p.t / p.omur, a = p.ice ? Math.min(1, k * 3) : 1 - k * k, b = Math.min(72, p.boy * olcu);
    if (p.kuyruk) {
      for (let i = 8; i >= 0; i--) { cx.font = yazi; koy("@#*+=-:.."[i], p.x - p.vx * i * 0.022, p.y - p.vy * i * 0.022, renk(p.h, 1 - i * 0.09, 62, a)); }
      return;
    }
    cx.save();
    cx.translate(p.x, p.y);
    cx.rotate(p.don);
    cx.font = `500 ${b.toFixed(1)}px "DM Mono", ui-monospace, Menlo, monospace`;
    cx.fillStyle = renk(p.h, p.v, 66, a);
    cx.fillText(p.g, 0, 0);
    cx.restore();
  }

  let yazi = "", tasYazi = "";
  function ciz() {
    const o = devicePixelRatio || 1;
    cx.setTransform(o, 0, 0, o, 0, 0);
    cx.clearRect(0, 0, en, boy);
    cx.textAlign = "center";
    cx.textBaseline = "middle";
    cx.font = yazi;
    if (titre > 0.3 && !durgun.matches) cx.translate((Math.random() - 0.5) * titre, (Math.random() - 0.5) * titre);
    for (const g of gezegenler.values()) {
      if (g.x < -g.R * 3 || g.x > en + g.R * 3) continue;
      yildizlar(g);
      halkaCiz(g, false);
      govde(g);
      halkaCiz(g, true);
      if (g.dalga) dalgaCiz(g);
      if (g.tas) tasCiz(g);
    }
    if (yeniKol.isConnected && yeniKol.R) {   // the place of the next one
      for (let i = 0; i < 36; i++) {
        const a = i / 36 * TAU + saat * 0.12;
        koy(i % 3 ? "." : ":", yeniKol.x + Math.cos(a) * yeniKol.R * 0.75, yeniKol.y + Math.sin(a) * yeniKol.R * 0.75, renk(268, 0.3, 25));
      }
      cx.font = tasYazi;
      koy("+", yeniKol.x, yeniKol.y, renk(268, 0.7, 40));
      cx.font = yazi;
    }
    for (const p of parcalar) parcaCiz(p);
  }

  function olc() {
    const kutu = kok.getBoundingClientRect(), o = devicePixelRatio || 1;
    if (!kutu.width) return;
    if (en !== kutu.width || boy !== kutu.height || tuval.width !== Math.round(kutu.width * o)) {
      en = kutu.width; boy = kutu.height;
      tuval.width = Math.round(en * o); tuval.height = Math.round(boy * o);
      tuval.style.width = `${en}px`; tuval.style.height = `${boy}px`;
    }
    const yer = (alan, nesne) => {
      const r = alan.getBoundingClientRect();
      nesne.x = r.x - kutu.x + r.width / 2; nesne.y = r.y - kutu.y + r.height / 2;
      nesne.R = Math.max(18, Math.min(r.width * 0.255, r.height * 0.43));
      return nesne.R;
    };
    let R = 60;
    for (const g of gezegenler.values()) R = yer(g.alan, g);
    if (yeniKol.isConnected) yer(yeniKol.firstChild, yeniKol);
    hh = sinirla(Math.round(R / 4.4) / 2, 5.5, 12); hw = hh * 0.64;
    yazi = `500 ${hh}px "DM Mono", ui-monospace, Menlo, monospace`;
    tasYazi = `500 ${Math.round(hh * 1.9)}px "DM Mono", ui-monospace, Menlo, monospace`;
  }

  const hareketli = () => parcalar.length || kuyruklu > 0 || [...gezegenler.values()].some((g) => g.olay || g.tas || g.dalga || g.karisik > 0 || g.toplam !== g.hedef);

  function kare(t) {
    istek = 0;
    if (!kok.isConnected || document.hidden || !gorunur) { son = 0; return; }
    const gecen = son ? (t - son) / 1000 : 0.04;   // the first picture is always drawn, also when nothing moves
    if (durgun.matches) { for (const g of gezegenler.values()) { g.toplam = g.hedef = g.son.total; g.seri = g.son.streak; g.tamam = g.son.done; g.olay = g.tas = null; } ciz(); return; }
    if (gecen >= (hareketli() ? 0.012 : 0.04)) { son = t; ilerlet(Math.min(0.05, gecen)); ciz(); }   // at rest 25 pictures a second are enough
    istek = requestAnimationFrame(kare);
  }
  function calis() { if (!istek) istek = requestAnimationFrame(kare); }

  new ResizeObserver(() => { olc(); calis(); }).observe(kok);
  new IntersectionObserver(([g]) => { gorunur = g.isIntersecting; calis(); }).observe(kok);
  document.addEventListener("visibilitychange", calis);
  koyu.addEventListener("change", calis);
  ray.addEventListener("scroll", () => { olc(); calis(); }, { passive: true });
  kok.addEventListener("pointermove", (e) => { const r = kok.getBoundingClientRect(); imlec.x = e.clientX - r.x; imlec.y = e.clientY - r.y; imlec.var = e.pointerType !== "touch"; });
  kok.addEventListener("pointerleave", () => { imlec.var = false; });
  document.fonts?.ready.then(() => { olc(); calis(); });
  return { kok, ver };
}

// ---------------------------------------------------------------- the past half year

export function gecmis(durum) {
  if (!durum.habits.length) return el("div", "soz", "Henüz alışkanlık yok.");
  return el("div", "gecmis", ...durum.habits.map((h, i) => {
    const kutu = el("section", "alis"), cizim = el("pre", "takvim"), hafta = haftalar(durum.today, h.days, 26);
    kutu.style.setProperty("--ton", TONLAR[i % TONLAR.length]);
    cizim.setAttribute("role", "img");
    cizim.setAttribute("aria-label", `${h.name}: son 26 haftada ${h.days.length} gün`);
    for (let g = 0; g < 7; g++) {
      for (const w of hafta) cizim.append(w[g] ? el("b", "", "# ") : w[g] === null ? "  " : "· ");
      cizim.append("\n");
    }
    kutu.append(el("div", "alisad", h.name), cizim, el("div", "soz", `toplam ${h.total} · seri ${h.streak} · en uzun ${h.best}`));
    return kutu;
  }));
}
