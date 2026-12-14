/**
 * The LernTausch config panel (AP21, reworked in **AP80**).
 *
 * The panel is a **custom element**: the frontend creates it for the panel
 * core registered (``webcomponent_name``) and hands it the ``hass`` object and
 * the panel's own config. It therefore:
 *
 *  - reads the configuration of the entry **once**, through the integration's
 *    WebSocket command ``lerntausch/get_config`` -- the rights-filtered path
 *    the integration uses for the frontend, never the stored state out of
 *    band;
 *  - never reads on every render: the ``hass`` object changes with every
 *    change in the home, and a read per render would be a read per heartbeat
 *    (``docs/WORKINGPLAN.md`` §5 rule 6);
 *  - shows **nothing** to a viewer without the parent's rights: the command is
 *    parent-only, so the refusal is what the panel shows -- in words, not as an
 *    empty page.
 *
 * The panel edits nothing by hand: the config subentries stay the way the
 * configuration is changed. The one write is the task exchange of the task
 * page (AP81), which goes through the same merge writer as the import action.
 *
 * **Pages** (December 2026): the panel shows one page at a time -- an overview
 * and one page per area -- and remembers the page in the URL's hash, so a
 * reload stays on it. The task page keeps its search, filters and page as
 * element state; typing re-renders only the results, so the field keeps focus.
 * The document is read again whenever the panel is attached again, so a child
 * added under "Configure" shows up when the parent comes back.
 *
 * **The read must not get stuck** (**AP80**). A read that starts before the
 * frontend's websocket connection is up is never answered -- core's frontend
 * drops the message instead of answering it -- so the panel waits for the
 * connection, gives every read a deadline and lets a new read supersede a
 * pending one. Before **AP80** a single such read left the page on "Lade …"
 * for ever: the button that would have read it again was disabled while the
 * read was pending.
 */

import { errorMessage } from "./card-model";
import {
  type PanelDocument,
  type PanelHass,
  type PanelInfo,
  type PanelResolution,
  PANEL_TYPE,
  resolvePanel,
} from "./panel-model";
import { PanelStringsLoader } from "./panel-i18n";
import {
  type PanelTab,
  type PanelViewState,
  SETTINGS_PATH,
  isPanelTab,
  panelRenderKey,
  renderPanel,
} from "./panel-view";
import { panelStringsFor } from "./panel-strings";
import { type TaskGrouping, type TaskQuery, defaultTaskQuery } from "./panel-tasks";
import { renderTaskResults } from "./panel-tasks-view";
import { type ExchangeFormat, TaskExchange, renderExchange } from "./panel-exchange";
import { TaskGenerator, aiTaskEntities, renderGenerate } from "./panel-generate";
import { setTaskImage } from "./panel-images";

export { PANEL_TYPE };

/** The command the panel reads the configuration with. */
const GET_CONFIG = "lerntausch/get_config";

/**
 * The deadline of one read, in milliseconds.
 *
 * A read that is not answered within this time is given up on: the panel
 * shows the reason and offers the read again, instead of waiting for an
 * answer that never comes.
 */
const READ_TIMEOUT_MS = 10000;

/**
 * Report whether an error is core's refusal of an unauthorized caller.
 *
 * The command is parent-only, so a viewer without the parent's rights gets
 * this refusal -- and the panel says so in words instead of showing a raw
 * error message.
 */
function isUnauthorized(error: unknown): boolean {
  if (!error || typeof error !== "object") return false;
  const record = error as { code?: unknown; message?: unknown };
  const code = typeof record.code === "string" ? record.code.toLowerCase() : "";
  if (code === "unauthorized") return true;
  const message = typeof record.message === "string" ? record.message.toLowerCase() : "";
  return message.includes("unauthorized");
}

/**
 * The panel element: the page under **Settings > Devices & services**.
 */
