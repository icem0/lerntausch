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

/** Remember the page in the URL's hash without a new history entry. */
export function writeTab(tab: PanelTab): void {
  if (tab === "reset") return;
  if (typeof history === "undefined" || typeof location === "undefined") return;
  history.replaceState(history.state, "", `${location.pathname}${location.search}#${tab}`);
}

/** Navigate inside the Home Assistant frontend (its own ``location-changed`` event). */
export function navigate(path: string): void {
  if (typeof history === "undefined" || typeof window === "undefined") return;
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}
