import { type ChangeEvent, useEffect, useRef, useState } from "react";
import { api, type Schemas } from "../api";
import { rich, t } from "../language";
import { Help } from "../puli";
import { Card, Field, Result, Select } from "../ui";

type Template = Schemas["Card"];
type Part = keyof Template;

const CUSTOM = "custom";
const TYPING_PAUSE = 300;

/** What a result looks like in the player. Without a card of their own (`null`) the user gets the default. */
export function CardEditor(props: {
  card: Template | null;
  language: Schemas["Preferences"]["text_language"];
  favourites: string[];
  onChange: (card: Template | null) => void;
}) {
  const choices = api.useQuery("get", "/web/cards");
  const [isOpen, setOpen] = useState(false);
  const presets = choices.data?.presets ?? [];
  const standard = presets[0]?.card;
  const card = props.card ?? standard;
  const chosen = presets.find((preset) => isSame(preset.card, card))?.id ?? CUSTOM;

  function choose(id: string) {
    const preset = presets.find((preset) => preset.id === id);
    if (preset) {
      props.onChange(preset.card === standard ? null : preset.card);
    } else {
      setOpen(true); // a card of one's own starts from the one before it
    }
  }

  return (
    <Card
      title={t("A találatok kinézete")}
      aside={
        <>
          {card && (
            <Select
              aria-label={t("Kinézet")}
              className="small"
              options={[
                ...presets.map(({ id, label }) => ({ value: id, label })),
                { value: CUSTOM, label: t("Egyéni") },
              ]}
              value={chosen}
              onChange={choose}
            />
          )}
          <Help about={t("Hogyan működik a sablon?")}>
            <p>
              {t(
                "A kapcsos zárójelek helyére a találat adatai kerülnek, minden más úgy marad, ahogy leírtad. Például:",
              )}
            </p>
            <dl className="examples">
              <dt>{"{stream.resolution}"}</dt>
              <dd>{t("A felbontás, például 2160p.")}</dd>
              <dt>{"{? · {stream.encode}?}"}</dt>
              <dd>{t("Ez a rész a pöttyel együtt eltűnik, ha nem ismert a kódolás.")}</dd>
              <dt>{'{service.cached["⚡"||""]}'}</dt>
              <dd>{t("Egy villám, de csak akkor, ha már letöltődött.")}</dd>
            </dl>
            <p>
              {t(
                "A „Beszúrható adatok” között mindet megtalálod. Elrontani nem tudod: hibás sablont nem lehet elmenteni, és az alapra bármikor visszatérhetsz.",
              )}
            </p>
          </Help>
        </>
      }
    >
      <p className="hint">
        {t("Így néz ki egy-egy találat a lejátszóban. Az előnézet kitalált filmekkel készül.")}
      </p>
      <Result error={choices.error} />
      {card && (
        <>
          <Preview card={card} language={props.language} favourites={props.favourites} />
          <details open={isOpen} onToggle={(event) => setOpen(event.currentTarget.open)}>
            <summary>{t("Sablon szerkesztése")}</summary>
            {isOpen && (
              <TemplateForm card={card} fields={choices.data?.fields ?? []} onChange={props.onChange} />
            )}
          </details>
        </>
      )}
    </Card>
  );
}

function isSame(one: Template, other: Template | undefined): boolean {
  return one.name === other?.name && one.description === other.description;
}

function Preview(props: {
  card: Template;
  language: Schemas["Preferences"]["text_language"];
  favourites: string[];
}) {
  const { card, language, favourites } = usePaused(props, TYPING_PAUSE);
  const preview = api.useQuery(
    "post",
    "/web/cards/preview",
    { body: { card, text_language: language, languages: favourites } },
    { retry: false },
  );
  // While typing the template is often unfinished: the last good picture stays there with the error.
  const [shown, setShown] = useState(preview.data);
  useEffect(() => {
    if (preview.data) {
      setShown(preview.data);
    }
  }, [preview.data]);
  return (
    <>
      <ul className="stream-cards" aria-label={t("Előnézet")}>
        {shown?.examples.map(({ name, description }) => (
          <li key={description}>
            <strong>{name}</strong>
            <span className="description">{description}</span>
          </li>
        ))}
      </ul>
      <Result error={preview.error} />
      {shown && shown.unknown.length > 0 && (
        <p className="hint">
          {t("Ezekhez itt nincs adat, ezért üresen maradnak: {names}", { names: shown.unknown.join(", ") })}
        </p>
      )}
    </>
  );
}

