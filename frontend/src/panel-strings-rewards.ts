/**
 * The strings of the rewards page of the panel (December 2026).
 *
 * Part of {@link PanelStrings} (``panel-strings.ts`` extends this interface);
 * they live in the backend translations under ``selector.panel.options``.
 */

/** Every string of the rewards page. */
export interface RewardPageStrings {
  tabRewards: string;
  rwHowTitle: string;
  rwHowTask: string;
  rwHowReward: string;
  rwHowChoreops: string;
  rwListTitle: string;
  rwNone: string;
  rwName: string;
  rwNameHint: string;
  rwTasks: string;
  /** %count% is replaced. */
  rwTasksCount: string;
  rwTasksHint: string;
  rwFromSet: string;
  rwTakeSet: string;
  rwClearTasks: string;
  rwApproval: string;
  rwApprovalYes: string;
  rwApprovalNo: string;
  rwChoreops: string;
  rwChoreopsNone: string;
  rwInstance: string;
  rwCost: string;
  rwCostHint: string;
  rwDevice: string;
  rwNew: string;
  rwEdit: string;
  rwSave: string;
  rwCancel: string;
  rwDelete: string;
  /** %name% is replaced. */
  rwDeleteConfirm: string;
  /** %name% is replaced. */
  rwSaved: string;
  rwDeleted: string;
  rwNeedName: string;
  rwNeedTasks: string;
  rwChildrenTitle: string;
  rwChildrenHint: string;
  rwApproverHint: string;
  rwUser: string;
  rwNotConnected: string;
  rwApprover: string;
  rwApproverNone: string;
  rwConnect: string;
  /** %name% is replaced. */
  rwConnected: string;
  /** %name% is replaced. */
  rwMissingChild: string;
  rwNoChoreops: string;
  rwChoreopsEmpty: string;
  rwDetails: string;
  rwDetailsHint: string;
}

export const REWARDS_DE: RewardPageStrings = {
  tabRewards: "Belohnungen",
  rwHowTitle: "So hängt es zusammen",
  rwHowTask: "Eine Aufgabe ist eine Frage, die dein Kind löst.",
  rwHowReward:
    "Eine Belohnung legt fest, was dein Kind bekommt, wenn es eine der gewählten Aufgaben richtig löst " +
    "(früher „Regel“ und „Prämie“). Sie wird bei jeder gelösten Aufgabe ausgelöst, nicht nur beim ersten Mal.",
  rwHowChoreops:
    "Mit ChoreOps wählst du einfach eine ChoreOps-Belohnung aus: LernTausch bucht sie dann direkt in ChoreOps. " +
    "Dafür muss jedes Kind einmal unten mit seinem ChoreOps-Konto und einem Genehmiger verbunden sein.",
  rwListTitle: "Belohnungen",
  rwNone: "Noch keine Belohnung. Lege eine an.",
  rwName: "Name der Belohnung",
  rwNameHint: "z. B. „30 Minuten Tablet“. Der Name lässt sich später nicht mehr ändern.",
  rwTasks: "Aufgaben, die die Belohnung auslösen",
  rwTasksCount: "%count% Aufgaben gewählt",
  rwTasksHint: "Jede richtig gelöste Aufgabe dieser Liste löst die Belohnung einmal aus.",
  rwFromSet: "Aufgaben aus einem Satz übernehmen",
  rwTakeSet: "Übernehmen",
  rwClearTasks: "Alle abwählen",
  rwApproval: "Bestätigung",
  rwApprovalYes: "Ein Elternteil bestätigt die Antwort, erst dann gibt es die Belohnung",
  rwApprovalNo: "Sofort, ohne Bestätigung",
  rwChoreops: "ChoreOps-Belohnung",
  rwChoreopsNone: "keine (nur in LernTausch)",
  rwInstance: "ChoreOps-Instanz",
  rwCost: "Punkte",
  rwCostHint: "Leer: Preis aus ChoreOps, die Punkte werden abgezogen. 0: geschenkt.",
  rwDevice: "Gerät",
  rwNew: "Neue Belohnung",
  rwEdit: "Bearbeiten",
  rwSave: "Speichern",
  rwCancel: "Abbrechen",
  rwDelete: "Löschen",
  rwDeleteConfirm: "Belohnung „%name%“ löschen? Die Aufgaben bleiben erhalten.",
  rwSaved: "Belohnung „%name%“ gespeichert.",
  rwDeleted: "Belohnung gelöscht.",
  rwNeedName: "Gib der Belohnung einen Namen.",
  rwNeedTasks: "Wähle mindestens eine Aufgabe.",
  rwChildrenTitle: "Kinder mit ChoreOps verbinden",
  rwChildrenHint:
    "ChoreOps bucht eine Belohnung immer für eine Person und im Namen eines Genehmigers. Wähle deshalb " +
    "für jedes Kind sein ChoreOps-Konto und den Genehmiger (ein Elternteil in ChoreOps).",
  rwApproverHint:
    "Bestätigst du eine Antwort, prüft ChoreOps zusätzlich dein Home Assistant-Konto: Es muss Administrator " +
    "sein oder in ChoreOps als Genehmiger dieses Kindes eingetragen sein. Ohne Bestätigung entfällt diese Prüfung.",
  rwUser: "ChoreOps-Konto des Kindes",
  rwNotConnected: "nicht verbunden",
  rwApprover: "Genehmiger",
  rwApproverNone: "bitte wählen",
  rwConnect: "Speichern",
  rwConnected: "%name% ist mit ChoreOps verbunden.",
  rwMissingChild: "Noch nicht mit ChoreOps verbunden: %name%. Für diese Kinder wird nichts gebucht.",
  rwNoChoreops:
    "ChoreOps ist nicht installiert. Belohnungen funktionieren trotzdem: in der Karte und als Ereignis " +
    "für Automationen.",
  rwChoreopsEmpty:
    "ChoreOps zeigt noch keine Namen. Lege in ChoreOps Kinder, Belohnungen und Genehmiger an und lade die Seite neu.",
  rwDetails: "Technische Details",
  rwDetailsHint:
    "So ist es intern gespeichert. Geräte-Aktionen, Versuche und Sperren änderst du unter Konfigurieren.",
};

