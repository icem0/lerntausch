/**
 * The tests of the task tools of the task page: generator, pictures, languages.
 *
 * The messages and the markup are pure; the generator and the upload are
 * driven with a fake ``hass`` that answers the commands.
 */

import { describe, expect, it } from "vitest";

import { taskImage } from "./card-state";
import { renderBody } from "./card-view";
import { CMD_IMPORT_TASKS } from "./panel-exchange";
import {
  CMD_GENERATE_TASKS,
  TaskGenerator,
  aiTaskEntities,
  emptyGenerate,
  generateMessage,
  noteSummary,
  renderGenerate,
} from "./panel-generate";
import { CMD_SET_TASK_IMAGE, MAX_IMAGE_BYTES, setTaskImage } from "./panel-images";
import { languageLabel } from "./panel-labels";
import { type PanelHass, resolvePanel } from "./panel-model";
import { panelStringsFor } from "./panel-strings";
import { defaultTaskQuery, queryTasks, taskOptions } from "./panel-tasks";

const DE = panelStringsFor("de");
const NOTES = [
  { id: "ki-math-1-n01", type: "number", question: "6 · 7 = ?", answer: 42 },
  { id: "ki-math-1-n02", type: "choice", question: "3 · 3?", options: ["6", "9"], correct: 1 },
];

function fakeHass(answer: (message: Record<string, unknown>) => unknown): {
  hass: PanelHass;
  messages: Array<Record<string, unknown>>;
} {
  const messages: Array<Record<string, unknown>> = [];
  const hass = {
    language: "de",
    states: { "ai_task.ollama": {}, "light.kitchen": {} },
    callWS: async <T>(message: Record<string, unknown>): Promise<T> => {
      messages.push(message);
      return answer(message) as T;
    },
  } as unknown as PanelHass;
  return { hass, messages };
}

describe("the task generator", () => {
  it("offers only the AI Task entities", () => {
    expect(aiTaskEntities(fakeHass(() => ({})).hass)).toEqual(["ai_task.ollama"]);
  });

  it("sends the form, the entity only when one is picked", () => {
    const form = { ...emptyGenerate("de").form, prompt: "Bayern" };
    expect(generateMessage("e1", form)).toEqual({
      type: CMD_GENERATE_TASKS,
      subject: "math",
      grade: 3,
      count: 5,
      language: "de",
      prompt: "Bayern",
      kinds: ["number", "choice", "text", "cloze"],
      config_entry_id: "e1",
    });
    expect(generateMessage(undefined, { ...form, entity: "ai_task.ollama" }).entity_id).toBe("ai_task.ollama");
  });

  it("shows question and solution of every kind", () => {
    expect(noteSummary(NOTES[1])).toEqual({ question: "3 · 3? (6 / 9)", solution: "9" });
    expect(noteSummary({ id: "c", type: "cloze", text: "{{c1::Berlin::Stadt}} liegt an der {{c2::Spree}}." })).toEqual({
      question: "[…] liegt an der […].",
      solution: "Berlin, Spree",
    });
    expect(noteSummary({ id: "t", type: "text", question: "Hund?", answers: ["dog", "doggy"] }).solution).toBe("dog | doggy");
  });

  it("says what to set up when there is no AI Task entity", () => {
    expect(renderGenerate(emptyGenerate(), DE, [], "de")).toContain("Keine KI-Aufgaben-Entität gefunden");
    expect(renderGenerate(emptyGenerate(), DE, ["ai_task.ollama"], "de")).not.toContain("Keine KI-Aufgaben-Entität");
  });

  it("generates a preview, drops an unticked note and imports the rest", async () => {
    let imported = 0;
    const { hass, messages } = fakeHass((message) =>
      message.type === CMD_GENERATE_TASKS
        ? { document: { format: "lerntausch.tasks", version: 1, notes: NOTES }, problems: ["note 3: x"], rounds: 1 }
        : { tasks: 1, created: ["ki-math-1-n01"], updated: [], dry_run: false },
    );
    const generator = new TaskGenerator(() => undefined, () => (imported += 1), "de");
    await generator.generate(hass, "e1");
    const html = renderGenerate(generator.state, DE, ["ai_task.ollama"], "de");
    expect(html).toContain("2 geprüfte Vorschläge");
    expect(html).toContain("1 Vorschläge wurden verworfen");
    expect(html).toContain("42");
    generator.set("pick", { value: "ki-math-1-n02", checked: false } as HTMLInputElement);
    await generator.accept(hass, "e1", DE);
    const sent = messages[1];
    expect(sent.type).toBe(CMD_IMPORT_TASKS);
    expect(JSON.parse(String(sent.document)).notes.map((note: { id: string }) => note.id)).toEqual(["ki-math-1-n01"]);
    expect(imported).toBe(1);
    expect(generator.state.message).toBe("1 Aufgaben übernommen.");
    expect(generator.state.document).toBeUndefined();
  });

  it("shows the refusal of the backend", async () => {
    const { hass } = fakeHass(() => {
      throw { message: "ai: no AI Task integration is set up" };
    });
    const generator = new TaskGenerator(() => undefined, () => undefined);
    await generator.generate(hass, undefined);
    expect(generator.state.error).toContain("no AI Task integration");
  });
});

