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

import { DOMAIN, type CardConfig, type HassRegistries } from "../card-model";
import { statusEntities } from "../card-child";

/** The labels of the editor forms, in both languages. */
const FORM_LABELS: Record<string, { de: string; en: string }> = {
  child_entity: { de: "Kind", en: "Child" },
  pin: { de: "PIN (optional)", en: "PIN (optional)" },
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
 * The editor form of the **card of the child**.
 *
 * Only the child is a field: the PIN is a display guard for a shared tablet
 * (Q7) and the title overrides the name of the child.
 */
export function childCardForm(): Record<string, unknown> {
  const german = germanBrowser();
  return {
    schema: [
      {
        name: "child_entity",
        required: true,
        selector: {
          entity: { filter: { integration: DOMAIN, domain: "sensor" } },
        },
      },
      { name: "pin", selector: { text: { type: "password" } } },
      { name: "title", selector: { text: {} } },
    ],
    computeLabel: (schema: { name: string }): string => configLabel(schema.name, german),
  };
}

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
