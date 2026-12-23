import starlight from "@astrojs/starlight";
import { defineConfig } from "astro/config";

// The order of the pages. Every page exists in both languages, under the same file name.
const PAGES = {
  "Bemutatás|Overview": ["features", "how-it-works"],
  "Telepítés|Installation": ["install", "raspberry-nas", "windows", "switching"],
  "Beállítás|Setting up": ["setup", "catalogue", "https-vpn", "remote"],
  "Integrációk|Integrations": ["nuvio", "stremio", "kodi", "torznab"],
  "Funkciók|Features": ["playback", "stream-list", "subtitles", "storage-seeding", "torbox", "family"],
  "Használat|Using it": ["usage", "tips", "troubleshooting"],
};

export default defineConfig({
  site: "https://levfero.github.io",
  base: "/HunSource-plugin",
  trailingSlash: "always",
  publicDir: "../web/public", // the logo and the files that the program offers too
  integrations: [
    starlight({
      title: "HunSource",
      logo: {
        light: "./src/images/logo-light.svg",
        dark: "../web/public/logo.svg",
        alt: "HunSource",
        replacesTitle: true,
      },
      favicon: "/icon.svg",
      components: { SocialIcons: "./src/components/GitHub.astro" },
      customCss: ["./src/styles/theme.css"],
      locales: { root: { label: "Magyar", lang: "hu" }, en: { label: "English", lang: "en" } },
      sidebar: Object.entries(PAGES).map(([names, items]) => {
        const [label, english] = names.split("|");
        return { label, translations: { en: english }, items };
      }),
    }),
  ],
});
