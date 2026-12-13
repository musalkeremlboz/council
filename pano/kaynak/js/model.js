// model: pure view models - table, seats, questions, motion, diff of two reads, booklet pages.
// Text from the record passes through untouched; escaping is the DOM modules' job.
import { METIN, sayiYazi, sureDir, sureOnce, kagitZamani, kisaTarih, isSozu, aileAdi, kimAdi, gunSatiri, gunAdi } from "./metin.js";

export const KOLTUK_EN_COK = 8;
export const YARDIMCI_EN_COK = 3;

const HAREKET = { write: "yaz", draw: "yaz", read: "tara", search: "tara", run: "don", test: "don", delegate: "don", think: "dusun" };
const DUZENLER = ["side", "steps", "options"];
const IS_DURUMU = { done: "bitti", doing: "yapiliyor" };

function hareketi(kayit) {
  return kayit.state === "working" ? HAREKET[kayit.kind] ?? "yok" : "yok";
}

function neYazisi(kayit, simdi) {
  const kim = kimAdi(kayit);
  if (kayit.state === "stopped") return `${METIN.is.stopped} · ${sureDir(simdi - kayit.touched)}`;
  if (kayit.state === "waiting") return `${kim} · ${sureDir(simdi - kayit.asked)}`;
  return `${kim} · ${sureDir(simdi - kayit.since)}`;
}

function ajanModeli(kayit, simdi, soruyor) {
  const yardimcilar = (kayit.helpers ?? []).slice(0, YARDIMCI_EN_COK);
  const fazla = (kayit.helpers ?? []).length - yardimcilar.length;
  return {
    kagit: kayit.paper, aile: kayit.family, kim: kimAdi(kayit), soz: isSozu(kayit.kind, kayit.state), hareket: hareketi(kayit),
    durum: kayit.state, konu: kayit.topic, ne: neYazisi(kayit, simdi), soruyor,
    yardimcilar, yardimciFazla: fazla <= 0 ? "" : fazla === 1 ? METIN.masa.veYardimci : `ve ${sayiYazi(fazla)} ${METIN.masa.yardimci}`,
  };
}

function asamaModeli(asamalar, simdiki) {
  if (!asamalar?.length || simdiki == null) return null;
  const dil = 360 / asamalar.length;
  const parcalar = asamalar.map((_, i) => {
    const a0 = -90 + i * dil + 5;
    return { a0, a1: a0 + dil - 10, durum: i < simdiki ? "bitti" : i === simdiki ? "simdi" : "sirada" };
  });
  return { parcalar, ad: asamalar[simdiki] ?? "" };
}

export function masaModeli(tablo, simdi) {
  const projeler = tablo.projects ?? [];
  const sorular = [];
  let calisan = 0;
  for (const p of projeler) {
    for (const k of p.live ?? []) {
      if (k.state === "working") calisan += 1;
      if (k.state === "waiting") {
        sorular.push({
          slug: p.slug, proje: p.name, metin: k.question, kim: kimAdi(k), paper: k.paper, asked: k.asked,
          ne: `${METIN.soru.yanit}, ${sureDir(simdi - k.asked)}`,
        });
      }
    }
  }
  sorular.sort((a, b) => a.asked - b.asked);
  const merkez = sorular[0]?.paper;
  const koltuklar = projeler.slice(0, KOLTUK_EN_COK).map((p) => {
    const asama = asamaModeli(p.stages, p.current);
    return {
      slug: p.slug, ad: p.name, tanim: p.summary, sayi: p.papers, asama,
      sakin: asama ? null : `${METIN.masa.sessizSonIs} ${sureOnce(simdi - p.changed)}`,
      ajanlar: (p.live ?? []).map((k) => ajanModeli(k, simdi, k.state === "waiting" && k.paper !== merkez)),
    };
  });
  return {
    gun: { tarih: gunAdi(new Date(simdi * 1000)), satir: gunSatiri({ calisan, soru: sorular.length }) },
    koltuklar,
    fazla: projeler.slice(KOLTUK_EN_COK).map((p) => ({ slug: p.slug, name: p.name })),
    arsiv: (tablo.archive ?? []).map((a) => ({ slug: a.slug, name: a.name })),
    sorular: sorular.map(({ paper, ...soru }) => soru),
    calisanVar: calisan > 0,
  };
}

// "bir soru daha" under the centre question: how many more wait.
export function soruDaha(n) {
  if (n === 1) return METIN.soru.birDaha;
  if (n === 2) return METIN.soru.ikiDaha;
  return `${sayiYazi(n)} ${METIN.soru.daha}`;
}

