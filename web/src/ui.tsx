// The small pieces that the pages are made of.

import {
  type ComponentProps,
  type KeyboardEvent,
  type ReactNode,
  type RefObject,
  useId,
  useRef,
  useState,
} from "react";
import { Icon } from "./icons";
import { chooseLanguage, LANGUAGE_OPTIONS, language, t } from "./language";

export function Page(props: { title?: string; intro?: ReactNode; isWide?: boolean; children: ReactNode }) {
  const { title, intro, isWide, children } = props;
  return (
    <main className={isWide ? "wide" : undefined}>
      {title && <h1>{title}</h1>}
      {intro && <p className="intro">{intro}</p>}
      {children}
    </main>
  );
}

/** `aside` stands at the end of the line of the title, e.g. a `Help`. */
export function Card({
  title,
  aside,
  children,
}: {
  title?: ReactNode;
  aside?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="card">
      {(title || aside) && (
        <div className="head">
          {title && <h2>{title}</h2>}
          {aside}
        </div>
      )}
      {children}
    </section>
  );
}

/** Only its title is visible until it is opened. `note` stands at the end of that line. */
export function FoldedCard(props: { title: string; note: string; children: ReactNode }) {
  return (
    <section className="card folded">
      <details>
        <summary>
          <h2>{props.title}</h2>
          <span className="hint">{props.note}</span>
          <span className="chevron">
            <Icon name="chevron" />
          </span>
        </summary>
        <div className="stack">{props.children}</div>
      </details>
    </section>
  );
}

export function Field(props: {
  label: string;
  hint?: ReactNode;
  aside?: ReactNode;
  children: (input: { id: string; "aria-describedby"?: string }) => ReactNode;
}) {
  const id = useId();
  const hintId = props.hint ? `${id}-hint` : undefined;
  return (
    <div className="field">
      {props.aside ? (
        <div className="label-head">
          <label htmlFor={id}>{props.label}</label>
          {props.aside}
        </div>
      ) : (
        <label htmlFor={id}>{props.label}</label>
      )}
      {props.children({ id, "aria-describedby": hintId })}
      {props.hint && (
        <small id={hintId} className="hint">
          {props.hint}
        </small>
      )}
    </div>
  );
}

type FieldProps = Omit<Parameters<typeof Field>[0], "children">;
type Typed<Element extends "input" | "textarea"> = FieldProps & {
  value: string;
  onChange: (value: string) => void;
} & Omit<ComponentProps<Element>, "id" | "value" | "onChange">;

/** A field to type in. `action` stands next to it, e.g. a button. */
export function TextField(props: Typed<"input"> & { action?: ReactNode }) {
  const { label, hint, aside, action, value, onChange, ...rest } = props;
  return (
    <Field label={label} hint={hint} aside={aside}>
      {(field) => {
        const input = (
          <input {...field} {...rest} value={value} onChange={(event) => onChange(event.target.value)} />
        );
        return action ? (
          <div className="row">
            {input}
            {action}
          </div>
        ) : (
          input
        );
      }}
    </Field>
  );
}

