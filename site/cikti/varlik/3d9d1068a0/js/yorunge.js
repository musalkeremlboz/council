// COUNCIL ana sayfası, ASCII Yörünge: kaydırma altı sahneyi gezdirir, ziyaretçinin cümlesi uzayı yazar.
// Yalnız ana sayfada yüklenir (site.js, #uzay tuvali varsa içe aktarır) ve yüklenince kendisi başlar.
//
// Sayfadaki her metin HTML'de ya da #yorunge-metin içindedir. Betik yoksa bölümler alt alta okunur; sahneleri sabitleyen
// ve gizleyen her kural kökteki `yorunge-js` sınıfının altındadır. WebGL2 yoksa kök `yedek` sınıfını alır ve canlı
// sahnenin yerine durağan kareler (kareler-<dil>.js) gelir. Hareket azaltılmışsa sahneler arasında geçiş çizilmez.
import {
  AZ, BOY, GEN, IZ, YUK, baslat, ciz, dunyaHazir, ekranMetni, girdi, harfYenile, hepsiHazir, hx, hy, izYazi, izdus,
  kayip, olcuVer, pisirBiraz, tamponlar, uyarla, yenidenOlc,
} from "./yorunge-cizim.js";
import { D, abs, exp, hypot, kis, kur, kutuplu, max, min, mix, sin, yum, yumDog } from "./yorunge-hesap.js";

const $ = (kimlik) => document.getElementById(kimlik);
const kok = document.documentElement;
const M = JSON.parse($("yorunge-metin").textContent);
const SAHNELER = ["giris", "sabah", "aksam", "gokyuzu", "sonme", "kurulum"].map($);
const SON = SAHNELER.length - 1;
const yol = $("yol"), tuval = $("uzay"), ust = document.querySelector(".s-ust");

kok.classList.add("yorunge-js");
for (const kimlik of ["soyle", "gun", "oku", "sondur"]) $(kimlik).hidden = false;

/* ---------- durum ---------- */
let s = 0, sHedef = 0;                       // kaydırma yeri: 0 giriş … 5 kurulum
let zaman = 0, sonKare = 0, kirli = true;    // kirli: hareket azaltılmışken de yeniden çizilmeli
let dogumAni = -1, dogumIzi = 0;             // cümlenin söylendiği an; -1: henüz gece
let canli = false;                           // canlı sahne (true) ya da durağan kareler
let yolBoy = 1;
const zorla = { s: null, dogum: null, isik: null };   // denetim ve kare üretimi için sabitlenen değerler (yalnız ?denetim=1)

/* ---------- cümle ve notlar ---------- */
let secili = M.ornekler[0], notlar = [], seciliNot = null, duzen = false;
const ozel = (m) => ({ m, ...M.ozel });

// Söylenen cümleyi sayfanın her yerine yazar ve gökyüzünün notlarını yeniden kurar.
function cumleYaz(ornek) {
  secili = ornek;
  $("cumle").textContent = ornek.m;
  $("cumle").classList.toggle("uzun", ornek.m.length > 34);
  for (const k of ["q1", "a1", "q2", "a2"]) $(k).textContent = ornek[k];
  $("n1").textContent = ornek.m;
  const oteki = M.ornekler.filter((x) => x !== ornek).slice(0, 2).map((x) => ({ ad: x.ad, m: `${x.m}.` }));
  notlar = [{ ad: ornek.ad, m: ornek.m, sen: true }, ...M.notlar, ...oteki]
    .map((x, i) => ({ ...x, yer: i, var: true, g: 1, parlama: 0 }));   // g: görünürlük, var iken 1'e, silinince 0'a gider
  $("yillar").replaceChildren(...notlar.map((n) => {
    const dugme = document.createElement("button"), ad = document.createElement("span");
    dugme.type = "button";
    dugme.className = "yil";
    ad.textContent = n.ad;
    dugme.append(ad);
    dugme.addEventListener("click", () => notSec(n));
    n.dugme = dugme;
    return dugme;
  }));
  notSec(notlar[0]);
  harfYenile();
}

