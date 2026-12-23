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
 * The pages write through their own editors (``panel-manage.ts``,
 * ``panel-people.ts`` and so on); removing a child or a parent and the options
 * stay in the integration's settings.
 *
 * **Pages**: one page at a time, remembered in the URL's hash; typing on the task
 * page re-renders only the results. Attaching the panel again reads again.
 *
 * **The read must not get stuck** (**AP80**): the panel waits for the connection,
 * gives every read a deadline and lets a new read supersede a pending one.
 */

import { LitElement, html, type TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";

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
  ACCOUNTS_PATH,
  SETTINGS_PATH,
  isPanelTab,
  renderPanel,
} from "./panel-view";
import { panelStringsFor } from "./panel-strings";
import { type TaskGrouping, type TaskQuery, NONE, defaultTaskQuery } from "./panel-tasks";
import { renderTaskResults } from "./panel-tasks-view";
import {
  type ExchangeFormat,
  TaskExchange,
  readExchangeFile,
  renderExchange,
} from "./panel-exchange";
import { labelCells, revealTab } from "./panel-dom";
import { TaskGenerator, aiTaskEntities, renderGenerate } from "./panel-generate";
import { setTaskImage } from "./panel-images";
import { TagManager, renderTags } from "./panel-tags";
import { type ManageContext, TaskManager, manageContext } from "./panel-manage";
import { isUnauthorized, navigate, readTab, toggleMenu, writeTab } from "./panel-nav";
import { PeopleEditor } from "./panel-people";
import { renderSetsBlock } from "./panel-sets";
import { type RewardContext, RewardEditor } from "./panel-rewards";
import { type AssignmentContext } from "./panel-assignments";
import { type ExerciseForm, ExerciseEditor, type PickRender, formOfSet, formOfTasks } from "./panel-exercises";
import { renderPickHead, renderPickList, renderPickSummary } from "./panel-exercise-pick";
import { ResetEditor } from "./panel-reset";
import { AssignmentEditor } from "./panel-assignments";

export { PANEL_TYPE };

/** The command the panel reads the configuration with. */
const GET_CONFIG = "lerntausch/get_config";

/** The deadline of one read (ms): an unanswered read is given up and offered again. */
const READ_TIMEOUT_MS = 10000;

/**
 * The panel element: the page under **Settings > Devices & services**.
 *
 * Since **AP93b** it is a **Lit element**: the render is reactive, and the
 * markup is the one the page renderers build (they are pure functions and
 * they stay). The two things the port buys:
 *
 * - the panel needs no **render key** any more -- Lit decides when a render
 *   is needed, and the panel only says "the state changed";
 * - the **caret** of the search field stays: the partial renders (the
 *   results of the task page) write into the DOM **after** the render of
 *   Lit, so the toolbar is never rebuilt while the parent types.
 */
export class LernTauschPanel extends LitElement {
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
  /** Home Assistant is in its narrow (phone) layout and hides its sidebar. */
  private _narrow = false;
  /** The address of the panel while it is attached. */
  private _path = "";
  /** The search and filters of the task page. */
  private _taskQuery: TaskQuery = defaultTaskQuery();
  /** The task whose preview is open in the task table (not saved anywhere). */
  private _previewTask?: string;
  /** The folded blocks (``data-fold``) the parent opened. */
  private readonly _open = new Set<string>();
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
  /** The tag management: rename, merge, delete; a write reads again. */
  private readonly _tags = new TagManager(
    () => this._renderBlock(".task-tags", () => renderTags(this._tags.state, this._resolution.tasks, this._view().strings)),
    () => void this._load(true),
  );
  /** The refusal of the last picture upload. */
  private _imageError?: string;
  /** The task management: selection, deleting, task sets; a write reads again. */
  private readonly _manager = new TaskManager(
    (part) =>
      part === "sets"
        ? this._renderBlock(".task-sets", () => renderSetsBlock(this._view()))
        : this._renderResults(),
    () => void this._load(true),
    (setId) => {
      if (this._hass) void this._exchange.exportTasks(this._hass, this._entryId(), "json", this._view().strings, setId);
    },
  );

  /** The rewards, exercises and assignments pages: a write reads again. */
  private readonly _rewards = new RewardEditor(() => this._rerender(), () => void this._load(true));
  private readonly _exercises = new ExerciseEditor(
    () => this._rerender(),
    () => void this._load(true),
    (part) => this._renderPick(part),
    (exerciseId) => {
      this._assignments.start(exerciseId);
      this._showForm("assignments");
    },
  );
  private readonly _reset = new ResetEditor(() => this._rerender(), () => void this._load(true));
  private readonly _assignments = new AssignmentEditor(
    () => this._rerender(),
    () => void this._load(true),
  );

