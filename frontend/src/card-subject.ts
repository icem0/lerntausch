/**
 * The names of the Fächer (subjects) in the two languages of the dashboard.
 *
 * A run counts for the Fach of its exercise (``math``, ``german`` …); the
 * cards show that key as a word. The names live here, apart from the rest of
 * the model, because they are a map of labels and not a type of a card --
 * the same pattern as the school types (``card-school.ts``).
 *
 * The panel knows the same names (``panel-labels.ts``); it reads them from
 * Home Assistant's translations first and falls back to these.
 */

/** The Fach names of the dashboard and of the panel (the same as in ``de.json``). */
const SUBJECTS: Record<"de" | "en", Record<string, string>> = {
  de: {
    math: "Mathematik",
    vocabulary: "Vokabular",
    geography: "Erdkunde",
    science: "Naturkunde",
    grammar: "Grammatik",
    history: "Historie",
    german: "Deutsch",
    english: "Englisch",
    french: "Französisch",
    latin: "Latein",
    spanish: "Spanisch",
    biology: "Biologie",
    physics: "Physik",
    chemistry: "Chemie",
  },
  en: {
    math: "Mathematics",
    vocabulary: "Vocabulary",
    geography: "Geography",
    science: "Science",
    grammar: "Grammar",
    history: "History",
    german: "German",
    english: "English",
    french: "French",
    latin: "Latin",
    spanish: "Spanish",
    biology: "Biology",
    physics: "Physics",
    chemistry: "Chemistry",
  },
};

/**
 * Return the name of a Fach.
 *
 * An unknown key is returned unchanged, so a subject this version does not
 * know still shows what it says.
 */
export function subjectLabel(key: string, language?: string): string {
  const german = (language || "en").toLowerCase().startsWith("de");
  return SUBJECTS[german ? "de" : "en"][key] ?? key;
}
