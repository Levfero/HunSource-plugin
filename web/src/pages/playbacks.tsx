import { api } from "../api";
import { ago } from "../format";
import { Card, Loaded, Page } from "../ui";

export function PlaybacksPage() {
  const playbacks = api.useQuery("get", "/web/playbacks", {}, { refetchInterval: 5000 });
  return (
    <Page title="Lejátszások" intro="Ki mit néz most, és mit nézett az elmúlt fél évben.">
      <Loaded query={playbacks}>
        {({ playing, watched }) => (
          <>
            <Card title="Most">
              {playing.length === 0 && <p>Most senki nem néz semmit.</p>}
              <ul className="list">
                {playing.map((item) => (
                  <li key={`${item.user} ${item.torrent} ${item.file}`}>
                    <div>
                      <strong>{item.file}</strong>
                      <small className="hint">
                        {item.user}, {ago(item.started_at)} kezdte
                      </small>
                      <progress max={1} value={item.progress} aria-label="Eddig ért a lejátszó" />
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
            <Card title="Korábban">
              {watched.length === 0 && <p>Még nincs mit mutatni.</p>}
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
