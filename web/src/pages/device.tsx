import { type SubmitEvent, useState } from "react";
import { api } from "../api";
import { IS_DEMO } from "../demo";
import { t } from "../language";
import { Card, CopyField, Field, Page, Result } from "../ui";

export function DevicePage() {
  const [code, setCode] = useState("");
  const approve = api.useMutation("post", "/web/pairing", { onSuccess: () => setCode("") });

  function submit(event: SubmitEvent) {
    event.preventDefault();
    approve.mutate({ body: { code } });
  }

  return (
    <Page
      title={t("Eszköz párosítása")}
      intro={t("Olyan lejátszóhoz, amely kódot mutat, például Kodihoz a tévén.")}
    >
      <Card title={t("1. A lejátszón")}>
        <p>{t("A StremHU Kodi-kiegészítőjében ezt a címet add meg:")}</p>
        <CopyField
          label={t("A szerver címe")}
          value={IS_DEMO ? "http://192.168.1.10:7070" : window.location.origin}
        />
      </Card>
      <Card title={t("2. Itt")}>
        <p>
          {t("A lejátszó mutat egy négyjegyű kódot. Ha beírod, a te nevedben fogja használni a szervert.")}
        </p>
        <form onSubmit={submit} onChange={() => approve.reset()}>
          <Field label={t("Kód")}>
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
          <Result
            error={approve.error}
            done={approve.isSuccess && t("Kész, az eszköz be van jelentkezve.")}
          />
          <button type="submit" className="primary" disabled={approve.isPending}>
            {t("Párosítás")}
          </button>
        </form>
      </Card>
    </Page>
  );
}