describe("the pictures of the tasks", () => {
  it("uploads a picture and removes it again", async () => {
    const { hass, messages } = fakeHass(() => ({}));
    const file = { size: 10 } as Blob;
    expect(await setTaskImage(hass, "e1", "t1", file, DE, async () => "data:image/png;base64,AAA")).toBeUndefined();
    expect(await setTaskImage(hass, "e1", "t1", null, DE)).toBeUndefined();
    expect(messages).toEqual([
      { type: CMD_SET_TASK_IMAGE, task_id: "t1", image: "data:image/png;base64,AAA", config_entry_id: "e1" },
      { type: CMD_SET_TASK_IMAGE, task_id: "t1", image: null, config_entry_id: "e1" },
    ]);
  });

  it("refuses a picture over 2 MB before it travels", async () => {
    const { hass, messages } = fakeHass(() => ({}));
    const error = await setTaskImage(hass, "e1", "t1", { size: MAX_IMAGE_BYTES + 1 } as Blob, DE);
    expect(error).toContain("größer als 2 MB");
    expect(messages).toEqual([]);
  });

  it("shows only a picture of this Home Assistant or an https picture on the card", () => {
    expect(taskImage("/lerntausch/media/ab.png")).toBe("/lerntausch/media/ab.png");
    expect(taskImage("https://example.org/a.png")).toBe("https://example.org/a.png");
    expect(taskImage("javascript:alert(1)")).toBeUndefined();
    expect(taskImage("//evil.example/a.png")).toBeUndefined();
    expect(taskImage(42)).toBeUndefined();
  });
});

describe("the language of the tasks", () => {
  const tasks = resolvePanel({
    tasks: [
      { task_id: "a", kind: "math", question: "1+1", lang: "de", image: "/lerntausch/media/a.png" },
      { task_id: "b", kind: "math", question: "2+2", lang: "en" },
      { task_id: "c", kind: "math", question: "3+3" },
    ],
  }).tasks;

  it("is a filter of the task page", () => {
    expect(taskOptions(tasks).langs).toEqual(["de", "en"]);
    const page = queryTasks(tasks, { ...defaultTaskQuery(), lang: "en" });
    expect(page.matched).toBe(1);
    expect(page.filtered).toBe(true);
    expect(tasks[0].image).toBe("/lerntausch/media/a.png");
  });

  it("is named in the language of the panel", () => {
    expect(languageLabel("en", "de")).toBe("Englisch");
    expect(languageLabel("de", "en")).toBe("German");
  });
});

describe("the picture on the card", () => {
  it("stands above the question", () => {
    const html = renderBody({
      unlocked: true,
      busy: false,
      draft: "",
      strings: { pin: "PIN", unlock: "", noChallenge: "", offer: "", answer: "", submit: "" },
      challenge: { id: "x", question: "Wie viele Äpfel?", image: "/lerntausch/media/a.png" },
    } as unknown as Parameters<typeof renderBody>[0]);
    expect(html.indexOf("<img")).toBeGreaterThan(-1);
    expect(html.indexOf("<img")).toBeLessThan(html.indexOf("Wie viele Äpfel?"));
  });
});