// "ve bir proje daha" for the projects that found no seat.
export function projeDaha(n) {
  return n === 1 ? METIN.masa.veBirProjeDaha : `${METIN.masa.veProje} ${sayiYazi(n)} ${METIN.masa.projeDaha}`;
}

export function degisimler(eski, yeni) {
  if (!eski) return [];
  const olaylar = [];
  for (const koltuk of yeni.koltuklar) {
    const onceki = eski.koltuklar.find((k) => k.slug === koltuk.slug);
    if (!onceki) continue;
    const simdiki = new Map(koltuk.ajanlar.map((a) => [a.kagit, a]));
    const eskiler = new Map(onceki.ajanlar.map((a) => [a.kagit, a]));
    for (const id of eskiler.keys()) {
      if (!simdiki.has(id) && koltuk.sayi > onceki.sayi) olaylar.push({ tur: "dosyalandi", slug: koltuk.slug, kagit: id });
    }
    for (const [id, a] of simdiki) {
      const once = eskiler.get(id);
      if (!once) olaylar.push({ tur: "yeni", slug: koltuk.slug, kagit: id });
      else if (once.hareket !== a.hareket) olaylar.push({ tur: "is", slug: koltuk.slug, kagit: id, hareket: a.hareket });
    }
  }
  return olaylar;
}

export function guvenliBaglanti(adres) {
  if (typeof adres !== "string" || !adres.startsWith("https://")) return null;
  try {
    new URL(adres);
  } catch {
    return null;
  }
  return adres.length > "https://".length ? adres : null;
}

function kagitSayfasi(kagit, no, simdi) {
  const adres = guvenliBaglanti(kagit.try_link);
  return {
    no,
    ust: `${METIN.defter.kagit} ${no} · ${kagitZamani(kagit.finished, simdi)}`,
    baslik: kagit.title,
    cumle: kagit.sentence,
    duzen: DUZENLER.includes(kagit.layout) ? kagit.layout : "side",
    kanitlar: (kagit.proofs ?? []).map((p) => ({
      image: p.image ?? null, text: p.text ?? "", caption: p.caption ?? "", mark: p.mark ?? null, chosen: p.chosen === true,
    })),
    bitti: `${kimAdi(kagit)} · ${kisaTarih(new Date(kagit.finished * 1000))}`,
    dene: adres ? { metin: kagit.try_text || METIN.defter.kendinDene, adres } : null,
  };
}

function ozetModeli(sayfa, simdi) {
  const p = sayfa.project;
  const asamalar = p.stages?.length
    ? p.stages.map((ad, i) => ({ ad, durum: p.current == null || i > p.current ? "sirada" : i < p.current ? "bitti" : "simdi" }))
    : null;
  const calisanlar = Object.entries(p.workers ?? {});
  const enCok = Math.max(0, ...calisanlar.map(([, c]) => c.papers));
  const kimler = calisanlar
    .map(([aile, c]) => ({ aile, kim: aileAdi(aile), kagit: c.papers, yardim: c.helps, oran: enCok ? c.papers / enCok : 0 }))
    .sort((a, b) => b.kagit - a.kagit || a.kim.localeCompare(b.kim, "tr"));
  return {
    asamalar,
    masada: (sayfa.live ?? []).map((k) => ajanModeli(k, simdi, false)),
    isler: (p.tasks ?? []).map((t) => ({ metin: t.text, durum: IS_DURUMU[t.state] ?? "sirada" })),
    kimler,
  };
}

export function defterModeli(sayfa, tabloKoltugu, simdi) {
  const kagitlar = sayfa.papers ?? [];
  const toplam = Math.max(tabloKoltugu?.sayi ?? kagitlar.length, kagitlar.length);
  return {
    ad: sayfa.project.name,
    tarih: kisaTarih(new Date(simdi * 1000)),
    tanim: sayfa.project.summary,
    ozet: ozetModeli(sayfa, simdi),
    kagitlar: kagitlar.map((k, i) => kagitSayfasi(k, toplam - i, simdi)),
  };
}

export function yapraklar(sayfaSayisi, ikili) {
  const adim = ikili ? 2 : 1;
  const yaprak = [];
  for (let i = 0; i < sayfaSayisi; i += adim) yaprak.push(ikili && i + 1 < sayfaSayisi ? [i, i + 1] : [i]);
  return yaprak;
}