function notSec(n) {
  seciliNot = n;
  duzen = false;
  for (const x of notlar) x.dugme.setAttribute("aria-pressed", String(x === n));
  okuyucu();
}

function okuyucu() {
  const n = seciliNot, met = $("met"), g = M.gokyuzu;
  met.textContent = "";
  met.classList.toggle("sen", !!n?.sen);
  $("sec").hidden = !n;
  kirli = true;
  if (!n) {
    met.textContent = notlar.some((x) => x.var) ? g.baska : g.bos;
    return;
  }
  $("duzelt").textContent = duzen ? g.kaydet : g.duzelt;
  $("sil").textContent = duzen ? g.vazgec : g.sil;
  if (!duzen) {
    met.textContent = n.m;
    return;
  }
  const alan = document.createElement("input");
  alan.id = "duz";
  alan.value = n.m;
  alan.maxLength = 110;
  alan.setAttribute("aria-label", g.duzeltEtiket);
  alan.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); kaydet(); }
    if (e.key === "Escape") duzenKapat();
  });
  met.append(alan);
  alan.focus({ preventScroll: true });
}

function duzenKapat() {
  duzen = false;
  okuyucu();
  $("duzelt").focus({ preventScroll: true });
}

function kaydet() {
  const yeni = $("duz").value.trim();
  if (yeni) {
    seciliNot.m = yeni;
    seciliNot.parlama = 1;
    if (seciliNot.sen) {
      secili = { ...secili, m: yeni };
      $("cumle").textContent = yeni;
      $("n1").textContent = yeni;
    }
    harfYenile();
  }
  duzenKapat();
}

$("duzelt").addEventListener("click", () => {
  if (duzen) return kaydet();
  duzen = true;
  okuyucu();
});
$("sil").addEventListener("click", () => {
  if (duzen) return duzenKapat();
  seciliNot.var = false;
  if (AZ || !canli) seciliNot.g = 0;
  seciliNot = null;
  harfYenile();
  okuyucu();
  notlar.find((x) => x.var)?.dugme.focus({ preventScroll: true });
});

/* ---------- gökyüzü: notların yeri, ışığı ve ardındaki yazı ---------- */
// uzaklık, açı, yükseklik; dik ekranda ayrı yerler
const YER = [[6.4, 34, -.6], [7.6, -44, .2], [7.2, 82, .3], [8.8, 140, .5], [8.8, 216, .9], [8.6, -98, .2], [9.4, -8, -1.2]];
const YER_DIK = [[6.2, 30, -1.3], [8, -84, 0], [4.9, 92, .5], [8.8, 160, 0], [9.6, 223, 0], [9.4, -32, -.4], [12, 4, -.5]];
let gokG = 0;   // gökyüzü sahnesinin görünürlüğü

