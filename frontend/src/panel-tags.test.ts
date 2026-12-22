/** The tag management of the task page: counts, markup and the calls. */

import { describe, expect, it, vi } from "vitest";

import { type PanelHass, resolvePanel } from "./panel-model";
import { panelStringsFor } from "./panel-strings";
import { CMD_MANAGE_TAGS, TagManager, renderTags, tagCounts, tagMessage } from "./panel-tags";

const DE = panelStringsFor("de");

function tasks() {
  return resolvePanel({
    tasks: [
      { task_id: "a", kind: "math", question: "1?", title: "Eins", school_type: "gymnasium",
        tags: ["Bruchrechnen", "katalog"], own_tags: ["Bruchrechnen"] },
      { task_id: "b", kind: "math", question: "2?", own_tags: ["Bruchrechnen", "einheiten_umstellen"] },
      { task_id: "c", kind: "math", question: "3?", own_tags: [] },
    ],
  }).tasks;
}

function hass(callWS: PanelHass["callWS"]): PanelHass {
  return { callWS } as PanelHass;
}

describe("the tag block", () => {
  it("reads title, school type and only the own tags", () => {
    const [first] = tasks();
    expect(first.title).toBe("Eins");
    expect(first.schoolType).toBe("gymnasium");
    expect(tagCounts(tasks())).toEqual([
      { tag: "Bruchrechnen", count: 2 },
      { tag: "einheiten_umstellen", count: 1 },
    ]);
  });

  it("lists the tags with their counts and the three buttons", () => {
    const html = renderTags({ target: "", busy: false }, tasks(), DE);
    expect(html).toContain("Bruchrechnen");
    expect(html).not.toContain("katalog");
    expect(html.match(/data-action="t-open"/g)).toHaveLength(6);
  });

  it("builds the message of each action", () => {
    expect(tagMessage("e1", "rename", "a", "b")).toEqual({
      type: CMD_MANAGE_TAGS, action: "rename", tags: ["a"], target: "b", config_entry_id: "e1",
    });
    expect(tagMessage(undefined, "delete", "a", "")).toEqual({
      type: CMD_MANAGE_TAGS, action: "delete", tags: ["a"],
    });
  });
});

describe("the tag manager", () => {
  function button(dataset: Record<string, string>): HTMLElement {
    return { dataset } as unknown as HTMLElement;
  }

  it("renames after the parent typed a valid name, then reads again", async () => {
    const callWS = vi.fn().mockResolvedValue({});
    const changed = vi.fn();
    const manager = new TagManager(() => undefined, changed);
    manager.action("t-open", button({ mode: "rename", tag: "Bruch" }), hass(callWS), "e1", DE);
    manager.setTarget("Brüche");
    manager.action("t-apply", button({}), hass(callWS), "e1", DE);
    await vi.waitFor(() => expect(changed).toHaveBeenCalled());
    expect(callWS).toHaveBeenCalledWith(tagMessage("e1", "rename", "Bruch", "Brüche"));
    expect(manager.state.message).toContain("Brüche");
  });

  it("refuses a name with a space without calling the backend", () => {
    const callWS = vi.fn();
    const manager = new TagManager(() => undefined, () => undefined);
    manager.action("t-open", button({ mode: "merge", tag: "a" }), hass(callWS), undefined, DE);
    manager.setTarget("two words");
    manager.action("t-apply", button({}), hass(callWS), undefined, DE);
    expect(callWS).not.toHaveBeenCalled();
    expect(manager.state.error).toBe(DE.tagInvalid);
  });

  it("shows the refusal of the backend", async () => {
    const callWS = vi.fn().mockRejectedValue(new Error("change the exercise first"));
    const manager = new TagManager(() => undefined, () => undefined);
    manager.action("t-open", button({ mode: "delete", tag: "a" }), hass(callWS), undefined, DE);
    manager.action("t-apply", button({}), hass(callWS), undefined, DE);
    await vi.waitFor(() => expect(manager.state.error).toContain("change the exercise first"));
  });
});
