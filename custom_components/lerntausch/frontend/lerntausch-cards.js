/*!
 * LernTausch dashboard module -- build output of the Lit/TS sources in
 * `frontend/src` (tsup/Rollup, see `frontend/package.json` and
 * `frontend/tsup.config.ts`). Do not edit: regenerate with `npm run build`
 * inside `frontend/`, which writes this exact path.
 *
 * Hand-authored for AP18 instead of generated: neither this workspace nor CI
 * ships Node (`docs/WORKINGPLAN.md` §7: the JS is never executed here), so the
 * committed file is the ES2017 output of that config for the AP18 skeleton --
 * `minify: false`, `format: ["esm"]`, one bundled file.
 *
 * Version 0.1.0. The integration registers this file as
 * `/lerntausch/frontend/lerntausch-cards.js?v=0.1.0`: it copies the asset into
 * a per-process snapshot, serves that snapshot with long-lived cache headers
 * and loads it as an extra module URL, so the `?v=` query -- the release
 * version -- is what makes a replaced build reach the browser at all
 * (`custom_components/lerntausch/frontend_resources.py`).
 */

const CARD_TYPE = "lerntausch-cards";
const MODULE_VERSION = "0.1.0";

class LernTauschCardsCard extends HTMLElement {
  setConfig(config) {
    if (!config.child_id) {
      throw new Error(`${CARD_TYPE}: a child_id is required`);
    }
    this._config = config;
  }
}

customElements.define(CARD_TYPE, LernTauschCardsCard);

const customCards = window.customCards || [];

window.customCards = customCards;
customCards.push({
  type: CARD_TYPE,
  name: "LernTausch",
  description: "A LernTausch child's challenges (AP19 renders the card)",
  preview: false,
  documentationURL: `https://github.com/icem0/lerntausch/tree/v${MODULE_VERSION}`,
});
