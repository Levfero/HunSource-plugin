import { useState } from "react";
import { api, type Schemas } from "../api";
import { clock } from "../format";
import { t } from "../language";
import { Card, Check, Field, Loaded, Page, Result } from "../ui";

const FIRST = 200;
const ALL = 5000; // as many as the server keeps

export function LogPage() {
  const [only_problems, setOnlyProblems] = useState(false);
  const [search, setSearch] = useState("");
  const [limit, setLimit] = useState(FIRST);
  const query = { only_problems, search: search.trim() };
  const log = api.useQuery(
    "get",
    "/web/log",
    { params: { query: { ...query, limit } } },
    { refetchInterval: 5000, placeholderData: (previous) => previous },
  );
  const whole = api.useMutation("get", "/web/log", { onSuccess: download });

  return (
    <Page
      isWide
      title={t("Napló")}
      intro={t(
        "Minden, amit a szerver a konténer naplójába ír, a legfrissebb elöl. Az újraindítás előtti sorok is megmaradnak.",
      )}
    >
      <Card>
        <Field label={t("Keresés a naplóban")}>
          {(field) => (
            <input
              {...field}
              type="search"
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setLimit(FIRST);
              }}
            />
          )}
        </Field>
        <Check
          label={t("Csak a hibák és figyelmeztetések")}
          checked={only_problems}
          onChange={setOnlyProblems}
        />
        <button
          type="button"
          disabled={whole.isPending}
          onClick={() => whole.mutate({ params: { query: { limit: ALL } } })}
        >
          {t("Teljes napló letöltése")}
        </button>
        <p className="hint">
          {t(
            "Jelszó, süti, kulcs és teljes webcím nem kerül bele. Filmek és sorozatok címe viszont igen: nézd át, mielőtt megosztod.",
          )}
        </p>
        <Result error={whole.error} />
      </Card>
      <Loaded query={log}>
        {(lines) =>
          lines.length === 0 ? (
            <p className="hint">{t("Nincs ilyen bejegyzés.")}</p>
          ) : (
            <>
              <ul className="log" aria-label={t("Napló")}>
                {lines.toReversed().map((line) => (
                  <Line key={`${line.at} ${line.text}`} line={line} />
                ))}
              </ul>
              {lines.length === limit && limit < ALL && (
                <button type="button" onClick={() => setLimit(Math.min(limit * 5, ALL))}>
                  {t("Régebbiek")}
                </button>
              )}
            </>
          )
        }
      </Loaded>
    </Page>
  );
}

function Line({ line }: { line: Schemas["LogLine"] }) {
  // An unexpected error continues with the places in the code.
  const [text, ...more] = line.text.split("\n");
  return (
    <li className={line.level.toLowerCase()}>
      <time dateTime={line.at}>{clock(line.at)}</time> {text}
      {more.length > 0 && (
        <details>
          <summary>{t("Részletek")}</summary>
          <pre>{more.join("\n")}</pre>
        </details>
      )}
    </li>
  );
}

function download(lines: Schemas["LogLine"][]) {
  const text = lines.map((line) => `${line.at} ${line.level} ${line.origin}: ${line.text}\n`).join("");
  const address = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
  const link = document.createElement("a");
  link.href = address;
  link.download = "hunsource.log";
  link.click();
  URL.revokeObjectURL(address);
}
