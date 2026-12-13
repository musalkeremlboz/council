// metin: every Turkish string and the word, number and date helpers (Task 2).
// All fixed text of the page lives in METIN; later modules reference it by path.

function dondur(o) {
  for (const v of Object.values(o)) if (v && typeof v === "object") dondur(v);
  return Object.freeze(o);
}

export const METIN = dondur({
  gun: {
    bekleniyor: "Bağlantı bekleniyor",
    sonGuncelleme: "son güncelleme",
    bayat: { bagliDegil: "COUNCIL bağlı değil", izin: "izin verilmedi", yenidenGiris: "yeniden giriş yap", izinYok: "izin kapalı" },
    kimseYok: "masada kimse çalışmıyor",
    ajanCalisiyor: "ajan çalışıyor",
    soruBekliyor: "soru seni bekliyor",
  },
  is: {
    think: "düşünüyor",
    read: "okuyor",
    search: "arıyor",
    write: "yazıyor",
    run: "çalıştırıyor",
    test: "deniyor",
    draw: "çiziyor",
    delegate: "yardımcıya veriyor",
    stopped: "durdu",
    waiting: "bekliyor",
    bilinmeyen: "çalışıyor",
  },
  aile: {
    claude: "Claude",
    gemini: "Gemini",
    diger: "Ajan",
  },
  durum: {
    calisiyor: "çalışıyor",
    bekliyor: "bekliyor",
    durdu: "durdu",
    sessiz: "sessiz",
  },
  masa: {
    kimseYok: "masada kimse yok",
    buradayiz: "buradayız",
    kagit: "kâğıt",
    sessizSonIs: "sessiz · son iş",
    dakikadir: "dakikadır",
    yardimci: "yardımcı",
    veYardimci: "ve bir yardımcı",
    veProje: "ve",
    projeDaha: "proje daha",
    veBirProjeDaha: "ve bir proje daha",
    baslik: "Pano",
    proje: "proje",
    adim: "adım",
    adimin: "adımın",
    adimYok: "Süren iş, adımı yazılmamış",
    bitti: "bitti",
    kagitEtiket: "kâğıdı",
    defteriAc: "defterini aç",
    duzenSifirla: "düzeni sıfırla",
    tasiIpucu: "Taşımak için tut ve çek; klavyede Alt ve oklar",
  },
  soru: {
    etiket: "Seni bekleyen soru",
    yanit: "yanıtını bekliyor",
    birDaha: "bir soru daha",
    ikiDaha: "iki soru daha",
    daha: "soru daha",
  },
  arsiv: {
    eskiProje: "eski proje",
    eskiProjeler: "eski projeler",
    veProje: "ve",
    projeDaha: "proje daha",
    baslik: "Eski defterler",
  },
  defter: {
    acilamadi: "Defter şu an açılamadı; biraz sonra yeniden dene.",
    neredeyiz: "Neredeyiz",
    suAnMasada: "Şu an masada",
    kalanIsler: "Kalan işler",
    kimCalisti: "Kim çalıştı",
    kagit: "Kâğıt",
    kanit: "kanıt",
    bitti: "Bitti",
    yapiliyor: "yapılıyor",
    goruntuYok: "bu işin görüntüsü yok",
    secildi: "seçildi",
    goruntuAcilamadi: "görüntü açılamadı",
    adimYok: "Bu projenin adımları yazılmadı",
    kalanYok: "kalan iş yazılmadı",
    yardimciOnek: "yardımcı olarak",
    yardimciSon: "kez",
    onceki: "Önceki",
    sonraki: "Sonraki",
    kapat: "Kapat",
    kendinDene: "Kendin dene",
    kagitYok: "henüz biten kâğıt yok",
    yukleniyor: "görüntü getiriliyor",
    defter: "Defter",
    ozet: "özet",
    sirada: "sırada",
    yaprak: "Yaprak",
    kanitAlt: "kanıt görüntüsü",
  },
  kanit: {
    buyut: "görüntüyü büyüt",
    kucult: "görüntüyü kapat",
  },
  hata: {
    yok: "Bu görünümde COUNCIL'a ulaşılamıyor; gördüğün örnek veri. Gerçek pano için sayfayı Claude'da aç.",
    bagliDegil: "COUNCIL bağlı değil. Claude'un ayarlarında Bağlayıcılar bölümünden COUNCIL'ı bağla, sonra sayfayı yenile.",
    izin: "Bu sayfanın COUNCIL'a bakmasına henüz izin verilmedi. Aşağıdaki düğmeyle izin ver.",
    yenidenGiris: "COUNCIL'ın oturumu kapanmış. Claude'un ayarlarında Bağlayıcılar bölümünden COUNCIL'a yeniden giriş yap.",
    gecici: "COUNCIL'a şu an ulaşılamıyor. Birazdan kendiliğinden yeniden denenecek.",
    kapali: "Pano sunucuda kapalı ya da yanıt vermiyor. Bir ajana panoyu açmasını söyle.",
    izinYok: "Bu sayfanın COUNCIL'a bakması kapalı ya da kaldırılmış. Claude'da sayfanın bağlantı iznini yeniden aç.",
    izinDugme: "İzin ver",
    buyuk: "Bu görüntü çok büyük olduğu için açılamadı.",
  },
  ornek: {
    isaret: "Örnek veri",
  },
  uygulama: {
    kur: "Uygulama olarak kur",
    ac: "Uygulamayı aç",
  },
});

const BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"];
const ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"];

export function sayiYazi(n) {
  if (n === 0) return "hiç";
  if (!Number.isInteger(n) || n < 0 || n > 99) return String(n);
  const on = Math.floor(n / 10);
  const bir = n % 10;
  return [ONLAR[on], BIRLER[bir]].filter(Boolean).join(" ");
}

export function sure(saniye) {
  if (!(saniye >= 60)) return null;
  const dk = Math.floor(saniye / 60);
  if (dk < 60) return { sayi: dk, birim: "dakika" };
  const sa = Math.floor(dk / 60);
  if (sa < 24) return { sayi: sa, birim: "saat" };
  const gun = Math.floor(sa / 24);
  if (gun < 14) return { sayi: gun, birim: "gün" };
  return { sayi: Math.floor(gun / 7), birim: "hafta" };
}

const EK = { dakika: "dakikadır", saat: "saattir", gün: "gündür", hafta: "haftadır" };

export function sureDir(saniye) {
  const s = sure(saniye);
  return s ? `${sayiYazi(s.sayi)} ${EK[s.birim]}` : "az önce";
}

export function sureOnce(saniye) {
  const s = sure(saniye);
  return s ? `${sayiYazi(s.sayi)} ${s.birim} önce` : "az önce";
}

const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const GUNLER = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];

export function kisaTarih(tarih) {
  return `${tarih.getDate()} ${AYLAR[tarih.getMonth()]}`;
}

export function gunAdi(tarih) {
  return `${kisaTarih(tarih)} ${GUNLER[tarih.getDay()]}`;
}

function gunBasi(d) {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
}

function gunKusagi(saat24) {
  if (saat24 >= 5 && saat24 < 11) return "sabah";
  if (saat24 >= 11 && saat24 < 15) return "öğlen";
  if (saat24 >= 15 && saat24 < 21) return "akşam";
  return "gece";
}

export function kagitZamani(ts, simdi) {
  const d = new Date(ts * 1000);
  const bugun = new Date(simdi * 1000);
  const fark = Math.round((gunBasi(bugun) - gunBasi(d)) / 86400000);
  if (fark === 0) return `bugün ${gunKusagi(d.getHours())}`;
  if (fark === 1) return `dün ${gunKusagi(d.getHours())}`;
  return kisaTarih(d);
}

export function saat(ts) {
  const d = new Date(ts * 1000);
  return `${d.getHours()}.${String(d.getMinutes()).padStart(2, "0")}`;
}

export function isSozu(kind, state) {
  if (kind === "stopped" || state === "stopped") return METIN.is.stopped;
  if (state === "waiting") return METIN.is.waiting;
  if (kind !== "waiting" && Object.hasOwn(METIN.is, kind) && !["bilinmeyen", "stopped", "waiting"].includes(kind)) return METIN.is[kind];
  return METIN.is.bilinmeyen;
}

const SIRALI_BIR = ["", "birincisi", "ikincisi", "üçüncüsü", "dördüncüsü", "beşincisi", "altıncısı", "yedincisi", "sekizincisi", "dokuzuncusu"];
const SIRALI_ON = ["", "onuncusu", "yirmincisi", "otuzuncusu", "kırkıncısı", "ellincisi", "altmışıncısı", "yetmişincisi", "seksenincisi", "doksanıncısı"];

// "dördüncüsü" for 4, "on ikincisi" for 12 (as in "yedi adımın dördüncüsü").
export function siraSozu(n) {
  if (!Number.isInteger(n) || n < 1 || n > 99) return `${n}.`;
  const on = Math.floor(n / 10);
  const bir = n % 10;
  if (bir === 0) return SIRALI_ON[on];
  return [on ? ONLAR[on] : "", SIRALI_BIR[bir]].filter(Boolean).join(" ");
}

export function aileAdi(family) {
  if (family === "claude") return METIN.aile.claude;
  if (family === "gemini") return METIN.aile.gemini;
  return METIN.aile.diger;
}

export function kimAdi(kayit) {
  const ad = String(kayit?.agent ?? "").trim();
  const aile = String(kayit?.family ?? "");
  if (ad && ad.toLocaleLowerCase("tr") !== aile.toLocaleLowerCase("tr")) {
    return ad.charAt(0).toLocaleUpperCase("tr") + ad.slice(1);
  }
  return aileAdi(aile);
}

export function gunSatiri({ calisan, soru }) {
  const parcalar = [];
  if (calisan > 0) parcalar.push(`${sayiYazi(calisan)} ${METIN.gun.ajanCalisiyor}`);
  if (soru > 0) parcalar.push(`${sayiYazi(soru)} ${METIN.gun.soruBekliyor}`);
  return parcalar.length ? parcalar.join(", ") : METIN.gun.kimseYok;
}

const KACIS = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export function kac(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => KACIS[c]);
}
