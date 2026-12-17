/**
 * The readable text of the repair notes (v0.18.6).
 *
 * The coordinator reports a note as ``<key>: <detail>`` -- a technical text in
 * English. The panel shows a sentence of its own for every key it knows, in
 * the language of Home Assistant, with the detail (a name, a number) filled
 * in as ``%detail%``. A key it does not know is shown as it came.
 *
 * Part of {@link PanelStrings}; the strings live in the backend translations
 * under ``selector.panel.options`` like every other panel string.
 */

/** Every readable note text. */
export interface NoteStrings {
  noteRewardPrivilegeUnknown: string;
  noteChoreopsRewardPrivilegeUnknown: string;
  noteChoreopsPrivilegeUnknown: string;
  noteRewardSubentryUnreadable: string;
  noteChoreopsRewardSubentryUnreadable: string;
  noteChoreopsLinkUnreadable: string;
  noteParentSubentryUnreadable: string;
  noteRewardEntityMissing: string;
  noteRewardActionFailed: string;
  noteKidschoresDetected: string;
  noteChoreopsVersionUnsupported: string;
  noteChoreopsLinkBroken: string;
  noteChoreopsRequestRefused: string;
  noteChoreopsRewardNoLink: string;
  noteChoreopsRewardEntryMismatch: string;
  noteChoreopsChildUnknown: string;
  noteStateTasksWithoutSubentry: string;
  noteStateRulesWithoutSubentry: string;
  noteStateChildrenWithoutSubentry: string;
  notePrunedRuntimeOfDroppedTasks: string;
  notePrunedRuntimeOfDroppedChildren: string;
  noteRuleTaskIdsWithoutTask: string;
  noteDroppedRuleWithoutKnownTasks: string;
  noteExerciseTaskIdsWithoutTask: string;
  noteUnreadableTaskSets: string;
  noteUnreadableExercises: string;
  noteParentWithoutParentRights: string;
  noteParentAccountIsChild: string;
  /** Shown under a note in small print: the technical text it came from. */
  noteTechnical: string;
}

