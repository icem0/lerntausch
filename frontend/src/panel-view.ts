/**
 * Markup of the LernTausch config panel (AP21, reworked in **AP80** and in
 * December 2026).
 *
 * A pure function: it receives the already-resolved document and returns the
 * shadow-root HTML. Keeping the markup here leaves the element
 * (``panel.ts``) responsible only for the lifecycle, the read of the document
 * and the page the parent is on.
 *
 * Since December 2026 the panel has **pages**: an overview with one tile per
 * area, and one page each for the children, the tasks, the rewards and the
 * parents. The rewards and ChoreOps share one page, "Belohnungen"
 * (``panel-rewards.ts``); since v0.17.0 the page "Übungen" says which tasks
 * earn a reward (``panel-exercises.ts``). The task page has its own search, filters, groups
 * and paging (``panel-tasks-view.ts``), because an entry may hold hundreds of
 * tasks for many Fächer and classes.
 *
 * The markup never writes: every button names an action, and the element and
 * its page editors do the work.
 */

import { MODULE_VERSION, escapeHtml } from "./card-model";
import { type PanelLabels } from "./panel-labels";
import { type PanelResolution } from "./panel-model";
import { renderBar } from "./panel-bar";
import { renderIssues } from "./panel-pages";
import type { PeopleState } from "./panel-people";
import { renderChildren, renderParents } from "./panel-people-view";
import type { ExerciseState } from "./panel-exercises";
import { renderExercisePage } from "./panel-exercises-view";
import type { AssignmentState } from "./panel-assignments";
import { renderAssignmentPage } from "./panel-assignments-view";
import type { RewardState } from "./panel-rewards";
import { renderRewardPage } from "./panel-rewards-view";
import type { ResetState } from "./panel-reset";
import { renderResetPage } from "./panel-reset-view";
import { type PanelStrings } from "./panel-strings";
import { PANEL_STYLE } from "./panel-style";
import { type TaskQuery } from "./panel-tasks";
import type { ExchangeState } from "./panel-exchange";
import type { TagState } from "./panel-tags";
import type { GenerateState } from "./panel-generate";
import type { ManageState } from "./panel-manage";
import { renderTaskPage } from "./panel-tasks-view";

/** The pages of the panel, in the order of the tab bar. */
export const PANEL_TABS = [
  "overview",
  "children",
  "tasks",
  "exercises",
  "assignments",
  "rewards",
  "parents",
] as const;

/** One page of the tab bar. */
export type BarTab = (typeof PANEL_TABS)[number];

/** One page of the panel: the tab bar's and the reset page, which has no tab (v0.23.0). */
export type PanelTab = BarTab | "reset";

/** Whether a value names a page of the panel. */
export function isPanelTab(value: unknown): value is PanelTab {
  return value === "reset" || (typeof value === "string" && (PANEL_TABS as readonly string[]).includes(value));
}

/** Where the configuration is changed: the integration's page in the settings. */
export const SETTINGS_PATH = "/config/integrations/integration/lerntausch";

/** Where Home Assistant manages its people and their accounts. */
export const ACCOUNTS_PATH = "/config/person";

