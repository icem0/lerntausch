/**
 * The tests of the children and parents pages and of the top bar (v1.4.0).
 *
 * Run them with ``npm test`` (vitest).
 */

import { afterEach, describe, expect, it, vi } from "vitest";

import { LernTauschPanel, PANEL_TYPE } from "./panel";
import type { PanelDocument } from "./panel-model";
import { refusalText } from "./panel-people";
import { panelStringsFor } from "./panel-strings";

const people = {
  accounts: [
    { id: "u-mum", name: "Mum", admin: true },
    { id: "u-dad", name: "Dad", admin: true },
    { id: "u-anna", name: "Anna", admin: false },
    { id: "u-ben", name: "Ben", admin: false },
  ],
  notify_services: [{ id: "mobile_app_anna", name: "Anna's phone" }],
  child_notify: { anna: "mobile_app_anna" },
};
const configDocument: PanelDocument = {
  children: [{ child_id: "anna", name: "Anna", grade: 5, ha_user_id: "u-anna", school_type: "gymnasium" }],
  parents: [{ parent_id: "u-mum", ha_user_id: "u-mum", notify_service: null, own_view: false }],
  people,
};

if (!customElements.get(PANEL_TYPE)) customElements.define(PANEL_TYPE, LernTauschPanel);

type Call = Record<string, unknown>;

async function settle(panel: LernTauschPanel): Promise<void> {
  for (let round = 0; round < 10; round += 1) await Promise.resolve();
  await panel.updateComplete;
}

async function build(
  answer: (message: Call) => unknown = () => ({ name: "Ben" }),
  document_: PanelDocument = configDocument,
): Promise<{ panel: LernTauschPanel; root: ShadowRoot; writes: Call[] }> {
  const writes: Call[] = [];
  const panel = document.createElement(PANEL_TYPE) as LernTauschPanel;
  document.body.appendChild(panel);
  panel.narrow = true;
  panel.hass = {
    language: "en",
    callWS: async <T>(message: Call): Promise<T> => {
      if (message.type === "lerntausch/get_config") return document_ as T;
      writes.push(message);
      return answer(message) as T;
    },
  };
  await settle(panel);
  return { panel, root: panel.shadowRoot as ShadowRoot, writes };
}

async function click(panel: LernTauschPanel, selector: string): Promise<void> {
  const element = panel.shadowRoot?.querySelector<HTMLElement>(selector);
  if (!element) throw new Error(`nothing matches ${selector}`);
  element.click();
  await settle(panel);
}

async function fill(panel: LernTauschPanel, field: string, value: string): Promise<void> {
  const element = panel.shadowRoot?.querySelector<HTMLInputElement>(`.set-editor [data-person="${field}"]`);
  if (!element) throw new Error(`no field ${field}`);
  element.value = value;
  element.dispatchEvent(new Event(element.tagName === "INPUT" ? "input" : "change", { bubbles: true }));
  await settle(panel);
}

function accounts(root: ShadowRoot): string[] {
  return Array.from(root.querySelectorAll<HTMLOptionElement>('[data-person="account"] option'))
    .map((one) => one.value)
    .filter((one) => one !== "");
}

afterEach(() => {
  document.body.innerHTML = "";
  history.replaceState(null, "", "/lerntausch");
});

describe("the top bar where Home Assistant shows no sidebar", () => {
  it("opens the menu of Home Assistant", async () => {
    const { panel } = await build();
    const opened = vi.fn();
    document.body.addEventListener("hass-toggle-menu", opened, { once: true });
    await click(panel, '.bar [data-action="menu"]');
    expect(opened).toHaveBeenCalledOnce();
  });

  it("leads from a page to the overview and from there out of the panel", async () => {
    const { panel, root } = await build();
    expect(root.querySelector(".tabs")).toBeNull();
    await click(panel, '.tiles [data-tab="children"]');
    expect(root.querySelector(".bar h1")?.textContent).toBe("Children");
    expect(location.hash).toBe("#children");
    await click(panel, '.bar [data-action="back"]');
    expect(root.querySelector(".tiles")).toBeTruthy();
    const left = vi.fn();
    window.addEventListener("location-changed", left, { once: true });
    await click(panel, '.bar [data-action="back"]');
    expect(left).toHaveBeenCalledOnce();
    expect(location.pathname).toBe("/");
  });

  it("adds one history entry for a page, and follows the back button of the phone", async () => {
    const push = vi.spyOn(history, "pushState");
    const { panel, root } = await build();
    await click(panel, '.tiles [data-tab="children"]');
    await click(panel, '.tabs [data-tab="parents"]');
    expect(push).toHaveBeenCalledOnce();
    push.mockRestore();
    history.replaceState(null, "", "/lerntausch");
    window.dispatchEvent(new PopStateEvent("popstate"));
    await settle(panel);
    expect(root.querySelector(".tiles")).toBeTruthy();
  });

  it("is there when the read fails, and not beside the sidebar", async () => {
    const { panel, root } = await build();
    panel.narrow = false;
    await settle(panel);
    expect(root.querySelector(".bar")).toBeNull();
    expect(root.querySelector(".tabs")).toBeTruthy();
    const broken = document.createElement(PANEL_TYPE) as LernTauschPanel;
    document.body.appendChild(broken);
    broken.narrow = true;
    broken.hass = { callWS: () => Promise.reject(new Error("no")) };
    await settle(broken);
    expect(broken.shadowRoot?.querySelector('.bar [data-action="menu"]')).toBeTruthy();
  });
});

