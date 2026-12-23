/**
 * The top bar of the panel where Home Assistant shows no sidebar (v1.4.0).
 *
 * On a phone Home Assistant hides its sidebar, and a custom panel gets no
 * header of its own: until v1.4.0 there was no way out of the page. The bar
 * opens Home Assistant's menu, leads back -- from a page to the overview, from
 * the overview to the start page of Home Assistant -- and names the page.
 */

import { escapeHtml } from "./card-model";
import type { PanelViewState } from "./panel-view";

/** The Material Design icons Home Assistant uses for the same buttons. */
const ICONS = {
  menu: "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z",
  back: "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z",
  home: "M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z",
  reload:
    "M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z",
};

function button(action: string, icon: keyof typeof ICONS, label: string, disabled = false): string {
  const text = escapeHtml(label);
  return `<button data-action="${action}" aria-label="${text}" title="${text}"${disabled ? " disabled" : ""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[icon]}"/></svg></button>`;
}

/** The bar; ``title`` is markup. */
export function renderBar(overview: boolean, title: string, view: PanelViewState): string {
  const { strings } = view;
  return `<header class="bar">
      ${button("menu", "menu", strings.navMenu)}
      ${overview ? button("back", "home", strings.navHome) : button("back", "back", strings.navBack)}
      <h1>${title}</h1>
      ${button("reload", "reload", strings.reload, view.refreshing)}
    </header>`;
}
