import { type SubmitEvent, useState } from "react";
import { api, type Schemas } from "../api";
import type { PageProps } from "../app";
import { LANGUAGE_OPTIONS, t } from "../language";
import { Help } from "../puli";
import { Card, Check, Excluded, Field, Loaded, OrderedChoice, Page, Result, Select } from "../ui";
import { CardEditor } from "./cards";

type Preferences = Schemas["Preferences"];

const LANGUAGES = [
  { value: "hun", label: t("Magyar") },
  { value: "eng", label: t("Angol") },
  { value: "jpn", label: t("Japán") },
  { value: "kor", label: t("Koreai") },
  { value: "ger", label: t("Német") },
  { value: "fre", label: t("Francia") },
  { value: "spa", label: t("Spanyol") },
  { value: "ita", label: t("Olasz") },
];
const RESOLUTIONS: { value: Schemas["Resolution"]; label: string }[] = [
  { value: 2160, label: "4K (2160p)" },
  { value: 1080, label: "1080p" },
  { value: 720, label: "720p" },
  { value: 576, label: "576p" },
  { value: 480, label: "480p" },
];
const CRITERIA: { value: Schemas["Criterion"]; label: string }[] = [
  { value: "language", label: t("A hang nyelve") },
  { value: "resolution", label: t("Felbontás") },
  { value: "source", label: t("Forrás") },
  { value: "picture", label: "HDR" },
  { value: "sound", label: t("Hang formátuma") },
  { value: "tracker", label: "Tracker" },
  { value: "seeders", label: t("Seederek száma") },
  { value: "cloud", label: t("Megvan a TorBoxon") },
];
const PICTURES: { value: Schemas["Picture"]; label: string }[] = [
  { value: "DV", label: "Dolby Vision" },
  { value: "HDR", label: "HDR" },
  { value: "SDR", label: t("Sima (SDR)") },
];
const SOUNDS = ["Atmos", "DTS:X", "TrueHD", "DTS-HD", "FLAC", "DTS", "DD+", "DD", "AAC"];
const SOURCES = ["Remux", "BluRay", "WEB-DL", "WEBRip", "HDTV", "DVD", "CAM"];
const CODECS = ["AV1", "x265", "x264"];

export function PreferencesPage({ user }: PageProps) {
  return (
    <Page
      isWide
      title={t("Streamlista")}
      intro={t(
        "Mi legyen elöl a lejátszóban, és mit ne mutasson. A már letöltött és a legutóbb nézett torrent mindig az első.",
      )}
    >
      <PreferencesOf userId={user.id} />
    </Page>
  );
}

export function PreferencesOf({ userId }: { userId: string }) {
  const params = { path: { user_id: userId } };
  const saved = api.useQuery("get", "/web/users/{user_id}/preferences", { params });
  return <Loaded query={saved}>{(value) => <PreferencesForm userId={userId} saved={value} />}</Loaded>;
}

