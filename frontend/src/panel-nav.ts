/**
 * The small browser helpers of the config panel: the page in the URL's hash,
 * navigation inside the Home Assistant frontend and core's refusal.
 */

import { type PanelTab, isPanelTab } from "./panel-view";

/**
 * Report whether an error is core's refusal of an unauthorized caller.
 *
 * The command is parent-only, so a viewer without the parent's rights gets
 * this refusal -- and the panel says so in words instead of showing a raw
 * error message.
 */
export function isUnauthorized(error: unknown): boolean {
  if (!error || typeof error !== "object") return false;
  const record = error as { code?: unknown; message?: unknown };
  const code = typeof record.code === "string" ? record.code.toLowerCase() : "";
  if (code === "unauthorized") return true;
  const message = typeof record.message === "string" ? record.message.toLowerCase() : "";
  return message.includes("unauthorized");
}

/** The page named in the URL's hash, the overview when it names none. */
export function readTab(): PanelTab {
  const hash = typeof location === "undefined" ? "" : location.hash.replace(/^#/, "");
  // The pages of the rules and of ChoreOps became the rewards page (Dec 2026).
  if (hash === "rules" || hash === "choreops") return "rewards";
  // The reset page is reached by its link only, never by a remembered address.
  return isPanelTab(hash) && hash !== "reset" ? hash : "overview";
}

/** The mark of the history entry a page got when it was opened from the overview. */
const PAGE_MARK = "lerntauschPage";

function hasPageEntry(): boolean {
  return (history.state as Record<string, unknown> | null)?.[PAGE_MARK] === true;
}

/**
 * Remember the page in the URL's hash.
 *
 * Opening a page from the overview adds **one** history entry, so the back
 * button of the phone leads to the overview and not out of LernTausch
 * (v1.4.0). Changing from page to page adds none, and returning to the
 * overview takes the entry off again.
 */
export function writeTab(tab: PanelTab, from?: PanelTab): void {
  if (typeof history === "undefined" || typeof location === "undefined") return;
  if (tab === "overview" && hasPageEntry()) {
    history.back();
    return;
  }
  // The reset page is not remembered by its address, only by its entry.
  const url = tab === "reset" ? undefined : `${location.pathname}${location.search}#${tab}`;
  if (from === "overview" && tab !== "overview") history.pushState({ [PAGE_MARK]: true }, "", url);
  else history.replaceState(history.state, "", url);
}

/** Navigate inside the Home Assistant frontend (its own ``location-changed`` event). */
export function navigate(path: string): void {
  if (typeof history === "undefined" || typeof window === "undefined") return;
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}

/** Open the sidebar of Home Assistant: the event its own menu button sends. */
export function toggleMenu(element: HTMLElement): void {
  element.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
}
