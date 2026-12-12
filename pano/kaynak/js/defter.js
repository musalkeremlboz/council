// defter: the booklet DOM - spreads, turning, keys, proofs on demand, enlarged image (Task 6).
// Markup strings escape every value from the record with kac(); the DOM work uses textContent and setAttribute only.
import { METIN, kac, sayiYazi } from "./metin.js";
import { f } from "./geometri.js";
import { yapraklar } from "./model.js";
import { maskotSvg, kagitSvg, yolSvg } from "./cizim.js";

const IKILI_GENISLIK = 960;
const ODAKLANIR = 'button:not(:disabled), a[href], [tabindex]:not([tabindex="-1"])';

// ---------- Markup strings ----------

function dHal(a) {
  if (a.durum === "waiting") return "bekliyor";
  if (a.durum === "stopped") return "dur";
  return ["yaz", "tara", "don", "dusun"].includes(a.hareket) ? a.hareket : "dur";
}

function dMasadaKisi(a) {
  const halka = a.durum === "working" ? "calisiyor" : a.durum === "waiting" ? "bekliyor" : "";
  const halkaHtml = halka ? `<span class="c-durum" data-durum="${halka}"></span>` : "";
  const onek = `${a.kim} · `;
  const sure = a.ne.startsWith(onek) ? `${a.soz} · ${a.ne.slice(onek.length)}` : a.ne;
  const yazili = a.hareket === "yaz" && a.durum === "working" ? 2 : 0;
  const kagit = kagitSvg(yazili, { soluk: a.hareket === "tara" && a.durum === "working" });
  return `<div class="masada__kisi"><div class="masada__satir">${maskotSvg(a.aile, dHal(a), 44)}<span class="masada__kagit">${kagit}</span></div>`
    + `<p>${kac(a.konu || a.soz)}</p><small>${halkaHtml}${kac(sure)}</small></div>`;
}

function dIs(i) {
  if (i.durum === "bitti") return `<li><span class="c-isaret" data-isaretli role="img" aria-label="${kac(METIN.defter.bitti)}"></span><s>${kac(i.metin)}</s></li>`;
  if (i.durum === "yapiliyor") {
    return `<li><span class="c-isaret" role="img" aria-label="${kac(METIN.defter.yapiliyor)}"></span><span>${kac(i.metin)}</span>`
      + `<small><span class="c-durum" data-durum="calisiyor"></span>${kac(METIN.defter.yapiliyor)}</small></li>`;
  }
  return `<li><span class="c-isaret" role="img" aria-label="${kac(METIN.defter.sirada)}"></span><span>${kac(i.metin)}</span></li>`;
}

function dKim(k) {
  const yardim = k.yardim > 0 ? `<small class="not-satir">${kac(`${METIN.defter.yardimciOnek} ${sayiYazi(k.yardim)} ${METIN.defter.yardimciSon}`)}</small>` : "";
  return `<li>${maskotSvg(k.aile, "dur", 40)}<p>${kac(k.kim)} <span>${kac(k.kagit)} ${METIN.masa.kagit}</span></p>`
    + `<div class="c-serit" style="--deger:${f(Math.min(1, Math.max(0, k.oran)))}"></div>${yardim}</li>`;
}

