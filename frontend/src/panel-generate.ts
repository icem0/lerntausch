/**
 * The task generator of the task page: an AI Task entity writes, LernTausch checks.
 *
 * The parent picks Fach, class, number, language, the kinds and a free wish,
 * and ``lerntausch/generate_tasks`` answers with a **preview**: the notes that
 * passed the rules of the exchange format, plus the problems of the ones that
 * did not. Nothing is saved until the parent accepts -- then the picked notes
 * go through ``lerntausch/import_tasks`` like any other document.
 *
 * The markup is a pure function; the {@link TaskGenerator} controller keeps the
 * form and the preview and re-renders only its own container.
 */

import { escapeHtml } from "./card-model";
import { CMD_IMPORT_TASKS, errorText } from "./panel-exchange";
import { fill, kindLabel, languageLabel, subjectLabel } from "./panel-labels";
import type { PanelLabels } from "./panel-labels";
import type { PanelHass } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_GENERATE_TASKS = "lerntausch/generate_tasks";

/** The Faches and languages the backend accepts (``logic/ai_curriculum.py``). */
export const GENERATOR_SUBJECTS = [
  "math", "german", "english", "french", "latin", "spanish",
  "science", "biology", "physics", "chemistry", "geography", "history",
] as const;
export const GENERATOR_LANGUAGES = ["de", "en", "fr", "es", "it", "nl", "pl", "tr", "uk", "ar"] as const;
export const NOTE_KINDS = ["number", "choice", "text", "cloze"] as const;

/** One note of the preview, as the backend checked it. */
export interface GeneratedNote {
  id: string;
  type: string;
  question?: string;
  text?: string;
  answer?: number;
  options?: string[];
  correct?: number;
  answers?: string[];
}

/** What ``lerntausch/generate_tasks`` answers. */
export interface GenerateAnswer {
  document: { notes: GeneratedNote[] } & Record<string, unknown>;
  problems: string[];
  rounds: number;
}

export interface GenerateForm {
  entity: string;
  subject: string;
  grade: number;
  count: number;
  language: string;
  prompt: string;
  kinds: string[];
}

export interface GenerateState {
  form: GenerateForm;
  busy: boolean;
  document?: GenerateAnswer["document"];
  /** Which notes of the preview the parent keeps (by id). */
  dropped: string[];
  problems: string[];
  message?: string;
  error?: string;
}

export function emptyGenerate(language = "de"): GenerateState {
  const lang = (GENERATOR_LANGUAGES as readonly string[]).includes(language) ? language : "en";
  return {
    form: { entity: "", subject: "math", grade: 3, count: 5, language: lang, prompt: "", kinds: [...NOTE_KINDS] },
    busy: false,
    dropped: [],
    problems: [],
  };
}

/** The AI Task entities of this Home Assistant. */
export function aiTaskEntities(hass: PanelHass | undefined): string[] {
  const states = (hass as { states?: Record<string, unknown> } | undefined)?.states ?? {};
  return Object.keys(states).filter((id) => id.startsWith("ai_task.")).sort();
}

/** The message of one generation. */
export function generateMessage(entryId: string | undefined, form: GenerateForm): Record<string, unknown> {
  return {
    type: CMD_GENERATE_TASKS,
    subject: form.subject,
    grade: form.grade,
    count: form.count,
    language: form.language,
    prompt: form.prompt,
    kinds: form.kinds,
    ...(form.entity ? { entity_id: form.entity } : {}),
    ...(entryId ? { config_entry_id: entryId } : {}),
  };
}

/** The question and the solution of one note, for the preview. */
export function noteSummary(note: GeneratedNote): { question: string; solution: string } {
  if (note.type === "cloze") {
    const text = note.text ?? "";
    const gaps: string[] = [];
    const pattern = /\{\{c\d+::([^:}]+)/g;
    for (let match = pattern.exec(text); match; match = pattern.exec(text)) gaps.push(match[1]);
    const solution = gaps.join(", ");
    return { question: text.replace(/\{\{c\d+::([^:}]+)(?:::[^}]*)?\}\}/g, "[…]"), solution };
  }
  if (note.type === "choice") {
    const options = note.options ?? [];
    return {
      question: `${note.question ?? ""} (${options.join(" / ")})`,
      solution: options[note.correct ?? -1] ?? "",
    };
  }
  if (note.type === "number") return { question: note.question ?? "", solution: String(note.answer ?? "") };
  return { question: note.question ?? "", solution: (note.answers ?? []).join(" | ") };
}