// Notların ışıkları (çizime Float32Array olarak) ve düğmelerinin yeri. Ardına kendi yazısını sürükler.
function notIsiklari(k, t) {
  IZ.izler = [];
  if (gokG <= .002) {
    for (const n of notlar) n.dugme.style.visibility = "hidden";
    return null;
  }
  const veri = [], olcek = BOY / YUK, merkez = izdus(k, k.cis.p[0]);
  const yaricap = k.cis.r[0] / merkez[3] / k.tan[1] * YUK / 2;
  const arkada = (e) => e[3] > merkez[3] && hypot(e[0] - merkez[0], e[1] - merkez[1]) < yaricap;
  for (const n of notlar) {
    const b = n.dugme;
    n.g += (n.var - n.g) * (AZ ? 1 : .035);
    n.parlama *= .965;
    if (n.g < .02) {
      b.style.visibility = "hidden";
      continue;
    }
    const [r0, aci, y0] = (k.dik ? YER_DIK : YER)[n.yer];
    const dusus = 1 - n.g, R = r0 * (k.yat ? 1.32 : 1) * mix(1, .36, dusus * dusus);
    const w = aci + 9 * sin(t * .09 + n.yer * 1.9) + dusus * 70, y = y0 * (k.yat ? 2 : 1) + .35 * sin(t * .07 + n.yer);
    const e = izdus(k, kutuplu(R, w, y)), o = gokG * n.g * (arkada(e) ? 0 : 1), buSecili = n === seciliNot;
    const renk = (n.sen ? [1, .36, .14] : [1, .86, .70]).map((x) => x * (buSecili ? 1.7 : 1) * (1 + n.parlama * 2));
    veri.push(e[0] / GEN * 2 - 1, 1 - e[1] / YUK * 2, 54 * olcek * (1 + .4 * n.parlama), 0, ...renk, o);
    IZ.izler.push(() => izYazi(k, (u) => {
      const q = izdus(k, kutuplu(R, w + u / D, y));
      return arkada(q) ? [0, 0, -1] : q;
    }, n.m, o * (buSecili ? 1 : .8), n.sen, buSecili ? (GEN < 700 ? 26 : 48) : 0));
    const tasan = e[0] + b.offsetWidth - 14 - GEN, sol = tasan > 28;   // sağ kenarda ad ışığın soluna geçer, az taşarsa kayar
    const x = (hx(e[0]) + .5) * IZ.cw / IZ.dp - (sol ? b.offsetWidth : max(0, tasan)), yy = (hy(e[1]) + .5) * IZ.ch / IZ.dp;
    b.classList.toggle("sol", sol);
    b.style.visibility = o > .05 ? "visible" : "hidden";
    b.style.opacity = o;
    b.style.pointerEvents = gokG > .6 ? "auto" : "none";
    b.style.transform = `translate(${x.toFixed(1)}px,${yy.toFixed(1)}px)`;
  }
  return veri.length ? new Float32Array(veri) : null;
}

/* ---------- yıldızın sönmesi ve yeniden yanması ---------- */
const isik = { e: 1, kor: 1, r: 1, L: [1, 1, 1, 1, 1], kab: 0, kg: 0, sk: 0 };   // yıldız, gezegenlerin ışığı (L), kabuk, gök
const SONME = [[1, 1.5], [3, 2.4], [2, 3.3], [4, 2.8]], YANMA = [[1, 1.9], [3, 2.7], [2, 3.5], [4, 2.8]];   // gezegen, saniye
let sonuk = false, sonAn = -99, onceki = null, sozSaati = 0;

function isikGuncelle(t) {
  if (!onceki) return;
  const g = t - sonAn, b = onceki;
  if (sonuk) {
    isik.e = b.e * (1 - yum(.5, 3, g) * .7) * (1 - yum(3, 6.6, g));
    isik.kor = b.kor * (1 - yum(0, 1.9, g));
    isik.r = mix(b.r, .86, yum(.6, 3.1, g));
    for (const [i, a] of SONME) isik.L[i] = b.L[i] * (1 - yum(a, a + 1.15, g));
    isik.kg = 0;
    isik.sk = mix(b.sk, 1, yum(2.6, 7, g));
  } else {
    isik.e = mix(b.e, 1, yum(0, 1.5, g) * .42 + yum(1, 3, g) * .58);
    isik.kor = mix(b.kor, 1, yum(1.6, 3.8, g));
    isik.r = mix(b.r, 1, yum(.9, 2.8, g));
    for (const [i, a] of YANMA) isik.L[i] = mix(b.L[i], 1, yum(a, a + 1.1, g));
    isik.kab = 1 + max(0, g - 1.5) * 9;
    isik.kg = .045 * yum(1.5, 2, g) * (1 - yum(2.4, 4.4, g));
    isik.sk = mix(b.sk, 0, yum(1.2, 3.6, g));
  }
}

function cevir(yeni) {
  if (yeni === sonuk) return;
  isikGuncelle(zaman);
  onceki = { ...isik, L: [...isik.L] };
  sonuk = yeni;
  sonAn = AZ ? -99 : zaman;
  kirli = true;
  sozYaz();
}

