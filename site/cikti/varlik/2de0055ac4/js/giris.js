// The one script of the small widgets' page: the look first (tema.js), then the widget in it.
import { hazirla } from "./tema.js";

hazirla("wcss").then(async (t) => {
  if (t.ek) (await import("./kabuk.js")).ekle(await import(t.ek));
  await import(t.kendi ? `${t.kendi}widget.js` : "./widget.js");
});
