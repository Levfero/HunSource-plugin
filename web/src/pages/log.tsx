import { useState } from "react";
import { api, type Schemas } from "../api";
import { clock } from "../format";
import { t } from "../language";
import { Check, Loaded, Page } from "../ui";

export function LogPage() {
  const [onlyProblems, setOnlyProblems] = useState(false);
  const log = api.useQuery("get", "/web/log", {}, { refetchInterval: 5000 });
  return (
    <Page
      title={t("Napló")}
      intro={t("Az indítás óta történtek, a legfrissebb elöl. Jelszó és kulcs nem kerül bele.")}
    >
      <Check
        label={t("Csak a hibák és figyelmeztetések")}
        checked={onlyProblems}
        onChange={setOnlyProblems}
      />
      <div>
        <button type="button" disabled={!log.data} onClick={() => download(log.data ?? [])}>
          {t("Letöltés")}
        </button>
      </div>
      <Loaded query={log}>
        {(lines) => {
          const shown = lines.filter((line) => !onlyProblems || line.level !== "INFO").reverse();
          return shown.length === 0 ? (
            <p className="hint">{t("Nincs ilyen bejegyzés.")}</p>
          ) : (
            <ul className="log">
              {shown.map((line) => (
                <li key={`${line.at} ${line.text}`} className={line.level.toLowerCase()}>
                  <time dateTime={line.at}>{clock(line.at)}</time> {line.text}
                </li>
              ))}
            </ul>
          );
        }}
      </Loaded>
    </Page>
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