function sozYaz(hemen = AZ || !canli) {
  const m = M.sonme[sonuk ? "sonuk" : onceki ? "yine" : "acik"];
  const yaz = () => {
    $("soz-baslik").textContent = m.baslik;
    $("soz-alt").textContent = m.alt;
    $("soz").style.opacity = 1;
  };
  $("sondur").textContent = m.dugme;
  clearTimeout(sozSaati);
  if (hemen) return yaz();
  $("soz").style.opacity = 0;
  sozSaati = setTimeout(yaz, sonuk ? 3300 : 2500);   // söz, ışık son gezegene varınca değişir
}

$("sondur").addEventListener("click", () => cevir(!sonuk));

// Gezegenlerdeki yardımcıların selamı: sönükken tanımaz, yanınca cümleyle karşılar.
const SELAMLAR = [1, 3, 2].map((gezegen) => {
  const e = document.createElement("div");
  e.className = "sel";
  $("seller").append(e);
  return { gezegen, e };
});

function selamla(k, t) {
  const g = k.s > 3.55 && k.s < 4.45 ? kis((.45 - abs(k.s - 4)) * 9) : 0, z = t - sonAn;
  SELAMLAR.forEach(({ gezegen: j, e }, i) => {
    let o = 0;
    if (onceki && g) {
      const yanit = !sonuk && j === 2 ? 0 : 1;   // uydu yalnız sönükken konuşur
      o = sonuk ? yum(3.4 + i * .75, 4.2 + i * .75, z) : yanit * yum(2.6 + i * .8, 3.4 + i * .8, z) * (1 - yum(9, 10.5, z));
      if (AZ || !canli) o = yanit;
      const soz = sonuk ? M.sonme.yabanci : secili.sel;
      if (e.textContent !== soz) e.textContent = soz;
      let x = GEN * (k.dik ? .5 : .63), y = YUK * .9;
      if (j !== 2) {
        const c = izdus(k, k.cis.p[j]), R = k.cis.r[j] / c[2] / k.tan[1] * YUK / 2;
        x = c[0];
        // dik ekranda halkalı gezegenin selamı üstünde durur, ama düğmeye değmez
        y = k.dik && j === 3 ? max(c[1] - R * 1.25 - e.offsetHeight, $("sondur").getBoundingClientRect().bottom + 22)
          : c[1] + R * (j === 3 ? 1.25 : 1.2) + (k.yat ? 18 : 30);
      }
      const yari = e.offsetWidth / 2;
      e.style.transform = `translate(${kis(x - yari, 12, GEN - yari * 2 - 12)}px,${y - 12}px)`;
    }
    e.style.opacity = o * g;
  });
}

/* ---------- kaydırma ve sahneler ---------- */
const konum = () => scrollY / max(1, yolBoy - innerHeight) * SON;   // yolun ötesinde 5'i geçer
const GIRIS = [[-1, -.5], [.50, .60], [1.50, 1.60], [2.50, 2.62], [3.50, 3.60], [4.56, 4.70]];
const CIKIS = [[.38, .48], [1.36, 1.47], [2.30, 2.42], [3.36, 3.47], [4.40, 4.52]];
const SABAH_DIK = [.72, .80];   // dik ekranda dünya yazının yerinden geçer; yazı onu bekler

function panelleriYerlestir() {
  SAHNELER.forEach((p, i) => {
    const f = s - i, giris = i === 1 && innerWidth < innerHeight ? SABAH_DIK : GIRIS[i];
    const o = f < 0 ? yum(...giris, s) : i < SON ? 1 - yum(...CIKIS[i], s) : 1;
    p.style.opacity = o;
    p.classList.toggle("acik", o > .6);
    p.style.transform = AZ ? "" : `translateY(${(-f * 52 * (1 - o)).toFixed(1)}px)`;
  });
  gokG = yum(2.6, 2.8, s) * (1 - yum(3.3, 3.5, s));
}

function olc() {
  yolBoy = yol.offsetHeight;
  ustuBoya();
}
const ustuBoya = () => ust.classList.toggle("s-ust--dolu", scrollY > yolBoy - ust.offsetHeight);

