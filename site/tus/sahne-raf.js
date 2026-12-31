// To the agent that keeps the shelves: what to put on them.
import { sohbet } from "./sohbet.js";

export const sahne = (p) => sohbet(p, { renk: "mor", sinif: "rafsoz", ipucu: "Hangi eseri ekleyeyim?", ornek: () => ["Dune kitabını sıraya ekle", "Severance dizisini izleyeceklerime ekle", "Hades II oyununu istek listeme ekle"] });
