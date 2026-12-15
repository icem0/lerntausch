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
}

export const TASK_SETS_DE: TaskSetStrings = {
  taskSets: "Aufgabensätze",
  taskSetsHint:
    "Ein Aufgabensatz bündelt Aufgaben und legt fest, welche Kinder sie bekommen. Aufgaben ohne Satz " +
    "bekommen alle Kinder, deren Klasse passt. Gehört eine Aufgabe zu Sätzen, bekommt sie nur ein Kind, " +
    "dem einer dieser Sätze zugewiesen ist, und nur solange der Satz aktiv ist.",
  noTaskSets:
    "Noch keine Aufgabensätze. Lege einen an und ordne ihm unten Aufgaben zu, oder importiere eine " +
    "Datei mit Deck-Namen.",
  setName: "Name",
  setChildren: "Kinder",
  setAllChildren: "alle Kinder",
  setChildrenHint: "Kein Kind angehakt heißt: für alle Kinder.",
  setActive: "Aktiv",
  setInactive: "inaktiv",
  setNew: "Neuer Aufgabensatz",
  setEdit: "Bearbeiten",
  setSave: "Speichern",
  setCancel: "Abbrechen",
  setExport: "Exportieren",
  setDeleteConfirm:
    "Aufgabensatz „%name%“ löschen? Die Aufgaben bleiben erhalten; ohne anderen Satz gehen sie wieder an alle Kinder.",
  setSaved: "Aufgabensatz „%name%“ gespeichert.",
  setDeleted: "Aufgabensatz gelöscht.",
  setColumn: "Sätze",
  allSets: "Alle Sätze",
  noSet: "Ohne Satz",
  childFilter: "Für Kind",
  allChildren: "Alle Kinder",
  whoGets: "Wer bekommt was",
  whoGetsHint:
    "So viele eingerichtete Aufgaben kann die Rotation jedem Kind gerade anbieten: passend zur Klasse, " +
    "zu den Aufgabensätzen und zu den Filtern des Kindes.",
  childOffered: "%count% Aufgaben",
  childNone: "keine eigenen Aufgaben, bekommt Rechenaufgaben seiner Klasse",
  showTasks: "Zeigen",
  importTarget: "Neue Aufgaben aus Import und KI-Generator kommen in",
  importTargetNone: "keinen Satz (Import: Deck-Name der Datei)",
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
};

export const TASK_SETS_EN: TaskSetStrings = {
  taskSets: "Task sets",
  taskSetsHint:
    "A task set groups tasks and decides which children get them. Tasks in no set go to every child " +
    "whose class fits. A task in sets goes only to a child one of those sets is assigned to, and only " +
    "while the set is active.",
  noTaskSets:
    "No task sets yet. Create one and add tasks to it below, or import a file with a deck name.",
  setName: "Name",
  setChildren: "Children",
  setAllChildren: "all children",
  setChildrenHint: "No child ticked means: for every child.",
  setActive: "Active",
  setInactive: "inactive",
  setNew: "New task set",
  setEdit: "Edit",
  setSave: "Save",
  setCancel: "Cancel",
  setExport: "Export",
  setDeleteConfirm:
    "Delete the task set “%name%”? The tasks stay; without another set they go to every child again.",
  setSaved: "Task set “%name%” saved.",
  setDeleted: "Task set deleted.",
  setColumn: "Sets",
  allSets: "All sets",
  noSet: "No set",
  childFilter: "For child",
  allChildren: "All children",
  whoGets: "Who gets what",
  whoGetsHint:
    "How many configured tasks the rotation can offer each child right now: by class, task sets and " +
    "the child's filters.",
  childOffered: "%count% tasks",
  childNone: "no own tasks, gets math questions of its class",
  showTasks: "Show",
  importTarget: "New tasks from the import and the AI generator go into",
  importTargetNone: "no set (import: the file's deck name)",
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
