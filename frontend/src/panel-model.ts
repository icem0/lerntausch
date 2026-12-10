/**
 * Types, strings and styles of the LernTausch config panel (AP21).
 *
 * The panel is the integration's own page under **Settings > Devices &
 * services**: it shows the children, the tasks and the rules of the entry at
 * once, because the config subentries -- one little form per object -- make a
 * parent open every single one to see what is configured here.
 *
 * The panel is **read-only**. The subentry flows stay the way the
 * configuration is changed: a second editor here could drift away from them.
 *
 * The document is the one the WebSocket command ``lerntausch/get_state``
 * returns -- the rights-filtered view of the entry (``ws_payload_filter``).
 * A **parent** gets the whole document, a **child** gets their own status and
 * their own challenges and nothing else, so the panel shows the empty state to
 * a viewer without the parent's rights.
 */

/**
 * The tag name of the panel's web component.
 *
 * It is the name core's frontend creates for the panel
 * (``webcomponent_name`` of ``panel_custom.async_register_panel``), so the
 * backend and the frontend have to name it the same way.
 */
export const PANEL_TYPE = "lerntausch-panel";

/** One child of the entry, as the rights-filtered document holds them. */
export interface PanelChild {
  child_id?: string;
  name?: string;
  /** The class (Jahrgangsstufe) the child is in. */
  grade?: number;
  birth_year?: number | null;
  school_type?: string | null;
  /** The Home Assistant account of the child, if one is linked. */
  ha_user_id?: string | null;
}

/** One task of the entry, as the rights-filtered document holds them. */
export interface PanelTask {
  task_id?: string;
  kind?: string;
  payload?: { question?: unknown; grade?: unknown };
}

/** One rule of the entry, as the rights-filtered document holds them. */
export interface PanelRule {
  rule_id?: string;
  privilege?: string;
  task_ids?: string[];
  max_attempts?: number;
  expiry_minutes?: number;
  lockout_minutes?: number;
  require_approval?: boolean;
}

/**
 * The document the panel reads.
 *
 * It is the parent's view of the entry: the whole state plus the repair notes
 * and (since AP62) the waiting answers. The panel reads the configuration
 * half of it and nothing else.
 */
export interface PanelDocument {
  children?: PanelChild[];
  tasks?: PanelTask[];
  rules?: PanelRule[];
  repair_issues?: string[];
}

/** The part of `hass` the panel reads. */
export interface PanelHass {
  language?: string;
  callWS<T = unknown>(message: Record<string, unknown>): Promise<T>;
  loadBackendTranslation?(
    category: string,
    domain?: string | string[],
  ): Promise<(key: string) => string>;
}

/** The panel the frontend hands to the element. */
export interface PanelInfo {
  url_path?: string;
  title?: string;
  /**
   * The config the backend registered the panel with.
   *
   * It carries the id of the entry the panel belongs to, so the panel reads
   * that entry's document and not the one of another family.
   */
  config?: { config_entry_id?: string };
}

/** One child, ready to be shown. */
export interface PanelChildRow {
  id: string;
  name: string;
  /** The linked Home Assistant account -- empty when none is linked. */
  account: string;
  grade?: number;
  birthYear?: number;
  schoolType?: string;
}

/** One task, ready to be shown. */
export interface PanelTaskRow {
  id: string;
  question: string;
  kind: string;
  /** The class the task is meant for, when it names one. */
  grade?: number;
}

/** One rule, ready to be shown. */
export interface PanelRuleRow {
  id: string;
  privilege: string;
  /** The questions of the tasks the rule names. */
  tasks: string[];
  maxAttempts?: number;
  expiryMinutes?: number;
  lockoutMinutes?: number;
  requiresApproval: boolean;
}

/** What the panel may show for one document. */
export interface PanelResolution {
  /**
   * Whether the document is a parent's view.
   *
   * Only the parent's document carries the children; a child's carries their
   * own status and their own challenges. The panel therefore shows the
   * configuration to a parent and the empty state to everybody else.
   */
  isParent: boolean;
  children: PanelChildRow[];
  tasks: PanelTaskRow[];
  rules: PanelRuleRow[];
  repairIssues: string[];
}