function PreferencesForm({ userId, saved }: { userId: string; saved: Preferences }) {
  const [wanted, setWanted] = useState(saved);
  const save = api.useMutation("put", "/web/users/{user_id}/preferences");

  function set(change: Partial<Preferences>) {
    setWanted({ ...wanted, ...change });
    save.reset();
  }

  function submit(event: SubmitEvent) {
    event.preventDefault();
    save.mutate({ params: { path: { user_id: userId } }, body: wanted });
  }

  const names = api.useQuery("get", "/web/tracker-names", {}, { enabled: wanted.order.includes("tracker") });
  const isChanged = JSON.stringify(wanted) !== JSON.stringify(saved);

  return (
    <form onSubmit={submit}>
      <div className="columns">
        <div>
          <Card
            title={t("Sorrend")}
            aside={
              <Help about={t("Hogyan áll össze a sorrend?")}>
                <p>
                  {t(
                    "A lista elején mindig az van, amit már letöltöttél, utána az, amit legutóbb néztél. A többit ezek a szempontok rendezik, fentről lefelé.",
                  )}
                </p>
                <p>
                  {t(
                    "Például ha a hang nyelve az első, egy magyar 720p megelőzi az angol 4K-t. Ha a felbontást teszed előre, akkor fordítva. Új szempontot a lista alatti gombokkal vehetsz fel.",
                  )}
                </p>
                <p>
                  {t(
                    "Alapból a seederek száma az első, mert ami sokaknál megvan, az indul a leggyorsabban és akad a legkevésbé. Két torrentnek ritkán van ugyanannyi seedere, ezért a mögötte álló szempontok alig számítanak. Ha neked a nyelv vagy a felbontás fontosabb, tedd elé.",
                  )}
                </p>
                <p>{t("Amihez nincs seeder, az a többi mögé kerül, mert azt most nem lehet letölteni.")}</p>
                <p>
                  {t(
                    "Ami megvan a TorBoxon, az azonnal indul, ezért a seederek számánál is az élre kerül. Ez csak akkor számít, ha a szerverhez van megadva TorBox-kulcs.",
                  )}
                </p>
              </Help>
            }
          >
            <p className="hint">{t("Az első szempont dönt; a következő csak az egyformák között.")}</p>
            <OrderedChoice
              atLeastOne
              options={CRITERIA}
              value={wanted.order}
              onChange={(order) => set({ order })}
            />
          </Card>
          <Card
            title={t("A hang nyelve")}
            aside={
              <Help about={t("Honnan tudja a szerver a nyelvet?")}>
                <p>
                  {t(
                    "Az nCore-nál a torrent adatlapjáról, máshol a nevéből és a kategóriájából. A név néha hiányos, ezért a nyelv is lehet téves.",
                  )}
                </p>
                <p>{t("Ez a beállítás semmit nem rejt el, csak a sorrendet változtatja.")}</p>
              </Help>
            }
          >
            <p className="hint">
              {t("A kedvenced legyen elöl. Ami nincs a listában, az is látszik, csak hátrébb.")}
            </p>
            <OrderedChoice
              options={LANGUAGES}
              value={wanted.languages}
              onChange={(languages) => set({ languages })}
            />
          </Card>
          <Card title={t("Felbontás")}>
            <p className="hint">{t("A kedvenced legyen elöl. Amit elveszel, azt nem mutatja.")}</p>
            <OrderedChoice
              options={RESOLUTIONS}
              value={wanted.resolutions}
              onChange={(resolutions) => set({ resolutions })}
            />
            <Check
              label={t("Felbontásonként csak a legjobbak")}
              hint={t("Minden felbontásból csak az első néhány találat marad, a fenti sorrend szerint.")}
              checked={wanted.max_per_resolution != null}
              onChange={(isOn) => set({ max_per_resolution: isOn ? 2 : null })}
            />
            {wanted.max_per_resolution != null && (
              <Field label={t("Ennyi maradjon felbontásonként")}>
                {(field) => (
                  <Select
                    {...field}
                    options={limitOptions(wanted.max_per_resolution ?? 2)}
                    value={String(wanted.max_per_resolution)}
                    onChange={(limit) => set({ max_per_resolution: Number(limit) })}
                  />
                )}
              </Field>
            )}
          </Card>
          {wanted.order.includes("source") && (
            <Favourites
              title={t("Forrás")}
              options={asOptions(SOURCES)}
              value={wanted.sources}
              onChange={(sources) => set({ sources })}
            />
          )}
          {wanted.order.includes("picture") && (
            <Favourites
              title="HDR"
              options={PICTURES}
              value={wanted.pictures}
              onChange={(pictures) => set({ pictures })}
            />
          )}
          {wanted.order.includes("sound") && (
            <Favourites
              title={t("Hang formátuma")}
              options={asOptions(SOUNDS)}
              value={wanted.sounds}
              onChange={(sounds) => set({ sounds })}
            />
          )}
          {wanted.order.includes("tracker") && (
            <Favourites
              title="Tracker"
              options={(names.data ?? []).map(({ id, name }) => ({ value: id, label: name }))}
              value={wanted.trackers}
              onChange={(trackers) => set({ trackers })}
            />
          )}
          <Card
            title={t("Ezeket ne mutassa")}
            aside={
              <Help about={t("Mit érdemes elrejteni?")}>
                <p>
                  {t(
                    "A Remux a lemez tömörítés nélküli másolata: a legszebb kép, de egy film 50-80 GB is lehet. A CAM moziban, kamerával készült.",
                  )}
                </p>
                <p>
                  {t(
                    "Az AV1 és az x265 kisebb fájlt ad, de régebbi tévék nem tudják lejátszani. Ha akadozik vagy fekete a kép, próbáld meg elrejteni őket.",
                  )}
                </p>
              </Help>
            }
          >
            <Check
              label={t("HDR és Dolby Vision")}
              hint={t("Ha a tévéd nem tudja, fakó képet kapnál.")}
              checked={wanted.hide_hdr}
              onChange={(hide_hdr) => set({ hide_hdr })}
            />
            <Check
              label="3D"
              hint={t("Sima képernyőn kettőzött vagy összenyomott a képe.")}
              checked={wanted.hide_3d}
              onChange={(hide_3d) => set({ hide_3d })}
            />
            <Excluded
              title={t("Forrás")}
              options={SOURCES}
              value={wanted.hidden_sources}
              onChange={(hidden_sources) => set({ hidden_sources })}
            />
            <Excluded
              title={t("Kódolás")}
              options={CODECS}
              value={wanted.hidden_codecs}
              onChange={(hidden_codecs) => set({ hidden_codecs })}
            />
            <div className="inputs">
              <Field label={t("Ennél kevesebb seeder")}>
                {(field) => (
                  <input
                    {...field}
                    type="number"
                    min={0}
                    max={1000}
                    value={wanted.min_seeders}
                    onChange={(event) => set({ min_seeders: event.target.valueAsNumber || 0 })}
                  />
                )}
              </Field>
              <Field label={t("Ennél nagyobb fájl (GiB)")}>
                {(field) => (
                  <input
                    {...field}
                    type="number"
                    min={1}
                    max={1000}
                    placeholder={t("nincs korlát")}
                    value={wanted.max_size_gb ?? ""}
                    onChange={(event) => set({ max_size_gb: event.target.valueAsNumber || null })}
                  />
                )}
              </Field>
            </div>
          </Card>
        </div>
        <div>
          <CardEditor
            card={wanted.card ?? null}
            language={wanted.text_language}
            favourites={wanted.languages}
            onChange={(card) => set({ card })}
          />
          <Card
            title={t("Feliratok")}
            aside={
              <Help about={t("Mikor segít a másik torrent?")}>
                <p>
                  {t(
                    "Ha a nézett torrentben nincs külön magyar feliratfájl, a lejátszó feliratmenüjében megjelenik egy másik torrenté is.",
                  )}
                </p>
                <p>
                  {t(
                    "Csak akkor tölti le, amikor kiválasztod. Mivel egy másik változathoz készült, elcsúszhat a képhez képest, és azt a torrentet is seedelni kell.",
                  )}
                </p>
              </Help>
            }
          >
            <Check
              label={t("Magyar felirat másik torrentből, ha a nézettben nincs")}
              hint={t("Csúszhat a képhez képest, és azt a torrentet is seedelni kell.")}
              checked={wanted.borrow_subtitles}
              onChange={(borrow_subtitles) => set({ borrow_subtitles })}
            />
          </Card>
          <Card
            title={t("Előtöltés")}
            aside={
              <Help about={t("Hogyan működik az előtöltés?")}>
                <p>
                  {t(
                    "Sorozatnézés közben, amint az éppen nézett rész teljesen megérkezett a lemezre, a szerver a háttérben előre letölti ugyanabból az évadcsomagból a következő rész elejét, végét és magyar feliratát.",
                  )}
                </p>
                <p>
                  {t(
                    "Így a következő rész azonnal, pufferelés nélkül indul. Másik torrentet sosem nyit meg hozzá.",
                  )}
                </p>
              </Help>
            }
          >
            <Check
              label={t("Következő epizód előtöltése")}
              hint={t(
                "Ha egy sorozatrész letöltődött, ugyanabból a csomagból előre letölti a következő rész elejét és feliratát.",
              )}
              checked={wanted.preload_next}
              onChange={(preload_next) => set({ preload_next })}
            />
          </Card>
          <Card
            title={t("Keresés a lejátszóból")}
            aside={
              <Help about={t("Mire jó a keresés a lejátszóból?")}>
                <p>
                  {t(
                    "Ha a lejátszó keresőjébe beírsz egy címet, a HunSource közvetlenül a beállított trackereiden is rákeres — így az is előkerül, amit a külső katalógusok nem ismernek (például magyar műsorok vagy ritkább csomagok).",
                  )}
                </p>
                <p>
                  {t(
                    "Korhatáros felhasználónál biztonsági okból nem működik, mert egy torrent nevéből nem derül ki a korhatár.",
                  )}
                </p>
              </Help>
            }
          >
            <Check
              label={t("A lejátszó keresője a trackereken is keressen")}
              hint={t(
                "Így az is megtalálható, amit a katalógusok nem ismernek. A kiegészítőt egyszer újra fel kell venni hozzá, ha ennél régebben adtad hozzá.",
              )}
              checked={wanted.player_search}
              onChange={(player_search) => set({ player_search })}
            />
          </Card>
          <Card title={t("Letöltött tartalmak")}>
            <Check
              label={t("A letöltött és megkezdett tartalmak jelenjenek meg külön sávban")}
              hint={t(
                "A szerveren lévő filmek és sorozatok megjelennek a lejátszóban (HunSource – Letöltve). A kiegészítőt egyszer újra fel kell venni hozzá.",
              )}
              aside={
                <Help about={t("Hogyan működik a Letöltve sáv?")}>
                  <p>
                    {t(
                      "Két saját sávot tesz a Stremio és a Nuvio kezdőképernyőjére (filmekhez és sorozatokhoz), amelyben minden, a szerveren már letöltött vagy megkezdett tartalom megjelenik.",
                    )}
                  </p>
                  <p>
                    {t(
                      "Így a többi felhasználó is rögtön látja, mi van már lent a lemezen — ezeket azonnal, tárhelykeret nélkül is meg tudják nézni. Korhatáros fióknál biztonsági okból üres marad.",
                    )}
                  </p>
                </Help>
              }
              checked={wanted.downloaded_catalog}
              onChange={(downloaded_catalog) => set({ downloaded_catalog })}
            />
            <Check
              label={t("Tárhely kijelzése a forráslistában")}
              hint={t("A találatok alján mutatja a szabad tárhelyet (vagy a fennmaradó tárhelykeretedet).")}
              aside={
                <Help about={t("Hogyan néz ki a tárhely kijelzése?")}>
                  <p>
                    {t(
                      "A forráslista alján egy összefoglaló kártya mutatja az engedélyezett trackereid állapotát (zöld, ha működik; piros, ha hibás) és a rendelkezésre álló helyet.",
                    )}
                  </p>
                  <dl className="examples">
                    <dt>{t("Korlát nélkül")}</dt>
                    <dd>{t("💾 423.5 GiB szabad · 🟢 nCore · 🟢 HunTorrent")}</dd>
                    <dt>{t("Tárhelykerettel")}</dt>
                    <dd>{t("💾 31.6 GiB szabad / 50 GiB · 🟢 nCore")}</dd>
                  </dl>
                </Help>
              }
              checked={wanted.show_storage}
              onChange={(show_storage) => set({ show_storage })}
            />
          </Card>
          <Card title={t("Nyelv")}>
            <Field
              label={t("A lejátszó szövegeinek nyelve")}
              hint={t("Ezen a nyelven írja ki a lejátszóban például azt, hogy egy torrent már letöltődött.")}
            >
              {(field) => (
                <Select
                  {...field}
                  options={LANGUAGE_OPTIONS}
                  value={wanted.text_language}
                  onChange={(text_language) => set({ text_language })}
                />
              )}
            </Field>
          </Card>
        </div>
      </div>
      <div className="actions">
        {isChanged && !save.error && <span className="unsaved">{t("Mentetlen módosítások")}</span>}
        <Result
          error={save.error}
          done={!isChanged && save.isSuccess && t("Elmentve. A lista következő megnyitásától érvényes.")}
        />
        <button type="submit" className="primary" disabled={save.isPending}>
          {t("Mentés")}
        </button>
      </div>
    </form>
  );
}

/** The order within one of the criteria. */
function Favourites<T extends string>(props: {
  title: string;
  options: { value: T; label: string }[];
  value: T[];
  onChange: (value: T[]) => void;
}) {
  return (
    <Card title={props.title}>
      <p className="hint">
        {t("A kedvenced legyen elöl. Ami nincs a listában, az is látszik, csak hátrébb.")}
      </p>
      <OrderedChoice options={props.options} value={props.value} onChange={props.onChange} />
    </Card>
  );
}

/** The usual limits, and the saved one if it is something else. */
function limitOptions(saved: number) {
  return asOptions([...new Set([1, 2, 3, 4, 5, 10, saved])].sort((a, b) => a - b).map(String));
}

function asOptions(values: string[]) {
  return values.map((value) => ({ value, label: value }));
}
