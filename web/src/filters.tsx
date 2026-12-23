// Looking through a list: by words, and by user.

import { type ReactNode, useState } from "react";
import { locale, t } from "./language";
import { Field, Select } from "./ui";

/** Whether a text has every word that was typed. The names of torrents have dots instead of spaces. */
export function matcher(search: string): (text: string) => boolean {
  const words = search.toLocaleLowerCase(locale).split(/[\s.]+/);
  return (text) => {
    const lower = text.toLocaleLowerCase(locale);
    return words.every((word) => lower.includes(word));
  };
}

/** A field to choose one of the users in, if there is any. `chosen` is empty while everybody counts. */
export function useUserFilter(names: (string | null | undefined)[]): { chosen: string; field: ReactNode } {
  const [user, setUser] = useState("");
  const users = [...new Set(names.filter((name) => name != null))].sort((one, other) =>
    one.localeCompare(other, locale),
  );
  const chosen = users.includes(user) ? user : "";
  const options = [
    { value: "", label: t("Mindegyik") },
    ...users.map((name) => ({ value: name, label: name })),
  ];
  const field = users.length > 0 && (
    <Field label={t("Felhasználó")}>
      {(field) => <Select {...field} options={options} value={chosen} onChange={setUser} />}
    </Field>
  );
  return { chosen, field };
}

/** How many are left, if the filters have hidden any. */
export function FoundCount({ count, all }: { count: number; all: number }) {
  return count < all ? (
    <p className="hint" role="status">
      {t("{count} találat", { count })}
    </p>
  ) : null;
}