const git = (i) => scrollTo({
  top: i / SON * (yolBoy - innerHeight),
  behavior: AZ || abs(i - s) > 1.5 ? "auto" : "smooth",
});

// Altlarındaki karakterlerin boşalacağı metin kutuları; girişte gece ve gündüz ayrı.
const GECE = [$("gece")], GUNDUZ = ["cumle", "gun-alt", "degis"].map($);
const BLOKLAR = [null, [$("sabah").firstElementChild], [$("aksam").firstElementChild], [$("gokyuzu-metin"), $("oku")],
  [$("sonme").firstElementChild], [$("son-bas"), $("son-alt")]];
function bloklar() {
  const out = [];
  SAHNELER.forEach((p, i) => {
    const o = Number(p.style.opacity) || 0;
    if (o < .02) return;
    for (const e of BLOKLAR[i] ?? (kok.classList.contains("dogdu") ? GUNDUZ : GECE)) {
      const r = e.getBoundingClientRect();
      out.push([r.left, r.top, r.right, r.bottom, min(1, o * 2.4)]);
    }
  });
  return out;
}

// Yıldız cümleyi yazar; cümle silinmişse kalan notları, hiç not yoksa üç noktayı.
function yildizYazisi() {
  if (notlar.find((n) => n.sen)?.var) return secili.m;
  const kalan = notlar.filter((n) => n.var);
  return kalan.length ? kalan.map((n) => n.m).join(" * ") : ". . .";
}

const gece = () => dogumAni < 0 && zorla.dogum === null;
Object.assign(girdi, {
  isik, bloklar, gece,
  cumle: () => secili.m,
  taslak: () => (gece() ? $("yaz").value : secili.m),
  yildiz: yildizYazisi,
  harfler: () => secili.m + notlar.map((n) => n.m).join("") + $("yaz").value,
  notlar: notIsiklari,
});

/* ---------- bakış: fare hafifçe, sürükleme belirgin çevirir; dikey kaydırma sayfada kalır ---------- */
let bakis = [0, 0], bakisHedef = [0, 0], egim = [0, 0], egimHedef = [0, 0], tutulan = null;
addEventListener("pointerdown", (e) => {
  if (e.target.closest("button, input, a, label, .kurul, .ayrinti, .s-alt")) return;
  tutulan = { x: e.clientX, y: e.clientY, a: bakisHedef[0], b: bakisHedef[1], fare: e.pointerType === "mouse" };
});
addEventListener("pointermove", (e) => {
  const fareyle = e.pointerType === "mouse", sinirla = (x, m) => m * Math.tanh(x / m);
  girdi.fare = [e.clientX, e.clientY];
  girdi.fareAcik = fareyle || tutulan ? 1 : 0;
  if (fareyle) egimHedef = [-(e.clientX / innerWidth - .5), e.clientY / innerHeight - .5];
  if (!tutulan) return;
  bakisHedef[0] = sinirla(tutulan.a - (e.clientX - tutulan.x) / GEN * 46, 16);
  if (tutulan.fare) bakisHedef[1] = sinirla(tutulan.b + (e.clientY - tutulan.y) / YUK * 22, 8);
});
for (const olay of ["pointerup", "pointercancel"]) {
  addEventListener(olay, (e) => {
    tutulan = null;
    if (e.pointerType !== "mouse") girdi.fareAcik = 0;
  });
}