describe("the children page", () => {
  it("adds a child with a free account that is no parent's", async () => {
    const { panel, root, writes } = await build();
    await click(panel, '[data-tab="children"]');
    await click(panel, '[data-action="c-new"]');
    expect(accounts(root)).toEqual(["u-ben"]);
    await fill(panel, "account", "u-ben");
    await click(panel, '[data-action="c-save"]');
    expect(root.querySelector('[role="alert"]')?.textContent).toBe("Enter the class or the birth year.");
    await fill(panel, "birthYear", "2018");
    await click(panel, '[data-action="c-save"]');
    expect(writes).toEqual([
      {
        type: "lerntausch/save_child", ha_user_id: "u-ben", grade: null, birth_year: 2018,
        school_type: null, notify_service: null,
      },
    ]);
    expect(root.querySelector('[role="status"]')?.textContent).toBe("Ben saved.");
    expect(root.querySelector(".set-editor")).toBeNull();
  });

  it("changes a child with its stored values in the form", async () => {
    const { panel, writes } = await build();
    await click(panel, '[data-tab="children"]');
    await click(panel, '[data-action="c-edit"][data-person="anna"]');
    await fill(panel, "grade", "6");
    await click(panel, '[data-action="c-save"]');
    expect(writes[0]).toMatchObject({
      child_id: "anna", ha_user_id: "u-anna", grade: 6, school_type: "gymnasium",
      notify_service: "mobile_app_anna",
    });
  });

  it("says a refusal in words and keeps the form", async () => {
    const { panel, root } = await build(() => {
      throw new Error("notify_target_taken: 'x' is already used by 'anna'");
    });
    await click(panel, '[data-tab="children"]');
    await click(panel, '[data-action="c-edit"]');
    await click(panel, '[data-action="c-save"]');
    expect(root.querySelector('[role="alert"]')?.textContent).toBe("Another child already uses this notification.");
    expect(root.querySelector(".set-editor")).toBeTruthy();
    expect(refusalText("something else", panelStringsFor("en"))).toBe("something else");
  });

  it("is a list only for a parent without admin rights", async () => {
    const { panel, root } = await build(undefined, { ...configDocument, people: undefined });
    await click(panel, '[data-tab="children"]');
    expect(root.querySelector('[data-action="c-new"], [data-action="c-edit"]')).toBeNull();
  });
});

describe("the parents page", () => {
  it("names the accounts, and adds and changes a parent", async () => {
    const { panel, root, writes } = await build();
    await click(panel, '[data-tab="parents"]');
    expect(root.querySelector("tbody td")?.textContent).toBe("Mum");
    await click(panel, '[data-action="p-new"]');
    expect(accounts(root)).toEqual(["u-dad", "u-ben"]);
    await fill(panel, "account", "u-dad");
    await click(panel, '[data-action="p-save"]');
    await click(panel, '[data-action="p-edit"][data-person="u-mum"]');
    const box = root.querySelector<HTMLInputElement>('[data-person="ownView"]');
    if (!box) throw new Error("no box");
    box.checked = true;
    box.dispatchEvent(new Event("change", { bubbles: true }));
    await click(panel, '[data-action="p-save"]');
    expect(writes).toEqual([
      { type: "lerntausch/save_parent", ha_user_id: "u-dad", notify_service: null, own_view: true },
      { type: "lerntausch/save_parent", parent_id: "u-mum", ha_user_id: "u-mum", notify_service: null, own_view: true },
    ]);
  });
});

it("lets an empty entry add its first child", async () => {
  const { panel, root } = await build(undefined, { people });
  expect(root.textContent).toContain("Start with a child.");
  await click(panel, '.tiles [data-tab="children"]');
  expect(root.querySelector('[data-action="c-new"]')).toBeTruthy();
});
