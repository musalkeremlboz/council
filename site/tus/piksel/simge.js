// Small pictures of 12 by 12 squares for the names over the panels: "o" is lit, "#" the thing itself, "x" its shaded side.
const SVG = "http://www.w3.org/2000/svg";
export const RESIM = {
  damla: ".....o#.....|.....o#.....|....o##x....|....o##x....|...o####x...|..oo#####x..|.oo######xx.|.oo######xx.|.o#######xx.|.o#######xx.|..######xx..|...xxxxxx...",
  ay: "....o##.....|..oo#.......|.oo#........|.o##........|o###........|o###........|o###........|o####......x|.o####...##x|.o########x.|..#######x..|....xxxx....",
  oyun: "............|............|..oo#..##x..|.o########x.|o##.####o##x|o#...##o#o#x|o##.####o##x|o##########x|o##xx..xx##x|o#x......x#x|.x........x.|............",
  kitap: "............|.ooo#..#ooo.|o####xx####x|o#..#xx#..#x|o####xx####x|o#..#xx#..#x|o####xx####x|o#..#xx#..#x|o####xx####x|o####xx####x|.xxxx##xxxx.|.....xx.....",
  hedef: "....oooo....|..oo....##..|.o........#.|.o..oo##..#.|o..o....#..x|o..o.o#.#..x|o..#.#x.x..x|o..#....x..x|.#..##xx..x.|.#........x.|..##....xx..|....xxxx....",
  saat: "....oooo....|..oo####xx..|.o###..###x.|.o###..###x.|o####..####x|o####..####x|o####....##x|o######..##x|.o########x.|.o########x.|..xx####xx..|....xxxx....",
  oynat: "....oooo....|..oo####xx..|.o########x.|.o##.#####x.|o###...####x|o###.....##x|o###.....##x|o###...####x|.o##.#####x.|.o########x.|..xx####xx..|....xxxx....",
  bayrak: ".oo.........|.o#ooo......|.o######oo#.|.o#########.|.o########x.|.o#######x..|.o########x.|.o##xx####x.|.o#...xxxxx.|.o#.........|.o#.........|.xx.........",
  takvim: "..o#....o#..|.oo#oooo##x.|o##########x|o##########x|............|o##########x|o#..#..#..#x|o##########x|o#..#..#..#x|o##########x|.xxxxxxxxxx.|............",
  pasta: "...o..o..o..|...#..#..#..|...x..x..x..|.oooooooooo.|o##########x|o#.##.##.##x|............|o##########x|o##########x|o##########x|xxxxxxxxxxxx|............",
  sikke: "............|..ooooo.....|.o#####x....|.xxxxxxx....|.o#####x....|.xxxxxooooo.|.o##.o#####x|.xxx.xxxxxxx|.o##.o#####x|.xxx.xxxxxxx|............|............",
  kart: "............|............|.oooooooooo.|o##########x|............|............|o##########x|o##########x|o#...###..#x|o##########x|.xxxxxxxxxx.|............",
  sepet: "............|oo..........|.o#.........|.o#oooooooo.|.o#########x|..#########x|..o#######x.|..o#######x.|...xxxxxxx..|............|...o#...o#..|...xx...xx..",
  halter: "............|............|..o#....o#..|.oo#....o#x.|.oo#....o#x.|oo##oooo##xx|o###xxxx##xx|.o##....##x.|.o#x....#xx.|..xx....xx..|............|............",
  tabela: ".....o#.....|..ooooooo#..|..o#######x.|..o########x|..o#######x.|..xxxxxxxx..|.....o#.....|..ooooooo...|.o#######x..|o########x..|.xxxxxxxxx..|.....xx.....",
  kalp: "............|..oo#..##x..|.oo###x###x.|oo#########x|o##########x|o##########x|.o########x.|..o######x..|...o####x...|....o##x....|.....xx.....|............",
  kitaplar: "............|..oooooooo..|.o#.#######x|.xxxxxxxxxx.|ooooooooo#..|o########.#x|.xxxxxxxxxx.|..oooooooo..|.o#.#######x|.xxxxxxxxxx.|............|............",
  film: "........ooo.|...ooo##..##|ooo..##xxx..|##xxx.......|oooooooooooo|o..##..##..x|o##########x|o##########x|o##########x|o##########x|xxxxxxxxxxxx|............",
  kulaklik: "....oooo....|..oo####xx..|.o#......#x.|.o........x.|o#........#x|o#........#x|oo#......o#x|o##x....o##x|o##x....o##x|o##x....o##x|.xx......xx.|............",
  geri: "............|....o.......|...o#.......|..o#####x...|.o########x.|..#######xx.|...##....#x.|....#....#x.|........##x.|.....o###x..|....xxxxx...|............",
  kep: "............|.....oo.....|...oo##oo...|.oo######oo.|o##########x|.xx######xx.|..o#xxxx#x.#|..o######x.#|..o######x.#|...xxxxxx..#|..........##|............",
  yapilacak: "..oooooooo..|.o########x.|.xxxxxxxxxx.|..o######x..|..o#....#x..|..o######x..|..o#...##x..|..o######x..|..o#.....x..|.o########x.|.xxxxxxxxxx.|............",
  kumsaati: "..oooooooo..|..xxxxxxxx..|..o......x..|..o######x..|...o####x...|....o##x....|....o.#x....|...o..#.x...|..o..##..x..|..o######x..|.oooooooooo.|.xxxxxxxxxx.",
  gunes: ".....o#.....|.o...o#...#x|..o......#x.|....oo##....|...o####x...|oo.o####x.##|...o####x...|....##xx....|..o......x..|.o...o#...#.|.....o#.....|............",
  defterim: "..........oo|.........o#x|.oooooo.o#x.|o#####oo#x#x|o#....o#x.#x|o#####o##.#x|o#...x#x..#x|o#########.x|o#....##..#x|o##########x|xxxxxxxxxxxx|............",
  cubuk: "............|..oo........|..##...oo...|..##...##...|..##...##.oo|..##.oo##.##|..##.##.#.##|..##.##.#.##|..##.##.#.##|oooooooooooo|xxxxxxxxxxxx|............",
  zincir: "..oooo......|.o#..#x.....|.o....x.....|.o....#oo...|.o#..#o..x..|..xxxo#..#x.|....o#xxx...|.....o#..#x.|.....o....x.|.....o....x.|......##xx..|............",
};

/** One of them as an element; its three inks come from the page's style. */
export function simge(ad) {
  const s = document.createElementNS(SVG, "svg");
  for (const [k, v] of [["viewBox", "0 0 12 12"], ["class", "sim"], ["aria-hidden", "true"], ["shape-rendering", "crispEdges"]]) s.setAttribute(k, v);
  for (const c of "o#x") {
    const yol = document.createElementNS(SVG, "path");
    yol.setAttribute("class", { o: "acik", "#": "orta", x: "koyu" }[c]);
    yol.setAttribute("d", RESIM[ad].split("|").flatMap((r, y) => [...r.matchAll(c === "#" ? /#+/g : c === "o" ? /o+/g : /x+/g)].map((m) => `M${m.index} ${y}h${m[0].length}v1h-${m[0].length}z`)).join(""));
    s.append(yol);
  }
  return s;
}
