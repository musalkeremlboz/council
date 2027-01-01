// To an agent, about what waits for the owner: a task is touched, and one of three questions or their own.
import { sohbet } from "./sohbet.js";

export const sahne = (p) => sohbet(p, { renk: "turuncu", sinif: "sorsoz", ipucu: "Bir iş seç ya da doğrudan sor", ornek: (is) => (is ? ["Bu iş ne, şu an ne durumda?", "Bunu nasıl yapacağım?", "İlk adım ne?"] : []) });
