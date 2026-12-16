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
  /** %count% is replaced. */
  rwChoreops: string;
  rwChoreopsNone: string;
  rwInstance: string;
  rwCost: string;
  rwCostHint: string;
  rwDevice: string;
  rwUsedBy: string;
  rwUnused: string;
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
  rwChildrenTitle: string;
  rwChildrenHint: string;
  rwApproverHint: string;
  rwUser: string;
  rwNotConnected: string;
  rwApprover: string;
  rwApproverNone: string;
  /** %name% is the parent account (v0.19.2, several parents). */
  rwParentApprover: string;
  rwParentApproversHint: string;
  rwApproverRemove: string;
  rwConnect: string;
  /** %name% is replaced. */
  rwConnected: string;
  /** %name% is replaced. */
  rwMissingChild: string;
  rwGotoChildren: string;
  rwNeedApprover: string;
  rwNoChoreops: string;
  rwChoreopsEmpty: string;
  rwDetails: string;
  rwDetailsHint: string;
}

export const REWARDS_DE: RewardPageStrings = {
  tabRewards: "Belohnungen",
  rwHowTitle: "So hängt es zusammen",
  rwHowTask: "Eine Übung legt fest, welche Aufgaben dein Kind wie gut lösen muss (Reiter „Übungen“).",
  rwHowReward:
    "Eine Belohnung ist das, was es für eine bestandene Übung bekommt. Hier legst du sie an; " +
    "welche Übung sie gibt, wählst du bei der Übung.",
  rwHowChoreops:
    "Mit ChoreOps wählst du einfach eine ChoreOps-Belohnung aus: LernTausch bucht sie dann direkt in ChoreOps. " +
    "Dafür muss jedes Kind einmal unten mit seinem ChoreOps-Konto und einem Genehmiger verbunden sein.",
  rwListTitle: "Belohnungen",
  rwNone: "Noch keine Belohnung. Lege eine an.",
  rwName: "Name der Belohnung",
  rwNameHint: "z. B. „30 Minuten Tablet“. Der Name lässt sich später nicht mehr ändern.",
  rwChoreops: "ChoreOps-Belohnung",
  rwChoreopsNone: "keine (nur in LernTausch)",
  rwInstance: "ChoreOps-Instanz",
  rwCost: "Punkte",
  rwCostHint: "Leer: Preis aus ChoreOps, die Punkte werden abgezogen. 0: geschenkt.",
  rwDevice: "Gerät",
  rwUsedBy: "Gegeben von: %names%",
  rwUnused: "Noch in keiner Übung, dein Kind kann sie so nicht bekommen.",
  rwNew: "Neue Belohnung",
  rwEdit: "Bearbeiten",
  rwSave: "Speichern",
  rwCancel: "Abbrechen",
  rwDelete: "Löschen",
  rwDeleteConfirm: "Belohnung „%name%“ löschen? Übungen bleiben, geben sie dann aber nicht mehr.",
  rwSaved: "Belohnung „%name%“ gespeichert.",
  rwDeleted: "Belohnung gelöscht.",
  rwNeedName: "Gib der Belohnung einen Namen.",
  rwChildrenTitle: "Kinder mit ChoreOps verbinden",
  rwChildrenHint:
    "ChoreOps bucht eine Belohnung immer für eine Person und im Namen eines Genehmigers. Wähle deshalb " +
    "für jedes Kind sein ChoreOps-Konto und trage den Genehmiger ein: den Namen eines Elternteils, wie er in " +
    "ChoreOps heißt. ChoreOps gibt seine Eltern nicht als Liste heraus; die Vorschläge kommen aus den " +
    "Elternkonten von Home Assistant.",
  rwApproverHint:
    "Bestätigst du eine Antwort, prüft ChoreOps zusätzlich dein Home Assistant-Konto: Es muss Administrator " +
    "sein oder in ChoreOps als Genehmiger dieses Kindes eingetragen sein. Ohne Bestätigung entfällt diese Prüfung.",
  rwUser: "ChoreOps-Konto des Kindes",
  rwNotConnected: "nicht verbunden",
  rwApprover: "Genehmiger",
  rwApproverNone: "Name eines Elternteils",
  rwParentApprover: "Genehmiger für %name%",
  rwParentApproversHint:
    "Mehrere Elternkonten: Jeder Elternteil bestätigt im eigenen ChoreOps-Namen. Leer und ohne eigenen Namen: " +
    "der Genehmiger oben. ChoreOps prüft dabei auch dein Home Assistant-Konto.",
  rwApproverRemove: "entfernen",
  rwConnect: "Speichern",
  rwConnected: "%name% ist mit ChoreOps verbunden.",
  rwMissingChild:
    "In LernTausch noch nicht mit ihrem ChoreOps-Konto verknüpft: %name%. In ChoreOps selbst ist dafür nichts zu " +
    "tun: LernTausch muss nur einmal wissen, welches ChoreOps-Konto zu welchem Kind gehört. Bis dahin bucht " +
    "LernTausch für diese Kinder nichts in ChoreOps. Wähle unten unter „Kinder mit ChoreOps verbinden“ das " +
    "ChoreOps-Konto und den Genehmiger und tippe auf Speichern.",
  rwGotoChildren: "Jetzt verbinden",
  rwNeedApprover: "Gib den Genehmiger an: den Namen eines Elternteils, wie er in ChoreOps heißt.",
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
  rwHowTask: "An exercise says which tasks your child solves and how well (the “Exercises” tab).",
  rwHowReward:
    "A reward is what it gets for a passed exercise. You create it here; which exercise gives it " +
    "is chosen on the exercise.",
  rwHowChoreops:
    "With ChoreOps you simply pick a ChoreOps reward: LernTausch then books it in ChoreOps directly. " +
    "For that, connect every child once below with its ChoreOps account and an approver.",
  rwListTitle: "Rewards",
  rwNone: "No reward yet. Create one.",
  rwName: "Name of the reward",
  rwNameHint: "e.g. “30 minutes tablet”. The name cannot be changed later.",
  rwChoreops: "ChoreOps reward",
  rwChoreopsNone: "none (LernTausch only)",
  rwInstance: "ChoreOps instance",
  rwCost: "Points",
  rwCostHint: "Empty: the ChoreOps price, the points are deducted. 0: free.",
  rwDevice: "Device",
  rwUsedBy: "Given by: %names%",
  rwUnused: "Not in any exercise yet, so your child cannot earn it.",
  rwNew: "New reward",
  rwEdit: "Edit",
  rwSave: "Save",
  rwCancel: "Cancel",
  rwDelete: "Delete",
  rwDeleteConfirm: "Delete the reward “%name%”? Exercises stay but no longer give it.",
  rwSaved: "Reward “%name%” saved.",
  rwDeleted: "Reward deleted.",
  rwNeedName: "Give the reward a name.",
  rwChildrenTitle: "Connect children with ChoreOps",
  rwChildrenHint:
    "ChoreOps always books a reward for one person and in the name of an approver. Pick each child's " +
    "ChoreOps account and enter the approver: the name of a parent as it is called in ChoreOps. ChoreOps does " +
    "not publish its parents as a list; the suggestions come from the parent accounts of Home Assistant.",
  rwApproverHint:
    "When you confirm an answer, ChoreOps also checks your Home Assistant account: it has to be an " +
    "administrator or an approver of this child in ChoreOps. Without confirmation there is no such check.",
  rwUser: "The child's ChoreOps account",
  rwNotConnected: "not connected",
  rwApprover: "Approver",
  rwApproverNone: "a parent's name",
  rwParentApprover: "Approver for %name%",
  rwParentApproversHint:
    "Several parent accounts: each parent confirms in their own ChoreOps name. Empty and with no name of its own: " +
    "the approver above. ChoreOps also checks your Home Assistant account there.",
  rwApproverRemove: "remove",
  rwConnect: "Save",
  rwConnected: "%name% is connected with ChoreOps.",
  rwMissingChild:
    "Not linked to their ChoreOps account in LernTausch yet: %name%. Nothing needs doing in ChoreOps itself: " +
    "LernTausch only has to know once which ChoreOps account belongs to which child. Until then LernTausch books " +
    "nothing in ChoreOps for these children. Below, under “Connect children with ChoreOps”, choose the ChoreOps " +
    "account and the approver and tap Save.",
  rwGotoChildren: "Connect now",
  rwNeedApprover: "Enter the approver: the name of a parent as it is called in ChoreOps.",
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
