/**
 * The tests of the readable repair notes (v0.18.6).
 */

import { describe, expect, it } from "vitest";

import { noteHtml } from "./panel-pages";
import { panelStringsFor } from "./panel-strings";
import { NOTES_DE, NOTES_EN, noteField, parseNote } from "./panel-strings-notes";

const DE = panelStringsFor("de");
const EN = panelStringsFor("en");
const NAMES = new Map([["ada", "Ada"]]);

describe("the repair notes", () => {
  it("split a note into its key and its detail", () => {
    expect(parseNote("choreops_reward_privilege_unknown: Bildschirmzeit +30min")).toEqual({
      key: "choreops_reward_privilege_unknown",
      detail: "Bildschirmzeit +30min",
    });
    expect(parseNote("choreops_link_unreadable: 2 subentries").detail).toBe("2");
    expect(parseNote("state_tasks_without_subentry: ['t1', 't2']").detail).toBe("t1, t2");
    expect(parseNote("Something else").key).toBe("");
  });

  it("know a text for every key in both languages", () => {
    expect(Object.keys(NOTES_DE).sort()).toEqual(Object.keys(NOTES_EN).sort());
    expect(noteField("kidschores_detected")).toBe("noteKidschoresDetected");
    expect(noteField("technical")).toBeUndefined();
    expect(noteField("no_such_note")).toBeUndefined();
  });

  it("read in German and English, with the technical text below", () => {
    const kids =
      "kidschores_detected: a config entry of the legacy domain 'kidschores' is set up (KidsChores); LernTausch does not connect";
    const de = noteHtml(kids, DE, NAMES);
    expect(de).toContain("Die alte Integration KidsChores ist noch eingerichtet.");
    expect(de).toContain("Technisch: kidschores_detected");
    expect(noteHtml(kids, EN, NAMES)).toContain("The old KidsChores integration is still set up.");
    expect(noteHtml("choreops_reward_privilege_unknown: Bildschirmzeit +30min", DE, NAMES)).toContain(
      "Die ChoreOps-Buchung „Bildschirmzeit +30min“ gehört zu keiner Belohnung mehr.",
    );
  });

  it("name the child instead of its id and keep unknown notes as they came", () => {
    expect(noteHtml("choreops_reward_no_link: ada (Tablet)", DE, NAMES)).toContain("Für Ada (Tablet) wurde nichts");
    expect(noteHtml("brand_new_note: x", DE, NAMES)).toBe("brand_new_note: x");
  });
});
