import { useState } from "react";
import { api } from "../api";
import { clock } from "../format";
import { Check, Loaded, Page } from "../ui";

export function LogPage() {
  const [onlyProblems, setOnlyProblems] = useState(false);
  const log = api.useQuery("get", "/web/log", {}, { refetchInterval: 5000 });
  return (
    <Page title="Napló" intro="Az indítás óta történtek, a legfrissebb elöl. Jelszó és kulcs nem kerül bele.">
      <Check label="Csak a hibák és figyelmeztetések" checked={onlyProblems} onChange={setOnlyProblems} />
      <Loaded query={log}>
        {(lines) => {
          const shown = lines.filter((line) => !onlyProblems || line.level !== "INFO").reverse();
          return shown.length === 0 ? (
            <p className="hint">Nincs ilyen bejegyzés.</p>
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