  /** The children and parents pages (v1.4.0): a write reads again. */
  private readonly _children = new PeopleEditor("child", () => this._rerender(), () => void this._load(true));
  private readonly _parents = new PeopleEditor("parent", () => this._rerender(), () => void this._load(true));

  /** The back button of the browser or the phone: show the page of the address. */
  private readonly _onPopState = (): void => {
    if (location.pathname !== this._path) return; // Home Assistant left the panel.
    const tab = readTab();
    if (tab === this._tab) return;
    this._reset.leave();
    this._tab = tab;
    this._render();
  };

  /**
   * The events of the panel come from the shadow root: the page renders its
   * buttons and fields with \`data-action\`, \`data-filter\` and friends.
   *
   * The shadow root is created by **Lit** -- with the first update, not in the
   * constructor -- so the listeners go there afterwards. A second
   * \`attachShadow\` would be an error.
   */
  protected override firstUpdated(): void {
    const root = this.renderRoot as ShadowRoot;
    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("input", (event) => this._onInput(event));
    root.addEventListener("change", (event) => this._onInput(event));
    root.addEventListener("keydown", (event) => this._onKeyDown(event));
    // ``toggle`` does not bubble: the capture phase sees it.
    root.addEventListener("toggle", (event) => {
      const fold = event.target as HTMLDetailsElement;
      const name = fold.dataset?.fold;
      if (!name) return;
      if (fold.open) this._open.add(name);
      else this._open.delete(name);
    }, true);
  }

  /** The names of the columns and the tab in view: both need the finished DOM. */
  protected override updated(): void {
    labelCells(this.renderRoot);
    revealTab(this.renderRoot);
  }

  /**
   * The panel was attached (again).
   *
   * The frontend keeps the element while the parent is on another page -- for
   * example adding a child under "Configure". Coming back reads the document
   * again, so the new child is there without pressing "Reload".
   */
  override connectedCallback(): void {
    super.connectedCallback();
    this._path = location.pathname;
    window.addEventListener("popstate", this._onPopState);
    if (this._loaded) void this._load(true);
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener("popstate", this._onPopState);
  }

  /** Home Assistant says whether it is in its narrow layout (a phone). */
  set narrow(narrow: boolean) {
    if (this._narrow === narrow) return;
    this._narrow = narrow;
    this._render();
  }

