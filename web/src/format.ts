import { locale, t } from "./language";

const RELATIVE = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
const CLOCK = new Intl.DateTimeFormat(locale, {
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});
const PERIODS: [Intl.RelativeTimeFormatUnit, number][] = [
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

export function clock(time: string): string {
  return CLOCK.format(new Date(time));
}
