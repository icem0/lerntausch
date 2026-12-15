/**
 * The strings of the exercises page of the panel (v0.17.0).
 *
 * Part of {@link PanelStrings} (``panel-strings.ts`` extends this interface);
 * they live in the backend translations under ``selector.panel.options``.
 */

export const EXERCISES_DE = {
  tabExercises: "Übungen",
  exHowTitle: "So funktionieren Übungen",
  exHowTasks:
    "Eine Übung legt fest, welche Aufgaben dein Kind bekommt: alle, die zu einem Filter passen " +
    "(z. B. Fach Mathematik), oder eine feste Liste.",
  exHowQuota:
    "Daraus zieht LernTausch X Aufgaben. Es zählt nur der erste Versuch. Sind mindestens Y richtig, " +
    "ist die Übung bestanden und es gibt die Belohnung.",
  exHowOnly:
    "Sobald es eine Übung gibt, bekommt dein Kind nur noch Aufgaben aus seinen Übungen, eine nach der " +
    "anderen. Abgelaufene Aufgaben zählen nicht als falsch.",
  exListTitle: "Übungen",
  exNone: "Noch keine Übung. Lege eine an.",
  exNew: "Neue Übung",
  exEdit: "Bearbeiten",
  exSave: "Speichern",
  exCancel: "Abbrechen",
  exDelete: "Löschen",
  exDeleteConfirm: "Übung „%name%“ löschen? Ihr Fortschritt geht verloren, Aufgaben und Belohnung bleiben.",
  exSaved: "Übung „%name%“ gespeichert.",
  exDeleted: "Übung gelöscht.",
  exName: "Name der Übung",
  exEnabled: "Aktiv",
  exPaused: "pausiert",
  exSource: "Aufgaben",
  exSourceFilter: "Nach Filter",
  exSourceTasks: "Feste Aufgaben",
  exAny: "beliebig",
  exGrade: "Klasse",
  exTags: "Themen (mit Komma getrennt)",
  exSets: "Nur aus diesen Sätzen",
  exFilterHint: "Leer gelassene Felder schränken nicht ein. Es kommen nur Aufgaben in Frage, die dem Kind zugewiesen sind.",
  exTasksCount: "%count% Aufgaben gewählt",
  exFromSet: "Aufgaben aus einem Satz übernehmen",
  exTakeSet: "Übernehmen",
  exClearTasks: "Alle abwählen",
  exCount: "Anzahl Aufgaben (X)",
  exRequired: "Davon richtig (Y)",
  exQuota: "%required% von %count% richtig (%percent% %)",
  exFor: "Für",
  exAllChildren: "Alle Kinder",
  exReward: "Belohnung",
  exRewardNone: "keine",
  exRewardNew: "oder neue Belohnung",
  exRewardHint: "Eine neue Belohnung wird beim Speichern angelegt. Mit ChoreOps verknüpfst du sie unter „Belohnungen“.",
  exRepeat: "Wiederholen",
  exRepeatOnce: "Einmal: nach dem Bestehen ist Schluss",
  exRepeatAgain: "Immer wieder: nach dem Bestehen startet die nächste Runde",
  exRetry: "Wartezeit nach „nicht bestanden“ (Minuten)",
  exRetryHint: "0: sofort neu. Beim Neustart zieht LernTausch neue Aufgaben, wenn es genug gibt.",
  exRetryNever: "Bei „Einmal“ heißt 0: kein neuer Versuch.",
  exApproval: "Bestätigung",
  exApprovalYes: "Ein Elternteil bestätigt jede Antwort",
  exApprovalNo: "Ohne Bestätigung",
  exPreview: "Passende Aufgaben zählen",
  exPreviewResult: "%name%: %count% passende Aufgaben",
  exShort: "Zu wenig Aufgaben für %name%: %available% passen, %count% werden gebraucht. Für dieses Kind startet die Übung erst, wenn es genug gibt.",
  exNeedName: "Gib der Übung einen Namen.",
  exNeedTasks: "Wähle mindestens eine Aufgabe.",
  exNeedChild: "Wähle mindestens ein Kind.",
  exProgress: "%name%: %done% von %count% erledigt, %right% richtig, braucht noch %needed%",
  exPassed: "%name%: bestanden (%right% von %count% richtig)",
  exFailed: "%name%: nicht bestanden (%right% von %count% richtig)",
  exNotStarted: "%name%: noch nicht begonnen",
  exReset: "Neu starten",
  exResetDone: "Übung für %name% zurückgesetzt.",
  exGoal: "Ziel",
  exProgressTitle: "Stand",
  exFixedTasks: "%count% feste Aufgaben",
  exFilterAll: "alle zugewiesenen Aufgaben",
};

