/**
 * The tests of the markup of the config panel (AP21, **AP80**).
 *
 * The panel is a read-only overview: it shows what is configured and points at
 * the forms that change it. What is checked here:
 *
 *  * the sections appear with the data of the document -- the children, the
 *    tasks, the rules, the rewards, the ChoreOps mappings, the ChoreOps
 *    rewards and the parents;
 *  * a document that is not one shows the empty state -- and nothing else;
 *  * a viewer without the parent's rights is told so in words;
 *  * the panel never offers to change anything.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import { type PanelDocument, resolvePanel } from "./panel-model";
import { type PanelViewState, renderPanel } from "./panel-view";
import { panelStringsFor } from "./panel-strings";
import { defaultTaskQuery } from "./panel-tasks";

/** A view of a configured entry with one child, one task and one rule. */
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
    tasks: [{ task_id: "math-7-3", kind: "math", question: "7 - 3 = ?" }],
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
    rewards: [
      {
        privilege: "screen_time",
        entity_id: "switch.tv",
        action: "turn_on",
        value: null,
        revert_action: "turn_off",
      },
    ],
    choreops_links: [
      {
        child_id: "anna",
        choreops_entry_id: "choreops-1",
        privilege: "screen_time",
        user_name: "Anna",
        reward_name: "Screen time",
        cost_override: 0,
        bonus_name: null,
      },
    ],
    choreops_rewards: [
      {
        privilege: "garden",
        choreops_entry_id: "choreops-1",
        reward_name: "Garden",
        cost_override: 10,
      },
    ],
    parents: [
      {
        parent_id: "u-mum",
        ha_user_id: "u-mum",
        notify_service: "notify.mobile_app_mum",
        notify_enabled: true,
        notify_active: true,
        own_view: false,
      },
    ],
  };
  return {
    strings: panelStringsFor("en"),
    resolution: resolvePanel(document),
    loading: false,
    language: "en",
    taskQuery: defaultTaskQuery(),
    ...overrides,
  };
}

