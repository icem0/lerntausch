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