function text(value: unknown): string {
  // A trimmed string, or an empty string for anything else.
  if (typeof value !== "string") return "";
  return value.trim();
}

function optionalNumber(value: unknown): number | undefined {
  // A number, or undefined when the value is not one.
  if (typeof value !== "number" || Number.isNaN(value)) return undefined;
  return value;
}

/** The question of a task, or its id when the task carries none. */
function questionOf(task: PanelTask): string {
  const question = text(task.payload?.question);
  if (question) return question;
  return text(task.task_id);
}

/** One child of the document, ready to be shown. */
function childRow(child: PanelChild): PanelChildRow {
  const id = text(child.child_id);
  return {
    id,
    name: text(child.name) || id,
    account: text(child.ha_user_id),
    grade: optionalNumber(child.grade),
    birthYear: optionalNumber(child.birth_year),
    schoolType: text(child.school_type) || undefined,
  };
}

/** One task of the document, ready to be shown. */
function taskRow(task: PanelTask): PanelTaskRow {
  const id = text(task.task_id);
  return {
    id,
    question: questionOf(task),
    kind: text(task.kind),
    grade: optionalNumber(task.payload?.grade),
  };
}

/**
 * One rule of the document, ready to be shown.
 *
 * The tasks a rule names are shown as the **questions** of those tasks: the
 * ids are slugs a parent never typed and never saw.
 */
function ruleRow(rule: PanelRule, questions: Map<string, string>): PanelRuleRow {
  const ids = Array.isArray(rule.task_ids) ? rule.task_ids : [];
  return {
    id: text(rule.rule_id),
    privilege: text(rule.privilege),
    tasks: ids.map((id) => questions.get(text(id)) ?? text(id)),
    maxAttempts: optionalNumber(rule.max_attempts),
    expiryMinutes: optionalNumber(rule.expiry_minutes),
    lockoutMinutes: optionalNumber(rule.lockout_minutes),
    requiresApproval: rule.require_approval === true,
  };
}

/**
 * Resolve one document into the three lists the panel shows.
 *
 * The function is pure, so the resolution can be tested without a browser
 * (see ``panel-model.test.ts``) -- and so the panel cannot show more than the
 * document carries.
 */
export function resolvePanel(document?: PanelDocument): PanelResolution {
  const children = Array.isArray(document?.children) ? document.children : [];
  const tasks = Array.isArray(document?.tasks) ? document.tasks : [];
  const rules = Array.isArray(document?.rules) ? document.rules : [];
  const questions = new Map<string, string>();
  for (const task of tasks) {
    const id = text(task.task_id);
    if (id) questions.set(id, questionOf(task));
  }
  const issues = Array.isArray(document?.repair_issues) ? document.repair_issues : [];
  return {
    isParent: Array.isArray(document?.children),
    children: children.map(childRow),
    tasks: tasks.map(taskRow),
    rules: rules.map((rule) => ruleRow(rule, questions)),
    repairIssues: issues.map((issue) => text(issue)).filter((issue) => issue !== ""),
  };
}

/** The strings the panel shows. */
export interface PanelStrings {
  /** The heading of the page. */
  heading: string;
  /** The button that reads the document again. */
  reload: string;
  /** The pointer to the forms that change the configuration. */
  hint: string;
  loading: string;
  error: string;
  /** The empty state of a viewer without the parent's rights. */
  empty: string;
  children: string;
  tasks: string;
  rules: string;
  name: string;
  account: string;
  /** The account of a child that is not linked to one. */
  noAccount: string;
  grade: string;
  birthYear: string;
  schoolType: string;
  question: string;
  kind: string;
  privilege: string;
  /** The tasks a rule names. */
  ruleTasks: string;
  attempts: string;
  expiry: string;
  lockout: string;
  /** The rule asks a parent to confirm the answer. */
  approval: string;
  /** The rule unlocks on its own. */
  noApproval: string;
  noChildren: string;
  noTasks: string;
  noRules: string;
  repairIssues: string;
}