export const REWARDS_EN: RewardPageStrings = {
  tabRewards: "Rewards",
  rwHowTitle: "How it fits together",
  rwHowTask: "A task is a question your child solves.",
  rwHowReward:
    "A reward says what your child gets when it solves one of the chosen tasks correctly (formerly " +
    "“rule” and “reward”). It fires for every solved task, not only the first time.",
  rwHowChoreops:
    "With ChoreOps you simply pick a ChoreOps reward: LernTausch then books it in ChoreOps directly. " +
    "For that, connect every child once below with its ChoreOps account and an approver.",
  rwListTitle: "Rewards",
  rwNone: "No reward yet. Create one.",
  rwName: "Name of the reward",
  rwNameHint: "e.g. “30 minutes tablet”. The name cannot be changed later.",
  rwTasks: "Tasks that earn the reward",
  rwTasksCount: "%count% tasks chosen",
  rwTasksHint: "Every correctly solved task of this list earns the reward once.",
  rwFromSet: "Take the tasks of a set",
  rwTakeSet: "Take",
  rwClearTasks: "Clear",
  rwApproval: "Confirmation",
  rwApprovalYes: "A parent confirms the answer before the reward is given",
  rwApprovalNo: "At once, without confirmation",
  rwChoreops: "ChoreOps reward",
  rwChoreopsNone: "none (LernTausch only)",
  rwInstance: "ChoreOps instance",
  rwCost: "Points",
  rwCostHint: "Empty: the ChoreOps price, the points are deducted. 0: free.",
  rwDevice: "Device",
  rwNew: "New reward",
  rwEdit: "Edit",
  rwSave: "Save",
  rwCancel: "Cancel",
  rwDelete: "Delete",
  rwDeleteConfirm: "Delete the reward “%name%”? The tasks stay.",
  rwSaved: "Reward “%name%” saved.",
  rwDeleted: "Reward deleted.",
  rwNeedName: "Give the reward a name.",
  rwNeedTasks: "Choose at least one task.",
  rwChildrenTitle: "Connect children with ChoreOps",
  rwChildrenHint:
    "ChoreOps always books a reward for one person and in the name of an approver. Pick each child's " +
    "ChoreOps account and the approver (a parent in ChoreOps).",
  rwApproverHint:
    "When you confirm an answer, ChoreOps also checks your Home Assistant account: it has to be an " +
    "administrator or an approver of this child in ChoreOps. Without confirmation there is no such check.",
  rwUser: "The child's ChoreOps account",
  rwNotConnected: "not connected",
  rwApprover: "Approver",
  rwApproverNone: "please choose",
  rwConnect: "Save",
  rwConnected: "%name% is connected with ChoreOps.",
  rwMissingChild: "Not connected with ChoreOps yet: %name%. Nothing is booked for these children.",
  rwNoChoreops:
    "ChoreOps is not installed. Rewards still work: in the card and as an event for automations.",
  rwChoreopsEmpty:
    "ChoreOps shows no names yet. Add children, rewards and approvers in ChoreOps and reload the page.",
  rwDetails: "Technical details",
  rwDetailsHint:
    "This is how it is stored. Device actions, attempts and lockouts are changed under Configure.",
};

function snake(field: string): string {
  return field.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
}

/** The names of the reward-page strings in ``selector.panel.options``. */
export const REWARD_STRING_NAMES = Object.keys(REWARDS_EN).reduce(
  (names, field) => ({ ...names, [field]: snake(field) }),
  {} as Record<keyof RewardPageStrings, string>,
);
