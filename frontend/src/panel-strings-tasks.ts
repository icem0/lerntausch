/**
 * The strings of the task tools of the panel: pictures, languages and the generator.
 *
 * They are part of {@link PanelStrings} (``panel-strings.ts`` extends this
 * interface) and live in the same block of the backend translations,
 * ``selector.panel.options``; this module only keeps them together, so the
 * fallback trees of the panel stay readable.
 */

/** Every string of the task tools. */
export interface TaskToolStrings {
  /** The language of a task. */
  language: string;
  allLanguages: string;
  noLanguage: string;
  /** The picture of a task. */
  image: string;
  solutionHint: string;
  tip: string;
  /** The title of a task. */
  title: string;
  /** The tag management. */
  tagsManage: string;
  tagsHint: string;
  noTags: string;
  tagRename: string;
  tagMerge: string;
  tagNewName: string;
  tagMergeInto: string;
  tagApply: string;
  /** The preview of a task as the child card shows it. */
  preview: string;
  previewHint: string;
  previewAnswer: string;
  previewClose: string;
  /** What only the parent sees beside the preview. */
  taskDetails: string;
  taskId: string;
  /** The fold of the filters that are needed less often. */
  moreFilters: string;
  /** A name that is no tag. */
  tagInvalid: string;
  /** Delete question; %tag% and %count% are replaced. */
  tagDeleteConfirm: string;
  /** Done; %tag% and %target% are replaced. */
  tagRenamed: string;
  tagMerged: string;
  tagDeleted: string;
  imageAdd: string;
  imageRemove: string;
  /** A picture over the size limit. */
  imageTooLarge: string;
  /** The heading of the generator. */
  generate: string;
  generateHint: string;
  /** The select of the AI Task entity. */
  generateEntity: string;
  /** No entity picked: Home Assistant's preferred one. */
  generateDefault: string;
  /** There is no AI Task entity at all. */
  generateNoEntity: string;
  generateCount: string;
  generateKinds: string;
  /** The free text for the model. */
  generatePrompt: string;
  generatePromptPlaceholder: string;
  generateRun: string;
  /** The model is writing. */
  generateBusy: string;
  /** The preview; %count% is replaced. */
  generatePreview: string;
  /** Notes the check refused; %count% is replaced. */
  generateProblems: string;
  generateAccept: string;
  generateAgain: string;
  generateDiscard: string;
  /** Accepted; %count% is replaced. */
  generateAccepted: string;
  /** Not one usable note. */
  generateEmpty: string;
  /** The solution column of the preview. */
  solution: string;
  /** The kind cloze (a gap text). */
  kindCloze: string;
}

export const TASK_TOOLS_DE: TaskToolStrings = {
  language: "Sprache",
  allLanguages: "Alle Sprachen",
  noLanguage: "Ohne Sprache",
  image: "Bild",
  solutionHint: "Lösungshinweis",
  tip: "Tipp",
  title: "Titel",
  tagsManage: "Tags verwalten",
  tagsHint:
    "Tags ordnen Aufgaben zu, z. B. Bruchrechnen. Umbenennen, zusammenführen oder löschen gilt für " +
    "alle eigenen Aufgaben (und Übungs-Filter). Die Tags des Katalogs sind fest.",
  noTags: "Noch keine Tags. Tags stehen im Feld „tags“ einer Aufgabe, kommagetrennt.",
  tagRename: "Umbenennen",
  tagMerge: "Zusammenführen",
  tagNewName: "Neuer Name",
  tagMergeInto: "Zusammenführen mit Tag",
  tagApply: "Übernehmen",
  preview: "Vorschau",
  previewHint: "So sieht das Kind die Aufgabe auf der Kinderkarte. Nichts wird gespeichert.",
  previewAnswer: "Antwort des Kindes",
  previewClose: "Schließen",
  taskDetails: "Nur für Eltern",
  taskId: "Kennung",
  moreFilters: "Weitere Filter und Ansicht",
  tagInvalid: "Ein Tag besteht aus Buchstaben, Ziffern und _ . - (ohne Leerzeichen, höchstens 40 Zeichen).",
  tagDeleteConfirm: "Tag „%tag%“ von %count% Aufgaben entfernen?",
  tagRenamed: "Tag „%tag%“ heißt jetzt „%target%“.",
  tagMerged: "Tag „%tag%“ wurde mit „%target%“ zusammengeführt.",
  tagDeleted: "Tag „%tag%“ wurde entfernt.",
  imageAdd: "Bild hochladen",
  imageRemove: "Bild entfernen",
  imageTooLarge: "Das Bild ist größer als 2 MB. Bitte ein kleineres Bild wählen.",
  generate: "Aufgaben mit KI generieren",
  generateHint:
    "Eine KI-Aufgaben-Entität von Home Assistant (z. B. Ollama) schreibt Vorschläge. Jeder " +
    "Vorschlag wird wie beim Import geprüft: genau eine eindeutige Lösung. Erst „Übernehmen“ speichert.",
  generateEntity: "KI-Entität",
  generateDefault: "Standard von Home Assistant",
  generateNoEntity:
    "Keine KI-Aufgaben-Entität gefunden. Richte unter Einstellungen → Geräte & Dienste eine ein, " +
    "z. B. Ollama, und füge dort einen „AI Task“ hinzu.",
  generateCount: "Anzahl",
  generateKinds: "Aufgabenarten",
  generatePrompt: "Wunsch an die KI",
  generatePromptPlaceholder: "z. B. Bayern, Bruchrechnung, Kapitel 4 im Buch",
  generateRun: "Generieren",
  generateBusy: "Die KI schreibt … Mit einem lokalen Modell kann das einige Minuten dauern.",
  generatePreview: "%count% geprüfte Vorschläge",
  generateProblems: "%count% Vorschläge wurden verworfen:",
  generateAccept: "Übernehmen",
  generateAgain: "Neu generieren",
  generateDiscard: "Verwerfen",
  generateAccepted: "%count% Aufgaben übernommen.",
  generateEmpty: "Die KI hat keine brauchbare Aufgabe geliefert. Versuche es erneut oder ändere den Wunsch.",
  solution: "Lösung",
  kindCloze: "Lückentext",
};

