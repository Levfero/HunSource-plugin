import { api } from "../api";
import { ago } from "../format";
import { t } from "../language";
import { Puli } from "../puli";
import { Card, Loaded, Page } from "../ui";

export function PlaybacksPage() {
  const playbacks = api.useQuery("get", "/web/playbacks", {}, { refetchInterval: 5000 });
  return (
    <Page isWide title={t("Lejátszások")} intro={t("Ki mit néz most, és mit nézett az elmúlt fél évben.")}>
      <Loaded query={playbacks}>
        {({ playing, watched }) => (
          <div className="lounge">
            <Puli mood={playing.length > 0 ? "watching" : "idle"} />
            {playing.length === 0 && (
              <p className="status">
                <strong>{t("Most senki nem néz semmit.")}</strong>
                {t("Indíts el valamit a lejátszóban, és itt követheted, hol tart.")}
              </p>
            )}
            {playing.length > 0 && (
              <Card title={t("Most megy")}>
                <ul className="list">
                  {playing.map((item) => (
                    <li key={`${item.user} ${item.torrent} ${item.file}`}>
                      <div>
                        <strong>{item.file}</strong>
                        <small className="hint">
                          {t("{user}, {when} kezdte", { user: item.user, when: ago(item.started_at) })}
                        </small>
                        <progress max={1} value={item.progress} aria-label={t("Eddig ért a lejátszó")} />
                      </div>
                    </li>
                  ))}
                </ul>
              </Card>
            )}
            <Card title={t("Legutóbb")}>
              {watched.length === 0 && <p>{t("Még nincs mit mutatni.")}</p>}
              <ul className="list">
                {watched.map((item) => (
                  <li key={`${item.user} ${item.torrent} ${item.file}`}>
                    <div>
                      {item.file}
                      <small className="hint">
                        {item.user}, {ago(item.watched_at)}
                      </small>
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        )}
      </Loaded>
    </Page>
  );
}
