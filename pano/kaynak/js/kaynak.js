// kaynak: the adapter - live source, sample source, error mapping, timeout, proof cache.
// The page reads one server and calls two read-only tools; it never writes.
export const SUNUCU = "COUNCIL";
export const OKUMA_ARACI = "council_board_read";
export const KANIT_ARACI = "council_board_proof";
export const ZAMAN_ASIMI = 20000;
export const KANIT_SAKLA = 40;

export class KaynakHatasi extends Error {
  constructor(durum, mesaj) {
    super(mesaj ?? durum);
    this.name = "KaynakHatasi";
    this.durum = durum;
  }
}

const KOD_DURUMU = {
  not_granted: "izinYok", capability_disabled: "izinYok", capability_removed: "izinYok", held_export: "izinYok",
  server_not_connected: "bagliDegil", server_not_found: "bagliDegil", selection_required: "bagliDegil",
  not_in_manifest: "izin", approval_required: "izin", blocked_by_policy: "izin", consent_required: "izin",
  needs_reauth: "yenidenGiris",
  tool_error: "kapali",
  response_too_large: "buyuk",
};

export function hataDurumu(err) {
  if (err instanceof KaynakHatasi) return err.durum;
  const kod = err && typeof err === "object" ? err.code : undefined;
  return (typeof kod === "string" && Object.hasOwn(KOD_DURUMU, kod) && KOD_DURUMU[kod]) || "gecici";
}

export function zamanAsimi(soz, ms) {
  return new Promise((coz, red) => {
    const sayac = setTimeout(() => red({ code: "sayfa_zaman_asimi", message: "no answer in time" }), ms);
    Promise.resolve(soz).then(
      (v) => { clearTimeout(sayac); coz(v); },
      (e) => { clearTimeout(sayac); red(e); },
    );
  });
}

function hataya(err) {
  if (err instanceof KaynakHatasi) return err;
  const mesaj = err && typeof err === "object" && typeof err.message === "string" ? err.message : String(err);
  return new KaynakHatasi(hataDurumu(err), mesaj);
}

// A payload that says `error`: the board being off or unavailable on the server is its own state.
function yukHatasi(metin) {
  const kapali = /unavailable|\boff\b|disabled|not enabled/i.test(metin);
  return new KaynakHatasi(kapali ? "kapali" : "gecici", metin);
}

function yukAl(sonuc) {
  const nesne = (x) => (x && typeof x === "object" && !Array.isArray(x) ? x : null);
  let yuk = nesne(sonuc?.payload) ?? nesne(sonuc?.structuredContent);
  if (!yuk) {
    const blok = Array.isArray(sonuc?.content) ? sonuc.content[0] : undefined;
    if (blok && blok.type === "text" && typeof blok.text === "string") {
      try { yuk = nesne(JSON.parse(blok.text)); } catch { yuk = null; }
    }
  }
  if (!yuk || typeof yuk !== "object") throw new KaynakHatasi("gecici", "empty answer");
  if (yuk.error !== undefined) throw yukHatasi(String(yuk.error));
  return yuk;
}

export function baglantiKaynagi(mcp) {
  const oku = async (girdi) => {
    try {
      return yukAl(await zamanAsimi(mcp.callTool(SUNUCU, OKUMA_ARACI, girdi, { cache: false }), ZAMAN_ASIMI));
    } catch (e) {
      throw hataya(e);
    }
  };
  const saklanan = new Map(); // proof id -> data URL, oldest first
  const basarisiz = new Map(); // proof id -> first state, only for permanent failures (too large, missing, not an image)
  const yolda = new Map();

  const kanitIste = async (id) => {
    let sonuc;
    try {
      sonuc = await zamanAsimi(mcp.callTool(SUNUCU, KANIT_ARACI, { id }, { cache: false }), ZAMAN_ASIMI);
    } catch (e) {
      throw hataya(e);
    }
    const blok = Array.isArray(sonuc?.content) ? sonuc.content.find((b) => b && b.type === "image" && b.data && typeof b.mimeType === "string" && b.mimeType.startsWith("image/")) : undefined;
    if (!blok) throw new KaynakHatasi("buyuk", "no image in the answer");
    return `data:${blok.mimeType};base64,${blok.data}`;
  };

  return {
    tur: "baglanti",
    anlik: (since) => oku(since ? { since } : {}),
    sayfa: (slug) => oku({ project: slug }),
    async kanit(id) {
      if (basarisiz.has(id)) throw new KaynakHatasi(basarisiz.get(id), "proof failed before");
      if (saklanan.has(id)) {
        const url = saklanan.get(id);
        saklanan.delete(id);
        saklanan.set(id, url);
        return url;
      }
      if (!yolda.has(id)) {
        yolda.set(id, kanitIste(id).then(
          (url) => {
            yolda.delete(id);
            saklanan.set(id, url);
            while (saklanan.size > KANIT_SAKLA) saklanan.delete(saklanan.keys().next().value);
            return url;
          },
          (e) => {
            yolda.delete(id);
            // "no such proof" stays missing; the board being off for a moment does not.
            if (e.durum === "buyuk" || /no such proof/i.test(e.message)) basarisiz.set(id, e.durum);
            throw e;
          },
        ));
      }
      return yolda.get(id);
    },
  };
}

export function ornekKaynagi(ornek) {
  const sar = async (is) => {
    try { return is(); } catch (e) { throw hataya(e); }
  };
  return {
    tur: "ornek",
    anlik: (since) => sar(() => ornek.anlik(since)),
    sayfa: (slug) => sar(() => {
      const s = ornek.sayfa(slug);
      if (s && s.error) throw yukHatasi(String(s.error));
      return s;
    }),
    kanit: (id) => sar(() => {
      const url = ornek.kanit(id);
      if (!url) throw new KaynakHatasi("buyuk", "no such proof");
      return url;
    }),
  };
}

// Milliseconds between reads; null while the page is hidden.
export function bekleme({ calisanVar, sonDegisim, simdi, gizli }) {
  if (gizli) return null;
  return calisanVar || simdi - sonDegisim < 120 ? 4000 : 20000;
}