  /** Home Assistant hands the panel a fresh ``hass`` on every change. */
  set hass(hass: PanelHass) {
    const wasConnected = this._hass?.connected !== false;
    if (this._hass?.dockedSidebar !== hass.dockedSidebar) this._render();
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
      this._manager.prune(this._resolution);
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
      // A page that is on screen stays there while it is read again.
      loading: (this._pending || this._waiting) && !this._loaded,
      refreshing: this._pending && this._loaded,
      open: this._open,
      error: this._error,
      noRights: this._noRights,
      language: this._language(),
      tab: this._tab,
      taskQuery: this._taskQuery,
      labels: this._strings.labels,
      exchange: this._exchange.state,
      tags: this._tags.state,
      generate: this._generator.state,
      aiEntities: aiTaskEntities(this._hass),
      imageError: this._imageError,
      manage: this._manager.state,
      preview: this._previewTask,
      rewards: this._rewards.state,
      exercises: this._exercises.state,
      assignments: this._assignments.state,
      reset: this._reset.state,
      childForm: this._children.state,
      parentForm: this._parents.state,
      bar: this._narrow || this._hass?.dockedSidebar === "always_hidden",
    };
  }

  /** What the task management needs for an action: the call and the shown tasks. */
  private _manageContext(): ManageContext {
    return manageContext(this._view(), this._hass, this._entryId());
  }

  /** What the rewards page needs for an action. */
  private _rewardContext(): RewardContext {
    return { hass: this._hass, entryId: this._entryId(), strings: this._view().strings, resolution: this._resolution };
  }

  /** What the assignments page needs for an action. */
  private _assignmentContext(): AssignmentContext {
    return {
      hass: this._hass,
      entryId: this._entryId(),
      strings: this._view().strings,
      resolution: this._resolution,
    };
  }

  /** Render the whole panel again, whatever the key says. */
  private _rerender(): void {
    this._render();
  }

  /**
   * Render the panel.
   *
   * Lit decides whether a render is needed -- the panel only says that the
   * state changed. The markup comes from the page renderers (they are pure
   * functions and their tests stay).
   */
  protected override render(): TemplateResult {
    return html`${unsafeHTML(renderPanel(this._view()))}`;
  }

  /** Say that the state changed: Lit renders again. */
  private _render(): void {
    this.requestUpdate();
  }

  /**
   * Render the results of the task page only.
   *
   * The toolbar stays as it is, so the search field keeps its focus and caret
   * while the parent types. Without the container the whole panel renders.
   */
  private _renderResults(): void {
    // **Nach** dem Render von Lit: sonst schreibt der Teil-Render in einen
    // DOM, den Lit im selben Moment ersetzt -- und der Cursor des
    // Suchfeldes waere weg.
    void this.updateComplete.then(() => {
      const container = this.shadowRoot?.querySelector<HTMLElement>(".task-results");
      if (!container) {
        this._render();
        return;
      }
      container.innerHTML = renderTaskResults(this._view());
      labelCells(container);
    });
  }

  /** Open or close the preview of a task; the focus stays on the button of its row. */
  private _showPreview(taskId: string | undefined, focus: string | undefined): void {
    this._previewTask = taskId;
    this._renderResults();
    void this.updateComplete.then(() => {
      const buttons = this.renderRoot.querySelectorAll<HTMLElement>('[data-action="task-preview"]');
      Array.from(buttons).find((one) => one.dataset.task === focus)?.focus({ preventScroll: true });
    });
  }

  /** Render the exchange block only, so the pasted text keeps its caret. */
  private _renderExchange(): void {
    this._renderBlock(".task-exchange", () => renderExchange(this._exchange.state, this._view().strings));
  }

  /** Render one block of the task page only; the whole panel when it is not there. */
  private _renderBlock(selector: string, markup: () => string): void {
    void this.updateComplete.then(() => {
      const container = this.shadowRoot?.querySelector<HTMLElement>(selector);
      if (container) {
        container.innerHTML = markup();
        labelCells(container);
        return;
      }
      this._render();
    });
  }

  /** Render the head and the summary of the task picker, and its list when the tasks change. */
  private _renderPick(part: PickRender): void {
    const form = this._exercises.state.form;
    if (!form) return;
    const focus = (this.shadowRoot?.activeElement as HTMLElement | null)?.dataset.exercise;
    this._renderBlock(".pick-head", () => renderPickHead(form, this._view()));
    if (part === "all") this._renderBlock(".pick-list", () => renderPickList(form, this._view()));
    this._renderBlock(".pick-sum", () => renderPickSummary(form, this._view()));
    if (focus !== "all" && focus !== "onlyChosen") return;
    // The tick that was pressed is a new element now: the keyboard stays on it.
    void this.updateComplete.then(() =>
      this.renderRoot.querySelector<HTMLElement>(`[data-exercise="${focus}"]`)?.focus({ preventScroll: true }),
    );
  }

  /** Open the exercise form with tasks chosen on the task page. */
  private _startExercise(patch: Partial<ExerciseForm>): void {
    this._exercises.start(patch);
    this._showForm("exercises");
  }

  /** Show a page with its form in view: the form stands below the list. */
  private _showForm(tab: PanelTab): void {
    this._showTab(tab);
    void this.updateComplete.then(() =>
      this.renderRoot.querySelector<HTMLElement>(".set-editor")?.scrollIntoView?.({ block: "start" }),
    );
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
      const dryRun = element.dataset.dryRun !== "false";
      void this._exchange.importTasks(hass, this._entryId(), dryRun, strings, this._manager.target(this._resolution));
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
      const target = this._manager.target(this._resolution);
      void this._generator.accept(this._hass, this._entryId(), this._view().strings, target);
    } else if (action === "gen-discard") this._generator.discard();
    else if (action?.startsWith("t-") && element) {
      this._tags.action(action, element, this._hass, this._entryId(), this._view().strings);
    } else if (action === "m-exercise") this._startExercise(formOfTasks(this._manager.state.selected, this._resolution));
    else if (action === "m-set-exercise") this._startExercise(formOfSet(element?.dataset.set ?? "", this._resolution));
    else if (action?.startsWith("m-") && element) this._manager.action(action, element, this._manageContext());
    else if (action?.startsWith("r-") && element) this._rewards.action(action, element, this._rewardContext());
    else if (action?.startsWith("x-") && element) this._exercises.action(action, element, this._rewardContext());
    else if (action?.startsWith("v-")) this._reset.action(action, { ...this._rewardContext(), language: this._language() });
    else if (action?.startsWith("z-") && element) this._assignments.action(action, element, this._assignmentContext());
    else if ((action?.startsWith("c-") || action?.startsWith("p-")) && element) {
      const editor = action.startsWith("c-") ? this._children : this._parents;
      editor.action(action.slice(2), element, this._rewardContext());
      if (editor.state.form && /-(new|edit)$/.test(action)) this._showForm(this._tab);
    } else if (action === "menu") toggleMenu(this);
    else if (action === "back") {
      if (this._tab === "overview") navigate("/");
      else this._showTab("overview");
    } else if (action === "accounts") navigate(ACCOUNTS_PATH);
    else if (action === "filter-child") {
      this._taskQuery = { ...this._taskQuery, child: element?.dataset.child ?? "", page: 1 };
      this._render();
    } else if (action === "task-preview") {
      // The same button opens and closes the preview below its row.
      const id = element?.dataset.task;
      this._showPreview(id && id !== this._previewTask ? id : undefined, id);
    } else if (action === "task-preview-close") {
      this._showPreview(undefined, this._previewTask);
    } else if (action === "filter-orphans") {
      this._taskQuery = { ...defaultTaskQuery(), group: this._taskQuery.group, set: NONE };
      this._render();
    } else if (action === "image-remove") void this._setImage(element?.dataset.task ?? "", null);
    else if (action === "tab" && isPanelTab(element?.dataset.tab)) this._showTab(element.dataset.tab);
    else if (action === "page") {
      this._taskQuery = { ...this._taskQuery, page: Number(element?.dataset.page) || 1 };
      this._renderResults();
    } else if (action === "reset-filters") {
      this._taskQuery = { ...defaultTaskQuery(), group: this._taskQuery.group, pageSize: this._taskQuery.pageSize };
      this._render();
    } else if (action === "settings") {
      event.preventDefault();
      navigate(SETTINGS_PATH);
    }
  }

  /** The arrow keys walk the tab bar, as a tab list is expected to. */
  private _onKeyDown(event: Event): void {
    const key = (event as KeyboardEvent).key;
    if (key !== "ArrowLeft" && key !== "ArrowRight" && key !== "Home" && key !== "End") return;
    const target = event.target as HTMLElement | null;
    const tab = target?.closest<HTMLElement>('[role="tab"]');
    if (!tab) return;
    const tabs = Array.from(this.renderRoot.querySelectorAll<HTMLElement>('[role="tab"]'));
    const index = tabs.indexOf(tab);
    if (index < 0) return;
    event.preventDefault();
    let next = index;
    if (key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
    else if (key === "ArrowRight") next = (index + 1) % tabs.length;
    else if (key === "Home") next = 0;
    else next = tabs.length - 1;
    const name = tabs[next].dataset.tab;
    if (!isPanelTab(name) || name === "reset") return;
    this._showTab(name);
    void this.updateComplete.then(() => {
      this.renderRoot.querySelector<HTMLElement>(`[role="tab"][data-tab="${name}"]`)?.focus();
    });
  }

  /** Show one page and remember it in the URL's hash. */
  private _showTab(tab: PanelTab): void {
    if (tab !== "reset") this._reset.leave();
    const from = this._tab;
    this._tab = tab;
    if (tab !== from) writeTab(tab, from);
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
    if (target && (target as HTMLElement).dataset?.tags === "target") {
      if (event.type === "input") this._tags.setTarget(String(target.value ?? ""));
      return;
    }
    const gen = (target as HTMLElement | null)?.dataset?.gen;
    if (target && gen) {
      this._generator.set(gen, target);
      return;
    }
    const manage = (target as HTMLElement | null)?.dataset?.manage;
    if (target && manage) {
      this._manager.input(manage, target, this._manageContext(), event.type);
      return;
    }
    const { reward, exercise, assignment, reset, person } = (target as HTMLElement | null)?.dataset ?? {};
    if (target && (reward || exercise || assignment || reset || person)) {
      // A text field changes the state while typing (it keeps its focus); a pick renders.
      const typing = target.tagName === "INPUT" && (target as HTMLInputElement).type === "text";
      if (event.type !== (typing ? "input" : "change")) return;
      if (reset) this._reset.input(reset, target, typing);
      else if (exercise) this._exercises.input(exercise, target, typing, this._rewardContext());
      else if (assignment) this._assignments.input(assignment, target, typing);
      else if (person) (this._tab === "children" ? this._children : this._parents).input(person, target, typing);
      else if (reward) this._rewards.input(reward, target, this._rewardContext());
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
    else if (["subject", "grade", "kind", "topic", "lang", "set", "child"].includes(filter)) {
      query[filter as "subject" | "grade" | "kind" | "topic" | "lang" | "set" | "child"] = value;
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
      if (file) readExchangeFile(file, this._exchange);
    }
  }
}