/* ---------- döngü ---------- */
function adim(ms) {
  if (!canli) return;
  requestAnimationFrame(adim);
  if (kayip() || document.hidden) return;
  const gecen = ms - sonKare, dt = min(gecen || 16, 100);
  sonKare = ms;
  if (uyarla(gecen)) return duraganaGec();
  sHedef = zorla.s ?? kis(konum(), 0, SON);
  s = AZ ? Math.round(sHedef) : abs(sHedef - s) < 1e-4 ? sHedef : s + (sHedef - s) * (1 - exp(-dt / 170));
  panelleriYerlestir();
  if (!AZ) zaman += dt / 1000;
  for (let i = 0; i < 2; i++) {
    if (!tutulan) bakisHedef[i] *= exp(-dt / 1400);
    bakis[i] += (bakisHedef[i] - bakis[i]) * (1 - exp(-dt / 120));
    egim[i] += (egimHedef[i] - egim[i]) * (1 - exp(-dt / 500));
  }
  if (!hepsiHazir()) {   // yüzeyler kare aralarında hazırlanır; önce dünya
    pisirBiraz(dunyaHazir() ? 5 : 400);
    kirli = true;
  }
  if (!dunyaHazir()) return;
  if (scrollY >= yolBoy && zorla.s === null) return;   // sahne ayrıntıların altında kaldı
  if (AZ) {
    girdi.acilis = 1;
    if (!kirli && s === adim.son) return;
    adim.son = s;
    kirli = false;
  } else girdi.acilis = min(1, girdi.acilis + dt / 1500);
  const d = dogumAni >= 0 ? (AZ ? 1 : yumDog((zaman - dogumAni) / 5.2)) : 0;
  dogumIzi = AZ || d > dogumIzi ? d : max(d, dogumIzi - dt / 1500);
  girdi.dogum = zorla.dogum ?? max(dogumIzi, yum(.05, .34, s));   // cümle söylenmeden kaydırılırsa da gün doğar
  if (sonuk && (s > 4.52 || s < 3.5) && zorla.isik === null) cevir(false);
  isikGuncelle(zorla.isik ?? zaman);
  const salinim = AZ ? 0 : sin(zaman * .05) * .5;
  const k = kur(s, girdi.dogum, [bakis[0] + egim[0] * 2.2 + salinim, bakis[1] + egim[1] * 1.4], GEN, YUK);
  ciz(k, zaman);
  selamla(k, zorla.isik ?? zaman);
}

/* ---------- WebGL2 yoksa ya da çok yavaşsa: durağan kareler ---------- */
async function duraganaGec() {
  canli = false;
  kok.classList.add("yedek");
  tuval.hidden = true;
  const pre = $("kare");
  pre.hidden = false;
  const KARELER = await import(`./kareler-${kok.lang}.js`).then((x) => x.KARELER, () => null);   // gelmezse yazılar yeter
  const PENCERE = { yatay: [1280, 800], dikey: [450, 974] };   // karelerin çekildiği pencere (site/kare.py), hücresi 7x11 px
  const goster = () => {
    const yon = innerWidth < innerHeight ? "dikey" : "yatay";
    s = Math.round(zorla.s ?? kis(konum(), 0, SON));
    if (sonuk && s !== 4) cevir(false);
    const no = s === 0 ? (gece() ? 0 : 1) : s === 4 && sonuk ? 7 : s + 1;   // 0 gece, 1 gündüz, 2-6 sahneler, 7 sönük
    if (KARELER && pre.dataset.no !== yon + no) {
      pre.dataset.no = yon + no;
      pre.textContent = KARELER[yon][no];
    }
    pre.style.fontSize = `${max(innerWidth / PENCERE[yon][0], innerHeight / PENCERE[yon][1]) * 7 / .6}px`;   // DM Mono'da harf eni 0,6 em
    olcuVer(innerWidth, innerHeight);
    panelleriYerlestir();
    const k = kur(s, gece() ? 0 : 1, [0, 0], GEN, YUK);
    notIsiklari(k, 0);
    selamla(k, 0);
  };
  addEventListener("scroll", goster, { passive: true });
  addEventListener("resize", goster);
  for (const olay of ["click", "submit", "keyup"]) document.addEventListener(olay, () => setTimeout(goster));
  goster();
  kok.dataset.hazir = "durgun";
}

