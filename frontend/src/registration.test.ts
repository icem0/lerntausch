/**
 * The tests of the **registration** helpers (``frontend/src/registration.ts``).
 *
 * The helpers are pure functions over the two picker lists, so they need no
 * DOM: the tests call them with plain arrays.
 *
 * What is checked here:
 *
 * * a picker entry of the same type is **replaced**, not added -- the module
 *   can be in the browser twice, and the picker would show every card twice,
 * * the entries of an older release of the module are **removed**: the picker
 *   shows only the cards of the current build,
 * * the entries of the other plugins are never touched,
 * * an element is defined **once** -- a second ``define`` would throw and kill
 *   the whole module.
 */

import { describe, expect, it } from "vitest";

import { defineOnce, pruneEntries, upsertEntry } from "./registration";

/** One entry of the picker, as the helpers see it. */
interface Entry {
  type: string;
  name: string;
}

const CHILD = "custom:lerntausch-child-card";
const PARENT = "custom:lerntausch-parent-card";
const LEGACY = "custom:lerntausch-cards";

describe("the registration of the module", () => {
  it("replaces an entry of the same type instead of adding it", () => {
    const list: Entry[] = [{ type: CHILD, name: "LernTausch – Kind" }];
    upsertEntry(list, { type: CHILD, name: "LernTausch – Kind (neu)" });
    expect(list).toHaveLength(1);
    expect(list[0]?.name).toBe("LernTausch – Kind (neu)");
  });

  it("adds an entry that is not in the list yet", () => {
    const list: Entry[] = [];
    upsertEntry(list, { type: CHILD, name: "LernTausch – Kind" });
    upsertEntry(list, { type: PARENT, name: "LernTausch – Eltern" });
    expect(list.map((one) => one.type)).toEqual([CHILD, PARENT]);
  });

  it("removes the card of an older release from the picker", () => {
    const list: Entry[] = [
      { type: CHILD, name: "LernTausch – Kind" },
      { type: LEGACY, name: "LernTausch" },
      { type: PARENT, name: "LernTausch – Eltern" },
    ];
    const removed = pruneEntries(list, [CHILD, PARENT], "custom:lerntausch-");
    expect(removed).toEqual([LEGACY]);
    expect(list.map((one) => one.type)).toEqual([CHILD, PARENT]);
  });

  it("leaves the entries of the other plugins alone", () => {
    const list: Entry[] = [
      { type: "custom:mushroom-template-card", name: "Mushroom" },
      { type: LEGACY, name: "LernTausch" },
    ];
    pruneEntries(list, [CHILD, PARENT], "custom:lerntausch-");
    expect(list.map((one) => one.type)).toEqual([
      "custom:mushroom-template-card",
    ]);
  });

  it("defines an element only once", () => {
    const known = new Map<string, unknown>();
    const registry = {
      get: (name: string): unknown => known.get(name),
    };
    let defined = 0;
    expect(defineOnce(registry, "lerntausch-child-card", () => {
      defined += 1;
      known.set("lerntausch-child-card", {});
    })).toBe(true);
    expect(defineOnce(registry, "lerntausch-child-card", () => {
      defined += 1;
    })).toBe(false);
    expect(defined).toBe(1);
  });
});
