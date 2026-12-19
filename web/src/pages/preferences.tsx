import { type FormEvent, useState } from "react";
import { api, type Schemas } from "../api";
import type { PageProps } from "../app";
import { LANGUAGE_OPTIONS, t } from "../language";
import { Card, Check, Field, Loaded, OrderedChoice, Page, Result, Select } from "../ui";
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
  { value: "seeders", label: t("Seederek száma") },
];
const SOURCES = ["Remux", "BluRay", "WEB-DL", "WEBRip", "HDTV", "DVD", "CAM"];
const CODECS = ["AV1", "x265", "x264"];

export function PreferencesPage({ user }: PageProps) {
  return (
    <Page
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

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ params: { path: { user_id: userId } }, body: wanted });
  }

  return (
    <form onSubmit={submit}>
      <Card title={t("Sorrend")}>
        <p className="hint">{t("Az első szempont dönt; a következő csak az egyformák között.")}</p>
        <OrderedChoice fixed options={CRITERIA} value={wanted.order} onChange={(order) => set({ order })} />
      </Card>
      <Card title={t("A hang nyelve")}>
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
      </Card>
      <Card title={t("Ezeket ne mutassa")}>
        <Check
          label={t("HDR és Dolby Vision")}
          hint={t("Ha a tévéd nem tudja, fakó képet kapnál.")}
          checked={wanted.hide_hdr}
          onChange={(hide_hdr) => set({ hide_hdr })}
        />
        <Choices
          title={t("Forrás")}
          options={SOURCES}
          value={wanted.hidden_sources}
          onChange={(hidden_sources) => set({ hidden_sources })}
        />
        <Choices
          title={t("Kódolás")}
          options={CODECS}
          value={wanted.hidden_codecs}
          onChange={(hidden_codecs) => set({ hidden_codecs })}
        />
        <div className="row wrap">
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
          <Field label={t("Felbontásonként ennyi után a többi")} hint={t("Üresen mindet mutatja.")}>
            {(field) => (
              <input
                {...field}
                type="number"
                min={1}
                max={100}
                value={wanted.max_per_resolution ?? ""}
                onChange={(event) => set({ max_per_resolution: event.target.valueAsNumber || null })}
              />
            )}
          </Field>
          <Field label={t("Ennél nagyobb fájl (GiB)")} hint={t("Üresen nincs korlát.")}>
            {(field) => (
              <input
                {...field}
                type="number"
                min={1}
                max={1000}
                value={wanted.max_size_gb ?? ""}
                onChange={(event) => set({ max_size_gb: event.target.valueAsNumber || null })}
              />
            )}
          </Field>
        </div>
      </Card>
      <CardEditor
        card={wanted.card ?? null}
        language={wanted.text_language}
        favourites={wanted.languages}
        onChange={(card) => set({ card })}
      />
      <Card title={t("Feliratok")}>
        <Check
          label={t("Magyar felirat másik torrentből, ha a nézettben nincs")}
          hint={t("Csúszhat a képhez képest, és azt a torrentet is seedelni kell.")}
          checked={wanted.borrow_subtitles}
          onChange={(borrow_subtitles) => set({ borrow_subtitles })}
        />
      </Card>
      <Card title={t("Keresés a lejátszóból")}>
        <Check
          label={t("A lejátszó keresője a trackereken is keressen")}
          hint={t(
            "Így az is megtalálható, amit a katalógusok nem ismernek. A kiegészítőt egyszer újra fel kell venni hozzá, ha ennél régebben adtad hozzá.",
          )}
          checked={wanted.player_search}
          onChange={(player_search) => set({ player_search })}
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
      <div className="actions">
        <button type="submit" className="primary" disabled={save.isPending}>
          {t("Mentés")}
        </button>
        <Result
          error={save.error}
          done={save.isSuccess && t("Elmentve. A lista következő megnyitásától érvényes.")}
        />
      </div>
    </form>
  );
}

function Choices(props: {
  title: string;
  options: string[];
  value: string[];
  onChange: (value: string[]) => void;
}) {
  return (
    <fieldset className="row wrap">
      <legend>{props.title}</legend>
      {props.options.map((option) => (
        <Check
          key={option}
          label={option}
          checked={props.value.includes(option)}
          onChange={(chosen) => {
            const others = props.value.filter((other) => other !== option);
            props.onChange(chosen ? [...others, option] : others);
          }}
        />
      ))}
    </fieldset>
  );
}
