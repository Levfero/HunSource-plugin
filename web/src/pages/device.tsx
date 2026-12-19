import { type FormEvent, useState } from "react";
import { api } from "../api";
import { Card, CopyField, Field, Page, Result } from "../ui";

export function DevicePage() {
  const [code, setCode] = useState("");
  const approve = api.useMutation("post", "/web/pairing", { onSuccess: () => setCode("") });

  function submit(event: FormEvent) {
    event.preventDefault();
    approve.mutate({ body: { code } });
  }

  return (
    <Page title="Eszköz párosítása" intro="Olyan lejátszóhoz, amely kódot mutat, például Kodihoz a tévén.">
      <Card title="1. A lejátszón">
        <p>A StremHU Kodi-kiegészítőjében ezt a címet add meg:</p>
        <CopyField label="A szerver címe" value={window.location.origin} />
      </Card>
      <Card title="2. Itt">
        <p>A lejátszó mutat egy négyjegyű kódot. Ha beírod, a te nevedben fogja használni a szervert.</p>
        <form onSubmit={submit} onChange={() => approve.reset()}>
          <Field label="Kód">
            {(field) => (
              <input
                {...field}
                required
                inputMode="numeric"
                autoComplete="off"
                maxLength={4}
                value={code}
                onChange={(event) => setCode(event.target.value)}
              />
            )}
          </Field>
          <Result error={approve.error} done={approve.isSuccess && "Kész, az eszköz be van jelentkezve."} />
          <button type="submit" className="primary" disabled={approve.isPending}>
            Párosítás
          </button>
        </form>
      </Card>
    </Page>
  );
}
