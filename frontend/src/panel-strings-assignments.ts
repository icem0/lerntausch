/**
 * The strings of the assignments page of the panel (v0.20.0).
 *
 * Part of {@link PanelStrings} (``panel-strings.ts`` extends this interface);
 * they live in the backend translations under ``selector.panel.options``.
 */

export const ASSIGNMENTS_DE = {
  tabAssignments: "Zuteilungen",
  asHowTitle: "So funktionieren Zuteilungen",
  asHowText:
    "Eine Zuteilung sagt, wer welche Übung bekommt: für wie lange, wofür und ab " +
    "welcher Note die Übung bestanden ist. Ohne Zuteilung bekommt ein Kind keine Übung.",
  asListTitle: "Zuteilungen",
  asNone: "Noch keine Zuteilung. Lege eine an.",
  asNew: "Neue Zuteilung",
  asEdit: "Bearbeiten",
  asSave: "Speichern",
  asCancel: "Abbrechen",
  asDelete: "Löschen",
  asDeleteConfirm: "Zuteilung „%name%“ löschen? Die Übung selbst bleibt.",
  asSaved: "Zuteilung „%name%“ gespeichert.",
  asDeleted: "Zuteilung gelöscht.",
  asExercise: "Übung",
  asChild: "Kind",
  asReward: "Belohnung",
  asRewardNone: "keine",
  asRewardNew: "oder neue Belohnung",
  asRewardHint:
    "Eine neue Belohnung wird beim Speichern angelegt. Mit ChoreOps verknüpfst du sie unter „Belohnungen“.",
  asPassGrade: "Bestanden ab Note",
  asPassGradeHint:
    "Die Note 1 ist die beste, die Note 6 die schlechteste. Bestanden ist, wenn die Note der Übung " +
    "gleich oder besser ist.",
  asStartDate: "Ab",
  asEndDate: "Bis",
  asDatesHint: "Leer: ohne Begrenzung. Außerhalb dieser Tage bekommt dein Kind die Übung nicht.",
  asEnabled: "Aktiv",
  asPaused: "pausiert",
  asWindow: "Zeitraum",
  asNoWindow: "ohne Begrenzung",
  asNeedExercise: "Wähle eine Übung.",
  asNeedChild: "Wähle ein Kind.",
  asGrades: "Noten",
  asGradeHint: "Die Fach-Note ist der Durchschnitt der letzten abgeschlossenen Übungssätze.",
  asSubject: "Fach",
  asFrom: "ab %date%",
  asUntil: "bis %date%",
  asNoGrades: "Noch keine abgeschlossene Übung: es gibt noch keine Note.",
};

/** Every string of the assignments page. */
export type AssignmentStrings = typeof ASSIGNMENTS_DE;

export const ASSIGNMENTS_EN: AssignmentStrings = {
  tabAssignments: "Assignments",
  asHowTitle: "How assignments work",
  asHowText:
    "An assignment says who gets which exercise: for how long, what for and from which grade " +
    "the exercise is passed. Without an assignment a child gets no exercise.",
  asListTitle: "Assignments",
  asNone: "No assignment yet. Create one.",
  asNew: "New assignment",
  asEdit: "Edit",
  asSave: "Save",
  asCancel: "Cancel",
  asDelete: "Delete",
  asDeleteConfirm: "Delete the assignment “%name%”? The exercise itself stays.",
  asSaved: "Assignment “%name%” saved.",
  asDeleted: "Assignment deleted.",
  asExercise: "Exercise",
  asChild: "Child",
  asReward: "Reward",
  asRewardNone: "none",
  asRewardNew: "or a new reward",
  asRewardHint:
    "A new reward is created on saving. Connect it with ChoreOps under “Rewards”.",
  asPassGrade: "Passed from grade",
  asPassGradeHint:
    "Grade 1 is the best, grade 6 the worst. The exercise is passed when its grade is equal or better.",
  asStartDate: "From",
  asEndDate: "Until",
  asDatesHint: "Empty: no limit. Outside these days your child does not get the exercise.",
  asEnabled: "Active",
  asNeedExercise: "Choose an exercise.",
  asNeedChild: "Choose a child.",
  asPaused: "paused",
  asWindow: "Period",
  asNoWindow: "without limit",
  asGrades: "Grades",
  asGradeHint: "The subject grade is the average of the last finished exercise rounds.",
  asSubject: "Subject",
  asFrom: "from %date%",
  asUntil: "until %date%",
  asNoGrades: "No finished exercise yet: there is no grade.",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the assignment-page strings in ``selector.panel.options``. */
export const ASSIGNMENT_STRING_NAMES = Object.keys(ASSIGNMENTS_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof AssignmentStrings, string>,
);