/** For a text of several lines that a program has made. */
export function TextArea({ label, hint, aside, value, onChange, ...rest }: Typed<"textarea">) {
  return (
    <Field label={label} hint={hint} aside={aside}>
      {(field) => (
        <textarea
          {...field}
          {...rest}
          spellCheck={false}
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </Field>
  );
}

/** Sends what was filled in without leaving the page. */
export function Form({
  onSubmit,
  ...rest
}: Omit<ComponentProps<"form">, "onSubmit"> & { onSubmit: () => void }) {
  return (
    <form
      {...rest}
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    />
  );
}

/** The end of a form: what became of the request, and the button that sends it. */
export function Submit(props: {
  request: { error: unknown; isPending: boolean; isSuccess: boolean };
  done?: string;
  isPlain?: boolean; // not the main thing to do on the page
  children: ReactNode;
}) {
  const { request, done, isPlain, children } = props;
  return (
    <>
      <Result error={request.error} done={request.isSuccess && done} />
      <button type="submit" className={isPlain ? undefined : "primary"} disabled={request.isPending}>
        {children}
      </button>
    </>
  );
}

export function Check(props: {
  label: string;
  hint?: string;
  aside?: ReactNode;
  checked: boolean;
  onChange: (on: boolean) => void;
}) {
  const control = (
    <label className="check">
      <input
        type="checkbox"
        checked={props.checked}
        onChange={(event) => props.onChange(event.target.checked)}
      />
      <span>
        {props.label}
        {props.hint && <small className="hint">{props.hint}</small>}
      </span>
    </label>
  );
  if (!props.aside) {
    return control;
  }
  return (
    <div className="check-head">
      {control}
      {props.aside}
    </div>
  );
}

/** Any number of the trackers can be chosen. */
export function TrackerChecks(props: {
  trackers: { id: string; name: string }[];
  chosen: string[];
  onChange: (chosen: string[]) => void;
}) {
  const { trackers, chosen, onChange } = props;
  if (trackers.length === 0) {
    return <p className="hint">{t("Nincs beállított tracker.")}</p>;
  }
  return trackers.map(({ id, name }) => (
    <Check
      key={id}
      label={name}
      checked={chosen.includes(id)}
      onChange={(isOn) => onChange(isOn ? [...chosen, id] : chosen.filter((other) => other !== id))}
    />
  ));
}

/** A link to another site. */
export function Elsewhere({
  href,
  className,
  children,
}: {
  href: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <a href={href} className={className} target="_blank" rel="noreferrer">
      {children}
    </a>
  );
}

/** For the pages only; what the player shows is one of the user's preferences. */
export function LanguageChoice() {
  return (
    <Select
      aria-label={t("Nyelv")}
      className="small"
      options={LANGUAGE_OPTIONS}
      value={language}
      onChange={chooseLanguage}
    />
  );
}

export function Select<T extends string>(props: {
  options: { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  id?: string;
  className?: string;
  "aria-label"?: string;
  "aria-describedby"?: string;
}) {
  const { options, onChange, ...rest } = props;
  return (
    <select {...rest} onChange={(event) => onChange(event.target.value as T)}>
      {options.map(({ value, label }) => (
        <option key={value} value={value}>
          {label}
        </option>
      ))}
    </select>
  );
}

/** Shows one thing at a time. What belongs to the chosen one has to follow it on the page. */
export function Tabs<T extends string>(props: {
  label: string; // for screen readers
  tabs: { value: T; label: string; count?: number; kind?: string }[]; // `kind`: the class of its colour, if any
  value: T;
  onChange: (value: T) => void;
}) {
  const { label, tabs, value, onChange } = props;

  function move(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    const next = step && tabs[(index + step + tabs.length) % tabs.length];
    if (next) {
      onChange(next.value);
      const buttons = event.currentTarget.parentElement?.children;
      (buttons?.[tabs.indexOf(next)] as HTMLElement | undefined)?.focus();
    }
  }

  return (
    <div className="tabs" role="tablist" aria-label={label}>
      {tabs.map((tab, index) => (
        <button
          key={tab.value}
          type="button"
          role="tab"
          className="tab"
          aria-selected={tab.value === value}
          tabIndex={tab.value === value ? 0 : -1}
          onClick={() => onChange(tab.value)}
          onKeyDown={(event) => move(event, index)}
        >
          {tab.kind && <span className={`key ${tab.kind}`} />}
          {tab.label}
          {tab.count !== undefined && <small>{tab.count}</small>}
        </button>
      ))}
    </div>
  );
}

/** One of several options; those with the same `name` belong together. */
export function Radio(props: {
  name: string;
  label: string;
  hint?: string;
  checked: boolean;
  onChoose: () => void;
}) {
  return (
    <label className="check">
      <input type="radio" name={props.name} checked={props.checked} onChange={props.onChoose} />
      <span>
        {props.label}
        {props.hint && <small className="hint">{props.hint}</small>}
      </span>
    </label>
  );
}

export function Fact({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

/** Something is turned on and works. */
export function Badge({ children }: { children: ReactNode }) {
  return <span className="badge">{children}</span>;
}

/** The state of a request: what went wrong, or that it is done. */
export function Result({ error, done }: { error?: unknown; done?: string | false }) {
  if (error instanceof Error) {
    return (
      <p className="error" role="alert">
        {error.message}
      </p>
    );
  }
  return done ? (
    <p className="done" role="status">
      {done}
    </p>
  ) : null;
}

/** The result of a query: an error, a short wait, or the content. */
export function Loaded<T>(props: { query: { data?: T; error: unknown }; children: (data: T) => ReactNode }) {
  if (props.query.data !== undefined) {
    return props.children(props.query.data);
  }
  return props.query.error ? <Result error={props.query.error} /> : <p className="hint">{t("Betöltés…")}</p>;
}

export function CopyField({ label, value }: { label: string; value: string }) {
  const input = useRef<HTMLInputElement>(null);
  const [copied, setCopied] = useState(false);

  async function copy() {
    input.current?.select();
    // Browsers only offer the clipboard on HTTPS pages, and this one is often opened on the local network.
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(value);
    } else {
      document.execCommand("copy");
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <Field label={label}>
      {(field) => (
        <div className="row">
          <input {...field} ref={input} readOnly value={value} onFocus={(event) => event.target.select()} />
          <button type="button" onClick={copy}>
            {copied ? t("Kimásolva") : t("Másolás")}
          </button>
        </div>
      )}
    </Field>
  );
}

/** A button that first asks whether the user is sure. */
export function ConfirmButton(props: {
  label: string;
  question: ReactNode;
  confirm: string;
  disabled?: boolean;
  onConfirm: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <>
      <button
        type="button"
        className="danger"
        disabled={props.disabled}
        onClick={() => dialog.current?.showModal()}
      >
        {props.label}
      </button>
      <Question dialog={dialog} confirm={props.confirm} onConfirm={props.onConfirm}>
        <p>{props.question}</p>
      </Question>
    </>
  );
}

/** A dialog with a question. Whoever has the reference opens it. */
export function Question(props: {
  dialog: RefObject<HTMLDialogElement | null>;
  confirm: string;
  onConfirm: () => void;
  onCancel?: () => void;
  children: ReactNode;
}) {
  const close = (then?: () => void) => () => {
    props.dialog.current?.close();
    then?.();
  };
  return (
    <dialog ref={props.dialog} onCancel={props.onCancel}>
      {props.children}
      <div className="row end">
        <button type="button" onClick={close(props.onCancel)}>
          {t("Mégse")}
        </button>
        <button type="button" className="danger" onClick={close(props.onConfirm)}>
          {props.confirm}
        </button>
      </div>
    </dialog>
  );
}

/** Puts the chosen options in order; what is not chosen can be added back. */
export function OrderedChoice<T extends string | number>(props: {
  options: { value: T; label: string }[];
  value: T[];
  onChange: (value: T[]) => void;
  fixed?: boolean; // only the order can be changed
  atLeastOne?: boolean; // the last one cannot be taken out
}) {
  const { options, value, onChange } = props;
  const [dragged, setDragged] = useState<T>();
  const label = (item: T) => options.find((option) => option.value === item)?.label ?? String(item);
  const rest = options.filter((option) => !value.includes(option.value));

  function move(item: T, to: number) {
    const next = value.filter((other) => other !== item);
    next.splice(to, 0, item);
    onChange(next);
  }

  return (
    <div className="ordered">
      <ol>
        {value.map((item, index) => (
          // The buttons do the same for those who use a keyboard or a touchscreen.
          <li
            key={item}
            draggable
            className={item === dragged ? "dragged" : undefined}
            onDragStart={() => setDragged(item)}
            onDragEnter={() => dragged !== undefined && dragged !== item && move(dragged, index)}
            onDragOver={(event) => event.preventDefault()}
            onDragEnd={() => setDragged(undefined)}
          >
            <Icon name="grip" size={16} />
            <span>{label(item)}</span>
            <button
              type="button"
              className="small"
              disabled={index === 0}
              aria-label={t("{item} előrébb", { item: label(item) })}
              onClick={() => move(item, index - 1)}
            >
              <Icon name="up" size={15} />
            </button>
            <button
              type="button"
              className="small"
              disabled={index === value.length - 1}
              aria-label={t("{item} hátrébb", { item: label(item) })}
              onClick={() => move(item, index + 1)}
            >
              <Icon name="down" size={15} />
            </button>
            {!props.fixed && !(props.atLeastOne && value.length === 1) && (
              <button
                type="button"
                className="small danger"
                aria-label={t("{item} elvétele", { item: label(item) })}
                onClick={() => onChange(value.filter((other) => other !== item))}
              >
                <Icon name="close" size={15} />
              </button>
            )}
          </li>
        ))}
      </ol>
      {!props.fixed && rest.length > 0 && (
        <div className="chips">
          {rest.map((option) => (
            <button
              key={option.value}
              type="button"
              className="chip add"
              aria-label={`+ ${option.label}`}
              onClick={() => onChange([...value, option.value])}
            >
              <Icon name="plus" size={14} />
              {option.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

/** Options that are taken out one by one, e.g. what the list should not show. */
export function Excluded(props: {
  title: string;
  options: string[];
  value: string[];
  onChange: (value: string[]) => void;
}) {
  return (
    <fieldset className="chips">
      <legend>{props.title}</legend>
      {props.options.map((option) => (
        <label key={option} className="chip exclude">
          <input
            type="checkbox"
            className="unseen"
            checked={props.value.includes(option)}
            onChange={(event) => {
              const others = props.value.filter((other) => other !== option);
              props.onChange(event.target.checked ? [...others, option] : others);
            }}
          />
          {option}
        </label>
      ))}
    </fieldset>
  );
}
