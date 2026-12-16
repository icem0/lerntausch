/**
 * LernTausch frontend module -- the entry `tsup` builds (AP18).
 *
 * One module carries everything the frontend needs from this repository: the
 * **two cards** of the dashboard (``lerntausch-child-card`` and
 * ``lerntausch-parent-card``, AP90/AP91), the **old card** as an alias
 * (``lerntausch-cards``, AP92), the card feature (``custom:lerntausch-progress``,
 * AP21) and the web component of the config panel (AP21). It is built into the
 * integration folder and the integration loads it itself -- served under
 * ``/lerntausch/frontend/`` by ``hass.http.async_register_static_paths`` and
 * added as an extra module URL by ``frontend.add_extra_js_url`` (see
 * ``custom_components/lerntausch/frontend_resources.py``). That is why the
 * Marketplace needs no second, dashboard-plugin repository
 * (``docs/marketplace.md``, ``docs/dashboard_integration.md`` §9 item 1).
 *
 * The cards are **Lit** elements (AP89): the render is reactive, the input of
 * a child keeps its focus while the state changes, and the animations are
 * real CSS.
 */

import { CARD_TYPE, DOMAIN, MODULE_VERSION } from "./card-model";
import {
  FEATURE_TYPE,
  type FeatureContext,
  LernTauschProgressFeature,
  isProgressSupported,
} from "./card-feature";
import { type Hass } from "./card-model";
import { pickerDescription } from "./dashboard/dashboard-config";
import {
  type CardSuggestion,
  childCardSuggestion,
  parentCardSuggestion,
} from "./dashboard/entity-suggestions";
import { CHILD_CARD_TYPE, LernTauschChildCard } from "./child-card/child-card";
import { CHILD_CARD_EDITOR, LernTauschChildCardEditor } from "./dashboard/child-card-editor";
import { LernTauschLegacyCard } from "./legacy-card";
import { PARENT_CARD_TYPE, LernTauschParentCard } from "./parent-card/parent-card";
import { LernTauschPanel, PANEL_TYPE } from "./panel";
import { defineOnce, pruneEntries, upsertEntry } from "./registration";

// Every element is defined **once**: the module can be in the browser twice
// (a second module URL or a dashboard resource), and a second
// ``customElements.define`` would throw and kill the whole module
// (``frontend/src/registration.ts``).
defineOnce(customElements, CHILD_CARD_TYPE, () =>
  customElements.define(CHILD_CARD_TYPE, LernTauschChildCard),
);
defineOnce(customElements, CHILD_CARD_EDITOR, () =>
  customElements.define(CHILD_CARD_EDITOR, LernTauschChildCardEditor),
);
defineOnce(customElements, PARENT_CARD_TYPE, () =>
  customElements.define(PARENT_CARD_TYPE, LernTauschParentCard),
);
// The old card stays registered: a dashboard that was written by hand keeps
// working (AP92). It is not in the picker any more.
defineOnce(customElements, CARD_TYPE, () =>
  customElements.define(CARD_TYPE, LernTauschLegacyCard),
);
// The card feature of AP21: the progress of the child in the tile card of
// Home Assistant (and in a Mushroom card, whose ``features:`` take it too).
defineOnce(customElements, FEATURE_TYPE, () =>
  customElements.define(FEATURE_TYPE, LernTauschProgressFeature),
);
// The config panel of AP21: the web component core's frontend creates for the
// panel the integration registers (``webcomponent_name``).
defineOnce(customElements, PANEL_TYPE, () =>
  customElements.define(PANEL_TYPE, LernTauschPanel),
);

/** One entry of `window.customCards`: this is what puts a card in the picker. */
interface PickerEntry {
  type: string;
  name: string;
  description: string;
  preview: boolean;
  documentationURL: string;
  /** The suggestion of the entity picker (Home Assistant 2026.6+). */
  getEntitySuggestion?: (hass: Hass, entityId: string) => CardSuggestion[] | null;
}

/** One entry of `window.customCardFeatures`: this is what a feature picker reads. */
interface FeatureEntry {
  type: string;
  name: string;
  isSupported: (hass: Hass, context: FeatureContext) => boolean;
  configurable: boolean;
}

const browserWindow = window as unknown as {
  customCards?: PickerEntry[];
  customCardFeatures?: FeatureEntry[];
};

const customCards: PickerEntry[] = browserWindow.customCards || [];

browserWindow.customCards = customCards;
const language = navigator.language;
upsertEntry(customCards, {
  type: CHILD_CARD_TYPE,
  name: "LernTausch – Kind",
  // The description follows the language of the browser (AP50): it used to be
  // a hard-wired English sentence, so a German dashboard offered an English
  // card.
  description: pickerDescription(language),
  preview: false,
  // The version is in the URL, so a card that is loaded out of a stale module
  // still points a user at the docs of the build they actually got.
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`,
  // "Add card → by entity" with a LernTausch sensor offers this card, set
  // to the child of that sensor -- before, only foreign cards showed up.
  getEntitySuggestion: (hass, entityId) => childCardSuggestion(hass, entityId, CHILD_CARD_TYPE),
});
upsertEntry(customCards, {
  type: PARENT_CARD_TYPE,
  name: "LernTausch – Eltern",
  description: parentDescription(language),
  preview: false,
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`,
  getEntitySuggestion: (hass, entityId) => parentCardSuggestion(hass, entityId, PARENT_CARD_TYPE),
});

/**
 * The **card types this build offers** in the picker.
 *
 * The old card (``custom:lerntausch-cards``) is not one of them: it stays
 * registered as an alias of the child card, so a dashboard that was written
 * by hand keeps working (AP92) -- but adding it today would give the user a
 * third entry that cannot show the approvals of the parents.
 */
const CURRENT_CARD_TYPES: readonly string[] = [CHILD_CARD_TYPE, PARENT_CARD_TYPE];

/**
 * Remove the LernTausch entries of the picker that this build does not offer.
 *
 * A module of an **older release** can be in the browser at the same time
 * (the assets are snapshotted once per process, so an update without a
 * restart keeps the old build). Its card of the past would then sit in the
 * picker next to the two current ones -- and the user cannot tell which of
 * the many entries to use.
 */
function prunePicker(): void {
  pruneEntries(customCards, CURRENT_CARD_TYPES, `custom:${DOMAIN}-`);
}

// The cleanup runs again when the page is loaded: a module of an older
// release can be loaded **after** this one (the frontend loads the module
// URLs in the order of the list), and it would put its old entry back.
if (document.readyState === "complete") {
  window.setTimeout(prunePicker, 0);
} else {
  window.addEventListener("load", prunePicker);
}

/** The description of the parent card in the picker. */
function parentDescription(language: string): string {
  return (language || "en").toLowerCase().startsWith("de")
    ? "Offene Freigaben und der Stand aller Kinder"
    : "Open approvals and the progress of every child";
}

// The feature picker of the card editor reads this list. The feature is only
// offered for a card that is about a LernTausch status sensor -- the
// `isSupported` is what says so.
const customCardFeatures: FeatureEntry[] = browserWindow.customCardFeatures || [];

browserWindow.customCardFeatures = customCardFeatures;
upsertEntry(customCardFeatures, {
  type: FEATURE_TYPE,
  name: "LernTausch",
  isSupported: isProgressSupported,
  // The feature has no options of its own: it shows the status sensor the
  // card is about.
  configurable: false,
});

// The same for the feature picker: only the feature of this build stays.
pruneEntries(customCardFeatures, [FEATURE_TYPE], `custom:${DOMAIN}-`);
