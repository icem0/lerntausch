/**
 * The one LernTausch dashboard module (AP18): Lit/TS sources in `src/` built
 * down to a single JS file that ships **inside** the integration folder,
 * `custom_components/lerntausch/frontend/lerntausch-cards.js`.
 *
 * Build-tool decision (`docs/STATUS.md`, open item "Frontend build tool
 * choice (Vite vs Rollup) -> AP18"): **tsup, i.e. esbuild plus Rollup
 * bundling** -- chosen over Vite because the artifact is one browser module
 * with no dev server, no component framework and no HTML to compile, so the
 * smallest config that still gets Rollup's single-file bundling and
 * treeshaking is the one to keep. `treeshake: true` is what pulls Rollup in.
 *
 * Not a CI step: `docs/STATUS.md` keeps the frontend unbuilt in CI (no Node in
 * the test image, and `docs/WORKINGPLAN.md` §7 says JS is never executed in
 * this environment). The committed file in the integration folder is the
 * output of `npm run build` and is reviewed as build output
 * (`.gitattributes`: `custom_components/lerntausch/frontend/** linguist-generated`).
 */

import { defineConfig } from "tsup";

import packageJson from "./package.json";

/**
 * The version of the module -- the one `package.json` carries.
 *
 * The banner names it twice (the version and the `?v=` handle the integration
 * registers), so it is read once here instead of being written out twice.
 */
const VERSION: string = packageJson.version;

export default defineConfig({
  name: "lerntausch-cards",

  // Named entry: the key is the output file name, so the build writes
  // `lerntausch-cards.js` -- the name the integration registers.
  entry: { "lerntausch-cards": "./src/index.ts" },

  // Straight into the integration folder: Marketplace copies that folder, so
  // the built module is installed with the integration (docs/marketplace.md).
  outDir: "../custom_components/lerntausch/frontend",

  // Home Assistant loads the module as `type: module`
  // (`frontend.add_extra_js_url(hass, url, es5=False)`), hence ESM.
  format: ["esm"],

  // tsup would name an ESM build `.mjs`; the integration registers
  // `lerntausch-cards.js` (const.FRONTEND_MODULE_NAME), so keep the `.js` suffix.
  outExtension: () => ({ js: ".js" }),

  // One bundled file, no code splitting: cards, card features and the config
  // panel (AP19-AP21) all ship in this module (docs/dashboard_integration.md
  // §2, "one module may register several building blocks at once").
  bundle: true,
  splitting: false,
  treeshake: true,

  // **Lit is bundled** (AP89): the browser loads this one module from the
  // integration's own folder, and it cannot fetch a package from npm. tsup
  // keeps the ``dependencies`` external by default -- the card would then look
  // for a module named ``lit`` that no Home Assistant serves.
  noExternal: ["lit"],
  target: "es2017",
  platform: "browser",

  // Readable output: the card is reviewed in a PR, and the AP18 budget keeps
  // the file small. `banner` is what carries the header through the bundle, so
  // the installed file says where it came from and which version it is.
  //
  // The version comes from `package.json` (**AP80**): it was a literal twice,
  // and the release bump forgot the second one -- the banner then named a
  // `?v=` handle the integration does not serve any more.
  minify: false,
  sourcemap: false,
  banner: {
    js: `/*! LernTausch dashboard module -- built from frontend/src by tsup.
 * Version ${VERSION}: the integration registers it as
 * /lerntausch/frontend/lerntausch-cards.js?v=${VERSION}, and that query is the
 * cache handle, since the file is served with long-lived cache headers. */`,
  },
});