export const TASK_TOOLS_EN: TaskToolStrings = {
  language: "Language",
  allLanguages: "All languages",
  noLanguage: "No language",
  image: "Picture",
  solutionHint: "Solution hint",
  tip: "Tip",
  title: "Title",
  tagsManage: "Manage tags",
  tagsHint:
    "Tags group tasks, for example fractions. Rename, merge or delete applies to all your own " +
    "tasks (and exercise filters). The catalog's tags are fixed.",
  noTags: "No tags yet. Tags are the comma-separated \"tags\" field of a task.",
  tagRename: "Rename",
  tagMerge: "Merge",
  tagNewName: "New name",
  tagMergeInto: "Merge into tag",
  tagApply: "Apply",
  preview: "Preview",
  previewHint: "This is how the child sees the task on the child card. Nothing is saved.",
  previewAnswer: "The child's answer",
  previewClose: "Close",
  taskDetails: "For parents only",
  taskId: "Id",
  moreFilters: "More filters and view",
  tagInvalid: "A tag has letters, digits and _ . - only (no spaces, at most 40 characters).",
  tagDeleteConfirm: "Remove the tag \"%tag%\" from %count% tasks?",
  tagRenamed: "The tag \"%tag%\" is now \"%target%\".",
  tagMerged: "The tag \"%tag%\" was merged into \"%target%\".",
  tagDeleted: "The tag \"%tag%\" was removed.",
  imageAdd: "Upload picture",
  imageRemove: "Remove picture",
  imageTooLarge: "The picture is larger than 2 MB. Please choose a smaller one.",
  generate: "Generate tasks with AI",
  generateHint:
    "An AI Task entity of Home Assistant (for example Ollama) writes suggestions. Every " +
    "suggestion is checked like an import: exactly one unambiguous solution. Only “Accept” saves.",
  generateEntity: "AI entity",
  generateDefault: "Home Assistant default",
  generateNoEntity:
    "No AI Task entity found. Set one up under Settings → Devices & services, for example " +
    "Ollama, and add an “AI Task” there.",
  generateCount: "Number",
  generateKinds: "Task kinds",
  generatePrompt: "Wish for the AI",
  generatePromptPlaceholder: "e.g. fractions, chapter 4 of the textbook",
  generateRun: "Generate",
  generateBusy: "The AI is writing … With a local model this can take a few minutes.",
  generatePreview: "%count% checked suggestions",
  generateProblems: "%count% suggestions were dropped:",
  generateAccept: "Accept",
  generateAgain: "Generate again",
  generateDiscard: "Discard",
  generateAccepted: "%count% tasks accepted.",
  generateEmpty: "The AI did not deliver a usable task. Try again or change the wish.",
  solution: "Solution",
  kindCloze: "Gap text",
};

/** The snake-case name of a field in the backend translations. */
function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the task-tool strings in ``selector.panel.options``. */
export const TASK_TOOL_STRING_NAMES = Object.keys(TASK_TOOLS_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof TaskToolStrings, string>,
);
