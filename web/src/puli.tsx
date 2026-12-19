// The puli, the mascot of HunSource. It greets, keeps the viewers company, and explains.

import { type ReactNode, useEffect, useId, useRef, useState } from "react";
import { Icon } from "./icons";
import { t } from "./language";
import idle from "./puli/idle.webp";
import watching from "./puli/watching.webp";
import welcome from "./puli/welcome.webp";

const MOODS = {
  idle: { src: idle, width: 840, height: 412 },
  watching: { src: watching, width: 560, height: 616 },
  welcome: { src: welcome, width: 840, height: 574 },
};

/** Decoration: what it expresses has to be said in words as well. */
export function Puli({ mood }: { mood: keyof typeof MOODS }) {
  return <img className={`puli ${mood}`} alt="" {...MOODS[mood]} />;
}

/** A question mark that the puli answers. For settings that need more than a line or two of explanation. */
export function Help({ about, children }: { about: string; children: ReactNode }) {
  const [isOpen, setOpen] = useState(false);
  const place = useRef<HTMLDivElement>(null);
  const id = useId();

  useEffect(() => {
    if (!isOpen) {
      return;
    }
    const onPress = (event: PointerEvent) => {
      if (!place.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    document.addEventListener("pointerdown", onPress);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onPress);
      document.removeEventListener("keydown", onKey);
    };
  }, [isOpen]);

  return (
    <div className="help" ref={place}>
      <button
        type="button"
        className="ask"
        aria-expanded={isOpen}
        aria-controls={id}
        aria-label={t("Segítség: {about}", { about })}
        onClick={() => setOpen(!isOpen)}
      >
        <Icon name="help" />
      </button>
      {/* It is always there, so that a screen reader notices when the text appears in it. */}
      <div id={id} aria-live="polite" className={isOpen ? "answer" : undefined}>
        {isOpen && (
          <>
            <Puli mood="watching" />
            <div className="bubble">
              <strong>{about}</strong>
              {children}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
