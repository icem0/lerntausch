/**
 * The vitest configuration of the LernTausch frontend.
 *
 * The tests of the two cards of the dashboard (AP90/AP91) need a **real DOM**:
 * they are Lit elements, and a stand-in cannot tell us anything about the
 * rendering, the events or the focus. Since AP89 the environment is
 * ``happy-dom`` for every test file -- the tests that used a hand-built DOM
 * stand-in bring their own and do not need the global one.
 */

import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "happy-dom",
    include: ["src/**/*.test.ts"],
  },
});
