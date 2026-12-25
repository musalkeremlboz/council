// ASCII widgets for a Notion page (an embed). ?w=saat | gezegen | ay | yil | geri-sayim&tarih=YYYY-AA-GG&ad=... | telefon&tarih=...&ad=...
// Everything is worked out in the visitor's browser: nothing is sent, nothing is stored.
const GUN = 86400000;
const iki = (x) => String(x).padStart(2, "0");
const gunBasi = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

const RAKAM = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717" };

export function rakamlar(yazi) {
  const satir = (r) => [...yazi].map((c) => (c === ":" ? (r === 1 || r === 3 ? "##" : "  ")
    : [4, 2, 1].map((b) => (RAKAM[c][r] & b ? "##" : "  ")).join(""))).join(" ");
  return [0, 1, 2, 3, 4].map(satir).join("\n");
}

export function cubuk(pay, n) {
  const k = Math.floor(pay * n + 0.001);
  return "[" + "#".repeat(k) + ".".repeat(n - k) + "]";
}

/** Whole days from now to a YYYY-MM-DD day, or null when it is not a real day. */
export function kalanGun(simdi, tarih) {
  const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(tarih || "");
  if (!m) return null;
  const hedef = new Date(+m[1], m[2] - 1, +m[3]);
  if (hedef.getMonth() !== m[2] - 1 || hedef.getDate() !== +m[3]) return null;
  return Math.round((hedef - gunBasi(simdi)) / GUN);
}

export function yil(simdi) {
  const bas = new Date(simdi.getFullYear(), 0, 1), son = new Date(simdi.getFullYear() + 1, 0, 1);
  return (simdi - bas) / (son - bas);
}

const EVRELER = ["Yeni ay", "Hilal", "İlk dördün", "Şişkin ay", "Dolunay", "Şişkin ay", "Son dördün", "Hilal"];

export function ay(simdi) {
  const p = (((simdi.getTime() - Date.UTC(2000, 0, 6, 18, 14)) / GUN / 29.530588853) % 1 + 1) % 1, k = Math.cos(p * 2 * Math.PI);
  const satirlar = [];
  for (let j = 0; j < 9; j++) {
    let satir = "";
    for (let i = 0; i < 19; i++) {
      const x = (i - 9) / 9, y = (j - 4) / 4.4, e = 1 - y * y;
      if (x * x > e) { satir += " "; continue; }
      const sinir = k * Math.sqrt(e), aydinlik = p < 0.5 ? x > sinir : x < -sinir;
      satir += aydinlik ? "@#%#@%##@%"[(i * 7 + j * 3) % 10] : ".";
    }
    satirlar.push(satir);
  }
  return { cizim: satirlar.join("\n"), ad: EVRELER[Math.round(p * 8) % 8] };
}

/** A ringed planet among stars, filling en x boy characters. On a light page ink is shade, so the lit side is the sparse one. */
export function gezegen(t, en, boy, acik = false) {
  const S = " .:-=+*#%@", egim = -0.32, r0 = Math.max(3, Math.min(boy / 2.65, en / 11)), satirlar = [];
  for (let j = 0; j < boy; j++) {
    let satir = "";
    for (let i = 0; i < en; i++) {
      const x = (i - en / 2) / (r0 * 2.1), y = (j - (boy - 1) / 2) / r0, d = x * x + y * y;
      const u = x * Math.cos(egim) - y * Math.sin(egim), v = (x * Math.sin(egim) + y * Math.cos(egim)) / 0.27, r = Math.hypot(u, v);
      const h = Math.abs(Math.sin(i * 127.1 + j * 311.7) * 43758.5453) % 1;
      let c = " ";
      if (h > 0.972) c = Math.sin(t * 0.12 + h * 900) > 0.2 ? "*" : "."; else if (h > 0.94) c = ".";
      if (r > 1.25 && r < 2.45) c = " ";
      if (d < 1) {
        const z = Math.sqrt(1 - d), boylam = Math.atan2(x, z) + t * 0.05, isik = Math.max(0, x * -0.55 + y * -0.5 + z * 0.67);
        c = S[Math.max(1, Math.min(9, Math.round(((acik ? 1 - isik : isik) * 0.85 + 0.1 + Math.sin(boylam * 3 + Math.sin(y * 5) * 1.2) * 0.16) * 9)))];
      }
      const halka = (r > 1.4 && r < 1.8) || (r > 1.95 && r < 2.3);
      if (halka && (d >= 1 || v > 0)) c = r < 1.8 ? (Math.sin(Math.atan2(v, u) * 7 - t * 0.09) > 0 ? "=" : "+") : "-";
      satir += c;
    }
    satirlar.push(satir);
  }
  return satirlar.join("\n");
}

