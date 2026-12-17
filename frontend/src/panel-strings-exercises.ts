/**
 * The strings of the exercises page of the panel (v0.17.0, v0.20.0).
 *
 * Part of {@link PanelStrings} (``panel-strings.ts`` extends this interface);
 * they live in the backend translations under ``selector.panel.options``.
 *
 * Since v0.20.0 the exercise is only the **task definition**: how many tasks
 * it draws and where they come from. *Who* gets it, *when*, *what for* and
 * *which grade passes* live on the assignment
 * (:mod:`./panel-strings-assignments`).
 */

export const EXERCISES_DE = {
  tabExercises: "Übungen",
  exHowTitle: "So funktionieren Übungen",
  exHowTasks:
    "Eine Übung legt fest, welche Aufgaben dein Kind bekommt: alle, die zu einem Filter passen " +
    "(z. B. Fach Mathematik), oder eine feste Liste.",
  exHowNote:
    "Daraus zieht LernTausch X Aufgaben pro Runde. Es zählt nur der erste Versuch. Am Ende steht " +
    "eine Note von 1 bis 6; ob die Übung bestanden ist, entscheidet die Zuteilung.",
  exHowOnly:
    "Dein Kind bekommt nur Aufgaben aus den Übungen, die ihm zugeteilt sind. Abgelaufene Aufgaben " +
    "zählen nicht als falsch.",
  exListTitle: "Übungen",
  exNone: "Noch keine Übung. Lege eine an.",
  exNew: "Neue Übung",
  exEdit: "Bearbeiten",
  exSave: "Speichern",
  exCancel: "Abbrechen",
  exDelete: "Löschen",
  exDeleteConfirm: "Übung „%name%“ löschen? Ihre Fortschritt geht verloren, die Aufgaben bleiben.",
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
  exProgress: "%name%: %done% von %count% erledigt, %right% richtig",
  exPassed: "%name%: bestanden (Note %grade%, %right% von %count% richtig)",
  exFailed: "%name%: nicht bestanden (Note %grade%, %right% von %count% richtig)",
  exNotStarted: "%name%: noch nicht begonnen",
  exReset: "Neu starten",
  exResetDone: "Übung für %name% zurückgesetzt.",
  exGoal: "Umfang",
  exProgressTitle: "Stand",
  exFixedTasks: "%count% feste Aufgaben",
  exFilterAll: "alle zugewiesenen Aufgaben",
  exRepeatDaily: "Täglich: einmal pro Tag",
  exRepeatWeekly: "Wöchentlich: einmal pro Woche",
  exRepeatMonthly: "Monatlich: einmal pro Monat",
  exPeriodWeekday: "Neue Woche beginnt am",
  exPeriodDay: "Neuer Monat beginnt am Tag (1–28)",
  exPeriodTime: "um (HH:MM)",
  exPeriodHint:
    "Pro Zeitraum kann die Übung einmal bestanden werden. Eine nicht fertige Runde verfällt am Ende des " +
    "Zeitraums: sie zählt nicht als „nicht bestanden“, und es startet eine neue.",
  exWeekdays: "Montag,Dienstag,Mittwoch,Donnerstag,Freitag,Samstag,Sonntag",
  exPeriodDaily: "täglich ab %time%",
  exPeriodWeekly: "wöchentlich ab %day% %time%",
  exPeriodMonthly: "monatlich ab dem %day%. um %time%",
  exExpired: "%name%: letzte Runde verfallen (Note %grade%)",
  exHistory: "Verlauf",
  exHistoryNone: "Noch keine abgeschlossene Runde.",
  exRunPassed: "bestanden",
  exRunFailed: "nicht bestanden",
  exRunExpired: "verfallen",
  exHistoryLine: "%date% · %name%: %status% (Note %grade%)",
};

/** Every string of the exercises page. */
export type ExerciseStrings = typeof EXERCISES_DE;

export const EXERCISES_EN: ExerciseStrings = {
  tabExercises: "Exercises",
  exHowTitle: "How exercises work",
  exHowTasks:
    "An exercise says which tasks your child gets: all that match a filter (e.g. the subject " +
    "mathematics), or a fixed list.",
  exHowNote:
    "LernTausch draws X tasks per round from them. Only the first try counts. At the end there is a " +
    "grade from 1 to 6; the assignment says which grade passes.",
  exHowOnly:
    "Your child only gets tasks of the exercises that are assigned to them. Expired tasks do not " +
    "count as wrong.",
  exListTitle: "Exercises",
  exNone: "No exercise yet. Create one.",
  exNew: "New exercise",
  exEdit: "Edit",
  exSave: "Save",
  exCancel: "Cancel",
  exDelete: "Delete",
  exDeleteConfirm: "Delete the exercise “%name%”? Its progress is lost, the tasks stay.",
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
  exProgress: "%name%: %done% of %count% done, %right% right",
  exPassed: "%name%: passed (grade %grade%, %right% of %count% right)",
  exFailed: "%name%: not passed (grade %grade%, %right% of %count% right)",
  exNotStarted: "%name%: not started yet",
  exReset: "Restart",
  exResetDone: "Exercise reset for %name%.",
  exGoal: "Scope",
  exProgressTitle: "Progress",
  exFixedTasks: "%count% fixed tasks",
  exFilterAll: "all assigned tasks",
  exRepeatDaily: "Daily: once a day",
  exRepeatWeekly: "Weekly: once a week",
  exRepeatMonthly: "Monthly: once a month",
  exPeriodWeekday: "A new week starts on",
  exPeriodDay: "A new month starts on day (1–28)",
  exPeriodTime: "at (HH:MM)",
  exPeriodHint:
    "The exercise can be passed once per period. An unfinished round expires at the end of the period: " +
    "it does not count as “not passed”, and a new one starts.",
  exWeekdays: "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday",
  exPeriodDaily: "daily from %time%",
  exPeriodWeekly: "weekly from %day% %time%",
  exPeriodMonthly: "monthly from day %day% at %time%",
  exExpired: "%name%: last round expired (grade %grade%)",
  exHistory: "History",
  exHistoryNone: "No finished round yet.",
  exRunPassed: "passed",
  exRunFailed: "not passed",
  exRunExpired: "expired",
  exHistoryLine: "%date% · %name%: %status% (grade %grade%)",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the exercise-page strings in ``selector.panel.options``. */
export const EXERCISE_STRING_NAMES = Object.keys(EXERCISES_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof ExerciseStrings, string>,
);