/** Everything the panel's markup needs; resolved by the element before render. */
export interface PanelViewState {
  strings: PanelStrings;
  resolution: PanelResolution;
  loading: boolean;
  /** The configuration is read again while the page stays on screen. */
  refreshing?: boolean;
  /** The folded blocks the parent opened: they stay open when the page renders again. */
  open?: ReadonlySet<string>;
  error?: string;
  /**
   * The viewer is not a parent.
   *
   * The command that hands the document out is parent-only, so a viewer
   * without the parent's rights gets a refusal instead of a document -- and
   * the panel says that in words instead of showing an empty page.
   */
  noRights?: boolean;
  language?: string;
  /** The page shown; the overview when not given. */
  tab?: PanelTab;
  /** The search and filters of the task page. */
  taskQuery: TaskQuery;
  /** The names of Fächer and topics from Home Assistant's translations. */
  labels?: PanelLabels;
  /** The task exchange of the task page (AP81); it renders its own container. */
  exchange?: ExchangeState;
  /** The tag management of the task page; it renders its own container. */
  tags?: TagState;
  /** The task generator; it renders its own container. */
  generate?: GenerateState;
  /** The AI Task entities the generator offers. */
  aiEntities?: string[];
  /** The refusal of the last picture upload, in words. */
  imageError?: string;
  /** The task management: selection, deleting, task sets. */
  manage?: ManageState;
  /** The task whose preview (as the child card shows it) is open, if any. */
  preview?: string;
  /** The rewards page: its form, its question before deleting, its message. */
  rewards?: RewardState;
  /** The exercises page (v0.17.0): its form, its question before deleting, its message. */
  exercises?: ExerciseState;
  /** The assignments page (v0.20.0): its form, its question before deleting, its message. */
  assignments?: AssignmentState;
  /** The reset page (v0.23.0): the child, the subject, the question before a reset. */
  reset?: ResetState;
  /** The children and parents pages (v1.4.0): their form and their message. */
  childForm?: PeopleState;
  parentForm?: PeopleState;
  /** Home Assistant shows no sidebar (a phone): the panel brings its own top bar (v1.4.0). */
  bar?: boolean;
}

/** The key that decides whether the panel has to be rendered again. */
export function panelRenderKey(view: PanelViewState): string {
  return JSON.stringify({
    resolution: view.resolution,
    loading: view.loading,
    error: view.error,
    noRights: view.noRights,
    tab: view.tab,
    taskQuery: view.taskQuery,
    imageError: view.imageError,
    manage: view.manage,
    rewards: view.rewards,
    exercises: view.exercises,
    assignments: view.assignments,
    reset: view.reset,
    childForm: view.childForm,
    parentForm: view.parentForm,
    bar: view.bar,
  });
}

/** Render the whole panel for one resolved view state. */
export function renderPanel(view: PanelViewState): string {
  const { strings, resolution } = view;
  const error = view.error
    ? `<div class="error" role="alert">${escapeHtml(strings.error)}: ${escapeHtml(
        view.error === "timeout" ? strings.timeout : view.error,
      )}</div>`
    : "";
  const loading = view.loading
    ? `<div class="muted" role="status">${escapeHtml(strings.loading)}</div>`
    : "";
  // While the read is pending there is nothing to say yet; a finished read
  // either has a document or has a reason why there is none.
  const body = view.loading
    ? ""
    : view.noRights
      ? `<div class="muted">${escapeHtml(strings.noRights)}</div>`
      : view.error
        ? ""
        : renderBody(resolution, view);
  const tab = view.tab ?? "overview";
  const version = `<span class="muted small">v${escapeHtml(MODULE_VERSION)}</span>`;
  const head = view.bar
    ? renderBar(tab === "overview", tab === "overview" ? `${escapeHtml(strings.heading)} ${version}` : escapeHtml(tabLabel(tab, strings)), view)
    : `<div class="head">
        <h1>${escapeHtml(strings.heading)} ${version}</h1>
        <button data-action="reload"${view.refreshing ? " disabled" : ""}>${escapeHtml(view.refreshing ? strings.loading : strings.reload)}</button>
      </div>`;
  // With the top bar only the overview carries the hint and the links: a page
  // of a phone starts with its own content.
  const links = view.bar && tab !== "overview" ? "" : `<p class="hint">${escapeHtml(strings.hint)}</p>
      <div class="head-links">
        <a class="settings" href="${SETTINGS_PATH}" data-action="settings">${escapeHtml(strings.openSettings)}</a>
        <button class="plain small" data-action="tab" data-tab="reset">${escapeHtml(strings.resetLink)}</button></div>`;
  return `<style>${PANEL_STYLE}</style>
    <div class="panel${view.bar ? " with-bar" : ""}">
      ${head}
      ${links}
      ${error}${loading}${body}
    </div>`;
}

