/**
 * The strings of the children and parents pages and of the top bar (v1.4.0).
 *
 * Part of {@link PanelStrings} (``panel-strings.ts`` extends this interface);
 * they live in the backend translations under ``selector.panel.options``.
 */

export const PEOPLE_DE = {
  navMenu: "Menü von Home Assistant öffnen",
  navBack: "Zurück zur Übersicht",
  navHome: "Zur Startseite von Home Assistant",
  pplStart: "Beginne mit einem Kind.",
  pplAddChild: "Kind hinzufügen",
  pplAddParent: "Elternteil hinzufügen",
  pplNewChild: "Neues Kind",
  pplNewParent: "Neues Elternteil",
  pplEdit: "Bearbeiten",
  pplEditTitle: "%name% bearbeiten",
  pplSave: "Speichern",
  pplCancel: "Abbrechen",
  pplSaved: "%name% gespeichert.",
  pplPickAccount: "Konto wählen",
  pplNoNotify: "keine Benachrichtigung",
  pplGradeFromYear: "aus dem Geburtsjahr",
  pplOwnView: "Eigene Ansicht",
  pplChildHint: "Der Name kommt vom Konto. Die Klasse zählt jedes Jahr am 1. September von selbst hoch.",
  pplParentHint: "Ein Elternteil darf Antworten und Belohnungen bestätigen.",
  pplAccountHint:
    "Konto nicht in der Liste? Lege es in Home Assistant unter „Personen“ an. Bereits vergebene Konten und, " +
    "bei Kindern, Administratoren stehen nicht zur Wahl.",
  pplOpenAccounts: "Personen öffnen",
  pplRemoveHint: "Entfernen kannst du Kinder und Eltern in den Einstellungen der Integration.",
  pplNeedAccount: "Wähle ein Konto.",
  pplNeedClass: "Gib die Klasse oder das Geburtsjahr an.",
  pplBadYear: "Das Geburtsjahr passt zu keiner Klasse von 1 bis 12. Prüfe es oder wähle die Klasse.",
  pplChildIsParent: "Dieses Konto gehört einem Elternteil und kann kein Kind sein.",
  pplParentIsChild: "Dieses Konto gehört einem Kind und kann kein Elternteil sein.",
  pplChildExists: "Für dieses Konto oder diesen Namen gibt es schon ein Kind.",
  pplParentExists: "Dieses Konto ist schon als Elternteil eingerichtet.",
  pplNotifyTaken: "Diese Benachrichtigung nutzt schon ein anderes Kind.",
};

/** Every string of the children and parents pages. */
export type PeopleStrings = typeof PEOPLE_DE;

export const PEOPLE_EN: PeopleStrings = {
  navMenu: "Open the Home Assistant menu",
  navBack: "Back to the overview",
  navHome: "To the Home Assistant start page",
  pplStart: "Start with a child.",
  pplAddChild: "Add child",
  pplAddParent: "Add parent",
  pplNewChild: "New child",
  pplNewParent: "New parent",
  pplEdit: "Edit",
  pplEditTitle: "Edit %name%",
  pplSave: "Save",
  pplCancel: "Cancel",
  pplSaved: "%name% saved.",
  pplPickAccount: "Choose an account",
  pplNoNotify: "no notification",
  pplGradeFromYear: "from the birth year",
  pplOwnView: "Own view",
  pplChildHint: "The name comes from the account. The class moves up by itself every 1 September.",
  pplParentHint: "A parent may confirm answers and rewards.",
  pplAccountHint:
    "Account not on the list? Create it in Home Assistant under “People”. Accounts already in use and, " +
    "for children, administrators are not offered.",
  pplOpenAccounts: "Open people",
  pplRemoveHint: "You can remove children and parents in the settings of the integration.",
  pplNeedAccount: "Choose an account.",
  pplNeedClass: "Enter the class or the birth year.",
  pplBadYear: "The birth year fits no class from 1 to 12. Check it or choose the class.",
  pplChildIsParent: "This account belongs to a parent and cannot be a child.",
  pplParentIsChild: "This account belongs to a child and cannot be a parent.",
  pplChildExists: "There is already a child for this account or this name.",
  pplParentExists: "This account is already set up as a parent.",
  pplNotifyTaken: "Another child already uses this notification.",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of these strings in ``selector.panel.options``. */
export const PEOPLE_STRING_NAMES = Object.keys(PEOPLE_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof PeopleStrings, string>,
);
