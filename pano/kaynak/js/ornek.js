// ornek: built-in sample data, its tick script and sample proof images (Task 3).
// Everything here is made up and marked as a sample by the page. Nothing leaves this module except plain values.

const SIRA = ["write", "read", "test", "think"]; // what a working sample agent rotates through
const TIK_DEGISIM = 3; // data (and the mark) changes every 3rd call
const TIK_KAGIT = 6; // a paper is filed every 6th call
const GUN = 86400;

// Phone-screen drawings; ASCII only so btoa is enough. Colours are brand tokens (light values).
// Colour values are written out here: an SVG data URL is drawn on its own and cannot read CSS variables.
const MUREKKEP = "#111416";
const ZEMIN = "#F4F5F3";
const YUZEY = "#FFFFFF";
const CIZGI = "#848B91";

function ekran(parca) {
  const cer = `<rect x="1" y="1" width="88" height="176" fill="${YUZEY}" stroke="${MUREKKEP}" stroke-width="2"/>` +
    `<line x1="38" y1="169" x2="52" y2="169" stroke="${MUREKKEP}" stroke-width="2"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 178" width="180" height="356">` +
    `<rect width="90" height="178" fill="${ZEMIN}"/>${cer}${parca}</svg>`;
}
const k = (x1, y1, x2, y2, w = 2, renk = MUREKKEP) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${renk}" stroke-width="${w}"/>`;
const dolu = `<path d="M12 138H70L78 146V158H12Z" fill="${MUREKKEP}"/>`;

const EKRANLAR = [
  ekran(k(12, 22, 56, 22, 4) + `<circle cx="18" cy="48" r="6" fill="none" stroke="${MUREKKEP}" stroke-width="2"/>` +
    k(32, 48, 74, 48, 1.5, CIZGI) + `<circle cx="18" cy="72" r="6" fill="none" stroke="${MUREKKEP}" stroke-width="2"/>` +
    `<circle cx="18" cy="72" r="2.5" fill="${MUREKKEP}"/>` + k(32, 72, 70, 72) + dolu),
  ekran(k(12, 22, 62, 22, 4) + k(12, 42, 40, 42, 1.5, CIZGI) +
    `<rect x="12" y="48" width="66" height="18" fill="none" stroke="${MUREKKEP}" stroke-width="2"/>` + k(18, 57, 50, 57) +
    `<rect x="12" y="88" width="66" height="18" fill="none" stroke="${CIZGI}" stroke-width="1.5"/>` + dolu),
  ekran(k(12, 22, 48, 22, 4) + k(12, 40, 70, 40, 1.5, CIZGI) +
    [0, 1, 2, 3].map((j) => `<rect x="${12 + j * 17}" y="56" width="13" height="20" fill="none" stroke="${j < 3 ? MUREKKEP : CIZGI}" stroke-width="${j < 3 ? 2 : 1.5}"/>`).join("") + dolu),
  ekran(`<circle cx="45" cy="66" r="22" fill="none" stroke="${MUREKKEP}" stroke-width="4"/>` +
    k(35, 66, 42, 73, 3) + k(42, 73, 56, 59, 3) + k(20, 108, 70, 108, 3) + k(26, 122, 64, 122, 1.5, CIZGI)),
];

function b64(metin) {
  const bayt = new TextEncoder().encode(metin);
  let s = "";
  for (const b of bayt) s += String.fromCharCode(b);
  return btoa(s);
}
const EKRAN_URL = EKRANLAR.map((svg) => `data:image/svg+xml;base64,${b64(svg)}`);

const KANIT = ["9f8e7d6c5b4a3921", "1c2d3e4f5a6b7c8d", "5a4b3c2d1e0f9a8b", "7e6d5c4b3a291807", "3b4c5d6e7f809192", "a1b2c3d4e5f60718"];
const KANIT_URL = new Map(KANIT.map((id, i) => [id, EKRAN_URL[i % EKRAN_URL.length]]));

