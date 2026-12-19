import { type FormEvent, useState } from "react";
import { api, type Schemas } from "../api";
import type { PageProps } from "../app";
import { Card, Check, Field, Loaded, OrderedChoice, Page, Result } from "../ui";

type Preferences = Schemas["Preferences"];

const LANGUAGES = [
  { value: "hun", label: "Magyar" },
  { value: "eng", label: "Angol" },
  { value: "jpn", label: "Japán" },
  { value: "kor", label: "Koreai" },
  { value: "ger", label: "Német" },
  { value: "fre", label: "Francia" },
  { value: "spa", label: "Spanyol" },
  { value: "ita", label: "Olasz" },
];
const RESOLUTIONS: { value: Schemas["Resolution"]; label: string }[] = [
  { value: 2160, label: "4K (2160p)" },
  { value: 1080, label: "1080p" },
  { value: 720, label: "720p" },
  { value: 576, label: "576p" },
  { value: 480, label: "480p" },
];
const CRITERIA: { value: Schemas["Criterion"]; label: string }[] = [
  { value: "language", label: "A hang nyelve" },
  { value: "resolution", label: "Felbontás" },
  { value: "seeders", label: "Seederek száma" },
];
const SOURCES = ["Remux", "BluRay", "WEB-DL", "WEBRip", "HDTV", "DVD"];

export function PreferencesPage({ user }: PageProps) {
  return (
    <Page
      title="Streamlista"
      intro="Mi legyen elöl a lejátszóban, és mit ne mutasson. A már letöltött és a legutóbb nézett torrent mindig az első."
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
      <Card title="Sorrend">
        <p className="hint">Az első szempont dönt; a következő csak az egyformák között.</p>
        <OrderedChoice fixed options={CRITERIA} value={wanted.order} onChange={(order) => set({ order })} />
      </Card>
      <Card title="A hang nyelve">
        <p className="hint">A kedvenced legyen elöl. Ami nincs a listában, az is látszik, csak hátrébb.</p>
        <OrderedChoice
          options={LANGUAGES}
          value={wanted.languages}
          onChange={(languages) => set({ languages })}
        />
      </Card>
      <Card title="Felbontás">
        <p className="hint">A kedvenced legyen elöl. Amit elveszel, azt nem mutatja.</p>
        <OrderedChoice
          options={RESOLUTIONS}
          value={wanted.resolutions}
          onChange={(resolutions) => set({ resolutions })}
        />
      </Card>
      <Card title="Ezeket ne mutassa">
        <Check
          label="HDR és Dolby Vision"
          hint="Ha a tévéd nem tudja, fakó képet kapnál."
          checked={wanted.hide_hdr}
          onChange={(hide_hdr) => set({ hide_hdr })}
        />
        <fieldset className="row wrap">
          <legend>Forrás</legend>
          {SOURCES.map((source) => (
            <Check
              key={source}
              label={source}
              checked={wanted.hidden_sources.includes(source)}
              onChange={(hidden) => {
                const others = wanted.hidden_sources.filter((other) => other !== source);
                set({ hidden_sources: hidden ? [...others, source] : others });
              }}
            />
          ))}
        </fieldset>
        <div className="row wrap">
          <Field label="Ennél kevesebb seeder">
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
          <Field label="Ennél nagyobb fájl (GiB)" hint="Üresen nincs korlát.">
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
      <Card title="Feliratok">
        <Check
          label="Magyar felirat másik torrentből, ha a nézettben nincs"
          hint="Csúszhat a képhez képest, és azt a torrentet is seedelni kell."
          checked={wanted.borrow_subtitles}
          onChange={(borrow_subtitles) => set({ borrow_subtitles })}
        />
      </Card>
      <Card title="Keresés a lejátszóból">
        <Check
          label="A lejátszó keresője a trackereken is keressen"
          hint="Így az is megtalálható, amit a katalógusok nem ismernek. A kiegészítőt egyszer újra fel kell venni hozzá, ha ennél régebben adtad hozzá."
          checked={wanted.player_search}
          onChange={(player_search) => set({ player_search })}
        />
      </Card>
      <div className="actions">
        <button type="submit" className="primary" disabled={save.isPending}>
          Mentés
        </button>
        <Result
          error={save.error}
          done={save.isSuccess && "Elmentve. A lista következő megnyitásától érvényes."}
        />
      </div>
    </form>
  );
}
