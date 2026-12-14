/**
 * LernTausch frontend module -- the entry `tsup` builds (AP18).
 *
 * One module carries everything the frontend needs from this repository: the
 * custom cards (`window.customCards`), the card features
 * (`window.customCardFeatures`, AP21) and the web component of the config
 * panel (AP21). It is built into the integration folder and the integration
 * loads it itself -- served under `/lerntausch/frontend/` by
 * `hass.http.async_register_static_paths` and added as an extra module URL by
 * `frontend.add_extra_js_url` (see `custom_components/lerntausch/frontend_resources.py`).
 * That is why the Marketplace needs no second, dashboard-plugin repository
 * (`docs/marketplace.md`, `docs/dashboard_integration.md` §9 item 1).
 */

import { CARD_TYPE, LernTauschCardsCard, MODULE_VERSION } from "./lerntausch-cards";
import {
  FEATURE_TYPE,
  type FeatureContext,
  LernTauschProgressFeature,
  isProgressSupported,
} from "./card-feature";
import { type Hass } from "./card-model";
import { pickerDescription } from "./card-model";
import { LernTauschPanel, PANEL_TYPE } from "./panel";

customElements.define(CARD_TYPE, LernTauschCardsCard);
// The card feature of AP21: the progress of the child in the tile card of
// Home Assistant (and in a Mushroom card, whose ``features:`` take it too).
customElements.define(FEATURE_TYPE, LernTauschProgressFeature);
// The config panel of AP21: the web component core's frontend creates for the
// panel the integration registers (``webcomponent_name``).
customElements.define(PANEL_TYPE, LernTauschPanel);

/** One entry of `window.customCards`: this is what puts a card in the picker. */
interface PickerEntry {
  type: string;
  name: string;
  description: string;
  preview: boolean;
  documentationURL: string;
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
customCards.push({
  type: CARD_TYPE,
  name: "LernTausch",
  // The description follows the language of the browser (AP50): it used to be
  // a hard-wired English sentence, so a German dashboard offered an English
  // card.
  description: pickerDescription(navigator.language),
  preview: false,
  // The version is in the URL, so a card that is loaded out of a stale module
  // still points a user at the docs of the build they actually got.
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`,
});

// The feature picker of the card editor reads this list. The feature is only
// offered for a card that is about a LernTausch status sensor -- the
// `isSupported` is what says so.
const customCardFeatures: FeatureEntry[] = browserWindow.customCardFeatures || [];

browserWindow.customCardFeatures = customCardFeatures;
customCardFeatures.push({
  type: FEATURE_TYPE,
  name: "LernTausch",
  isSupported: isProgressSupported,
  // The feature has no options of its own: it shows the status sensor the
  // card is about.
  configurable: false,
});
