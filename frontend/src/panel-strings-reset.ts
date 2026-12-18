/**
 * The strings of the reset page of the panel (v0.23.0).
 *
 * Part of {@link PanelStrings} (``panel-strings.ts`` extends this interface);
 * they live in the backend translations under ``selector.panel.options``.
 */

export const RESET_DE = {
  resetLink: "Werte zurücksetzen …",
  resetTitle: "Werte zurücksetzen",
  resetHint:
    "Hier setzt du Werte eines Kindes zurück, zum Beispiel nach einem Test, um frisch zu beginnen. " +
    "Einstellungen, Kinder, Aufgaben, Übungen und Zuteilungen bleiben. Das Zurücksetzen lässt sich nicht rückgängig machen.",
  resetChild: "Kind",
  resetPickChild: "Kind wählen",
  resetNoChildren: "Es gibt noch kein Kind.",
  resetSubjectTitle: "Note eines Fachs zurücksetzen",
  resetSubjectText:
    "Entfernt alle Übungsrunden des Kindes in diesem Fach, auch die laufende. Damit beginnt die Fachnote neu. " +
    "Punkte und Abzeichen bleiben.",
  resetSubject: "Fach",
  resetPickSubject: "Fach wählen",
  resetNoSubjects: "Dieses Kind hat noch keine Übungsrunden in einem Fach.",
  resetSubjectButton: "Note zurücksetzen …",
  resetSubjectConfirm:
    "Note von %name% im Fach „%subject%“ wirklich zurücksetzen? %count% Runden werden gelöscht.",
  resetSubjectDone: "Note von %name% im Fach „%subject%“ zurückgesetzt (%count% Runden entfernt).",
  resetAllTitle: "Alle Werte eines Kindes zurücksetzen",
  resetAllText:
    "Entfernt alle Übungsrunden, Aufgabenversuche, Punkte, Level, Serien, Abzeichen, freigeschaltete " +
    "Privilegien und Sperren des Kindes. Name, Klasse, Konto und Aufgabenzuweisung bleiben. " +
    "Belohnungen, die schon in ChoreOps stehen, bleiben dort unverändert.",
  resetAllButton: "Alles zurücksetzen …",
  resetAllConfirm:
    "Wirklich ALLE Werte von %name% zurücksetzen? Zur Bestätigung tippe den Namen des Kindes.",
  resetAllTyped: "Name des Kindes",
  resetAllMismatch: "Der Name stimmt nicht. Tippe „%name%“, um das Zurücksetzen zu bestätigen.",
  resetAllDone: "Alle Werte von %name% zurückgesetzt (%count% Runden entfernt).",
  resetYes: "Ja, zurücksetzen",
  resetCancel: "Abbrechen",
  resetBack: "Zurück",
  exResetConfirm: "Übung für %name% wirklich neu starten? Die laufende Runde und ihre Antworten gehen verloren.",
};

export type ResetStrings = typeof RESET_DE;

export const RESET_EN: ResetStrings = {
  resetLink: "Reset values …",
  resetTitle: "Reset values",
  resetHint:
    "Reset values of a child here, for example after a test, to start fresh. " +
    "Settings, children, tasks, exercises and assignments stay. A reset cannot be undone.",
  resetChild: "Child",
  resetPickChild: "Choose a child",
  resetNoChildren: "There is no child yet.",
  resetSubjectTitle: "Reset the grade of a subject",
  resetSubjectText:
    "Removes all exercise rounds of the child in this subject, including the running one. The subject grade " +
    "starts over. Points and badges stay.",
  resetSubject: "Subject",
  resetPickSubject: "Choose a subject",
  resetNoSubjects: "This child has no exercise rounds in a subject yet.",
  resetSubjectButton: "Reset grade …",
  resetSubjectConfirm:
    "Really reset the grade of %name% in “%subject%”? %count% rounds will be deleted.",
  resetSubjectDone: "Grade of %name% in “%subject%” reset (%count% rounds removed).",
  resetAllTitle: "Reset all values of a child",
  resetAllText:
    "Removes all exercise rounds, task attempts, points, level, streaks, badges, unlocked privileges and " +
    "lockouts of the child. Name, class, account and task assignment stay. " +
    "Rewards already in ChoreOps stay there unchanged.",
  resetAllButton: "Reset everything …",
  resetAllConfirm:
    "Really reset ALL values of %name%? To confirm, type the child's name.",
  resetAllTyped: "Name of the child",
  resetAllMismatch: "The name does not match. Type “%name%” to confirm the reset.",
  resetAllDone: "All values of %name% reset (%count% rounds removed).",
  resetYes: "Yes, reset",
  resetCancel: "Cancel",
  resetBack: "Back",
  exResetConfirm: "Restart the exercise for %name%? The running round and its answers are lost.",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the reset-page strings in ``selector.panel.options``. */
export const RESET_STRING_NAMES = Object.keys(RESET_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof ResetStrings, string>,
);