describe("the markup of the panel (AP21, AP80)", () => {
  it("shows the children of the entry", () => {
    const html = renderPanel(view({ tab: "children" }));
    expect(html).toContain("Children");
    expect(html).toContain("Anna");
    expect(html).toContain("u-anna");
    expect(html).toContain("Gymnasium");
  });

  it("shows the tasks of the entry", () => {
    const html = renderPanel(view({ tab: "tasks" }));
    expect(html).toContain("Tasks");
    expect(html).toContain("7 - 3 = ?");
    expect(html).toContain("Arithmetic");
  });

  it("shows the rules of the entry", () => {
    const html = renderPanel(view({ tab: "rewards" }));
    expect(html).toContain("Rules");
    expect(html).toContain("screen_time");
    expect(html).toContain("Confirmation by a parent");
  });

  it("shows the rewards of the entry", () => {
    const html = renderPanel(view({ tab: "rewards" }));
    expect(html).toContain("Rewards");
    expect(html).toContain("switch.tv");
    expect(html).toContain("turn_on");
  });

  it("shows the ChoreOps half of the entry", () => {
    const html = renderPanel(view({ tab: "rewards" }));
    expect(html).toContain("ChoreOps mappings");
    expect(html).toContain("Screen time");
    expect(html).toContain("ChoreOps rewards");
    expect(html).toContain("Garden");
  });

  it("shows the parents of the entry", () => {
    const html = renderPanel(view({ tab: "parents" }));
    expect(html).toContain("Parents");
    expect(html).toContain("u-mum");
    expect(html).toContain("notify.mobile_app_mum");
  });

  it("points at the forms that change the configuration", () => {
    const html = renderPanel(view());
    expect(html).toContain("Edit children and parents in the settings");
  });

  it("shows the empty state for a document that is not one", () => {
    const html = renderPanel(
      view({ resolution: resolvePanel(undefined) }),
    );
    expect(html).toContain("parent");
    expect(html).not.toContain("Anna");
    expect(html).not.toContain("screen_time");
  });

  it("says that a list is empty", () => {
    const html = renderPanel(
      view({
        resolution: resolvePanel({
          children: [{ child_id: "anna", name: "Anna" }],
          tasks: [],
          rules: [],
          rewards: [],
          choreops_links: [],
          choreops_rewards: [],
          parents: [],
        }),
      }),
    );
    expect(html).toContain("Children");
    const page = (tab: "tasks" | "rewards") =>
      renderPanel(
        view({
          tab,
          resolution: resolvePanel({ children: [{ child_id: "anna", name: "Anna" }] }),
        }),
      );
    expect(page("tasks")).toContain("No tasks configured.");
    expect(page("rewards")).toContain("No rules configured.");
    expect(page("rewards")).toContain("No rewards configured.");
    expect(page("rewards")).toContain("No reward yet. Create one.");
  });

  it("says that the entry configures nothing at all", () => {
    const html = renderPanel(
      view({
        resolution: resolvePanel({
          children: [],
          tasks: [],
          rules: [],
          rewards: [],
          choreops_links: [],
          choreops_rewards: [],
          parents: [],
        }),
      }),
    );
    expect(html).toContain("This entry has not set anything up yet.");
  });

  it("shows an error", () => {
    const html = renderPanel(view({ error: "unauthorized" }));
    expect(html).toContain("Error");
    expect(html).toContain("unauthorized");
  });

  it("shows a timeout in words", () => {
    const html = renderPanel(view({ error: "timeout" }));
    expect(html).toContain("The answer took too long.");
  });

  it("tells a viewer without the parent's rights what the page is for", () => {
    const html = renderPanel(view({ noRights: true }));
    expect(html).toContain("parent account");
    expect(html).not.toContain("Anna");
  });

  it("writes only through the task tools and the rewards page (AP81, AP82, AP83, task sets, rewards)", () => {
    const reading = [
      'data-action="reload"',
      'data-action="tab"',
      'data-action="settings"',
      'data-action="page"',
      'data-action="task-preview"',
      'data-action="task-preview-close"',
      'data-action="filter-orphans"',
    ];
    const exchange = [
      'data-action="filter-child"',
      ...["m-set-new", "m-set-edit", "m-set-export", "m-set-delete", "m-delete", "m-select-matches"].map(
        (action) => `data-action="${action}"`,
      ),
      'data-action="export-tasks"',
      'data-action="import-tasks"',
      'data-action="gen-run"',
      'data-action="gen-accept"',
      'data-action="gen-discard"',
      'data-action="image-remove"',
    ];
    const rewards = ["r-new", "r-edit", "r-delete", "r-connect"].map((action) => `data-action="${action}"`);
    for (const tab of ["overview", "children", "tasks", "rewards", "parents"] as const) {
      const html = renderPanel(view({ tab }));
      const actions = new Set(html.match(/data-action="[^"]*"/g) || []);
      const allowed = tab === "tasks" ? [...reading, ...exchange] : tab === "rewards" ? [...reading, ...rewards] : reading;
      for (const action of actions) expect(allowed).toContain(action);
    }
  });

  it("leads from the children and the parents to the settings that edit them", () => {
    const button = (label: string) => `<button data-action="settings">${label}</button>`;
    expect(renderPanel(view({ tab: "children" }))).toContain(button("Edit children in the settings"));
    expect(renderPanel(view({ tab: "parents" }))).toContain(button("Edit parents in the settings"));
    expect(renderPanel(view({ tab: "rewards" }))).not.toContain("<button data-action=\"settings\"");
  });

  it("shows one page at a time, with a tab per area", () => {
    const html = renderPanel(view());
    expect(html).toContain('data-tab="children"');
    expect(html).toContain('data-tab="tasks"');
    expect(html).not.toContain("u-anna");
    expect(html).not.toContain("switch.tv");
  });

  it("marks the tab one is on, so the page has an address (AP102)", () => {
    const html = renderPanel(view({ tab: "tasks" }));
    expect(html).toContain('data-tab="tasks" aria-selected="true"');
    expect(html).not.toContain('data-tab="children" aria-selected="true"');
  });

  it("names the page each tab controls and wraps the page in a tabpanel", () => {
    const html = renderPanel(view({ tab: "tasks" }));
    expect(html).toContain('id="tab-tasks" aria-controls="panel-page" tabindex="0"');
    expect(html).toContain('role="tabpanel" id="panel-page" aria-labelledby="tab-tasks"');
    expect(html).toContain('<details class="block"');
  });

  it("gives the columns of ticks and numbers a class to keep them narrow (AP102)", () => {
    const html = renderPanel(view({ tab: "tasks" }));
    expect(html).toContain('<td class="pick">');
    expect(html).toContain('<th class="pick">');
  });

  it("never shrinks a tab, so the names do not run into each other on a phone (v1.2.0)", () => {
    expect(renderPanel(view())).toMatch(/\.tabs button \{ flex: 0 0 auto; white-space: nowrap;/);
  });

  it("keeps the page on screen while it is read again (v1.2.0)", () => {
    const html = renderPanel(view({ tab: "tasks", refreshing: true }));
    expect(html).toContain('data-action="reload" disabled');
    expect(html).toContain('class="task-results"');
  });

  it("lists every child on the children page", () => {
    const html = renderPanel(
      view({
        tab: "children",
        resolution: resolvePanel({
          children: [
            { child_id: "anna", name: "Anna" },
            { child_id: "ben", name: "Ben" },
            { child_id: "carla", name: "Carla" },
          ],
        }),
      }),
    );
    expect(html).toContain("Anna");
    expect(html).toContain("Ben");
    expect(html).toContain("Carla");
  });

  it("shortens the tasks of a rule", () => {
    const html = renderPanel(
      view({
        tab: "rewards",
        resolution: resolvePanel({
          tasks: ["a", "b", "c", "d", "e"].map((id) => ({ task_id: id, question: `Q-${id}` })),
          rules: [{ rule_id: "r", privilege: "tv", task_ids: ["a", "b", "c", "d", "e"] }],
        }),
      }),
    );
    expect(html).toContain("Q-c");
    expect(html).not.toContain("Q-d");
    expect(html).toContain("… and 2 more");
  });

  it("offers the reload while the read is pending", () => {
    // The button used to be disabled while the read was pending -- so a read
    // that was never answered could not be repeated.
    const html = renderPanel(view({ loading: true }));
    expect(html).toContain('<button data-action="reload">');
  });

  it("escapes what it shows", () => {
    const html = renderPanel(
      view({
        resolution: resolvePanel({
          children: [{ child_id: "x", name: "<script>alert(1)</script>" }],
        }),
        tab: "children",
      }),
    );
    expect(html).not.toContain("<script>");
    expect(html).toContain("&lt;script&gt;");
  });
});
