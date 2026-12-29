// Every tracker has its own colour, wherever it is listed. It does not depend on which others are there.

/**
 * As far from each other as so many can be, and from the colours of the other tags; all can be read on the dark
 * cards. Still, some are alike, so the name is always written out.
 */
const COLOURS: Record<string, string> = {
  nCore: "#1f98ed",
  HunTorrent: "#f15fd4",
  BitHUmen: "#ccb6e5",
  iNSANE: "#f99532",
  "Majompar\u00e1d\u00e9": "#ada3ff",
  FileList: "#d86bf8",
  IPTorrents: "#a1d378",
};

/** The one that is not listed here stays grey. */
export function trackerColour(name: string): { color?: string } {
  const color = COLOURS[name];
  return color ? { color } : {};
}