function kagitNo(slug, n) {
  // Deterministic 16-hex id from a project and a running number.
  let h = 2166136261;
  for (const c of `${slug}:${n}`) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  const a = h.toString(16).padStart(8, "0");
  const b = (Math.imul(h, 2654435761) >>> 0).toString(16).padStart(8, "0");
  return a + b;
}

// Titles of papers the sample files while it runs (no digits: numbers in sentences are words).
const BASLIKLAR = ["Raf sayfasının üst bölümü hazır", "Ödünç defterinin ilk sayfası yazıldı", "Kitap kartları yeniden dizildi", "Sayfa altındaki bağlantılar toparlandı"];

const kanit = (image, text = "", caption = "", mark = null, chosen = false) => ({ image, text, caption, mark, chosen });

export function ornekVeri() {
  const t0 = Date.now() / 1000;
  const durum = { tik: 0, dosyalanan: [] }; // dosyalanan: papers the sample has filed, newest last

  const tabanKitaplik = () => [
    { id: kagitNo("kitaplik", 0), title: "Raf listesi üç adımda hazır", sentence: "Kitap ekleme, rafa koyma ve ödünç verme adımları çalışıyor.", layout: "steps",
      proofs: [kanit(KANIT[0], "", "Kitabı ekle"), kanit(KANIT[1], "", "Rafı seç"), kanit(KANIT[2], "", "Ödünç ver")],
      finished: t0 - 2 * 3600, family: "claude", agent: "claude", try_link: "https://example.com/kitaplik/deneme", try_text: "Kendin dene: raf listesini aç" },
    { id: kagitNo("kitaplik", 1), title: "Arama kutusu yazıldı", sentence: "Başlığın bir parçasını yazınca kitaplar süzülüyor; bulunan yer işaretli.", layout: "side",
      proofs: [kanit(KANIT[3], "Aranan söz: sessiz", "Arama sonucu", { x: 20, y: 50, w: 60, h: 20 })],
      finished: t0 - GUN - 3 * 3600, family: "gemini", agent: "gemini", try_link: "", try_text: "" },
    { id: kagitNo("kitaplik", 2), title: "Sayfa metinleri gözden geçirildi", sentence: "Düğme ve başlık yazıları sadeleştirildi; ekran görüntüsü gerekmedi.", layout: "side",
      proofs: [kanit(null, "Eski: Gönder. Yeni: Kaydet.", "")],
      finished: t0 - 2 * GUN, family: "claude", agent: "claude", try_link: "", try_text: "" },
  ];
  const tabanFirin = () => [
    { id: kagitNo("firin", 0), title: "Üç ana sayfa düzeninden biri seçildi", sentence: "Üç düzen çizildi; ortadaki seçildi.", layout: "options",
      proofs: [kanit(KANIT[0], "", "Birinci düzen"), kanit(KANIT[1], "", "İkinci düzen", null, true), kanit(KANIT[2], "", "Üçüncü düzen")],
      finished: t0 - 5 * 3600, family: "gemini", agent: "gemini", try_link: "https://example.com/firin/duzenler", try_text: "Kendin dene: düzenleri gör" },
  ];
  const tabanBisiklet = () => [
    { id: kagitNo("bisiklet", 0), title: "Üyelik formu yazıldı", sentence: "Form kayıt alıyor; deneme kaydı yapılmadı, ekran görüntüsü yok.", layout: "side",
      proofs: [], finished: t0 - 3 * GUN, family: "claude", agent: "claude", try_link: "", try_text: "" },
  ];

  const kagitlar = (slug, taban) => {
    const dosya = slug === "kitaplik" ? durum.dosyalanan.slice().reverse() : [];
    return [...dosya, ...taban()];
  };

  const SAYFALAR = {
    kitaplik: {
      adlar: { name: "Kitaplık", summary: "Evdeki kitapları listeleyen, ödünç verileni not eden küçük bir site.", stages: ["Fikir", "Taslak", "Yapım", "Deneme", "Yayın"], current: 2 },
      tasks: [{ text: "Arama kutusu", state: "done" }, { text: "Raf sayfası", state: "doing" }, { text: "Ödünç defteri", state: "todo" }],
      taban: tabanKitaplik, helps: { claude: 2, gemini: 1 },
    },
    firin: {
      adlar: { name: "Fırın sitesi", summary: "Mahalle fırınının ürünleri ve çalışma saatleri.", stages: ["Fikir", "Taslak", "Yapım", "Yayın"], current: 1 },
      tasks: [{ text: "Ana sayfa düzeni", state: "doing" }, { text: "Ürün listesi", state: "todo" }, { text: "Çalışma saatleri", state: "done" }],
      taban: tabanFirin, helps: { gemini: 1 },
    },
    bisiklet: {
      adlar: { name: "Bisiklet kulübü", summary: "Hafta sonu sürüşleri için üyelik ve duyuru sayfası.", stages: ["Taslak", "Yapım", "Yayın"], current: 0 },
      tasks: [{ text: "Üyelik formu", state: "done" }, { text: "Sürüş takvimi", state: "todo" }],
      taban: tabanBisiklet, helps: {},
    },
    butce: {
      adlar: { name: "Ev bütçesi", summary: "Aylık gelir ve gider tablosu.", stages: [], current: null },
      tasks: [], taban: () => [], helps: {},
    },
  };

  // Archived projects: quiet pages in the same shape, nothing live, everything done.
  const ARSIV = {
    "eski-1": { name: "Eski defter", summary: "Eskiden tutulan ders notları.", tasks: ["Not başlıkları", "Dizin sayfası"], gun: 40, kagit: "Dizin sayfası yazıldı" },
    "eski-2": { name: "Eski not defteri", summary: "Kapanmış bir not alma denemesi.", tasks: ["Not ekleme", "Silme düğmesi", "Arama"], gun: 55, kagit: null },
    "eski-3": { name: "Eski plan", summary: "Tamamlanmış bir gezi planı.", tasks: ["Durak listesi"], gun: 70, kagit: "Durak listesi toplandı" },
    "eski-4": { name: "Eski liste", summary: "Bitmiş bir alışveriş listesi sayfası.", tasks: ["Liste ekranı", "Üstünü çizme"], gun: 90, kagit: null },
  };
  function arsivSayfasi(slug) {
    const a = ARSIV[slug];
    const bitis = t0 - a.gun * GUN;
    const papers = a.kagit ? [{
      id: kagitNo(slug, 0), title: a.kagit, sentence: "Örnek veri: bu kâğıt eski bir projeden.", layout: "side", proofs: [],
      finished: bitis, family: "claude", agent: "claude", try_link: "", try_text: "",
    }] : [];
    return {
      project: { slug, name: a.name, summary: a.summary, stages: [], current: null,
        tasks: a.tasks.map((text) => ({ text, state: "done" })), updated: bitis, workers: papers.length ? { claude: { papers: papers.length, helps: 0 } } : {} },
      live: [],
      papers,
    };
  }

  const surum = () => Math.floor(durum.tik / TIK_DEGISIM);
  const nokta = (ofset) => SIRA[(surum() + ofset) % SIRA.length];
  const kitaplikSayisi = () => tabanKitaplik().length + durum.dosyalanan.length;

  function canli(simdi) {
    const kitaplikKagit = kagitNo("kitaplik", kitaplikSayisi());
    return {
      kitaplik: [{ paper: kitaplikKagit, family: "claude", agent: "claude", kind: nokta(0), state: "working", topic: "Raf sayfasını yazıyor",
        since: t0 - 600, touched: simdi - 4, question: "", asked: 0, helpers: ["gemini"] },
      // a second agent at the same project, so the sample shows stacked agents; its paper keeps one id for good
      { paper: kagitNo("kitaplik-okur", 0), family: "gemini", agent: "gemini", kind: "read", state: "working", topic: "Kitap kartlarını okuyor",
        since: t0 - 420, touched: simdi - 5, question: "", asked: 0, helpers: [] }],
      firin: [{ paper: kagitNo("firin", 1), family: "claude", agent: "claude", kind: "think", state: "waiting", topic: "Ana sayfa fotoğrafı",
        since: t0 - 1500, touched: t0 - 1200, question: "Ana sayfadaki fotoğrafı hangisinden alayım?", asked: t0 - 1200, helpers: [] }],
      bisiklet: [{ paper: kagitNo("bisiklet", 1), family: "gemini", agent: "gemini", kind: nokta(1), state: "working", topic: "Sürüş takvimine bakıyor",
        since: t0 - 300, touched: simdi - 6, question: "", asked: 0, helpers: [] }],
      butce: [],
    };
  }

  const degisim = {
    kitaplik: (simdi) => simdi - 30,
    firin: () => t0 - 1200,
    bisiklet: (simdi) => simdi - 200,
    butce: () => t0 - 3 * GUN,
  };

  function proje(slug, simdi) {
    const s = SAYFALAR[slug];
    return { slug, name: s.adlar.name, summary: s.adlar.summary, stages: [...s.adlar.stages], current: s.adlar.current };
  }

  function tablo(simdi) {
    const live = canli(simdi);
    const sira = ["firin", "kitaplik", "bisiklet", "butce"]; // waiting first, then working, then quiet
    const sayilar = { kitaplik: kitaplikSayisi(), firin: tabanFirin().length, bisiklet: tabanBisiklet().length, butce: 0 };
    return {
      mark: `o${surum()}`, changed: true, now: simdi,
      projects: sira.map((slug) => ({ ...proje(slug, simdi), papers: sayilar[slug], changed: degisim[slug](simdi), live: live[slug] })),
      archive: Object.entries(ARSIV).map(([slug, a]) => ({ slug, name: a.name })),
    };
  }

  function ilerle(simdi) {
    durum.tik += 1;
    if (durum.tik % TIK_KAGIT === 0) {
      const n = tabanKitaplik().length + durum.dosyalanan.length;
      const sekil = ["side", "steps", "options"][n % 3];
      const baslik = BASLIKLAR[durum.dosyalanan.length % BASLIKLAR.length];
      const kanitlar = sekil === "side" ? [kanit(KANIT[n % KANIT.length], "", "Yeni sayfa")]
        : [kanit(KANIT[n % KANIT.length], "", "Birinci"), kanit(KANIT[(n + 1) % KANIT.length], "", "İkinci", null, sekil === "options")];
      durum.dosyalanan.push({
        id: kagitNo("kitaplik", n), title: baslik, sentence: "Örnek veri: bu kâğıt kendiliğinden eklendi.",
        layout: sekil, proofs: kanitlar, finished: simdi, family: "claude", agent: "claude", try_link: "", try_text: "",
      });
    }
  }

  return {
    get tik() { return durum.tik; },
    anlik(since) {
      const simdi = Date.now() / 1000;
      ilerle(simdi);
      const isaret = `o${surum()}`;
      if (since === isaret) return { mark: isaret, changed: false };
      return tablo(simdi);
    },
    sayfa(slug) {
      if (Object.hasOwn(ARSIV, slug)) return arsivSayfasi(slug);
      const s = SAYFALAR[slug];
      if (!s) return { error: "no such project" };
      const simdi = Date.now() / 1000;
      const papers = kagitlar(slug, s.taban);
      const calisanlar = {};
      for (const p of papers) calisanlar[p.family] = { papers: (calisanlar[p.family]?.papers ?? 0) + 1, helps: 0 };
      for (const [aile, n] of Object.entries(s.helps)) calisanlar[aile] = { papers: calisanlar[aile]?.papers ?? 0, helps: n };
      return {
        project: { ...proje(slug, simdi), tasks: s.tasks.map((x) => ({ ...x })), updated: degisim[slug](simdi), workers: calisanlar },
        live: canli(simdi)[slug],
        papers: papers.map((p) => ({ ...p, proofs: p.proofs.map((x) => ({ ...x })) })),
      };
    },
    kanit(id) {
      return KANIT_URL.get(id) ?? null;
    },
  };
}