function kindOf(type: string, strings: PanelStrings): string {
  if (type === "cloze") return strings.kindCloze;
  return kindLabel({ number: "math", choice: "mc", text: "vocab" }[type] ?? type, strings);
}

function option(value: string, label: string, selected: string): string {
  return `<option value="${escapeHtml(value)}"${value === selected ? " selected" : ""}>${escapeHtml(label)}</option>`;
}

/** The markup of the generator block. */
export function renderGenerate(
  state: GenerateState,
  strings: PanelStrings,
  entities: string[],
  language?: string,
  labels?: PanelLabels,
): string {
  const { form } = state;
  const disabled = state.busy ? " disabled" : "";
  const entityOptions =
    option("", strings.generateDefault, form.entity) +
    entities.map((id) => option(id, id, form.entity)).join("");
  const subjects = GENERATOR_SUBJECTS.map((key) =>
    option(key, subjectLabel(key, language, labels), form.subject),
  ).join("");
  const grades = Array.from({ length: 12 }, (_, i) =>
    option(String(i + 1), fill(strings.gradeN, { grade: i + 1 }), String(form.grade)),
  ).join("");
  const languages = GENERATOR_LANGUAGES.map((code) =>
    option(code, languageLabel(code, language), form.language),
  ).join("");
  const kinds = NOTE_KINDS.map(
    (kind) => `<label class="check"><input type="checkbox" data-gen="kind" value="${kind}"${
      form.kinds.includes(kind) ? " checked" : ""
    }> ${escapeHtml(kindOf(kind, strings))}</label>`,
  ).join("");
  const missing = entities.length
    ? ""
    : `<p class="muted" role="note">${escapeHtml(strings.generateNoEntity)}</p>`;
  return `<h3>${escapeHtml(strings.generate)}</h3>
    <p class="hint">${escapeHtml(strings.generateHint)}</p>${missing}
    <div class="toolbar">
      <label>${escapeHtml(strings.generateEntity)}<select data-gen="entity">${entityOptions}</select></label>
      <label>${escapeHtml(strings.subject)}<select data-gen="subject">${subjects}</select></label>
      <label>${escapeHtml(strings.grade)}<select data-gen="grade">${grades}</select></label>
      <label>${escapeHtml(strings.generateCount)}<input type="number" min="1" max="20" data-gen="count" value="${form.count}"></label>
      <label>${escapeHtml(strings.language)}<select data-gen="language">${languages}</select></label>
    </div>
    <div class="exchange-row"><span>${escapeHtml(strings.generateKinds)}:</span> ${kinds}</div>
    <label class="exchange-text">${escapeHtml(strings.generatePrompt)}
      <textarea data-gen="prompt" rows="2" maxlength="500" placeholder="${escapeHtml(strings.generatePromptPlaceholder)}">${escapeHtml(form.prompt)}</textarea>
    </label>
    <div class="exchange-row">
      <button data-action="gen-run"${disabled}>${escapeHtml(state.document ? strings.generateAgain : strings.generateRun)}</button>
    </div>
    ${state.busy ? `<p class="muted" role="status">${escapeHtml(strings.generateBusy)}</p>` : ""}
    ${state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : ""}
    ${state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : ""}
    ${renderPreview(state, strings)}`;
}

