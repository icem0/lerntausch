/**
 * The labels of the keys the config panel shows (December 2026).
 *
 * A task carries technical keys -- its Fach (``geography``), its topics
 * (``fluss``) and its kind (``mc``). The panel shows them in words: the Fach and
 * topic names come from the integration's backend translations (the blocks
 * ``selector.catalog_subject`` and ``selector.catalog_topic`` the import action
 * already uses), with a built-in fallback while they load.
 */

import { subjectLabel as subjectName } from "./card-subject";
import type { PanelStrings } from "./panel-strings";

/** Look one key of a translation block up; an empty string when unknown. */
export type PanelLabels = (block: string, key: string) => string;

/** Replace the ``%name%`` placeholders of a string. */
export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/%(\w+)%/g, (match, name: string) =>
    name in values ? String(values[name]) : match,
  );
}

/** The name of a Fach. */
export function subjectLabel(key: string, language?: string, labels?: PanelLabels): string {
  return (
    labels?.("catalog_subject", key) ||
    labels?.("task_subject", key) ||
    subjectName(key, language)
  );
}

/** The name of a language code in the language of the panel (``de`` → „Deutsch“). */
export function languageLabel(code: string, language?: string): string {
  try {
    // ``Intl.DisplayNames`` is in every browser Home Assistant supports; the
    // build's ``lib`` predates it, hence the narrow type here.
    type Names = new (locales: string[], options: { type: string }) => { of(code: string): string | undefined };
    const DisplayNames = (Intl as unknown as { DisplayNames?: Names }).DisplayNames;
    const name = DisplayNames ? new DisplayNames([language || "en"], { type: "language" }).of(code) : undefined;
    return name ? name.charAt(0).toUpperCase() + name.slice(1) : code;
  } catch {
    return code;
  }
}

/** The name of a topic; an unknown (self-made) tag is shown as it is. */
export function topicLabel(key: string, labels?: PanelLabels): string {
  return labels?.("catalog_topic", key) || key;
}

/** The name of a school type; an unknown key is shown as it is. */
export function schoolTypeLabel(key: string, labels?: PanelLabels): string {
  return labels?.("catalog_school_type", key) || key;
}

/** The name of a task kind. */
export function kindLabel(kind: string, strings: PanelStrings): string {
  if (kind === "math") return strings.kindMath;
  if (kind === "mc") return strings.kindMc;
  if (kind === "vocab") return strings.kindVocab;
  return kind;
}