/* ---------- etkileşim ---------- */
function gunDogsun(ornek) {
  cumleYaz(ornek);
  kok.classList.add("dogdu");
  dogumAni = zaman;
  kirli = true;
}
$("hazir").append(...M.ornekler.map((ornek) => {
  const dugme = document.createElement("button");
  dugme.type = "button";
  dugme.className = "in";
  dugme.textContent = ornek.m;
  dugme.addEventListener("click", () => {
    gunDogsun(ornek);
    $("degis").focus({ preventScroll: true });
  });
  return dugme;
}));
$("soyle").addEventListener("submit", (e) => {
  e.preventDefault();
  const yazilan = $("yaz").value.trim(), duz = (x) => x.toLocaleLowerCase(kok.lang).replace(/\.$/, "");
  if (!yazilan) return $("yaz").focus();
  $("yaz").blur();
  gunDogsun(M.ornekler.find((x) => duz(x.m) === duz(yazilan)) ?? ozel(yazilan));
});
$("yaz").addEventListener("input", () => {
  harfYenile();
  kirli = true;
});
$("degis").addEventListener("click", () => {
  kok.classList.remove("dogdu");
  dogumAni = -1;
  kirli = true;
  $("yaz").value = "";
  $("yaz").focus({ preventScroll: true });
});

// Sahneler ekrana sabittir: bir sahneye giden bağlantı ve klavye odağı kaydırmayı oraya götürür.
const sahneNo = (kimlik) => SAHNELER.findIndex((p) => `#${p.id}` === kimlik);
document.addEventListener("click", (e) => {
  const bag = e.target.closest("a[href]");
  if (!bag || e.metaKey || e.ctrlKey || e.shiftKey) return;
  const no = bag.classList.contains("s-logo") ? 0 : sahneNo(bag.getAttribute("href"));
  if (no < 0) return;
  e.preventDefault();
  git(no);
  if (no) SAHNELER[no].querySelector("button")?.focus({ preventScroll: true });
});
const adreseGit = () => {
  const no = sahneNo(location.hash);
  if (no > 0) scrollTo(0, no / SON * (yolBoy - innerHeight));
};
addEventListener("hashchange", adreseGit);
document.addEventListener("focusin", (e) => {
  const no = e.target.classList.contains("yil") ? 3 : SAHNELER.indexOf(e.target.closest(".sahne"));
  if (no >= 0 && abs(konum() - no) > .35) git(no);
});

addEventListener("resize", () => {
  olc();
  if (canli) tamponlar();
  kirli = true;
});
addEventListener("scroll", () => {
  ustuBoya();
  kirli = true;
}, { passive: true });

/* ---------- başlangıç ---------- */
cumleYaz(secili);
olc();
adreseGit();
s = sHedef = kis(konum(), 0, SON);   // yenilenen sayfa kaldığı sahnede açılır
panelleriYerlestir();

const sorgu = new URLSearchParams(location.search), denetim = sorgu.get("denetim") === "1";
await document.fonts?.load('16px "DM Mono"', "aş@").catch(() => {});   // harf tablosu bu yazı tipiyle çizilir
canli = !(denetim && sorgu.has("durgun")) && baslat(tuval);
if (canli) {
  tuval.addEventListener("webglcontextlost", (e) => e.preventDefault());
  tuval.addEventListener("webglcontextrestored", () => { if (!baslat(tuval)) duraganaGec(); });
  requestAnimationFrame(adim);
} else await duraganaGec();

// Denetim ve site/kare.py: sahneyi bir ana sabitler, ekrandaki karakterleri düz yazı olarak verir.
if (denetim) {
  globalThis.yorunge = {
    hazir: () => !canli || (hepsiHazir() && girdi.acilis === 1),
    metin: ekranMetni,
    git,
    ayarla({ s: yer = null, gun = false, sonsun = false, cumle = "", hucre = 0, t = 5 }) {
      if (cumle) cumleYaz(ozel(cumle));
      zorla.s = yer;
      s = sHedef = yer ?? s;
      zaman = t;
      zorla.dogum = gun ? 1 : null;
      kok.classList.toggle("dogdu", gun);
      dogumAni = gun ? -99 : -1;
      if (sonsun !== sonuk) cevir(sonsun);
      zorla.isik = sonsun ? 20 : null;
      if (sonsun) sonAn = 0;
      sozYaz(true);
      if (girdi.hucre !== hucre) {
        girdi.hucre = hucre;
        if (canli) yenidenOlc();
      }
      kirli = true;
    },
  };
}