// The summary page of the booklet: where we are, who is at the table, what is left, who worked.
export function ozetHtml(m) {
  const o = m.ozet;
  const yol = o.asamalar ? yolSvg(o.asamalar) : `<p class="not-satir">${kac(METIN.defter.adimYok)}</p>`;
  const masada = o.masada.length ? o.masada.map(dMasadaKisi).join("") : `<p class="not-satir">${kac(METIN.masa.kimseYok)}</p>`;
  const isler = o.isler.length ? `<ul class="isler">${o.isler.map(dIs).join("")}</ul>` : `<p class="not-satir">${kac(METIN.defter.kalanYok)}</p>`;
  const kimler = o.kimler.length ? `<ul class="kimler">${o.kimler.map(dKim).join("")}</ul>` : "";
  const kagitYok = m.kagitlar.length ? "" : `<p class="not-satir">${kac(METIN.defter.kagitYok)}</p>`;
  return `<article class="sayfa" aria-label="${kac(METIN.defter.ozet)}">`
    + `<p class="sayfa__ust"><span>${kac(m.ad)} · ${kac(METIN.defter.ozet)}</span><span>${kac(m.tarih)}</span></p>`
    + `<div><h2 class="sayfa__baslik sayfa__baslik--b">${kac(m.ad)}</h2><p class="sayfa__cumle">${kac(m.tanim)}</p></div>`
    + `<div class="ozet-ust"><section><h3 class="bolum-ad yazi-etiket">${METIN.defter.neredeyiz}</h3>${yol}</section>`
    + `<section class="masada"><h3 class="bolum-ad yazi-etiket">${METIN.defter.suAnMasada}</h3>${masada}</section></div>`
    + `<div class="ozet-alt"><section><h3 class="bolum-ad yazi-etiket">${METIN.defter.kalanIsler}</h3>${isler}</section>`
    + `<section><h3 class="bolum-ad yazi-etiket">${METIN.defter.kimCalisti}</h3>${kimler}</section></div>${kagitYok}</article>`;
}

// 0..100, anything else is 0: a mark never carries anything but numbers into the style.
const yuzde = (v) => (Number.isFinite(Number(v)) && v !== null && v !== "" ? Math.min(100, Math.max(0, Number(v))) : 0);

function dHalka(mark) {
  if (!mark || typeof mark !== "object") return "";
  const [x, y, w, h] = [mark.x, mark.y, mark.w, mark.h].map(yuzde);
  const boy = Math.max(w, h);
  if (boy <= 0) return "";
  return `<span class="ekran__halka" style="left:${f(x + w / 2)}%;top:${f(y + h / 2)}%;inline-size:${f(boy)}%" aria-hidden="true"></span>`;
}

// One proof frame: an image (filled later, on demand) or its text.
function dCerceve(p) {
  if (p.image) {
    return `<div class="ekran__cerceve kare" data-kanit="${kac(p.image)}" data-alt="${kac(p.caption || METIN.defter.kanitAlt)}">`
      + `<span class="kare__bos" aria-hidden="true"></span>${dHalka(p.mark)}</div>`;
  }
  return `<div class="ekran__cerceve kare"><p class="kare__metin">${kac(p.text)}</p></div>`;
}

function dNot(p) {
  return p.image && p.text ? `<p class="not-satir">${kac(p.text)}</p>` : "";
}

function dKanitlar(k, kanitlar) {
  if (k.duzen === "steps") {
    return `<ol class="adimlar">${kanitlar.map((p, i) => `<li><span class="numara">${i + 1}</span>${dCerceve(p)}<span>${kac(p.caption)}</span>${dNot(p)}</li>`).join("")}</ol>`;
  }
  if (k.duzen === "options") {
    return `<ul class="taslaklar">${kanitlar.map((p) => `<li${p.chosen ? ' class="secildi"' : ""}>${dCerceve(p)}<span>${kac(p.caption)}</span>`
      + `${p.chosen ? `<span class="secildi-not"><span class="dolu-o" aria-hidden="true"></span>${METIN.defter.secildi}</span>` : ""}${dNot(p)}</li>`).join("")}</ul>`;
  }
  return `<div class="kanit-iki">${kanitlar.map((p) => `<figure class="ekran">${dCerceve(p)}<figcaption>${kac(p.caption)}</figcaption>${dNot(p)}</figure>`).join("")}</div>`;
}

