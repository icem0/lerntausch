/**
 * The labels of the school types (AP50).
 *
 * The school type is a fact about a **person**, so it travels in the
 * rights-filtered view -- and the browser needs a name for it. The names live
 * here, apart from the rest of the model, because they are a map of labels
 * and not a type of the card.
 *
 * **Two language trees** (AP50): the labels used to be German only, so an
 * English user interface showed "Mittelschule" -- a German word inside an
 * English sentence. Every label therefore names its German *and* its English
 * text; the German one is the name of the school type, the English one the
 * name an English reader knows it by.
 */

/**
 * The school types a child can attend: the key the model stores and the name
 * the user reads.
 *
 * The same four the Python side knows (``logic/school.py``); the logic layer
 * has its own label helper, and the browser needs its own map because the
 * frontend never imports the Python one.
 */
const SCHOOL_TYPE_LABELS: Record<string, { de: string; en: string } | undefined> = {
  grundschule: { de: "Grundschule", en: "Primary school" },
  mittelschule: { de: "Mittelschule", en: "Secondary school" },
  realschule: { de: "Realschule", en: "Realschule" },
  gymnasium: { de: "Gymnasium", en: "Gymnasium" },
};

/**
 * Return the name of a school type key.
 *
 * An unknown key is returned unchanged, so a document with a school type this
 * version does not know still shows what it says (the Python helper
 * ``logic/school.py::school_type_label`` behaves the same way).
 */
export function schoolTypeLabel(key: string, language?: string): string {
  const label = SCHOOL_TYPE_LABELS[key];
  if (label === undefined) return key;
  return (language || "en").toLowerCase().startsWith("de") ? label.de : label.en;
}

/** The keys of the school types, in the order of the form. */
export const SCHOOL_TYPE_KEYS = Object.keys(SCHOOL_TYPE_LABELS);
