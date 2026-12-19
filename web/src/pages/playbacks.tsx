import { api } from "../api";
import { ago } from "../format";
import { t } from "../language";
import { Card, Loaded, Page } from "../ui";

export function PlaybacksPage() {
  const playbacks = api.useQuery("get", "/web/playbacks", {}, { refetchInterval: 5000 });
  return (
    <Page title={t("Lejátszások")} intro={t("Ki mit néz most, és mit nézett az elmúlt fél évben.")}>
      <Loaded query={playbacks}>
        {({ playing, watched }) => (
          <>
            <Card title={t("Most")}>
              {playing.length === 0 && <p>{t("Most senki nem néz semmit.")}</p>}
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
            <Card title={t("Korábban")}>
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
          </>
        )}
      </Loaded>
    </Page>
  );
}
