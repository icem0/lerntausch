/**
 * The task exchange of the task page (AP81): export and import of
 * ``lerntausch.tasks`` documents (``docs/task-format.md``).
 *
 * The parent exports every task of the entry as a JSON or CSV file, or pastes
 * (or picks) a document, **checks** it -- the backend validates the whole
 * document and writes nothing -- and **imports** it. A document with one
 * ambiguous task is refused as a whole; the panel shows every problem.
 *
 * The messages, the summaries and the markup are pure functions; the small
 * {@link TaskExchange} controller keeps the pasted text and the last answer,
 * and re-renders only its own container, so typing never loses the caret.
 */

import { errorMessage, escapeHtml } from "./card-model";
import { fill } from "./panel-labels";
import type { PanelHass } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_EXPORT_TASKS = "lerntausch/export_tasks";
export const CMD_IMPORT_TASKS = "lerntausch/import_tasks";

export type ExchangeFormat = "json" | "csv";

/** What ``lerntausch/import_tasks`` answers. */
export interface ImportSummary {
  tasks: number;
  created: string[];
  updated: string[];
  dry_run: boolean;
}

/** What ``lerntausch/export_tasks`` answers. */
export interface ExportAnswer {
  document: unknown;
  csv?: string;
  skipped?: Array<{ task_id: string; reason: string }>;
}

/** The state of the exchange block. */
export interface ExchangeState {
  text: string;
  busy: boolean;
  /** The last summary (a check or an import), already in words. */
  message?: string;
  /** The last refusal, already in words. */
  error?: string;
  /** Tasks the last export left out, with the reason. */
  skipped: string[];
}

export function emptyExchange(): ExchangeState {
  return { text: "", busy: false, skipped: [] };
}

function target(entryId: string | undefined): Record<string, unknown> {
  return entryId ? { config_entry_id: entryId } : {};
}

/** The message of an export in one form. */
export function exportMessage(
  entryId: string | undefined,
  format: ExchangeFormat,
  setId?: string,
): Record<string, unknown> {
  return { type: CMD_EXPORT_TASKS, format, ...(setId ? { set_id: setId } : {}), ...target(entryId) };
}

/** The message of a check (``dryRun``) or an import; the backend guesses the form. */
export function importMessage(
  entryId: string | undefined,
  text: string,
  dryRun: boolean,
  setId?: string,
): Record<string, unknown> {
  const set = setId ? { set_id: setId } : {};
  return { type: CMD_IMPORT_TASKS, document: text, dry_run: dryRun, ...set, ...target(entryId) };
}

/** The file an export is saved as. */
export function exportFile(
  answer: ExportAnswer,
  format: ExchangeFormat,
): { name: string; content: string; mime: string } {
  if (format === "csv") {
    return { name: "lerntausch-aufgaben.csv", content: answer.csv ?? "", mime: "text/csv" };
  }
  return {
    name: "lerntausch-aufgaben.json",
    content: `${JSON.stringify(answer.document, null, 2)}\n`,
    mime: "application/json",
  };
}

/** The summary of a check or an import, in words. */
export function summaryText(summary: ImportSummary, strings: PanelStrings): string {
  const values = {
    tasks: summary.tasks,
    created: summary.created.length,
    updated: summary.updated.length,
  };
  return fill(summary.dry_run ? strings.exchangeChecked : strings.exchangeImported, values);
}

/** The text of a refusal: the backend lists every problem of the document. */
export function errorText(error: unknown): string {
  return errorMessage(error);
}

