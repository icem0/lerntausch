/**
 * LernTausch child card -- the module boundary, AP18.
 *
 * A custom card is a custom element: the tag registered in `index.ts`
 * (`lerntausch-cards`) is what a dashboard writes as
 * `type: custom:lerntausch-cards`, Home Assistant calls `setConfig` with the
 * card's configuration when the card is created and when that configuration
 * changes, and it sets a new `hass` object on the element on every change in
 * the home (`docs/dashboard_integration.md` §5, "Card lifecycle").
 *
 * AP18 fixes the module boundary only. What is deliberately **not** here yet
 * and where it comes from:
 *  - the render itself plus the picker and editor plumbing (`getStubConfig`,
 *    `getConfigForm`) -- AP19, which reads AP17's per-child entities out of
 *    `hass.states` and subscribes once instead of a `callWS` per render
 *    (`docs/WORKINGPLAN.md` §5 rule 6);
 *  - the parent card (AP20) and the config panel together with the
 *    `window.customCardFeatures` entries (AP21) -- same module, one install.
 */

/** The card type, which doubles as the custom element's tag name. */
export const CARD_TYPE = "lerntausch-cards";

/**
 * Version of this built module.
 *
 * The integration cache-busts the module URL with it
 * (`/lerntausch/frontend/lerntausch-cards.js?v=<version>`) and serves the file
 * with long-lived cache headers, so the version -- the release version `manifest.json`
 * and `manifest.json` declares -- is the handle that makes a new build load at all
 * (`docs/dashboard_integration.md` §9 item 2, the browser_mod caching lesson).
 */
export const MODULE_VERSION = "0.1.0";

/**
 * The configuration one LernTausch card takes.
 *
 * AP19 exposes it in the visual editor (`getConfigForm`) and offers it in the
 * card picker (`getStubConfig`); the placeholder keeps the shape so the tag
 * contract of the module is settled here.
 */
export interface CardConfig {
  /** Which child of the entry the card shows (the child config subentry id). */
  child_id?: string;
  /** Card-level PIN gate, never the WebSocket identity (WORKINGPLAN Q7). */
  pin?: string;
}

/**
 * The card element.
 *
 * A `setConfig` that throws is how Home Assistant reports a bad card
 * configuration -- the dashboard shows an error card instead of an empty one
 * -- so the configuration is checked on the way in even while the element
 * still renders nothing.
 */
export class LernTauschCardsCard extends HTMLElement {
  _config?: CardConfig;

  setConfig(config: CardConfig): void {
    if (!config.child_id) {
      throw new Error(`${CARD_TYPE}: a child_id is required`);
    }
    this._config = config;
  }
}
