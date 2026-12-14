/**
 * The strings of the config panel (AP21, reworked in **AP80**).
 *
 * The panel's strings live in the **backend translations** of the integration
 * (``translations/<language>.json``, the block ``selector.panel.options``) and
 * are loaded through the core API ``hass.loadBackendTranslation`` -- see
 * ``panel-i18n.ts``. The trees here are the **fallback**: they answer while the
 * load is pending and for every string Home Assistant does not know.
 *
 * The trees live in their own module so the model (the types and the
 * resolution) stays readable: the panel shows eight sections now, and every
 * section brings its own headings and its own column names.
 */

/** Every string the panel shows. */
export interface PanelStrings {
  /** The heading of the page. */
  heading: string;
  /** The button that reads the document again. */
  reload: string;
  /** The pointer to the forms that change the configuration. */
  hint: string;
  loading: string;
  error: string;
  /** The viewer is not a parent: the page has nothing to show them. */
  noRights: string;
  /** The read did not answer in time. */
  timeout: string;
  /** The entry configures nothing at all. */
  empty: string;

  /** The sections. */
  children: string;
  tasks: string;
  rules: string;
  rewards: string;
  choreopsLinks: string;
  choreopsRewards: string;
  parents: string;
  approvers: string;
  repairIssues: string;

  /** The columns. */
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
  entity: string;
  action: string;
  value: string;
  revert: string;
  child: string;
  choreopsUser: string;
  choreopsReward: string;
  approverName: string;
  cost: string;
  bonus: string;
  notify: string;
  /** The switch that says whether the parent is notified at all. */
  notifyEnabled: string;
  /** The switch that says whether the parent sees their own child's view. */
  ownView: string;
  /** A switch that is on. */
  on: string;
  /** A switch that is off. */
  off: string;
  /** A value that is not set. */
  none: string;

  /** What an empty section says. */
  noChildren: string;
  noTasks: string;
  noRules: string;
  noRewards: string;
  noLinks: string;
  noChoreOpsRewards: string;
  noParents: string;
  noApprovers: string;
}

const DE: PanelStrings = {
  heading: "LernTausch",
  reload: "Neu laden",
  hint:
    "Diese Seite zeigt, was dieser Eintrag eingerichtet hat. Geändert wird " +
    "unter „Konfigurieren“ über die Kind-, Aufgaben-, Regel-, Prämien-, " +
    "ChoreOps- und Eltern-Untereinträge.",
  loading: "Lade …",
  error: "Fehler",
  noRights:
    "Diese Seite zeigt die Konfiguration eines Elternteils. Bitte mit einem " +
    "Elternkonto anmelden.",
  timeout: "Die Antwort hat zu lange gedauert.",
  empty: "Dieser Eintrag hat noch nichts eingerichtet.",
  children: "Kinder",
  tasks: "Aufgaben",
  rules: "Regeln",
  rewards: "Prämien",
  choreopsLinks: "ChoreOps-Zuordnungen",
  choreopsRewards: "ChoreOps-Prämien",
  parents: "Elternteile",
  approvers: "Freigabeberechtigte Konten",
  repairIssues: "Hinweise",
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
  entity: "Entität",
  action: "Aktion",
  value: "Wert",
  revert: "Gegenaktion",
  child: "Kind",
  choreopsUser: "ChoreOps-Nutzer",
  choreopsReward: "ChoreOps-Belohnung",
  approverName: "ChoreOps-Approver",
  cost: "Kosten",
  bonus: "Bonus",
  notify: "Benachrichtigung",
  notifyEnabled: "Benachrichtigung aktiv",
  ownView: "eigene Ansicht",
  on: "an",
  off: "aus",
  none: "—",
  noChildren: "Keine Kinder eingerichtet.",
  noTasks: "Keine Aufgaben eingerichtet.",
  noRules: "Keine Regeln eingerichtet.",
  noRewards: "Keine Prämien eingerichtet.",
  noLinks: "Keine ChoreOps-Zuordnungen eingerichtet.",
  noChoreOpsRewards: "Keine ChoreOps-Prämien eingerichtet.",
  noParents: "Keine Elternteile eingerichtet.",
  noApprovers: "Keine weiteren freigabeberechtigten Konten.",
};

const EN: PanelStrings = {
  heading: "LernTausch",
  reload: "Reload",
  hint:
    "This page shows what this entry has set up. Change it under “Configure” " +
    "with the child, task, rule, reward, ChoreOps and parent subentries.",
  loading: "Loading …",
  error: "Error",
  noRights: "This page shows the configuration of a parent. Please sign in with a parent account.",
  timeout: "The answer took too long.",
  empty: "This entry has not set anything up yet.",
  children: "Children",
  tasks: "Tasks",
  rules: "Rules",
  rewards: "Rewards",
  choreopsLinks: "ChoreOps mappings",
  choreopsRewards: "ChoreOps rewards",
  parents: "Parents",
  approvers: "Accounts that may approve",
  repairIssues: "Notes",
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
  entity: "Entity",
  action: "Action",
  value: "Value",
  revert: "Reverse action",
  child: "Child",
  choreopsUser: "ChoreOps user",
  choreopsReward: "ChoreOps reward",
  approverName: "ChoreOps approver",
  cost: "Cost",
  bonus: "Bonus",
  notify: "Notification",
  notifyEnabled: "Notification on",
  ownView: "own view",
  on: "on",
  off: "off",
  none: "—",
  noChildren: "No children configured.",
  noTasks: "No tasks configured.",
  noRules: "No rules configured.",
  noRewards: "No rewards configured.",
  noLinks: "No ChoreOps mappings configured.",
  noChoreOpsRewards: "No ChoreOps rewards configured.",
  noParents: "No parents configured.",
  noApprovers: "No further accounts that may approve.",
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
