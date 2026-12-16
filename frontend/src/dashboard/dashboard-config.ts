/**
 * The **configuration surface** of the two cards of the dashboard.
 *
 * The card of the child is addressed by the **status sensor** of the child --
 * the entity dropdown of the editor offers the integration's own sensors, so
 * the user picks "Anna" and never types a slug (Q12, AP48). The card of the
 * parent needs **no** selection at all: it shows every child.
 *
 * The forms are plain objects (Home Assistant's ``getConfigForm``), and the
 * labels follow the language of the browser -- a German dashboard should not
 * offer an English card.
 */

import { type CardConfig, type HassRegistries } from "../card-model";
import { statusEntities } from "../card-child";

/** One child the editor offers: its status sensor and its name. */
export interface ChildChoice {
  entity: string;
  name: string;
}

/**
 * The children the editor of the child card offers, by **name**.
 *
 * The old form showed Home Assistant's entity picker: it listed every
 * LernTausch sensor (the exercise sensors too) under the name "Status", so a
 * parent had to know that "Status · Familie ▸ Anna" means "Anna". The editor
 * now lists the children themselves -- the name is the one of the child's
 * device, the value stays the status sensor, so old configurations keep
 * working.
 */
export function childChoices(hass: HassRegistries | undefined): ChildChoice[] {
  return statusEntities(hass)
    .map((entity) => {
      const deviceId = hass?.entities?.[entity]?.device_id;
      const device = deviceId ? hass?.devices?.[deviceId] : undefined;
      return { entity, name: device?.name_by_user || device?.name || entity };
    })
    .sort((one, other) => one.name.localeCompare(other.name));
}

/** The labels of the editor forms, in both languages. */
const FORM_LABELS: Record<string, { de: string; en: string }> = {
  child_entity: { de: "Kind", en: "Child" },
  automatic: {
    de: "Automatisch (das angemeldete Kind)",
    en: "Automatic (the child that is logged in)",
  },
  child_help: {
    de: "Meldet sich ein Kind mit seinem eigenen Konto an, sieht es immer seine eigene Karte. Die Auswahl gilt, wenn ein Elternkonto die Karte zeigt.",
    en: "A child that logs in with its own account always sees its own card. The choice counts when a parent account shows the card.",
  },
  no_children: {
    de: "Noch kein Kind angelegt: Einstellungen → Geräte & Dienste → LernTausch → Kind hinzufügen.",
    en: "No child yet: Settings → Devices & services → LernTausch → add a child.",
  },
  unknown_entity: {
    de: "Diese Entität gibt es nicht (mehr). Bitte das Kind neu wählen.",
    en: "This entity does not exist (any more). Please choose the child again.",
  },
  pin: { de: "PIN (optional)", en: "PIN (optional)" },
  pin_help: {
    de: "Nur ein Anzeigeschutz für ein gemeinsames Tablet, kein Ersatz für eigene Konten.",
    en: "Only a display guard for a shared tablet, no replacement for own accounts.",
  },
  title: { de: "Titel (optional)", en: "Title (optional)" },
};

/** Return the label of one field of the editor form. */
export function configLabel(name: string, german: boolean): string {
  const label = FORM_LABELS[name];
  return label ? (german ? label.de : label.en) : name;
}

/** Whether the browser speaks German. */
export function germanBrowser(): boolean {
  return (navigator.language || "en").toLowerCase().startsWith("de");
}

/**
 * The fields of the editor of the **card of the child** (``child-card-editor.ts``).
 *
 * The child is a list of names, not an entity picker; the PIN is a display
 * guard for a shared tablet (Q7) and the title overrides the name of the child.
 * The names are listed here so ``tests/test_examples.py`` knows the options.
 */
export const CHILD_CARD_FIELDS = [
  { name: "child_entity" },
  { name: "pin" },
  { name: "title" },
] as const;

/**
 * The editor form of the **card of the parent**.
 *
 * The parent card speaks for every child, so there is nothing to choose: the
 * form is empty, and the card says in a sentence when the account behind it
 * is no parent account.
 */
export function parentCardForm(): Record<string, unknown> {
  const german = germanBrowser();
  return {
    schema: [{ name: "title", selector: { text: {} } }],
    computeLabel: (schema: { name: string }): string => configLabel(schema.name, german),
  };
}

/**
 * The description of the card of the child in the picker.
 *
 * It follows the language of the browser: it used to be a hard-wired English
 * sentence, so a German dashboard offered an English card.
 */
export function pickerDescription(language?: string): string {
  return (language || "en").toLowerCase().startsWith("de")
    ? "Level, Punkte, Serie und die offene Aufgabe eines LernTausch-Kindes"
    : "Level, points, streak and the open challenge of one LernTausch child";
}

/**
 * The configuration a new card starts with.
 *
 * It is filled **only when there is exactly one child** (AP48): with several
 * children a guess would show the wrong child, so the dropdown asks the user
 * instead.
 */
export function stubConfig(hass: HassRegistries | undefined): CardConfig {
  const entities = statusEntities(hass);
  return entities.length === 1 ? { child_entity: entities[0] } : {};
}

/** Whether a language is German. */
export function isGerman(language?: string): boolean {
  return (language || "en").toLowerCase().startsWith("de");
}