export class LernTauschPanel extends HTMLElement {
  private _hass?: PanelHass;
  private _panel?: PanelInfo;
  private _resolution: PanelResolution = resolvePanel(undefined);
  private _error?: string;
  /** The viewer is not a parent: the command refused them. */
  private _noRights = false;
  /** A read is in flight. */
  private _pending = false;
  /** The frontend is not connected yet: the read waits for the connection. */
  private _waiting = false;
  /** The last read did not answer: it is not repeated on every change. */
  private _failed = false;
  private _loaded = false;
  private _loadedEntryId?: string;
  private _renderKey = "";
  /**
   * The number of the read that is running.
   *
   * Every read gets a number of its own: a read that answers after a newer
   * read started is dropped -- its document belongs to an older state of the
   * entry.
   */
  private _readId = 0;
  /**
   * The strings of Home Assistant (the same pattern the card uses).
   *
   * They arrive asynchronously: until they are there the panel shows its
   * built-in fallback.
   */
  private readonly _strings = new PanelStringsLoader();
  /** The page the parent is on. */
  private _tab: PanelTab = readTab();
  /** The search and filters of the task page. */
  private _taskQuery: TaskQuery = defaultTaskQuery();
  /** The task exchange (AP81): an import that wrote reads the configuration again. */
  private readonly _exchange = new TaskExchange(
    () => this._renderExchange(),
    () => void this._load(true),
  );
  /** The task generator: accepted tasks are imported, then the page reads again. */
  private readonly _generator = new TaskGenerator(
    () => this._renderBlock(".task-generate", () => {
      const view = this._view();
      return renderGenerate(this._generator.state, view.strings, view.aiEntities ?? [], view.language, view.labels);
    }),
    () => void this._load(true),
  );
  /** The refusal of the last picture upload. */
  private _imageError?: string;

  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("input", (event) => this._onInput(event));
    root.addEventListener("change", (event) => this._onInput(event));
  }

  /**
   * The panel was attached (again).
   *
   * The frontend keeps the element while the parent is on another page -- for
   * example adding a child under "Configure". Coming back reads the document
   * again, so the new child is there without pressing "Reload".
   */
  connectedCallback(): void {
    if (this._loaded) void this._load(true);
  }

  /** Home Assistant hands the panel a fresh ``hass`` on every change. */
  set hass(hass: PanelHass) {
    const wasConnected = this._hass?.connected !== false;
    this._hass = hass;
    void this._loadStrings();
    // Only the first read fetches: a new ``hass`` is not a reason to read the
    // document again.
    if (wasConnected !== (hass.connected !== false)) {
      // The connection came up (or went down): a read that waited for it is
      // worth another try, and the page leaves its "waiting" state.
      this._failed = false;
      this._waiting = false;
    }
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
   * Read the configuration of the entry.
   *
   * The command is the one the panel owns: it answers with the configuration
   * of the entry -- the children, the tasks, the rules, the rewards, the
   * ChoreOps mappings and the parents -- and it is parent-only, so a viewer
   * without the parent's rights is refused instead of served.
   *
   * The read is **bounded**: it has a deadline, and a new read supersedes a
   * pending one. Both matter, because a read that is never answered would
   * leave the page on "Lade …" for ever.
   */
  private async _load(force = false): Promise<void> {
    const hass = this._hass;
    if (!hass) return;
    if (!force && (this._pending || this._loaded || this._failed)) return;
    if (hass.connected === false) {
      // The frontend is not connected: a read now would never be answered.
      // The panel waits for the connection -- the frontend hands out a new
      // ``hass`` when the connection changes, and that one reads the document.
      this._waiting = true;
      this._render();
      return;
    }
    this._waiting = false;
    this._pending = true;
    this._failed = false;
    this._error = undefined;
    this._noRights = false;
    const id = ++this._readId;
    this._render();
    try {
      const message: Record<string, unknown> = { type: GET_CONFIG };
      const entryId = this._entryId();
      if (entryId) message.config_entry_id = entryId;
      const document = await this._read(hass, message);
      if (id !== this._readId) return; // A newer read answers now.
      this._resolution = resolvePanel(document);
      this._loadedEntryId = entryId;
      this._loaded = true;
      this._error = undefined;
      this._noRights = false;
    } catch (error) {
      if (id !== this._readId) return; // A newer read answers now.
      // The read did not answer: it is **not** repeated on every change in the
      // home (the frontend hands out a new ``hass`` with every one), but the
      // reload button reads it again.
      this._failed = true;
      if (isUnauthorized(error)) {
        this._noRights = true;
        this._error = undefined;
      } else {
        this._error = errorMessage(error);
        this._noRights = false;
      }
    } finally {
      if (id === this._readId) {
        this._pending = false;
        this._render();
      }
    }
  }

  /**
   * One read, with a deadline.
   *
   * The read is abandoned when it is not answered within
   * {@link READ_TIMEOUT_MS}: the caller reports the timeout as an error, so
   * the page says what happened and offers the read again.
   */
  private async _read(
    hass: PanelHass,
    message: Record<string, unknown>,
  ): Promise<PanelDocument> {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const deadline = new Promise<never>((_resolve, reject) => {
      timer = setTimeout(() => {
        reject(new Error("timeout"));
      }, READ_TIMEOUT_MS);
    });
    try {
      return await Promise.race([hass.callWS<PanelDocument>(message), deadline]);
    } finally {
      if (timer !== undefined) clearTimeout(timer);
    }
  }

  private _view(): PanelViewState {
    return {
      strings: panelStringsFor(this._language(), this._strings.overrides),
      resolution: this._resolution,
      loading: this._pending || this._waiting,
      error: this._error,
      noRights: this._noRights,
      language: this._language(),
      tab: this._tab,
      taskQuery: this._taskQuery,
      labels: this._strings.labels,
      exchange: this._exchange.state,
      generate: this._generator.state,
      aiEntities: aiTaskEntities(this._hass),
      imageError: this._imageError,
    };
  }

  /** Render the panel. */
  private _render(): void {
    const root = this.shadowRoot;
    if (!root) return;
    const view = this._view();
    const key = panelRenderKey(view);
    if (key === this._renderKey) return;
    this._renderKey = key;
    root.innerHTML = renderPanel(view);
  }

  /**
   * Render the results of the task page only.
   *
   * The toolbar stays as it is, so the search field keeps its focus and caret
   * while the parent types. Without the container the whole panel renders.
   */
  private _renderResults(): void {
    const container = this.shadowRoot?.querySelector<HTMLElement>(".task-results");
    if (!container) {
      this._render();
      return;
    }
    const view = this._view();
    this._renderKey = panelRenderKey(view);
    container.innerHTML = renderTaskResults(view);
  }

  /** Render the exchange block only, so the pasted text keeps its caret. */
  private _renderExchange(): void {
    this._renderBlock(".task-exchange", () => renderExchange(this._exchange.state, this._view().strings));
  }

  /** Render one block of the task page only; the whole panel when it is not there. */
  private _renderBlock(selector: string, markup: () => string): void {
    const container = this.shadowRoot?.querySelector<HTMLElement>(selector);
    if (container) {
      container.innerHTML = markup();
      return;
    }
    this._renderKey = "";
    this._render();
  }

  /** Store (a picked file) or remove (``null``) the picture of a task, then read again. */
  private async _setImage(taskId: string, file: File | null): Promise<void> {
    const hass = this._hass;
    if (!hass || !taskId) return;
    this._imageError = await setTaskImage(hass, this._entryId(), taskId, file, this._view().strings);
    if (this._imageError) this._renderResults();
    else void this._load(true);
  }

  /** Export or import tasks (AP81). */
  private _onExchange(action: string, element: HTMLElement): void {
    const hass = this._hass;
    if (!hass) return;
    const strings = this._view().strings;
    if (action === "export-tasks") {
      const format: ExchangeFormat = element.dataset.format === "csv" ? "csv" : "json";
      void this._exchange.exportTasks(hass, this._entryId(), format, strings);
    } else {
      void this._exchange.importTasks(hass, this._entryId(), element.dataset.dryRun !== "false", strings);
    }
  }

  private _onClick(event: Event): void {
    const target = event.target as HTMLElement | null;
    if (!target) return;
    const element = target.closest<HTMLElement>("[data-action]");
    const action = element?.dataset.action;
    // It reads again, switches pages, pages tasks and exchanges tasks.
    if (action === "reload") void this._load(true);
    else if ((action === "export-tasks" || action === "import-tasks") && element) {
      this._onExchange(action, element);
    }
    else if (action === "gen-run" && this._hass) void this._generator.generate(this._hass, this._entryId());
    else if (action === "gen-accept" && this._hass) {
      void this._generator.accept(this._hass, this._entryId(), this._view().strings);
    } else if (action === "gen-discard") this._generator.discard();
    else if (action === "image-remove") void this._setImage(element?.dataset.task ?? "", null);
    else if (action === "tab" && isPanelTab(element?.dataset.tab)) this._showTab(element.dataset.tab);
    else if (action === "page") {
      this._taskQuery = { ...this._taskQuery, page: Number(element?.dataset.page) || 1 };
      this._renderResults();
    } else if (action === "reset-filters") {
      this._taskQuery = { ...defaultTaskQuery(), group: this._taskQuery.group, pageSize: this._taskQuery.pageSize };
      this._renderKey = "";
      this._render();
    } else if (action === "settings") {
      event.preventDefault();
      navigate(SETTINGS_PATH);
    }
  }

  /** Show one page and remember it in the URL's hash. */
  private _showTab(tab: PanelTab): void {
    this._tab = tab;
    writeTab(tab);
    this._render();
  }

  /** A filter of the task page changed. */
  private _onInput(event: Event): void {
    const target = event.target as (HTMLInputElement | HTMLSelectElement) | null;
    const exchange = (target as HTMLElement | null)?.dataset?.exchange;
    if (target && exchange) {
      this._onExchangeInput(exchange, target as HTMLInputElement, event.type);
      return;
    }
    const gen = (target as HTMLElement | null)?.dataset?.gen;
    if (target && gen) {
      this._generator.set(gen, target);
      return;
    }
    const image = (target as HTMLElement | null)?.dataset?.image;
    if (target && image) {
      const file = (target as HTMLInputElement).files?.[0];
      if (event.type === "change" && file) void this._setImage(image, file);
      return;
    }
    const filter = target?.dataset?.filter;
    if (!target || !filter) return;
    const value = String(target.value ?? "");
    const query: TaskQuery = { ...this._taskQuery, page: 1 };
    if (filter === "search") {
      // Typing: only the results change, the field keeps its focus.
      if (event.type !== "input" || value === query.search) return;
      this._taskQuery = { ...query, search: value };
      this._renderResults();
      return;
    }
    if (filter === "group") query.group = value as TaskGrouping;
    else if (filter === "pageSize") query.pageSize = Number(value) || query.pageSize;
    else if (["subject", "grade", "kind", "topic", "lang"].includes(filter)) {
      query[filter as "subject" | "grade" | "kind" | "topic" | "lang"] = value;
    } else return;
    this._taskQuery = query;
    this._renderResults();
  }

  /** The pasted text or a picked file of the exchange block. */
  private _onExchangeInput(field: string, target: HTMLInputElement, type: string): void {
    if (field === "text" && type === "input") {
      this._exchange.setText(String(target.value ?? ""));
    } else if (field === "file" && type === "change") {
      const file = target.files?.[0];
      if (file) void file.text().then((text) => this._exchange.setText(text, true));
    }
  }
}

/** The page named in the URL's hash, the overview when it names none. */
function readTab(): PanelTab {
  const hash = typeof location === "undefined" ? "" : location.hash.replace(/^#/, "");
  return isPanelTab(hash) ? hash : "overview";
}

/** Remember the page in the URL's hash without a new history entry. */
function writeTab(tab: PanelTab): void {
  if (typeof history === "undefined" || typeof location === "undefined") return;
  history.replaceState(history.state, "", `${location.pathname}${location.search}#${tab}`);
}

/** Navigate inside the Home Assistant frontend (its own ``location-changed`` event). */
function navigate(path: string): void {
  if (typeof history === "undefined" || typeof window === "undefined") return;
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}
