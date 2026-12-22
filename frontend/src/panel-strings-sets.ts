/**
 * The strings of the task management of the panel: task sets, selection, deleting.
 *
 * They are part of {@link PanelStrings} (``panel-strings.ts`` extends this
 * interface) and live in the backend translations under
 * ``selector.panel.options``, like the strings of the task tools.
 */

/** Every string of the task management. */
export interface TaskSetStrings {
  taskSets: string;
  taskSetsHint: string;
  /** v1.3.0: once there is an exercise, a set is only a folder. */
  taskSetsFolder: string;
  setDeleteFolder: string;
  noTaskSets: string;
  setName: string;
  setChildren: string;
  setAllChildren: string;
  setChildrenHint: string;
  setActive: string;
  setInactive: string;
  setNew: string;
  setEdit: string;
  setSave: string;
  setCancel: string;
  setExport: string;
  /** %name% is replaced. */
  setDeleteConfirm: string;
  setSaved: string;
  setDeleted: string;
  /** The column and the select of the task page. */
  setColumn: string;
  allSets: string;
  noSet: string;
  childFilter: string;
  allChildren: string;
  whoGets: string;
  whoGetsHint: string;
  /** %count% is replaced. */
  childOffered: string;
  childNone: string;
  showTasks: string;
  importTarget: string;
  importTargetNone: string;
  /** %count% is replaced. */
  selected: string;
  selectPage: string;
  selectMatches: string;
  selectNone: string;
  chooseSet: string;
  addToSet: string;
  removeFromSet: string;
  delete: string;
  /** %count% is replaced. */
  deleteConfirm: string;
  /** %rules% is replaced. */
  deleteRules: string;
  deleteYes: string;
  deleted: string;
  deletedRules: string;
  /** %count% and %name% are replaced. */
  addedToSet: string;
  removedFromSet: string;
  /** v0.16.0: the table sets x children, the child's plan, the exceptions. */
  setAllColumn: string;
  setMatchGrade: string;
  orphanRow: string;
  /** %count% is replaced. */
  orphanHint: string;
  /** %count% and %fit% are replaced. */
  childCounts: string;
  /** %sets% is replaced. */
  childSets: string;
  childNoSets: string;
  generateMath: string;
  exceptions: string;
  showAgain: string;
  hideForChild: string;
  chooseChild: string;
  /** %count% and %name% are replaced. */
  hiddenFor: string;
  /** %name% is replaced. */
  shownFor: string;
  planSaved: string;
}

export const TASK_SETS_DE: TaskSetStrings = {
  taskSets: "Aufgabensätze",
  taskSetsHint:
    "Ein Kind bekommt genau die Aufgaben der aktiven Sätze, die in seiner Spalte angehakt sind. " +
    "„An Klasse anpassen“ gibt nur Aufgaben passend zur Klasse (±1), sonst alle des Satzes. " +
    "Aufgaben ohne Satz bekommt niemand.",
  taskSetsFolder:
    "Ein Satz ist ein Ordner für Aufgaben. Wer übt, legst du unter „Zuteilungen“ fest.",
  setDeleteFolder:
    "Aufgabensatz „%name%“ löschen? Die Aufgaben bleiben erhalten. Übungen, die nur diesen Satz nutzen, finden dann keine Aufgaben mehr.",
  noTaskSets:
    "Noch keine Aufgabensätze. Lege einen an und ordne ihm oben Aufgaben zu, oder importiere eine " +
    "Datei mit Deck-Namen.",
  setName: "Name",
  setChildren: "Kinder",
  setAllChildren: "alle Kinder",
  setChildrenHint: "Die Kinder hakst du in der Tabelle an.",
  setActive: "Aktiv",
  setInactive: "inaktiv",
  setNew: "Neuer Aufgabensatz",
  setEdit: "Bearbeiten",
  setSave: "Speichern",
  setCancel: "Abbrechen",
  setExport: "Exportieren",
  setDeleteConfirm:
    "Aufgabensatz „%name%“ löschen? Die Aufgaben bleiben erhalten; ohne anderen Satz bekommt sie niemand.",
  setSaved: "Aufgabensatz „%name%“ gespeichert.",
  setDeleted: "Aufgabensatz gelöscht.",
  setColumn: "Sätze",
  allSets: "Alle Sätze",
  noSet: "Ohne Satz",
  childFilter: "Für Kind",
  allChildren: "Alle Kinder",
  whoGets: "Was übt jedes Kind",
  whoGetsHint:
    "Die Sätze aus der Tabelle, abzüglich der Aufgaben, die du für ein Kind ausgeblendet hast " +
    "(Aufgaben oben anhaken, „Für Kind ausblenden“).",
  childOffered: "%count% Aufgaben",
  childNone: "keine passenden Aufgaben",
  showTasks: "Zeigen",
  importTarget: "Neue Aufgaben aus Import und KI-Generator kommen in",
  importTargetNone: "Deck-Name der Datei, sonst „Allgemein“",
  selected: "%count% ausgewählt",
  selectPage: "Alle auf dieser Seite auswählen",
  selectMatches: "Alle %count% Treffer auswählen",
  selectNone: "Auswahl aufheben",
  chooseSet: "Satz wählen …",
  addToSet: "Zum Satz hinzufügen",
  removeFromSet: "Aus Satz entfernen",
  delete: "Löschen",
  deleteConfirm: "%count% Aufgaben endgültig löschen? Das lässt sich nicht rückgängig machen.",
  deleteRules: "Regeln nutzen sie: %rules%. Eine Regel ohne verbleibende Aufgabe wird mit gelöscht.",
  deleteYes: "Ja, endgültig löschen",
  deleted: "%count% Aufgaben gelöscht.",
  deletedRules: "Mit gelöschte Regeln: %rules%.",
  addedToSet: "%count% Aufgaben zu „%name%“ hinzugefügt.",
  removedFromSet: "%count% Aufgaben aus „%name%“ entfernt.",
  setAllColumn: "Alle (auch neue Kinder)",
  setMatchGrade: "An Klasse anpassen",
  orphanRow: "Ohne Satz",
  orphanHint: "%count% Aufgaben sind in keinem Satz und gehen an niemanden.",
  childCounts: "%count% Aufgaben, davon %fit% passend zur Klasse",
  childSets: "übt: %sets%",
  childNoSets: "kein Satz angehakt",
  generateMath: "Wenn nichts passt: Rechenaufgaben erzeugen",
  exceptions: "Ausgeblendet",
  showAgain: "Wieder einblenden",
  hideForChild: "Für Kind ausblenden",
  chooseChild: "Kind wählen …",
  hiddenFor: "%count% Aufgaben für %name% ausgeblendet.",
  shownFor: "Für %name% gespeichert.",
  planSaved: "Gespeichert.",
};