/** Every string of the exercises page. */
export type ExerciseStrings = typeof EXERCISES_DE;

export const EXERCISES_EN: ExerciseStrings = {
  tabExercises: "Exercises",
  exHowTitle: "How exercises work",
  exHowTasks:
    "An exercise says which tasks your child gets: all that match a filter (e.g. the subject " +
    "mathematics), or a fixed list.",
  exHowQuota:
    "LernTausch draws X tasks from them. Only the first try counts. With at least Y right the " +
    "exercise is passed and the reward is given.",
  exHowOnly:
    "As soon as there is an exercise, your child only gets tasks of its exercises, one after the " +
    "other. Expired tasks do not count as wrong.",
  exListTitle: "Exercises",
  exNone: "No exercise yet. Create one.",
  exNew: "New exercise",
  exEdit: "Edit",
  exSave: "Save",
  exCancel: "Cancel",
  exDelete: "Delete",
  exDeleteConfirm: "Delete the exercise “%name%”? Its progress is lost, the tasks and the reward stay.",
  exSaved: "Exercise “%name%” saved.",
  exDeleted: "Exercise deleted.",
  exName: "Name of the exercise",
  exEnabled: "Active",
  exPaused: "paused",
  exSource: "Tasks",
  exSourceFilter: "By filter",
  exSourceTasks: "Fixed tasks",
  exAny: "any",
  exGrade: "Class",
  exTags: "Topics (separated by commas)",
  exSets: "Only from these sets",
  exFilterHint: "Empty fields do not narrow anything. Only tasks assigned to the child qualify.",
  exTasksCount: "%count% tasks chosen",
  exFromSet: "Take the tasks of a set",
  exTakeSet: "Take",
  exClearTasks: "Clear",
  exCount: "Number of tasks (X)",
  exRequired: "Of them right (Y)",
  exQuota: "%required% of %count% right (%percent% %)",
  exFor: "For",
  exAllChildren: "All children",
  exReward: "Reward",
  exRewardNone: "none",
  exRewardNew: "or a new reward",
  exRewardHint: "A new reward is created on saving. Connect it with ChoreOps under “Rewards”.",
  exRepeat: "Repeat",
  exRepeatOnce: "Once: it ends when passed",
  exRepeatAgain: "Again and again: a passed round starts the next one",
  exRetry: "Waiting time after “not passed” (minutes)",
  exRetryHint: "0: at once. A restart draws new tasks when there are enough.",
  exRetryNever: "With “Once”, 0 means: no new try.",
  exApproval: "Confirmation",
  exApprovalYes: "A parent confirms every answer",
  exApprovalNo: "Without confirmation",
  exPreview: "Count matching tasks",
  exPreviewResult: "%name%: %count% matching tasks",
  exShort: "Too few tasks for %name%: %available% match, %count% are needed. The exercise starts for this child once there are enough.",
  exNeedName: "Give the exercise a name.",
  exNeedTasks: "Choose at least one task.",
  exNeedChild: "Choose at least one child.",
  exProgress: "%name%: %done% of %count% done, %right% right, needs %needed% more",
  exPassed: "%name%: passed (%right% of %count% right)",
  exFailed: "%name%: not passed (%right% of %count% right)",
  exNotStarted: "%name%: not started yet",
  exReset: "Restart",
  exResetDone: "Exercise reset for %name%.",
  exGoal: "Goal",
  exProgressTitle: "Progress",
  exFixedTasks: "%count% fixed tasks",
  exFilterAll: "all assigned tasks",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the exercise-page strings in ``selector.panel.options``. */
export const EXERCISE_STRING_NAMES = Object.keys(EXERCISES_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof ExerciseStrings, string>,
);