const buyuk = (yazi) => ["pre", yazi, "buyuk"], cizgi = (yazi) => ["pre", yazi], soz = (yazi) => ["p", yazi];

/** "Name ....... value", always n characters. */
export function satir(ad, deger, n = 30) {
  const a = [...ad].slice(0, n - deger.length - 5).join("");
  return `${a} ${".".repeat(n - [...a].length - deger.length - 2)} ${deger}`;
}

/** The parts of a widget at a moment: [tag, text, class]. */
export function parcalar(w, simdi, secim = {}) {
  if (w === "ay") { const a = ay(simdi); return [buyuk(a.cizim), soz(a.ad)]; }
  if (w === "yil") return [cizgi(cubuk(yil(simdi), 26)), soz(`${simdi.getFullYear()} yılının %${Math.floor(yil(simdi) * 100)}'i bitti`)];
  if (w === "geri-sayim") {
    const n = kalanGun(simdi, secim.tarih), ad = (secim.ad || "").slice(0, 40);
    if (n === null) return [soz("Tarih yok: &tarih=2030-01-31")];
    return [soz(ad), n > 0 ? buyuk(rakamlar(iki(n))) : null, soz(n > 0 ? "gün kaldı" : n === 0 ? "Bugün" : "Geçti")].filter((p) => p && p[1]);
  }
  const saat = [buyuk(rakamlar(`${iki(simdi.getHours())}:${iki(simdi.getMinutes())}`)),
    cizgi(`${cubuk(simdi.getSeconds() / 59, 14)} ${iki(simdi.getSeconds())}`),
    soz(simdi.toLocaleDateString("tr-TR", { day: "numeric", month: "long", weekday: "long" }))];
  if (w !== "telefon") return saat;
  const n = kalanGun(simdi, secim.tarih), satirlar = [satir("Yılın geçen kısmı", `%${Math.floor(yil(simdi) * 100)}`)];
  if (n !== null && n >= 0) satirlar.unshift(satir(secim.ad || "Kalan", n ? `${n} gün` : "bugün"));
  saat[2][1] += ` · ${ay(simdi).ad}`;
  return [...saat, ["pre", satirlar.join("\n"), "satirlar"]];   // clock, date, moon, countdown and year in one box
}

function baslat(kutu) {
  const secim = Object.fromEntries(new URLSearchParams(location.search)), durgun = matchMedia("(prefers-reduced-motion: reduce)");
  const koyu = matchMedia("(prefers-color-scheme: dark)");
  const w = ["saat", "gezegen", "ay", "yil", "geri-sayim", "telefon"].includes(secim.w) ? secim.w : "saat";
  let t = 0, onceki = "";
  kutu.dataset.ad = w;

  function yaz(liste) {
    const yeni = JSON.stringify(liste);
    if (yeni === onceki) return;
    onceki = yeni;
    kutu.replaceChildren(...liste.map(([etiket, yazi, sinif]) => {
      const e = document.createElement(etiket);
      e.textContent = yazi;
      if (sinif) e.className = sinif;
      return e;
    }));
  }
  function ciz() {
    if (w === "gezegen") {
      kutu.ariaLabel = "Yıldızların arasında dönen halkalı gezegen";
      return yaz([["pre", gezegen(t, Math.ceil(innerWidth / 7.8), Math.ceil(innerHeight / 13.65), !koyu.matches)]]);
    }
    const liste = parcalar(w, new Date(), secim);
    yaz(liste);
    kutu.ariaLabel = liste.filter(([etiket, , sinif]) => etiket === "p" || sinif === "satirlar").map((p) => p[1]).join(" ") + (w === "geri-sayim" ? `: ${kalanGun(new Date(), secim.tarih)}` : "");
  }
  function sigdir() {   // the text grows and shrinks with the box Notion gives it
    ciz();
    if (w === "gezegen") return;
    kutu.style.fontSize = "10px";
    const ic = [...kutu.children], en = Math.max(...ic.map((e) => e.scrollWidth)), boy = ic.reduce((a, e) => a + e.offsetHeight, 8 * (ic.length - 1));
    kutu.style.fontSize = `${Math.max(6, Math.min(22, 10 * Math.min((innerWidth - 12) / en, (innerHeight - 12) / boy)))}px`;
  }
  addEventListener("resize", sigdir);
  koyu.addEventListener("change", sigdir);
  document.fonts.ready.then(sigdir);
  sigdir();
  setInterval(() => { if (!document.hidden && !(w === "gezegen" && durgun.matches)) { t++; ciz(); } }, w === "gezegen" ? 160 : 1000);
}

if (typeof document !== "undefined") baslat(document.getElementById("widget"));