export const TASK_SETS_EN: TaskSetStrings = {
  taskSets: "Task sets",
  taskSetsHint:
    "A child gets exactly the tasks of the active sets ticked in its column. “Match the class” " +
    "gives only tasks that fit the class (±1), otherwise every task of the set. Tasks in no set go " +
    "to nobody.",
  taskSetsFolder: "A set is a folder of tasks. Who practises is decided under “Assignments”.",
  setDeleteFolder:
    "Delete the task set “%name%”? The tasks stay. Exercises that only use this set find no tasks any more.",
  noTaskSets:
    "No task sets yet. Create one and add tasks to it above, or import a file with a deck name.",
  setName: "Name",
  setChildren: "Children",
  setAllChildren: "all children",
  setChildrenHint: "Tick the children in the table.",
  setActive: "Active",
  setInactive: "inactive",
  setNew: "New task set",
  setEdit: "Edit",
  setSave: "Save",
  setCancel: "Cancel",
  setExport: "Export",
  setDeleteConfirm:
    "Delete the task set “%name%”? The tasks stay; without another set nobody gets them.",
  setSaved: "Task set “%name%” saved.",
  setDeleted: "Task set deleted.",
  setColumn: "Sets",
  allSets: "All sets",
  noSet: "No set",
  childFilter: "For child",
  allChildren: "All children",
  whoGets: "What each child practises",
  whoGetsHint:
    "The sets of the table, minus the tasks you hid for a child (tick tasks above, “Hide for " +
    "child”).",
  childOffered: "%count% tasks",
  childNone: "no fitting tasks",
  showTasks: "Show",
  importTarget: "New tasks from the import and the AI generator go into",
  importTargetNone: "the file's deck name, else “Allgemein”",
  selected: "%count% selected",
  selectPage: "Select all on this page",
  selectMatches: "Select all %count% matches",
  selectNone: "Clear selection",
  chooseSet: "Choose a set …",
  addToSet: "Add to set",
  removeFromSet: "Remove from set",
  delete: "Delete",
  deleteConfirm: "Delete %count% tasks for good? This cannot be undone.",
  deleteRules: "Rules use them: %rules%. A rule left without a task is deleted too.",
  deleteYes: "Yes, delete for good",
  deleted: "%count% tasks deleted.",
  deletedRules: "Rules deleted with them: %rules%.",
  addedToSet: "%count% tasks added to “%name%”.",
  removedFromSet: "%count% tasks removed from “%name%”.",
  setAllColumn: "All (also new children)",
  setMatchGrade: "Match the class",
  orphanRow: "No set",
  orphanHint: "%count% tasks are in no set and go to nobody.",
  childCounts: "%count% tasks, %fit% of them fit the class",
  childSets: "practises: %sets%",
  childNoSets: "no set ticked",
  generateMath: "When nothing fits: generate math questions",
  exceptions: "Hidden",
  showAgain: "Show again",
  hideForChild: "Hide for child",
  chooseChild: "Choose a child …",
  hiddenFor: "%count% tasks hidden for %name%.",
  shownFor: "Saved for %name%.",
  planSaved: "Saved.",
};

/** The snake-case name of a field in the backend translations. */
function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the task-set strings in ``selector.panel.options``. */
export const TASK_SET_STRING_NAMES = Object.keys(TASK_SETS_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof TaskSetStrings, string>,
);
