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
 * resolution) stays readable: the panel shows several pages now, and every
 * section brings its own headings and its own column names.
 */

import { NOTES_DE, NOTES_EN, type NoteStrings } from "./panel-strings-notes";
import { REWARDS_DE, REWARDS_EN, type RewardPageStrings } from "./panel-strings-rewards";
import { RESET_DE, RESET_EN, type ResetStrings } from "./panel-strings-reset";
import { EXERCISES_DE, EXERCISES_EN, type ExerciseStrings } from "./panel-strings-exercises";
import {
  ASSIGNMENTS_DE,
  ASSIGNMENTS_EN,
  type AssignmentStrings,
} from "./panel-strings-assignments";
import { TASK_SETS_DE, TASK_SETS_EN, type TaskSetStrings } from "./panel-strings-sets";
import { TASK_TOOLS_DE, TASK_TOOLS_EN, type TaskToolStrings } from "./panel-strings-tasks";

/** Every string the panel shows. */
export interface PanelStrings
  extends
    TaskToolStrings,
    TaskSetStrings,
    RewardPageStrings,
    ExerciseStrings,
    ResetStrings,
    AssignmentStrings,
    NoteStrings {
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

  /** The pages and the task page (December 2026). */
  /** The tab of the overview page. */
  tabOverview: string;
  /** The tab of the ChoreOps page. */
  tabChoreops: string;
  /** The label of the tab bar. */
  pages: string;
  /** The link to the integration's settings page. */
  openSettings: string;
  /** The button of the children's page that leads to the settings. */
  editChildren: string;
  /** The button of the parents' page that leads to the settings. */
  editParents: string;
  /** What the overview page says above its tiles. */
  overviewHint: string;
  /** The search field of the task page. */
  search: string;
  /** The placeholder of the search field. */
  searchPlaceholder: string;
  /** The Fach of a task. */
  subject: string;
  /** The tags of a task. */
  topics: string;
  /** The filter option that keeps every Fach. */
  allSubjects: string;
  /** A task without a Fach. */
  noSubject: string;
  /** The filter option that keeps every class. */
  allGrades: string;
  /** A task without a class. */
  noGrade: string;
  /** One class, %grade% is replaced. */
  gradeN: string;
  /** The filter option that keeps every kind. */
  allKinds: string;
  /** The filter option that keeps every tag. */
  allTopics: string;
  /** The grouping select of the task page. */
  groupBy: string;
  /** No grouping at all. */
  groupNone: string;
  /** The column with the rules that name a task. */
  usedBy: string;
  /** A task no rule names. */
  notUsed: string;
  /** The range of the shown tasks; %from%, %to% and %count% are replaced. */
  range: string;
  /** How many of all tasks the filters keep; %count% and %total% are replaced. */
  filtered: string;
  /** No task passes the filters. */
  noMatch: string;
  /** The button that clears every filter. */
  resetFilters: string;
  /** The button to the previous page. */
  previous: string;
  /** The button to the next page. */
  next: string;
  /** The page indicator; %page% and %pages% are replaced. */
  pageOf: string;
  /** The page size select. */
  perPage: string;
  /** More entries than shown; %count% is replaced. */
  more: string;
  /** The kind math. */
  kindMath: string;
  /** The kind multiple choice. */
  kindMc: string;
  /** The kind short answer. */
  kindVocab: string;
  /** The heading of the task exchange (AP81). */
  exchange: string;
  /** What the task exchange does. */
  exchangeHint: string;
  /** The export button, JSON form. */
  exportJson: string;
  /** The export button, table form. */
  exportCsv: string;
  /** An export was saved; %name% is replaced. */
  exportDone: string;
  /** Tasks the export left out; %count% is replaced. */
  exchangeSkipped: string;
  /** The text field of the import. */
  importDocument: string;
  /** The file picker of the import. */
  importFile: string;
  /** Checks a document without writing. */
  importCheck: string;
  /** Writes the tasks of a document. */
  importRun: string;
  /** The result of a check. */
  exchangeChecked: string;
  /** The result of an import. */
  exchangeImported: string;
}

