/**
 * The card strings, from Home Assistant (AP52).
 *
 * The card used to carry two hand-written language trees (German and
 * English). Those trees are no Home Assistant translation set: they are
 * neither validated by HA nor maintained by the HA translators -- so a
 * Home Assistant in French showed an English card.
 *
 * The strings therefore live in the **backend translations** of the
 * integration (``translations/<language>.json``) and are loaded through the
 * core API ``hass.loadBackendTranslation(category, domain)``.
 *
 * **The category.** The backend serves a *category* of an integration --
 * the second level of its translation file. ``homeassistant/helpers/
 * translation.py`` reads it in ``build_resources()`` as
 * ``component_strings.get(category)``, and the core frontend asks for it
 * with ``loadBackendTranslation(category, domain)``. The card's strings
 * therefore live under the category ``selector``, in the block ``card``:
 *
 *     "selector": { "card": { "options": { "offer": "Offer a challenge" } } }
 *
 * The core frontend reads exactly that path for the select options of a
 * config flow (``ha-selector-select.ts``:
 * ``localizeValue(`${translationKey}.options.${value}`)``), and the core
 * schema accepts free option keys there -- so the block is a legal
 * translation file for ``hassfest``.
 *
 * **The fallback.** The built-in trees stay: they answer while the load is
 * pending and for every string Home Assistant does not know. The order is
 * always *the translations of Home Assistant first, the fallback second*.
 */

import { EXERCISE_CARD_NAMES } from "./card-exercise-strings";
import { type Hass, type StringOverrides, type Strings } from "./card-model";

/** The category of the integration the card strings live in. */
export const CARD_CATEGORY = "selector";

/** The domain of the integration the card belongs to. */
export const CARD_DOMAIN = "lerntausch";

/** The block of the category the card strings live in. */
export const CARD_BLOCK = "card";

/**
 * The key of one card string in the backend translations.
 *
 * The core flattens the translation file, so the key of a string is
 * ``component.<domain>.<category>.<block>.options.<name>``.
 */
export function cardKey(name: string): string {
  return `component.${CARD_DOMAIN}.${CARD_CATEGORY}.${CARD_BLOCK}.options.${name}`;
}

/**
 * The name of every plain string of the card in the backend translations.
 *
 * The names are snake case -- the core schema wants a translation key
 * (``[a-z0-9-_]+``), and the card reads them back into its own camel case
 * fields.
 */
const STRING_NAMES: Record<keyof Omit<Strings, "phases">, string> = {
  ...EXERCISE_CARD_NAMES,
  noChild: "no_child",
  noChallenge: "no_challenge",
  offer: "offer",
  submit: "submit",
  answer: "answer",
  correct: "correct",
  wrong: "wrong",
  locked: "locked",
  attempts: "attempts",
  due: "due",
  grade: "grade",
  schoolType: "school_type",
  pin: "pin",
  unlock: "unlock",
  wrongPin: "wrong_pin",
  error: "error",
  loading: "loading",
  approvals: "approvals",
  approve: "approve",
  deny: "deny",
  noApprovals: "no_approvals",
  approved: "approved",
  denied: "denied",
  statistics: "statistics",
  statChild: "stat_child",
  statToday: "stat_today",
  statWeek: "stat_week",
  statTotal: "stat_total",
  statRate: "stat_rate",
  statAttempts: "stat_attempts",
  statOpen: "stat_open",
  noStatistics: "no_statistics",
  statNote: "stat_note",
};

/**
 * The name of every phase of the card in the backend translations.
 *
 * The phases are **flat**: the core schema accepts text values only under
 * ``options``, so the phase map is stored as ``phases_<phase>``.
 */
const PHASE_NAMES: Record<string, string> = {
  idle: "phases_idle",
  offered: "phases_offered",
  answered: "phases_answered",
  unlocked: "phases_unlocked",
  graded: "phases_graded",
  locked_out: "phases_locked_out",
  expired: "phases_expired",
};

/**
 * Load the card strings from Home Assistant.
 *
 * The load is **asynchronous** -- ``loadBackendTranslation`` answers with a
 * promise -- so the card keeps its fallback until this resolves. A frontend
 * without the API and a failed load both leave the fallback in place: a card
 * that shows English is better than a card that shows nothing.
 */
export async function loadCardStrings(hass: Hass): Promise<StringOverrides> {
  const overrides: StringOverrides = { strings: {}, phases: {} };
  const load = hass.loadBackendTranslation;
  if (!load) return overrides;
  let localize: (key: string) => string;
  try {
    localize = await load(CARD_CATEGORY, CARD_DOMAIN);
  } catch {
    return overrides;
  }
  for (const [field, name] of Object.entries(STRING_NAMES)) {
    const value = localize(cardKey(name));
    if (value) overrides.strings[field as keyof typeof overrides.strings] = value;
  }
  for (const [phase, name] of Object.entries(PHASE_NAMES)) {
    const value = localize(cardKey(name));
    if (value) overrides.phases[phase] = value;
  }
  return overrides;
}

/**
 * The strings of the card, loaded from Home Assistant (AP52).
 *
 * The card holds one of these and asks it to load the strings of the
 * current language. It answers with the strings of Home Assistant -- and
 * with `undefined` while the load is pending, so the card shows its
 * built-in fallback in the meantime.
 *
 * The load happens **once per language**: a card whose language does not
 * change does not ask again, and a load that arrives after the language
 * changed is dropped -- its strings would be the wrong ones.
 */
export class CardStrings {
  private _overrides?: StringOverrides;
  private _language?: string;

  /** The strings of Home Assistant, once they have arrived. */
  get overrides(): StringOverrides | undefined {
    return this._overrides;
  }

  /**
   * Load the strings of a language and report whether they have arrived.
   *
   * The card renders again when they have: the strings are part of the
   * markup, so the card has to show them as soon as they are there.
   */
  async load(hass: Hass, language: string): Promise<boolean> {
    if (this._language === language) return false;
    this._language = language;
    const overrides = await loadCardStrings(hass);
    // The language may have changed while the load was running.
    if (this._language !== language) return false;
    this._overrides = overrides;
    return true;
  }
}
