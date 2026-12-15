/**
 * The configuration surface of the LernTausch card (AP48/AP49/AP50).
 *
 * Three things live here, all of them pure so they can be tested without a
 * browser:
 *
 * * **The visual editor form.** The child is chosen from a **dropdown of the
 *   integration's own status sensors** (``sensor.<name>_status``) -- the same
 *   entity selector the action menu uses (``services.yaml``). The slug
 *   ``anna-mustermann`` is never typed by anybody (Q12).
 * * **The normalisation of a configuration.** A card whose child is not (yet)
 *   known is a **valid** card: the normalisation only refuses a broken
 *   configuration, never a missing child (AP49).
 * * **The key of the PIN gate.** It is built from the **configured** child,
 *   never from a guessed one -- otherwise the unlock is written under one key
 *   and read under another, and the PIN is asked again after every reload
 *   (AP50).
 */

import {
  CARD_TYPE,
  DOMAIN,
  type CardConfig,
  type HassRegistries,
} from "./card-model";
import { statusEntities } from "./card-child";

/**
 * The labels of the editor form, in both languages.
 *
 * The labels follow the language of the browser (AP50): the form used to be
 * hard-wired English sentences, so a German dashboard offered an English card.
 */
const FORM_LABELS: Record<string, { de: string; en: string }> = {
  child_entity: { de: "Kind", en: "Child" },
  child_id: { de: "Kind-ID", en: "Child id" },
  pin: { de: "PIN (optional)", en: "PIN (optional)" },
  title: { de: "Titel (optional)", en: "Title (optional)" },
  show_approvals: { de: "Freigaben anzeigen", en: "Show approvals" },
  show_statistics: { de: "Statistik anzeigen", en: "Show statistics" },
};

/** Return the visual-editor label of one config field. */
export function configLabel(name: string, german: boolean): string {
  const label = FORM_LABELS[name];
  return label ? (german ? label.de : label.en) : name;
}

/**
 * Normalise a configuration that came from Home Assistant.
 *
 * Only a **broken** configuration is refused -- a value of the wrong type.
 * A card without a child is fine: the card then shows the empty state and
 * waits for the first WebSocket document (AP49).
 */
export function normalizeCardConfig(config: unknown): CardConfig {
  if (!config || typeof config !== "object") {
    throw new Error(`${CARD_TYPE}: a configuration object is required`);
  }
  const raw = config as Record<string, unknown>;
  // The card writes the resolved child id back into the configuration with a
  // `config-changed` event. Home Assistant reads the new configuration from
  // `event.detail.config`; should a version read the detail itself, the
  // nested configuration is used instead of the wrapper -- the card then
  // keeps its child in either case.
  const nested = raw.config;
  const source =
    nested && typeof nested === "object"
      ? (nested as Record<string, unknown>)
      : raw;
  return {
    child_entity: optionalText(source.child_entity, "child_entity"),
    child_id: optionalText(source.child_id, "child_id"),
    pin: optionalText(source.pin, "pin"),
    title: optionalText(source.title, "title"),
    show_approvals: optionalBoolean(source.show_approvals, "show_approvals"),
    show_statistics: optionalBoolean(source.show_statistics, "show_statistics"),
  };
}

/**
 * Return one optional text field of the configuration.
 *
 * `undefined` and `null` mean "not set"; a value of another type is a broken
 * configuration and is refused -- the error card of Home Assistant says more
 * than a silently ignored field.
 */
function optionalText(value: unknown, name: string): string | undefined {
  if (value === undefined || value === null) return undefined;
  if (typeof value !== "string") {
    throw new Error(`${CARD_TYPE}: ${name} must be a string`);
  }
  const trimmed = value.trim();
  return trimmed || undefined;
}

/**
 * Return one optional switch of the configuration.
 *
 * A switch that is not set is **off**: the card is used by children today, and
 * the approvals of a parent are an opt-in (AP62). A value that is not a
 * boolean is a broken configuration and is refused.
 */
function optionalBoolean(value: unknown, name: string): boolean {
  if (value === undefined || value === null) return false;
  if (typeof value !== "boolean") {
    throw new Error(`${CARD_TYPE}: ${name} must be a boolean`);
  }
  return value;
}

/**
 * The schema of the visual editor.
 *
 * The child is an **entity** on the integration's own sensors -- the user
 * picks the child by name, never by id (AP48). The `child_id` is not a field
 * of the form: it is derived from the entity and written back into the
 * configuration by the card itself.
 */
export function configForm(german: boolean): Record<string, unknown> {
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
      {
        // The parent's waiting answers (AP62). The switch is off by default:
        // the card is the child's card, and the approvals are the parent's
        // opt-in.
        name: "show_approvals",
        selector: { boolean: {} },
      },
      // The learning statistics of every child (AP20), the parent's opt-in too.
      { name: "show_statistics", selector: { boolean: {} } },
    ],
    computeLabel: (schema: { name: string }): string => configLabel(schema.name, german),
  };
}

/**
 * The configuration a new card starts with.
 *
 * It is filled **only when there is exactly one child** (AP48): with several
 * children a guess would show the wrong child, and the dropdown asks the
 * user instead.
 */
export function stubConfig(hass: HassRegistries | undefined): CardConfig {
  const entities = statusEntities(hass);
  return entities.length === 1 ? { child_entity: entities[0] } : {};
}

/**
 * The key the PIN gate is stored under.
 *
 * It is built from the **configured** child -- the entity the user picked or
 * the child id of the configuration. A guessed child is never part of it: the
 * guess may change with the registries, and the unlock would then be read
 * under a different key than it was written (AP50).
 */
export function pinKey(config: CardConfig | undefined): string {
  const scope = config?.child_entity || config?.child_id || "unknown";
  return `lerntausch-pin-${scope}`;
}

/**
 * Whether two configurations speak for the same child.
 *
 * The card writes the resolved child id back into the configuration (AP48),
 * so a configuration that only gained its `child_id` is still the same child --
 * and the open task stays.
 */
export function sameChild(before: CardConfig, after: CardConfig): boolean {
  if (before.child_entity && after.child_entity) {
    return before.child_entity === after.child_entity;
  }
  if (before.child_id && after.child_id) {
    return before.child_id === after.child_id;
  }
  return before.child_entity === after.child_entity && before.child_id === after.child_id;
}