const DE: PanelStrings = {
  ...TASK_TOOLS_DE,
  ...TASK_SETS_DE,
  ...REWARDS_DE,
  ...NOTES_DE,
  ...EXERCISES_DE,
  ...RESET_DE,
  ...ASSIGNMENTS_DE,
  heading: "LernTausch",
  reload: "Neu laden",
  hint:
    "Diese Seite zeigt, was dieser Eintrag eingerichtet hat.",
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
  tabOverview: "Übersicht",
  tabChoreops: "ChoreOps",
  pages: "Bereiche",
  openSettings: "Kinder und Eltern in den Einstellungen bearbeiten",
  editChildren: "Kinder in den Einstellungen bearbeiten",
  editParents: "Eltern in den Einstellungen bearbeiten",
  overviewHint: "Wähle einen Bereich, um alle Einträge zu sehen.",
  search: "Suchen",
  searchPlaceholder: "Frage, Id oder Thema …",
  subject: "Fach",
  topics: "Themen",
  allSubjects: "Alle Fächer",
  noSubject: "Ohne Fach",
  allGrades: "Alle Klassen",
  noGrade: "Ohne Klasse",
  gradeN: "Klasse %grade%",
  allKinds: "Alle Arten",
  allTopics: "Alle Themen",
  groupBy: "Gruppieren nach",
  groupNone: "nicht gruppieren",
  usedBy: "Verwendet in",
  notUsed: "keiner Regel",
  range: "%from%–%to% von %count%",
  filtered: "%count% von %total% Aufgaben passen",
  noMatch: "Keine Aufgabe passt zu den Filtern.",
  resetFilters: "Filter zurücksetzen",
  previous: "Zurück",
  next: "Weiter",
  pageOf: "Seite %page% von %pages%",
  perPage: "pro Seite",
  more: "… und %count% weitere",
  kindMath: "Rechnen",
  kindMc: "Auswahl",
  kindVocab: "Kurzantwort",
  exchange: "Aufgaben austauschen",
  exchangeHint: "Exportiert alle Aufgaben als lerntausch.tasks-Datei oder importiert eine. Jede Aufgabe braucht genau eine eindeutige Lösung; ein Dokument mit einem Fehler wird ganz abgelehnt. Vorhandene Aufgaben werden ergänzt oder aktualisiert, nie gelöscht.",
  exportJson: "Als JSON exportieren",
  exportCsv: "Als CSV exportieren",
  exportDone: "Gespeichert als %name%.",
  exchangeSkipped: "%count% Aufgaben ohne eindeutige Lösung wurden nicht exportiert:",
  importDocument: "Dokument zum Importieren (JSON oder CSV)",
  importFile: "Datei wählen",
  importCheck: "Prüfen",
  importRun: "Importieren",
  exchangeChecked: "Prüfung bestanden: %tasks% Aufgaben, davon %created% neu und %updated% zum Aktualisieren. Noch nichts gespeichert.",
  exchangeImported: "Importiert: %tasks% Aufgaben, davon %created% neu und %updated% aktualisiert.",
};

const EN: PanelStrings = {
  ...TASK_TOOLS_EN,
  ...TASK_SETS_EN,
  ...REWARDS_EN,
  ...NOTES_EN,
  ...EXERCISES_EN,
  ...RESET_EN,
  ...ASSIGNMENTS_EN,
  heading: "LernTausch",
  reload: "Reload",
  hint:
    "This page shows what this entry has set up.",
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
  tabOverview: "Overview",
  tabChoreops: "ChoreOps",
  pages: "Sections",
  openSettings: "Edit children and parents in the settings",
  editChildren: "Edit children in the settings",
  editParents: "Edit parents in the settings",
  overviewHint: "Pick a section to see all of its entries.",
  search: "Search",
  searchPlaceholder: "Question, id or topic …",
  subject: "Subject",
  topics: "Topics",
  allSubjects: "All subjects",
  noSubject: "No subject",
  allGrades: "All classes",
  noGrade: "No class",
  gradeN: "Class %grade%",
  allKinds: "All kinds",
  allTopics: "All topics",
  groupBy: "Group by",
  groupNone: "no grouping",
  usedBy: "Used by",
  notUsed: "no rule",
  range: "%from%–%to% of %count%",
  filtered: "%count% of %total% tasks match",
  noMatch: "No task matches the filters.",
  resetFilters: "Reset filters",
  previous: "Previous",
  next: "Next",
  pageOf: "Page %page% of %pages%",
  perPage: "per page",
  more: "… and %count% more",
  kindMath: "Arithmetic",
  kindMc: "Multiple choice",
  kindVocab: "Short answer",
  exchange: "Exchange tasks",
  exchangeHint: "Exports every task as a lerntausch.tasks file or imports one. Every task needs exactly one unambiguous solution; a document with one error is refused as a whole. Existing tasks are added to or updated, never deleted.",
  exportJson: "Export as JSON",
  exportCsv: "Export as CSV",
  exportDone: "Saved as %name%.",
  exchangeSkipped: "%count% tasks without an unambiguous solution were not exported:",
  importDocument: "Document to import (JSON or CSV)",
  importFile: "Choose a file",
  importCheck: "Check",
  importRun: "Import",
  exchangeChecked: "Check passed: %tasks% tasks, %created% new and %updated% to update. Nothing saved yet.",
  exchangeImported: "Imported: %tasks% tasks, %created% new and %updated% updated.",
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
