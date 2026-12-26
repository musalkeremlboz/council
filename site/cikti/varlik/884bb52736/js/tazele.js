// A page embedded in Notion stays open for days. When the site has been published anew it loads itself again, so nobody looks
// at an old one: the files of every version lie under a name of their own, and the page says which that is.
export const surum = (yazi) => /varlik\/([0-9a-f]{10})\//.exec(yazi)?.[1] || "";

/** `bos` says whether nothing would be lost by loading again now. */
export function tazele(bos = () => true, her = 600000) {
  const bu = surum(import.meta.url);
  let son = Date.now();
  async function bak() {
    if (!bu || document.hidden) return;
    son = Date.now();
    try {
      const r = await fetch(location.pathname, { cache: "no-cache", credentials: "omit" }), y = r.ok ? surum(await r.text()) : "";
      if (y && y !== bu && bos()) location.reload();
    } catch { /* no connection: the next look finds out */ }
  }
  setInterval(bak, her);
  document.addEventListener("visibilitychange", () => { if (Date.now() - son > 60000) bak(); });
}