/** The markup of the exchange block. */
export function renderExchange(state: ExchangeState, strings: PanelStrings): string {
  const disabled = state.busy ? " disabled" : "";
  const message = state.message
    ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>`
    : "";
  const error = state.error
    ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>`
    : "";
  const skipped = state.skipped.length
    ? `<p class="muted">${escapeHtml(fill(strings.exchangeSkipped, { count: state.skipped.length }))}</p>
       <ul class="list">${state.skipped.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>`
    : "";
  return `<p class="hint">${escapeHtml(strings.exchangeHint)}</p>
    <div class="exchange-row">
      <button class="plain" data-action="export-tasks" data-format="json"${disabled}>${escapeHtml(strings.exportJson)}</button>
      <button class="plain" data-action="export-tasks" data-format="csv"${disabled}>${escapeHtml(strings.exportCsv)}</button>
    </div>
    <label class="exchange-text">${escapeHtml(strings.importDocument)}
      <textarea data-exchange="text" rows="6" spellcheck="false">${escapeHtml(state.text)}</textarea>
    </label>
    <div class="exchange-row">
      <label class="file">${escapeHtml(strings.importFile)}
        <input type="file" data-exchange="file" accept=".json,.csv,.txt,application/json,text/csv"></label>
      <button class="plain" data-action="import-tasks" data-dry-run="true"${disabled}>${escapeHtml(strings.importCheck)}</button>
      <button data-action="import-tasks" data-dry-run="false"${disabled}>${escapeHtml(strings.importRun)}</button>
    </div>
    ${message}${error}${skipped}`;
}

/**
 * Save text as a file through the browser.
 *
 * The link goes into the document for the click and leaves it again right
 * after: a link that was never in the document is not accepted everywhere.
 * The object URL is released **after** the click -- the download runs
 * asynchronously, and a URL that is released in the same tick cancels it in
 * some browsers (Firefox), so the export lands nowhere while the panel says
 * it was saved.
 */
export function download(name: string, content: string, mime: string): void {
  if (typeof document === "undefined" || typeof URL === "undefined" || !URL.createObjectURL) return;
  const url = URL.createObjectURL(new Blob([content], { type: mime }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

/**
 * The exchange block's state and its two calls.
 *
 * ``render`` is called after every change of the state; ``imported`` after an
 * import that wrote, so the panel reads the configuration again.
 */
export class TaskExchange {
  state: ExchangeState = emptyExchange();

  constructor(
    private readonly render: () => void,
    private readonly imported: () => void,
    private readonly save: typeof download = download,
  ) {}

  /** The parent typed or picked a document; nothing renders while typing. */
  setText(text: string, rerender = false): void {
    this.state = { ...this.state, text };
    if (rerender) this.render();
  }

  /** The picked file could not be read: the block says so instead of staying silent. */
  setError(error: unknown): void {
    this.state = { ...this.state, error: errorText(error) };
    this.render();
  }
  async exportTasks(
    hass: PanelHass,
    entryId: string | undefined,
    format: ExchangeFormat,
    strings: PanelStrings,
    setId?: string,
  ): Promise<void> {
    this._start();
    try {
      const answer = await hass.callWS<ExportAnswer>(exportMessage(entryId, format, setId));
      const file = exportFile(answer, format);
      this.save(file.name, file.content, file.mime);
      const skipped = (answer.skipped ?? []).map((item) => `${item.task_id}: ${item.reason}`);
      this.state = { ...this.state, busy: false, skipped, message: fill(strings.exportDone, { name: file.name }) };
    } catch (error) {
      this.state = { ...this.state, busy: false, error: errorText(error) };
    }
    this.render();
  }

  async importTasks(
    hass: PanelHass,
    entryId: string | undefined,
    dryRun: boolean,
    strings: PanelStrings,
    setId?: string,
  ): Promise<void> {
    if (!this.state.text.trim()) return;
    this._start();
    try {
      const summary = await hass.callWS<ImportSummary>(
        importMessage(entryId, this.state.text, dryRun, setId),
      );
      this.state = { ...this.state, busy: false, message: summaryText(summary, strings) };
      this.render();
      if (!dryRun) this.imported();
      return;
    } catch (error) {
      this.state = { ...this.state, busy: false, error: errorText(error) };
    }
    this.render();
  }

  private _start(): void {
    this.state = { ...this.state, busy: true, message: undefined, error: undefined, skipped: [] };
    this.render();
  }
}

/**
 * Read the file the parent picked for the exchange block.
 *
 * A file that cannot be read -- moved away between picking and reading, an
 * error of the disk -- rejects the read. The block says so instead of staying
 * silently empty (and the browser complaining in the console).
 */
export function readExchangeFile(file: File, exchange: TaskExchange): void {
  void file
    .text()
    .then((text) => exchange.setText(text, true))
    .catch((error: unknown) => exchange.setError(error));
}
