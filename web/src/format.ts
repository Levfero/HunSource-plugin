import { locale, t } from "./language";

const RELATIVE = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
const CLOCK = new Intl.DateTimeFormat(locale, {
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});
const MOMENT: Intl.DateTimeFormatOptions = {
  month: "short",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
};
const PERIODS: ["day" | "hour" | "minute", number][] = [
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];
const SIZES: [string, number][] = [
  ["TiB", 1024 ** 4],
  ["GiB", 1024 ** 3],
  ["MiB", 1024 ** 2],
];

/** E.g. `1,5 GiB`. */
export function size(bytes: number): string {
  const [unit, factor] = SIZES.find(([, factor]) => bytes >= factor) ?? ["KiB", 1024];
  return `${(bytes / factor).toLocaleString(locale, { maximumFractionDigits: 1 })} ${unit}`;
}

/** E.g. `3 órával ezelőtt`. */
export function ago(time: string, now = Date.now()): string {
  const seconds = (now - new Date(time).getTime()) / 1000;
  const period = PERIODS.find(([, length]) => seconds >= length);
  return period ? RELATIVE.format(-Math.floor(seconds / period[1]), period[0]) : t("az imént");
}

/** E.g. `5 nap múlva`. */
export function until(time: string, now = Date.now()): string {
  const seconds = (new Date(time).getTime() - now) / 1000;
  const period = PERIODS.find(([, length]) => seconds >= 2 * length);
  return period
    ? RELATIVE.format(Math.round(seconds / period[1]), period[0])
    : RELATIVE.format(Math.max(Math.ceil(seconds / 60), 1), "minute");
}

/** E.g. `2 nap 3 óra`; the two largest units are enough. */
export function duration(seconds: number): string {
  let rest = Math.max(seconds, 60);
  const found: string[] = [];
  for (const [unit, length] of PERIODS) {
    const count = Math.floor(rest / length);
    rest -= count * length;
    if (count > 0 && found.length < 2) {
      found.push(new Intl.NumberFormat(locale, { style: "unit", unit, unitDisplay: "long" }).format(count));
    }
  }
  return found.join(" ");
}

/** Only says 100% if nothing is missing. */
export function percent(done: number, size: number): string {
  const part = size > 0 ? Math.floor((done / size) * 100) / 100 : 1;
  return part.toLocaleString(locale, { style: "percent" });
}

/** E.g. `jan. 12. 11:42`, with the year if it could be mistaken for another one. */
export function moment(time: string, now = Date.now()): string {
  const at = new Date(time);
  const isNear = Math.abs(at.getTime() - now) < 300 * 24 * 3600 * 1000;
  return at.toLocaleString(locale, isNear ? MOMENT : { ...MOMENT, year: "numeric" });
}

export function clock(time: string): string {
  return CLOCK.format(new Date(time));
}
