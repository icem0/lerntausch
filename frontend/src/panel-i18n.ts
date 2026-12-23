/**
 * The strings of the config panel, from Home Assistant (AP21).
 *
 * The panel follows the pattern of the card (**AP52**): the strings live in the
 * **backend translations** of the integration
 * (``translations/<language>.json``) and are loaded through the core API
 * ``hass.loadBackendTranslation(category, domain)``.
 *
 * **The category.** The backend serves a *category* of an integration -- the
 * second level of its translation file -- and the core frontend asks for it
 * with ``loadBackendTranslation(category, domain)``. The panel's strings
 * therefore live under the category ``selector``, in the block ``panel``:
 *
 *     "selector": { "panel": { "options": { "children": "Kinder" } } }
 *
 * The core schema accepts free option keys there, so the block is a legal
 * translation file for ``hassfest`` -- the same shape the card's block has.
 *
 * **The fallback.** The built-in trees stay: they answer while the load is
 * pending and for every string Home Assistant does not know. The order is
 * always *the translations of Home Assistant first, the fallback second*.
 */

import { type PanelLabels } from "./panel-labels";
import { type PanelHass } from "./panel-model";
import { type PanelStrings } from "./panel-strings";
import { NOTE_STRING_NAMES } from "./panel-strings-notes";
import { REWARD_STRING_NAMES } from "./panel-strings-rewards";
import { EXERCISE_STRING_NAMES } from "./panel-strings-exercises";
import { RESET_STRING_NAMES } from "./panel-strings-reset";
import { PEOPLE_STRING_NAMES } from "./panel-strings-people";
import { ASSIGNMENT_STRING_NAMES } from "./panel-strings-assignments";
import { TASK_SET_STRING_NAMES } from "./panel-strings-sets";
import { TASK_TOOL_STRING_NAMES } from "./panel-strings-tasks";

/** The category of the integration the panel strings live in. */
export const PANEL_CATEGORY = "selector";

/** The domain of the integration the panel belongs to. */
export const PANEL_DOMAIN = "lerntausch";

/** The block of the category the panel strings live in. */
export const PANEL_BLOCK = "panel";

/**
 * The key of one panel string in the backend translations.
 *
 * The core flattens the translation file, so the key of a string is
 * ``component.<domain>.<category>.<block>.options.<name>``.
 */
export function panelKey(name: string): string {
  return `component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${PANEL_BLOCK}.options.${name}`;
}

/**
 * The name of every plain string of the panel in the backend translations.
 *
 * The names are snake case -- the core schema wants a translation key
 * (``[a-z0-9-_]+``) -- and the panel reads them back into its own camel case
 * fields.
 */
export const PANEL_STRING_NAMES: Record<keyof PanelStrings, string> = {
  ...TASK_TOOL_STRING_NAMES,
  ...TASK_SET_STRING_NAMES,
  ...REWARD_STRING_NAMES,
  ...EXERCISE_STRING_NAMES,
  ...RESET_STRING_NAMES,
  ...ASSIGNMENT_STRING_NAMES,
  ...PEOPLE_STRING_NAMES,
  ...NOTE_STRING_NAMES,
  heading: "heading",
  reload: "reload",
  hint: "hint",
  loading: "loading",
  error: "error",
  noRights: "no_rights",
  timeout: "timeout",
  empty: "empty",
  children: "children",
  tasks: "tasks",
  rules: "rules",
  rewards: "rewards",
  choreopsLinks: "choreops_links",
  choreopsRewards: "choreops_rewards",
  parents: "parents",
  repairIssues: "repair_issues",
  name: "name",
  account: "account",
  noAccount: "no_account",
  grade: "grade",
  birthYear: "birth_year",
  schoolType: "school_type",
  question: "question",
  kind: "kind",
  privilege: "privilege",
  ruleTasks: "rule_tasks",
  attempts: "attempts",
  expiry: "expiry",
  lockout: "lockout",
  approval: "approval",
  noApproval: "no_approval",
  entity: "entity",
  action: "action",
  value: "value",
  revert: "revert",
  child: "child",
  choreopsUser: "choreops_user",
  choreopsReward: "choreops_reward",
  cost: "cost",
  bonus: "bonus",
  notify: "notify",
  notifyEnabled: "notify_enabled",
  ownView: "own_view",
  on: "on",
  off: "off",
  none: "none",
  noChildren: "no_children",
  noTasks: "no_tasks",
  noRules: "no_rules",
  noRewards: "no_rewards",
  noLinks: "no_links",
  noChoreOpsRewards: "no_choreops_rewards",
  noParents: "no_parents",
  tabOverview: "tab_overview",
  tabChoreops: "tab_choreops",
  pages: "pages",
  openSettings: "open_settings",
  overviewHint: "overview_hint",
  search: "search",
  searchPlaceholder: "search_placeholder",
  subject: "subject",
  topics: "topics",
  allSubjects: "all_subjects",
  noSubject: "no_subject",
  allGrades: "all_grades",
  noGrade: "no_grade",
  gradeN: "grade_n",
  allKinds: "all_kinds",
  allTopics: "all_topics",
  groupBy: "group_by",
  groupNone: "group_none",
  usedBy: "used_by",
  notUsed: "not_used",
  range: "range",
  filtered: "filtered",
  noMatch: "no_match",
  resetFilters: "reset_filters",
  previous: "previous",
  next: "next",
  pageOf: "page_of",
  perPage: "per_page",
  more: "more",
  kindMath: "kind_math",
  kindMc: "kind_mc",
  kindVocab: "kind_vocab",
  exchange: "exchange",
  exchangeHint: "exchange_hint",
  exportJson: "export_json",
  exportCsv: "export_csv",
  exportDone: "export_done",
  exchangeSkipped: "exchange_skipped",
  importDocument: "import_document",
  importFile: "import_file",
  importCheck: "import_check",
  importRun: "import_run",
  exchangeChecked: "exchange_checked",
  exchangeImported: "exchange_imported",
};

