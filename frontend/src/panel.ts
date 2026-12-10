/**
 * The LernTausch config panel (AP21).
 *
 * The panel is a **custom element**: the frontend creates it for the panel
 * core registered (``webcomponent_name``) and hands it the ``hass`` object and
 * the panel's own config. It therefore:
 *
 *  - reads the configuration of the entry **once**, through the integration's
 *    WebSocket command ``lerntausch/get_state`` -- the same rights-filtered
 *    path the cards use, never the stored state out of band;
 *  - never reads on every render: the ``hass`` object changes with every
 *    change in the home, and a read per render would be a read per heartbeat
 *    (``docs/WORKINGPLAN.md`` §5 rule 6);
 *  - shows **nothing** to a viewer without the parent's rights: a child's
 *    document carries no children, no tasks and no rules, so the panel shows
 *    the empty state.
 *
 * The panel is read-only. The config subentries of AP15/AP16 stay the way the
 * configuration is changed -- a second editor here could drift away from them.
 */

import { errorMessage } from "./card-model";
import {
  type PanelDocument,
  type PanelHass,
  type PanelInfo,
  type PanelResolution,
  PANEL_TYPE,
  panelStringsFor,
  resolvePanel,
} from "./panel-model";
import { PanelStringsLoader } from "./panel-i18n";
import { type PanelViewState, panelRenderKey, renderPanel } from "./panel-view";

export { PANEL_TYPE };

/** The command the panel reads its document with. */
const GET_STATE = "lerntausch/get_state";

/**
 * The panel element: the page under **Settings > Devices & services**.
 */
export class LernTauschPanel extends HTMLElement {
  private _hass?: PanelHass;
  private _panel?: PanelInfo;
  private _resolution: PanelResolution = resolvePanel(undefined);
  private _error?: string;
  private _loading = false;
  private _loaded = false;
  private _loadedEntryId?: string;
  private _renderKey = "";
  /**
   * The strings of Home Assistant (the same pattern the card uses).
   *
   * They arrive asynchronously: until they are there the panel shows its
   * built-in fallback.
   */
  private readonly _strings = new PanelStringsLoader();

  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.addEventListener("click", (event) => this._onClick(event));
  }

  /** Home Assistant hands the panel a fresh ``hass`` on every change. */
  set hass(hass: PanelHass) {
    this._hass = hass;
    void this._loadStrings();
    // Only the first read fetches: a new ``hass`` is not a reason to read the
    // document again.
    void this._load();
  }

  /** The panel the frontend created, with the config the backend registered. */
  set panel(panel: PanelInfo) {
    this._panel = panel;
    const entryId = this._entryId();
    if (entryId !== this._loadedEntryId) {
      // Another entry's document: read it.
      this._loaded = false;
      void this._load();
    }
  }

  /** The id of the entry the panel belongs to, if the backend named one. */
  private _entryId(): string | undefined {
    const entryId = this._panel?.config?.config_entry_id;
    return typeof entryId === "string" && entryId.trim() !== "" ? entryId.trim() : undefined;
  }

  private _language(): string {
    return this._hass?.language || "en";
  }

  /**
   * Load the strings of the panel from Home Assistant.
   *
   * The load is **asynchronous**: the panel shows its built-in fallback until
   * the translations arrive, and renders again once they are there. The load
   * itself happens once per language (the loader knows that).
   */
  private async _loadStrings(): Promise<void> {
    const hass = this._hass;
    if (!hass) return;
    if (!(await this._strings.load(hass, this._language()))) return;
    this._renderKey = "";
    this._render();
  }

  /**
   * Read the document of the entry.
   *
   * The command is the one the cards use: it answers with the rights-filtered
   * view of the viewer, so a child gets their own document and the panel shows
   * the empty state.
   */
  private async _load(force = false): Promise<void> {
    const hass = this._hass;
    if (!hass || this._loading) return;
    if (this._loaded && !force) return;
    this._loading = true;
    this._error = undefined;
    this._render();
    try {
      const message: Record<string, unknown> = { type: GET_STATE };
      const entryId = this._entryId();
      if (entryId) message.config_entry_id = entryId;
      const document = await hass.callWS<PanelDocument>(message);
      this._resolution = resolvePanel(document);
      this._loadedEntryId = entryId;
      this._loaded = true;
      this._error = undefined;
    } catch (error) {
      this._error = errorMessage(error);
    } finally {
      this._loading = false;
      this._render();
    }
  }

  /** Render the panel. */
  private _render(): void {
    const root = this.shadowRoot;
    if (!root) return;
    const view: PanelViewState = {
      strings: panelStringsFor(this._language(), this._strings.overrides),
      resolution: this._resolution,
      loading: this._loading,
      error: this._error,
      language: this._language(),
    };
    const key = panelRenderKey(view);
    if (key === this._renderKey) return;
    this._renderKey = key;
    root.innerHTML = renderPanel(view);
  }

  private _onClick(event: Event): void {
    const target = event.target as HTMLElement | null;
    if (!target) return;
    const action = target.closest<HTMLElement>("[data-action]")?.dataset.action;
    // The panel is read-only, so the only thing to do is to read it again.
    if (action === "reload") void this._load(true);
  }
}