export const NOTES_DE: NoteStrings = {
  noteRewardPrivilegeUnknown:
    "Die Geräte-Aktion „%detail%“ gehört zu keiner Belohnung. Lege unter „Belohnungen“ eine Belohnung mit genau diesem Namen an oder lösche die Geräte-Aktion.",
  noteChoreopsRewardPrivilegeUnknown:
    "Die ChoreOps-Buchung „%detail%“ gehört zu keiner Belohnung mehr. Lege unter „Belohnungen“ eine Belohnung mit diesem Namen an.",
  noteChoreopsPrivilegeUnknown:
    "Eine ChoreOps-Verbindung nennt die Belohnung „%detail%“, die es nicht mehr gibt. Sie wird ignoriert.",
  noteRewardSubentryUnreadable: "Gespeicherte Geräte-Aktionen sind beschädigt und werden ignoriert (%detail%).",
  noteChoreopsRewardSubentryUnreadable:
    "Gespeicherte ChoreOps-Buchungen sind beschädigt und werden ignoriert (%detail%).",
  noteChoreopsLinkUnreadable:
    "Gespeicherte ChoreOps-Verbindungen sind beschädigt und werden ignoriert (%detail%). Verbinde die Kinder unter „Belohnungen“ neu.",
  noteParentSubentryUnreadable: "Gespeicherte Elternkonten sind beschädigt und werden ignoriert (%detail%).",
  noteRewardEntityMissing:
    "Eine Geräte-Aktion lief ins Leere: %detail% gibt es in Home Assistant nicht (mehr).",
  noteRewardActionFailed: "Eine Geräte-Aktion ist fehlgeschlagen: %detail%",
  noteKidschoresDetected:
    "Die alte Integration KidsChores ist noch eingerichtet. LernTausch arbeitet nur mit ChoreOps zusammen; ChoreOps übernimmt die Daten von KidsChores. Danach kannst du KidsChores entfernen.",
  noteChoreopsVersionUnsupported:
    "Die installierte ChoreOps-Version passt nicht (LernTausch braucht 1.6.0 oder neuer). Aktualisiere ChoreOps und lade LernTausch neu.",
  noteChoreopsLinkBroken:
    "In ChoreOps konnte nichts gebucht werden: %detail%. Prüfe unter „Belohnungen“ das ChoreOps-Konto und den Genehmiger des Kindes.",
  noteChoreopsRequestRefused: "ChoreOps hat eine Anfrage abgelehnt: %detail%",
  noteChoreopsRewardNoLink:
    "Für %detail% wurde nichts in ChoreOps gebucht, weil das Kind noch nicht mit ChoreOps verbunden ist. Verbinde es unter „Belohnungen“.",
  noteChoreopsRewardEntryMismatch:
    "Belohnung und Kind gehören zu verschiedenen ChoreOps-Instanzen: %detail%. Wähle unter „Belohnungen“ dieselbe Instanz.",
  noteChoreopsChildUnknown: "Eine ChoreOps-Verbindung gehört zu einem Kind, das es nicht mehr gibt (%detail%).",
  noteStateTasksWithoutSubentry: "Aufgaben ohne Eintrag wurden aus dem Speicher entfernt: %detail%",
  noteStateRulesWithoutSubentry: "Regeln ohne Eintrag wurden aus dem Speicher entfernt: %detail%",
  noteStateChildrenWithoutSubentry: "Kinder ohne Eintrag wurden aus dem Speicher entfernt: %detail%",
  notePrunedRuntimeOfDroppedTasks: "Offene Aufgaben und Ergebnisse gelöschter Aufgaben wurden aufgeräumt.",
  notePrunedRuntimeOfDroppedChildren: "Offene Aufgaben und Ergebnisse gelöschter Kinder wurden aufgeräumt.",
  noteRuleTaskIdsWithoutTask: "Eine Regel nannte gelöschte Aufgaben; sie wurden entfernt: %detail%",
  noteDroppedRuleWithoutKnownTasks: "Eine Regel ohne vorhandene Aufgaben wurde entfernt: %detail%",
  noteExerciseTaskIdsWithoutTask:
    "Eine Übung nannte gelöschte Aufgaben; sie wurden entfernt: %detail%",
  noteUnreadableTaskSets: "Die Aufgabensätze konnten nicht gelesen werden: %detail%",
  noteUnreadableExercises: "Die Übungen konnten nicht gelesen werden: %detail%",
  noteParentWithoutParentRights:
    "Diese Elternkonten haben keine Elternrechte (weder Administrator noch Genehmiger): %detail%",
  noteParentAccountIsChild: "Ein Elternkonto ist zugleich als Kind eingetragen und zählt nicht als Elternteil: %detail%",
  noteTechnical: "Technisch: %detail%",
};