/** The value as it was when it last stopped changing. */
function usePaused<T>(value: T, milliseconds: number): T {
  const [paused, setPaused] = useState(value);
  const now = JSON.stringify(value);
  useEffect(() => {
    const timer = setTimeout(() => setPaused(JSON.parse(now)), milliseconds);
    return () => clearTimeout(timer);
  }, [now, milliseconds]);
  return paused;
}

function TemplateForm(props: {
  card: Template;
  fields: Schemas["FieldView"][];
  onChange: (card: Template | null) => void;
}) {
  const { card, fields, onChange } = props;
  const areas = { name: useRef<HTMLTextAreaElement>(null), description: useRef<HTMLTextAreaElement>(null) };
  const [last, setLast] = useState<Part>("description"); // which one was typed into
  const [problem, setProblem] = useState<Error>();

  function insert(name: string) {
    const area = areas[last].current;
    const [start, end] = [area?.selectionStart ?? card[last].length, area?.selectionEnd ?? card[last].length];
    onChange({ ...card, [last]: `${card[last].slice(0, start)}{${name}}${card[last].slice(end)}` });
    area?.focus();
  }

  async function load(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target;
    const text = await input.files?.[0]?.text();
    input.value = ""; // so that the same file can be chosen again
    if (text !== undefined) {
      const loaded = readTemplate(text);
      setProblem(
        loaded ? undefined : new Error(t("Ez nem sablonfájl: nincs benne „name” és „description”.")),
      );
      if (loaded) {
        onChange(loaded);
      }
    }
  }

  function part(key: Part, label: string, rows: number) {
    return (
      <Field label={label}>
        {(field) => (
          <textarea
            {...field}
            ref={areas[key]}
            rows={rows}
            maxLength={10000}
            spellCheck={false}
            value={card[key]}
            onFocus={() => setLast(key)}
            onChange={(event) => onChange({ ...card, [key]: event.target.value })}
          />
        )}
      </Field>
    );
  }

  return (
    <div className="template">
      <p className="hint">
        {rich(
          "A nyelve ugyanaz, mint az AIOStreams sablonjaié, ezért az ott mentett fájl is betölthető. A {group} rész csak akkor jelenik meg, ha minden adat megvan benne.",
          { group: <code>{"{? … ?}"}</code> },
        )}
      </p>
      {part("name", t("Név"), 4)}
      {part("description", t("Leírás"), 10)}
      <div className="row wrap">
        <label className="button">
          {t("Betöltés fájlból")}
          <input type="file" accept=".json,application/json" className="unseen" onChange={load} />
        </label>
        <a className="button" download="hunsource-sablon.json" href={asFile(card)}>
          {t("Mentés fájlba")}
        </a>
        <button type="button" onClick={() => onChange(null)}>
          {t("Vissza az alapra")}
        </button>
      </div>
      <Result error={problem} />
      <details>
        <summary>{t("Beszúrható adatok")}</summary>
        <ul className="list">
          {fields.map(({ name, meaning, example }) => (
            <li key={name}>
              <div>
                {meaning}
                <small className="hint">{example}</small>
              </div>
              <button type="button" className="small" onClick={() => insert(name)}>
                <code>{`{${name}}`}</code>
              </button>
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}

function readTemplate(text: string): Template | undefined {
  try {
    const { name, description } = JSON.parse(text);
    return typeof name === "string" && typeof description === "string" ? { name, description } : undefined;
  } catch {
    return undefined;
  }
}

function asFile({ name, description }: Template): string {
  const text = JSON.stringify({ name, description }, null, 2);
  return `data:application/json;charset=utf-8,${encodeURIComponent(text)}`;
}