/**
 * Load the panel strings from Home Assistant.
 *
 * The load is **asynchronous** -- ``loadBackendTranslation`` answers with a
 * promise -- so the panel keeps its fallback until this resolves. A frontend
 * without the API and a failed load both leave the fallback in place.
 */
export async function loadPanelStrings(hass: PanelHass): Promise<Partial<PanelStrings>> {
  return (await loadPanelTranslations(hass)).overrides;
}

/** The panel strings plus a lookup of the other ``selector`` blocks. */
async function loadPanelTranslations(
  hass: PanelHass,
): Promise<{ overrides: Partial<PanelStrings>; labels?: PanelLabels }> {
  const overrides: Partial<PanelStrings> = {};
  const load = hass.loadBackendTranslation;
  if (!load) return { overrides };
  let localize: (key: string) => string;
  try {
    localize = await load(PANEL_CATEGORY, PANEL_DOMAIN);
  } catch {
    return { overrides };
  }
  for (const [field, name] of Object.entries(PANEL_STRING_NAMES)) {
    const value = localize(panelKey(name));
    if (value) overrides[field as keyof PanelStrings] = value;
  }
  // The names of the Fächer and topics: the blocks the import action uses.
  const labels: PanelLabels = (block, key) => {
    try {
      return localize(`component.${PANEL_DOMAIN}.${PANEL_CATEGORY}.${block}.options.${key}`) || "";
    } catch {
      return "";
    }
  };
  return { overrides, labels };
}

/**
 * The strings of the panel, loaded from Home Assistant.
 *
 * The panel holds one of these and asks it to load the strings of the current
 * language. It answers with the strings of Home Assistant -- and with
 * ``undefined`` while the load is pending, so the panel shows its built-in
 * fallback in the meantime.
 *
 * The load happens **once per language**: a panel whose language does not
 * change does not ask again, and a load that arrives after the language
 * changed is dropped -- its strings would be the wrong ones.
 */
export class PanelStringsLoader {
  private _overrides?: Partial<PanelStrings>;
  private _labels?: PanelLabels;
  private _language?: string;

  /** The names of Fächer and topics, once the translations have arrived. */
  get labels(): PanelLabels | undefined {
    return this._labels;
  }

  /** The strings of Home Assistant, once they have arrived. */
  get overrides(): Partial<PanelStrings> | undefined {
    return this._overrides;
  }

  /**
   * Load the strings of a language and report whether they have arrived.
   *
   * The panel renders again when they have: the strings are part of the
   * markup, so the panel has to show them as soon as they are there.
   */
  async load(hass: PanelHass, language: string): Promise<boolean> {
    if (this._language === language) return false;
    this._language = language;
    const { overrides, labels } = await loadPanelTranslations(hass);
    // The language may have changed while the load was running.
    if (this._language !== language) return false;
    this._overrides = overrides;
    this._labels = labels;
    return true;
  }
}
