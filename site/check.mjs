// Looks through the finished pages: every link has to lead somewhere, and every page has to exist in both languages.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";

const BASE = "/HunSource-plugin/";
const files = readdirSync("dist", { recursive: true }).map((file) => file.replaceAll("\\", "/"));
const pages = files.filter((file) => file.endsWith(".html") && file !== "404.html");
const ids = new Map(
  pages.map((page) => [page, new Set([...read(page).matchAll(/ id="([^"]+)"/g)].map((found) => decode(found[1])))]),
);
const problems = [];

for (const page of pages) {
  const here = `https://guide${BASE}${page.replace(/index\.html$/, "")}`;
  for (const [, href] of read(page).matchAll(/<a [^>]*href="([^"]+)"/g)) {
    const target = new URL(decode(href), here);
    if (target.host !== "guide") {
      continue;
    }
    const path = decodeURIComponent(target.pathname).replace(BASE, "");
    const file = path === "" || path.endsWith("/") ? `${path}index.html` : path;
    const anchor = decodeURIComponent(target.hash.slice(1));
    if (!target.pathname.startsWith(BASE) || !files.includes(file) || !statSync(join("dist", file)).isFile()) {
      problems.push(`${page}: ${href} leads nowhere`);
    } else if (anchor && !ids.get(file)?.has(anchor)) {
      problems.push(`${page}: there is no such part: ${href}`);
    }
  }
}

const docs = readdirSync("src/content/docs", { recursive: true }).map((file) => file.replaceAll("\\", "/"));
const hungarian = docs.filter((file) => /\.mdx?$/.test(file) && !file.startsWith("en/"));
const english = docs.filter((file) => /^en\/.*\.mdx?$/.test(file)).map((file) => relative("en", file));
for (const file of new Set([...hungarian, ...english])) {
  const [hu, en] = [hungarian.includes(file), english.includes(file)];
  if (!hu || !en) {
    problems.push(`${file} is missing in ${hu ? "English" : "Hungarian"}`);
  } else if (headings(file) !== headings(`en/${file}`)) {
    problems.push(`${file}: the two languages do not have the same headings`);
  }
}

if (problems.length > 0) {
  console.error([...new Set(problems)].join("\n"));
  process.exit(1);
}
console.log(`${pages.length} pages, every link works`);

function read(page) {
  return readFileSync(join("dist", page), "utf8");
}

function decode(text) {
  return text.replaceAll("&amp;", "&").replaceAll("&#38;", "&");
}

/** Their levels, e.g. `2232`. */
function headings(file) {
  const text = readFileSync(join("src/content/docs", file), "utf8").replace(/```[\s\S]*?```/g, "");
  return [...text.matchAll(/^(#+) /gm)].map((found) => found[1].length).join("");
}