/** How many entries one page holds -- the number on its tab and its tile. */
function counts(resolution: PanelResolution): Record<BarTab, number> {
  return {
    overview: 0,
    children: resolution.children.length,
    tasks: resolution.tasks.length,
    exercises: resolution.exercisePage.items.length,
    assignments: resolution.assignmentPage.items.length,
    rewards: resolution.rewardPage.items.length,
    parents: resolution.parents.length,
  };
}

/** The name of a page. */
function tabLabel(tab: PanelTab, strings: PanelStrings): string {
  if (tab === "reset") return strings.resetTitle;
  if (tab === "overview") return strings.tabOverview;
  if (tab === "rewards") return strings.tabRewards;
  if (tab === "exercises") return strings.tabExercises;
  if (tab === "assignments") return strings.tabAssignments;
  return strings[tab];
}

/** The tab bar and the page the parent is on. */
function renderBody(resolution: PanelResolution, view: PanelViewState): string {
  const { strings } = view;
  if (!resolution.isParent) {
    return `<div class="muted">${escapeHtml(strings.noRights)}</div>`;
  }
  const numbers = counts(resolution);
  const active = view.tab ?? "overview";
  if (active === "reset") {
    return `<div class="tabpanel" role="tabpanel" id="panel-page">${renderResetPage(view)}</div>`;
  }
  if (view.bar && active === "overview") {
    // The tiles are the menu there: the tab bar would only say it twice.
    return `<div class="tabpanel" id="panel-page">${renderPage(active, resolution, view, numbers)}</div>`;
  }
  const tabs = PANEL_TABS.map((tab) => {
    const count = tab === "overview" ? "" : `<span class="count">${numbers[tab]}</span>`;
    const selected = tab === active;
    return `<button role="tab" data-action="tab" data-tab="${tab}" aria-selected="${
      selected ? "true" : "false"
    }" id="tab-${tab}" aria-controls="panel-page" tabindex="${selected ? "0" : "-1"}">${escapeHtml(
      tabLabel(tab, strings),
    )}${count}</button>`;
  }).join("");
  return `<nav class="tabs" role="tablist" aria-label="${escapeHtml(strings.pages)}">${tabs}</nav>
    <div class="tabpanel" role="tabpanel" id="panel-page" aria-labelledby="tab-${active}" tabindex="0">
      ${renderPage(active, resolution, view, numbers)}
    </div>`;
}

/** One page of the panel. */
function renderPage(
  tab: PanelTab,
  resolution: PanelResolution,
  view: PanelViewState,
  numbers: Record<BarTab, number>,
): string {
  switch (tab) {
    case "children":
      return renderChildren(resolution.children, view);
    case "tasks":
      return renderTaskPage(view);
    case "exercises":
      return renderExercisePage(view);
    case "assignments":
      return renderAssignmentPage(view);
    case "rewards":
      return renderRewardPage(view);
    case "parents":
      return renderParents(resolution.parents, view);
    default:
      return renderOverview(resolution, view, numbers);
  }
}

/** The overview: one tile per area and the repair notes. */
function renderOverview(
  resolution: PanelResolution,
  view: PanelViewState,
  numbers: Record<BarTab, number>,
): string {
  const { strings } = view;
  const tiles = PANEL_TABS.filter((tab) => tab !== "overview")
    .map(
      (tab) => `<button data-action="tab" data-tab="${tab}">
        <span class="number">${numbers[tab]}</span>
        <span>${escapeHtml(tabLabel(tab, strings))}</span>
      </button>`,
    )
    .join("");
  const empty = Object.values(numbers).every((count) => count === 0);
  const hint = empty ? `${strings.empty} ${strings.pplStart}` : strings.overviewHint;
  return `<p class="hint">${escapeHtml(hint)}</p>
    <div class="tiles">${tiles}</div>
    ${renderIssues(resolution.repairIssues, view)}`;
}