// A finished paper's page. No ember anywhere on it.
// The arrow of a link that leaves the page (as on the "Sonraki" button).
const OK_SAG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><line x1="4" y1="12" x2="20" y2="12"/><line x1="14" y1="6" x2="20" y2="12"/><line x1="14" y1="18" x2="20" y2="12"/></svg>`;

export function kagitHtml(k) {
  const kanitlar = k.kanitlar.filter((p) => p.image || p.text);
  const govde = kanitlar.length
    ? dKanitlar(k, kanitlar)
    : `<p class="sayfa__cumle sayfa__cumle--b">${kac(k.cumle)}</p><p class="not-satir">${kac(METIN.defter.goruntuYok)}</p>`;
  const cumle = kanitlar.length ? `<p class="sayfa__cumle">${kac(k.cumle)}</p>` : "";
  const dene = k.dene
    ? `<a class="c-dugme" href="${kac(k.dene.adres)}" target="_blank" rel="noopener noreferrer"><span>${kac(k.dene.metin)}</span>${OK_SAG}</a>`
    : "";
  return `<article class="sayfa" aria-label="${kac(`${METIN.defter.kagit} ${k.no}`)}">`
    + `<p class="sayfa__ust"><span>${kac(k.ust)}</span>${kanitlar.length ? `<span>${METIN.defter.kanit}</span>` : ""}</p>`
    + `<h2 class="sayfa__baslik">${kac(k.baslik)}</h2>${cumle}${govde}`
    + `<div class="sayfa__alt"><p class="bitti"><span class="bitti__o" aria-hidden="true"></span><span class="yazi-etiket">${METIN.defter.bitti}</span><span class="bitti__kim">${kac(k.bitti)}</span></p>${dene}</div></article>`;
}

// ---------- The booklet ----------

export function defterKur(kok, kaynak) {
  const belge = kok.ownerDocument;
  const pencere = belge.defaultView;
  const azHareket = pencere.matchMedia("(prefers-reduced-motion: reduce)");
  const bul = (s) => kok.querySelector(s);
  const sahne = bul("#sahne");
  const noktalar = bul("#noktalar");
  const geri = bul("#geri");
  const ileri = bul("#ileri");
  const kapatDugme = bul("#kapat");
  const adEl = bul("#defter-ad");
  const buyuk = belge.getElementById("buyuk");

  const S = {
    slug: null, model: null, sayfa: 0, ikili: false, acik: false, sonOdak: null, imza: "",
    kanit: new Map(), bozuk: new Set(), istek: new Set(), yer: -1, oturum: 0, buyukOdak: null, rz: 0,
  };
  const ikiliMi = () => pencere.innerWidth >= IKILI_GENISLIK;
  const sayfalar = () => [ozetHtml(S.model), ...S.model.kagitlar.map(kagitHtml)];
  const yapraklariBul = (n) => yapraklar(n, S.ikili);

  // ----- proofs, on demand -----
  function cerceveHata(cerceve) {
    cerceve.querySelector(".kare__ac")?.remove();
    cerceve.querySelector(".ekran__halka")?.remove();
    cerceve.querySelector(".kare__bos")?.remove();
    const p = belge.createElement("p");
    p.className = "kare__metin";
    p.textContent = METIN.defter.goruntuAcilamadi;
    cerceve.insertBefore(p, cerceve.firstChild);
  }
  function cerceveDoldur(cerceve, giris) {
    if (cerceve.dataset.dolu) return;
    cerceve.dataset.dolu = "1";
    cerceve.querySelector(".kare__bos")?.remove();
    if (giris.url && S.bozuk.has(cerceve.dataset.kanit)) giris = { hata: true };
    if (giris.url) {
      const dugme = belge.createElement("button");
      dugme.type = "button";
      dugme.className = "kare__ac";
      dugme.setAttribute("aria-label", METIN.kanit.buyut);
      const img = belge.createElement("img");
      img.setAttribute("src", giris.url);
      img.setAttribute("alt", cerceve.dataset.alt || METIN.defter.kanitAlt);
      dugme.appendChild(img);
      img.addEventListener("error", () => {
        S.bozuk.add(cerceve.dataset.kanit);
        cerceveHata(cerceve);
      });
      dugme.addEventListener("click", () => buyukAc(giris.url, img.getAttribute("alt"), dugme));
      cerceve.insertBefore(dugme, cerceve.firstChild);
    } else {
      cerceveHata(cerceve);
    }
  }
  function kanitlariDoldur(id, giris) {
    for (const c of sahne.querySelectorAll("[data-kanit]")) if (c.dataset.kanit === id) cerceveDoldur(c, giris);
  }
  function kanitlariIste(kapsam) {
    for (const c of kapsam.querySelectorAll("[data-kanit]")) {
      const id = c.dataset.kanit;
      if (S.kanit.has(id) || S.bozuk.has(id)) { cerceveDoldur(c, S.kanit.get(id) ?? { hata: true }); continue; }
      if (S.istek.has(id)) continue;
      S.istek.add(id);
      const oturum = S.oturum;
      Promise.resolve().then(() => kaynak().kanit(id)).then(
        (url) => (typeof url === "string" && url ? { url } : { hata: true }),
        () => ({ hata: true }),
      ).then((giris) => {
        if (oturum !== S.oturum) return;
        S.istek.delete(id);
        // Only a good answer is kept: a failure is not remembered here, the source decides what is permanent.
        if (giris.url) S.kanit.set(id, giris);
        kanitlariDoldur(id, giris);
      });
    }
  }

  // ----- the enlarged image -----
  function buyukAc(url, alt, odak) {
    S.buyukOdak = odak;
    buyuk.replaceChildren();
    const kapat = belge.createElement("button");
    kapat.type = "button";
    kapat.className = "c-dugme c-dugme--k c-dugme--ikincil";
    kapat.textContent = METIN.kanit.kucult;
    kapat.addEventListener("click", buyukKapa);
    const img = belge.createElement("img");
    img.setAttribute("src", url);
    img.setAttribute("alt", alt);
    img.addEventListener("error", () => {
      const p = belge.createElement("p");
      p.className = "kare__metin";
      p.textContent = METIN.defter.goruntuAcilamadi;
      img.replaceWith(p);
    });
    buyuk.append(kapat, img);
    buyuk.hidden = false;
    kapat.focus({ preventScroll: true });
  }
  function buyukKapa() {
    if (buyuk.hidden) return;
    buyuk.hidden = true;
    buyuk.replaceChildren();
    const odak = S.buyukOdak;
    S.buyukOdak = null;
    if (odak && odak.isConnected) odak.focus({ preventScroll: true });
    else kok.focus({ preventScroll: true });
  }

  // ----- drawing a spread -----
  function noktalariCiz(yaprak, yer) {
    noktalar.replaceChildren();
    yaprak.forEach((_, i) => {
      const li = belge.createElement("li");
      if (i === yer) li.setAttribute("aria-current", "step");
      const g = belge.createElement("span");
      g.className = "gizli";
      g.textContent = `${METIN.defter.yaprak} ${i + 1} / ${yaprak.length}`;
      li.appendChild(g);
      noktalar.appendChild(li);
    });
  }
  function ciz(yon) {
    const html = sayfalar();
    const yaprak = yapraklariBul(html.length);
    S.sayfa = Math.min(S.sayfa, html.length - 1);
    const yer = Math.max(0, yaprak.findIndex((y) => y.includes(S.sayfa)));
    S.sayfa = yaprak[yer][0];
    const imza = `${S.ikili}|${yer}|${html.join("")}`;
    if (!yon && imza === S.imza) return;
    S.imza = imza;
    const odak = belge.activeElement;
    const ayniYaprak = !yon && yer === S.yer;
    const kaydirma = ayniYaprak ? [...sahne.querySelectorAll(".sayfa")].map((e) => e.scrollTop) : [];
    S.yer = yer;
    const odakNo = [...sahne.querySelectorAll("button, a[href]")].indexOf(belge.activeElement);
    const y = belge.createElement("div");
    y.className = `yaprak${S.ikili ? "" : " tek"}`;
    y.innerHTML = yaprak[yer].map((i) => html[i]).join("");
    const eskiler = [...sahne.querySelectorAll(".yaprak")];
    if (yon && !azHareket.matches) {
      y.classList.add(yon > 0 ? "gel-ileri" : "gel-geri");
      y.addEventListener("animationend", () => eskiler.forEach((e) => e.remove()), { once: true });
    } else eskiler.forEach((e) => e.remove());
    sahne.appendChild(y);
    noktalariCiz(yaprak, yer);
    geri.disabled = yer === 0;
    ileri.disabled = yer >= yaprak.length - 1;
    kaydirma.forEach((t, i) => { const e = y.querySelectorAll(".sayfa")[i]; if (e) e.scrollTop = t; });
    if (odak === geri && geri.disabled) ileri.focus({ preventScroll: true });
    else if (odak === ileri && ileri.disabled) geri.focus({ preventScroll: true });
    kanitlariIste(y);
    if (odakNo >= 0) [...y.querySelectorAll("button, a[href]")][odakNo]?.focus({ preventScroll: true });
  }
  function cevir(d) {
    const yaprak = yapraklariBul(sayfalar().length);
    const yer = yaprak.findIndex((y) => y.includes(S.sayfa));
    const yeni = Math.max(0, Math.min(yaprak.length - 1, yer + d));
    if (yeni === yer) return;
    S.sayfa = yaprak[yeni][0];
    ciz(d);
  }
  function basligiYaz() {
    const [etiket, ad] = adEl.children;
    etiket.textContent = METIN.defter.defter;
    ad.textContent = S.model.ad;
  }

  // ----- keys and resize -----
  function tus(e) {
    if (!S.acik) return;
    if (!buyuk.hidden) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); buyukKapa(); }
      else if (e.key === "Tab") { e.preventDefault(); buyuk.querySelector("button")?.focus({ preventScroll: true }); }
      return;
    }
    const tusluk = e.altKey || e.metaKey || e.ctrlKey;
    if (e.key === "Escape") { e.preventDefault(); kapa(); }
    else if (tusluk && e.key !== "Tab") return;
    else if (e.key === "ArrowRight") { e.preventDefault(); cevir(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); cevir(-1); }
    else if (e.key === "Tab") {
      const o = [...kok.querySelectorAll(ODAKLANIR)];
      if (!o.length) return;
      const ilk = o[0];
      const son = o[o.length - 1];
      const iceride = kok.contains(belge.activeElement) && belge.activeElement !== kok;
      if (!iceride) { e.preventDefault(); (e.shiftKey ? son : ilk).focus(); }
      else if (e.shiftKey && belge.activeElement === ilk) { e.preventDefault(); son.focus(); }
      else if (!e.shiftKey && belge.activeElement === son) { e.preventDefault(); ilk.focus(); }
    }
  }
  function boyut() {
    pencere.cancelAnimationFrame(S.rz);
    S.rz = pencere.requestAnimationFrame(() => {
      if (!S.acik || S.ikili === ikiliMi()) return;
      S.ikili = ikiliMi();
      ciz(0);
    });
  }

  // ----- opening and closing -----
  function ac(slug, model) {
    S.oturum++;
    S.kanit = new Map();
    S.bozuk = new Set();
    S.yer = -1;
    S.istek = new Set();
    S.slug = slug;
    S.model = model;
    S.sayfa = 0;
    S.imza = "";
    S.ikili = ikiliMi();
    S.sonOdak = belge.activeElement;
    basligiYaz();
    ciz(0);
    if (azHareket.matches) kok.style.transition = "none";
    kok.setAttribute("data-acik", "");
    S.acik = true;
    void kok.offsetWidth;
    kok.style.transition = "";
    belge.addEventListener("keydown", tus);
    pencere.addEventListener("resize", boyut);
    kok.focus({ preventScroll: true });
  }
  function kapa() {
    if (!S.acik) return;
    buyukKapa();
    kok.removeAttribute("data-acik");
    S.acik = false;
    const slug = S.slug;
    S.slug = null;
    S.oturum++;
    belge.removeEventListener("keydown", tus);
    pencere.removeEventListener("resize", boyut);
    pencere.cancelAnimationFrame(S.rz);
    let hedef = S.sonOdak && S.sonOdak.isConnected && S.sonOdak !== belge.body ? S.sonOdak : null;
    if (!hedef) hedef = [...belge.querySelectorAll(".klasor")].find((k) => k.dataset.p === slug) ?? null;
    hedef?.focus({ preventScroll: true });
    S.sonOdak = null;
  }
  function yenile(model) {
    if (!S.acik) return;
    S.model = model;
    basligiYaz();
    ciz(0);
  }

  geri.addEventListener("click", () => cevir(-1));
  ileri.addEventListener("click", () => cevir(1));
  kapatDugme.addEventListener("click", kapa);

  return { ac, yenile, kapa, get acik() { return S.acik ? S.slug : null; } };
}