export const NOTES_EN: NoteStrings = {
  noteRewardPrivilegeUnknown:
    "The device action “%detail%” belongs to no reward. Add a reward with exactly this name under “Rewards” or delete the device action.",
  noteChoreopsRewardPrivilegeUnknown:
    "The ChoreOps booking “%detail%” belongs to no reward any more. Add a reward with this name under “Rewards”.",
  noteChoreopsPrivilegeUnknown:
    "A ChoreOps connection names the reward “%detail%”, which no longer exists. It is ignored.",
  noteRewardSubentryUnreadable: "Stored device actions are damaged and ignored (%detail%).",
  noteChoreopsRewardSubentryUnreadable: "Stored ChoreOps bookings are damaged and ignored (%detail%).",
  noteChoreopsLinkUnreadable:
    "Stored ChoreOps connections are damaged and ignored (%detail%). Connect the children again under “Rewards”.",
  noteParentSubentryUnreadable: "Stored parent accounts are damaged and ignored (%detail%).",
  noteRewardEntityMissing: "A device action went nowhere: %detail% does not exist in Home Assistant (any more).",
  noteRewardActionFailed: "A device action failed: %detail%",
  noteKidschoresDetected:
    "The old KidsChores integration is still set up. LernTausch works with ChoreOps only; ChoreOps takes over the KidsChores data. Afterwards you can remove KidsChores.",
  noteChoreopsVersionUnsupported:
    "The installed ChoreOps version does not fit (LernTausch needs 1.6.0 or newer). Update ChoreOps and reload LernTausch.",
  noteChoreopsLinkBroken:
    "Nothing could be booked in ChoreOps: %detail%. Check the child's ChoreOps account and approver under “Rewards”.",
  noteChoreopsRequestRefused: "ChoreOps refused a request: %detail%",
  noteChoreopsRewardNoLink:
    "Nothing was booked in ChoreOps for %detail% because the child is not connected with ChoreOps yet. Connect it under “Rewards”.",
  noteChoreopsRewardEntryMismatch:
    "Reward and child belong to different ChoreOps instances: %detail%. Choose the same instance under “Rewards”.",
  noteChoreopsChildUnknown: "A ChoreOps connection belongs to a child that no longer exists (%detail%).",
  noteStateTasksWithoutSubentry: "Tasks without an entry were removed from storage: %detail%",
  noteStateRulesWithoutSubentry: "Rules without an entry were removed from storage: %detail%",
  noteStateChildrenWithoutSubentry: "Children without an entry were removed from storage: %detail%",
  notePrunedRuntimeOfDroppedTasks: "Open tasks and results of deleted tasks were cleaned up.",
  notePrunedRuntimeOfDroppedChildren: "Open tasks and results of deleted children were cleaned up.",
  noteRuleTaskIdsWithoutTask: "A rule named deleted tasks; they were removed: %detail%",
  noteDroppedRuleWithoutKnownTasks: "A rule without existing tasks was removed: %detail%",
  noteExerciseTaskIdsWithoutTask:
    "An exercise named deleted tasks; they were removed: %detail%",
  noteUnreadableTaskSets: "The task sets could not be read: %detail%",
  noteUnreadableExercises: "The exercises could not be read: %detail%",
  noteParentWithoutParentRights:
    "These parent accounts have no parent rights (neither administrator nor approver): %detail%",
  noteParentAccountIsChild: "A parent account is also set up as a child and does not count as a parent: %detail%",
  noteTechnical: "Technical: %detail%",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the note strings in ``selector.panel.options``. */
export const NOTE_STRING_NAMES = Object.keys(NOTES_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof NoteStrings, string>,
);

/** The field of the readable text of a note key (``kidschores_detected`` -> ``noteKidschoresDetected``). */
export function noteField(key: string): keyof NoteStrings | undefined {
  const field = `note${key.replace(/(^|_)([a-z])/g, (_all, _sep: string, letter: string) => letter.toUpperCase())}`;
  return field in NOTES_EN && field !== "noteTechnical" ? (field as keyof NoteStrings) : undefined;
}

/** A note split into its key and its detail. */
export interface ParsedNote {
  key: string;
  detail: string;
}

/** Split ``<key>: <detail>`` -- a note without a key is all detail. */
export function parseNote(note: string): ParsedNote {
  const match = /^([a-z][a-z0-9_]*)(?::\s*([\s\S]*))?$/.exec(note.trim());
  if (!match) return { key: "", detail: note.trim() };
  let detail = (match[2] ?? "").trim();
  // "3 subentries" -> "3"; "['a', 'b']" -> "a, b".
  detail = detail.replace(/^(\d+) subentries$/, "$1");
  detail = detail.replace(/^\[([\s\S]*)\]$/, (_all, inner: string) => inner.replace(/'/g, ""));
  return { key: match[1], detail };
}
