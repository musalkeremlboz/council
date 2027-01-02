// Panels on one page talk to each other: a task that waits for the owner is handed to the talk with the agents (sahne-ajan.js).
const ac = () => new BroadcastChannel("council-sor");

/** Hands a task over; true when a talk on the page has taken it. */
export const sorulsun = (is) => new Promise((tamam) => {
  let k = null;
  const bitti = (oldu) => { k?.close(); tamam(oldu); };
  try { k = ac(); } catch { return tamam(false); }
  k.onmessage = (e) => { if (e.data?.aldi === is) bitti(true); };
  k.postMessage({ sor: is });
  setTimeout(() => bitti(false), 700);
});
/** `al(task)` says whether it knows the task. */
export function dinle(al) {
  try { const k = ac(); k.onmessage = (e) => { const is = e.data?.sor; if (typeof is === "string" && al(is)) k.postMessage({ aldi: is }); }; } catch { /* the task can be named in words */ }
}
/** The button of a task, which says what became of it. */
export async function soran(b, is) {
  const yazi = b.textContent;
  b.textContent = await sorulsun(is) ? "Sohbette" : "Sohbet kapalı";
  setTimeout(() => { b.textContent = yazi; }, 2600);
}
