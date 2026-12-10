/**
 * The tests of the markup of the config panel (AP21).
 *
 * The panel is a read-only overview: it shows what is configured and points at
 * the forms that change it. What is checked here:
 *
 *  * the three sections appear with the data of the document;
 *  * a document that is not a parent's shows the empty state -- and nothing
 *    else;
 *  * the panel never offers to change anything.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import { type PanelDocument, panelStringsFor, resolvePanel } from "./panel-model";
import { type PanelViewState, renderPanel } from "./panel-view";

/** A view of a parent document with two children, one task and one rule. */
function view(overrides: Partial<PanelViewState> = {}): PanelViewState {
  const document: PanelDocument = {
    children: [
      {
        child_id: "anna",
        name: "Anna",
        grade: 5,
        birth_year: 2015,
        school_type: "gymnasium",
        ha_user_id: "u-anna",
      },
    ],
    tasks: [{ task_id: "math-7-3", kind: "math", payload: { question: "7 - 3 = ?" } }],
    rules: [
      {
        rule_id: "rule-screen",
        privilege: "screen_time",
        task_ids: ["math-7-3"],
        max_attempts: 3,
        expiry_minutes: 45,
        lockout_minutes: 20,
        require_approval: true,
      },
    ],
  };
  return {
    strings: panelStringsFor("en"),
    resolution: resolvePanel(document),
    loading: false,
    language: "en",
    ...overrides,
  };
}

describe("the markup of the panel (AP21)", () => {
  it("shows the children of the entry", () => {
    const html = renderPanel(view());
    expect(html).toContain("Children");
    expect(html).toContain("Anna");
    expect(html).toContain("u-anna");
    expect(html).toContain("Gymnasium");
  });

  it("shows the tasks of the entry", () => {
    const html = renderPanel(view());
    expect(html).toContain("Tasks");
    expect(html).toContain("7 - 3 = ?");
    expect(html).toContain("math");
  });

  it("shows the rules of the entry", () => {
    const html = renderPanel(view());
    expect(html).toContain("Rules");
    expect(html).toContain("screen_time");
    expect(html).toContain("Confirmation by a parent");
  });

  it("points at the forms that change the configuration", () => {
    const html = renderPanel(view());
    expect(html).toContain("Configure");
  });

  it("shows the empty state for a document that is not a parent's", () => {
    const html = renderPanel(
      view({ resolution: resolvePanel({ viewer: "anna" } as unknown as PanelDocument) }),
    );
    expect(html).toContain("Nothing to show");
    expect(html).not.toContain("Anna");
    expect(html).not.toContain("screen_time");
  });

  it("says that a list is empty", () => {
    const html = renderPanel(
      view({ resolution: resolvePanel({ children: [], tasks: [], rules: [] }) }),
    );
    expect(html).toContain("No children configured.");
    expect(html).toContain("No tasks configured.");
    expect(html).toContain("No rules configured.");
  });

  it("shows an error", () => {
    const html = renderPanel(view({ error: "unauthorized" }));
    expect(html).toContain("Error");
    expect(html).toContain("unauthorized");
  });

  it("offers nothing but the reload", () => {
    const html = renderPanel(view());
    const actions = html.match(/data-action="[^"]*"/g) || [];
    expect(actions).toEqual(['data-action="reload"']);
  });

  it("escapes what it shows", () => {
    const html = renderPanel(
      view({
        resolution: resolvePanel({
          children: [{ child_id: "x", name: "<script>alert(1)</script>" }],
        }),
      }),
    );
    expect(html).not.toContain("<script>");
    expect(html).toContain("&lt;script&gt;");
  });
});