function renderPreview(state: GenerateState, strings: PanelStrings): string {
  const notes = state.document?.notes;
  if (!notes) return "";
  const problems = state.problems.length
    ? `<p class="muted">${escapeHtml(fill(strings.generateProblems, { count: state.problems.length }))}</p>
       <ul class="list">${state.problems.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}</ul>`
    : "";
  if (!notes.length) return `<p class="muted">${escapeHtml(strings.generateEmpty)}</p>${problems}`;
  const rows = notes
    .map((note) => {
      const { question, solution } = noteSummary(note);
      const kept = !state.dropped.includes(note.id);
      return `<tr>
        <td class="pick"><input type="checkbox" data-gen="pick" value="${escapeHtml(note.id)}"${kept ? " checked" : ""}></td>
        <td>${escapeHtml(question)}</td>
        <td>${escapeHtml(solution)}</td>
        <td>${escapeHtml(kindOf(note.type, strings))}</td>
      </tr>`;
    })
    .join("");
  const kept = notes.filter((note) => !state.dropped.includes(note.id)).length;
  return `<p><strong>${escapeHtml(fill(strings.generatePreview, { count: notes.length }))}</strong></p>
    <div class="scroll"><table>
      <thead><tr><th class="pick"></th><th>${escapeHtml(strings.question)}</th><th>${escapeHtml(strings.solution)}</th><th>${escapeHtml(strings.kind)}</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
    <div class="exchange-row">
      <button data-action="gen-accept"${state.busy || !kept ? " disabled" : ""}>${escapeHtml(strings.generateAccept)} (${kept})</button>
      <button class="plain" data-action="gen-discard"${state.busy ? " disabled" : ""}>${escapeHtml(strings.generateDiscard)}</button>
    </div>
    ${problems}`;
}

/** The generator's state and its two calls. */
export class TaskGenerator {
  state: GenerateState;

  constructor(
    private readonly render: () => void,
    private readonly imported: () => void,
    language?: string,
  ) {
    this.state = emptyGenerate((language || "de").slice(0, 2));
  }

  /** A field of the form changed; only a checkbox re-renders (the counter of the button). */
  set(field: string, target: HTMLInputElement | HTMLSelectElement): void {
    const value = String(target.value ?? "");
    const form = { ...this.state.form };
    if (field === "kind") {
      const checked = (target as HTMLInputElement).checked;
      form.kinds = NOTE_KINDS.filter((kind) => (kind === value ? checked : form.kinds.includes(kind)));
    } else if (field === "pick") {
      const checked = (target as HTMLInputElement).checked;
      const dropped = this.state.dropped.filter((id) => id !== value);
      this.state = { ...this.state, dropped: checked ? dropped : [...dropped, value] };
      this.render();
      return;
    } else if (field === "grade" || field === "count") {
      const number = Math.round(Number(value));
      form[field] = field === "grade" ? Math.min(12, Math.max(1, number || 1)) : Math.min(20, Math.max(1, number || 1));
    } else if (field === "entity" || field === "subject" || field === "language" || field === "prompt") {
      form[field] = value;
    } else return;
    this.state = { ...this.state, form };
    if (field === "kind") this.render();
  }

  async generate(hass: PanelHass, entryId: string | undefined): Promise<void> {
    if (!this.state.form.kinds.length) return;
    this.state = { ...this.state, busy: true, message: undefined, error: undefined };
    this.render();
    try {
      const answer = await hass.callWS<GenerateAnswer>(generateMessage(entryId, this.state.form));
      this.state = { ...this.state, busy: false, document: answer.document, problems: answer.problems ?? [], dropped: [] };
    } catch (error) {
      this.state = { ...this.state, busy: false, error: errorText(error) };
    }
    this.render();
  }

  async accept(
    hass: PanelHass,
    entryId: string | undefined,
    strings: PanelStrings,
    setId?: string,
  ): Promise<void> {
    const document = this.state.document;
    if (!document) return;
    const notes = document.notes.filter((note) => !this.state.dropped.includes(note.id));
    if (!notes.length) return;
    this.state = { ...this.state, busy: true, error: undefined };
    this.render();
    try {
      await hass.callWS({
        type: CMD_IMPORT_TASKS,
        document: JSON.stringify({ ...document, notes }),
        ...(setId ? { set_id: setId } : {}),
        ...(entryId ? { config_entry_id: entryId } : {}),
      });
      this.state = {
        ...this.state,
        busy: false,
        document: undefined,
        problems: [],
        dropped: [],
        message: fill(strings.generateAccepted, { count: notes.length }),
      };
      this.render();
      this.imported();
      return;
    } catch (error) {
      this.state = { ...this.state, busy: false, error: errorText(error) };
    }
    this.render();
  }

  discard(): void {
    this.state = { ...this.state, document: undefined, problems: [], dropped: [], message: undefined, error: undefined };
    this.render();
  }
}