const DE: PanelStrings = {
  heading: "LernTausch",
  reload: "Neu laden",
  hint:
    "Diese Seite zeigt nur, was konfiguriert ist. Geändert wird unter " +
    "„Konfigurieren“ über die Kind-, Aufgaben- und Regel-Untereinträge.",
  loading: "Lade …",
  error: "Fehler",
  empty:
    "Nichts zu zeigen: diese Seite zeigt die Konfiguration eines Elternteils.",
  children: "Kinder",
  tasks: "Aufgaben",
  rules: "Regeln",
  name: "Name",
  account: "Konto",
  noAccount: "nicht verknüpft",
  grade: "Klasse",
  birthYear: "Geburtsjahr",
  schoolType: "Schulart",
  question: "Frage",
  kind: "Art",
  privilege: "Privileg",
  ruleTasks: "Aufgaben",
  attempts: "Versuche",
  expiry: "Gültigkeit",
  lockout: "Sperre",
  approval: "Bestätigung durch ein Elternteil",
  noApproval: "ohne Bestätigung",
  noChildren: "Keine Kinder eingerichtet.",
  noTasks: "Keine Aufgaben eingerichtet.",
  noRules: "Keine Regeln eingerichtet.",
  repairIssues: "Hinweise",
};

const EN: PanelStrings = {
  heading: "LernTausch",
  reload: "Reload",
  hint:
    "This page only shows what is configured. Change it under “Configure” " +
    "with the child, task and rule subentries.",
  loading: "Loading …",
  error: "Error",
  empty: "Nothing to show: this page shows the configuration of a parent.",
  children: "Children",
  tasks: "Tasks",
  rules: "Rules",
  name: "Name",
  account: "Account",
  noAccount: "not linked",
  grade: "Class",
  birthYear: "Birth year",
  schoolType: "School type",
  question: "Question",
  kind: "Kind",
  privilege: "Privilege",
  ruleTasks: "Tasks",
  attempts: "Attempts",
  expiry: "Validity",
  lockout: "Lockout",
  approval: "Confirmation by a parent",
  noApproval: "no confirmation",
  noChildren: "No children configured.",
  noTasks: "No tasks configured.",
  noRules: "No rules configured.",
  repairIssues: "Notes",
};

/**
 * Return the strings for a Home Assistant language code.
 *
 * The **translations of Home Assistant win** (the same order the card uses):
 * they are the ones the HA translators maintain, and they cover every language
 * the frontend knows. The built-in trees are the fallback -- they answer while
 * the translations are still loading and for every string Home Assistant does
 * not know.
 */
export function panelStringsFor(
  language?: string,
  overrides?: Partial<PanelStrings>,
): PanelStrings {
  const base = (language || "en").toLowerCase().startsWith("de") ? DE : EN;
  if (!overrides) return base;
  const strings: PanelStrings = { ...base };
  for (const [field, value] of Object.entries(overrides)) {
    if (typeof value === "string" && value) {
      strings[field as keyof PanelStrings] = value;
    }
  }
  return strings;
}

/** The style of the panel: the settings page look, in the panel's own shadow root. */
export const PANEL_STYLE = `
  .panel { max-width: 960px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: 16px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  h1 { font-size: 1.5rem; font-weight: 600; margin: 0; }
  h2 { font-size: 1.1rem; font-weight: 600; margin: 0 0 8px; }
  .hint { color: var(--secondary-text-color); margin: 0; }
  .block { background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 12px; padding: 16px; }
  table { width: 100%; border-collapse: collapse; font-size: 0.95rem; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--divider-color); vertical-align: top; }
  th { color: var(--secondary-text-color); font-weight: 500; }
  tr:last-child td { border-bottom: none; }
  .muted { color: var(--secondary-text-color); }
  .error { color: var(--error-color); }
  .notes { margin: 8px 0 0; padding-left: 20px; color: var(--secondary-text-color); font-size: 0.9rem; }
  button { min-height: 44px; min-width: 44px; padding: 10px 14px; border-radius: 8px; border: 1px solid var(--primary-color); background: var(--primary-color); color: var(--text-primary-color); font-size: 1rem; cursor: pointer; }
  button:disabled { opacity: 0.6; cursor: default; }
`;
