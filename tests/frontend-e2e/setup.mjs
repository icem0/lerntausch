/**
 * Der Sicht-Test der Karten: ein echtes Home Assistant, ein echter Browser.
 *
 * Das Skript richtet die Test-Instanz ein (ein Kind mit Konto, Aufgaben, eine
 * offene Aufgabe) und knipst dann die beiden Karten.
 *
 * Es hat vier echte Fehler gefunden, die kein Unit-Test sehen konnte
 * (``docs/RELEASE-v0.18.0.md``):
 *
 * - das Kind-Formular war auf einer frischen Installation tot (das
 *   Notify-Dropdown ohne Auswahl),
 * - die Punkte, die Serie und die Abzeichen waren bei jedem Neustart weg,
 * - die Schulart stand als englischer Schluessel statt als Name,
 * - die Wochenbalken waren an Tagen ohne Aufgabe gruen.
 *
 * Aufruf (siehe ``README.md`` in diesem Ordner):
 *
 *     node tests/frontend-e2e/setup.mjs
 *     node tests/frontend-e2e/shots.mjs
 */

import { readFileSync, writeFileSync } from "node:fs";
import { api, connect, login, BASE } from "./ha.mjs";

const CONFIG = process.env.HA_CONFIG || "/root/ha-config";
const PATH = `${CONFIG}/.storage/lerntausch.data`;
const ACCOUNT = { user: "eltern", password: "test1234" };
const CHILD = { name: "Anna", username: "anna", password: "test1234" };

// 1. Das Elternkonto und das Kindkonto.
const token = await login(ACCOUNT.user, ACCOUNT.password);
const { socket, call } = await connect(token);
const users = await call("config/auth/list");
if (!users.find((one) => one.name === CHILD.name)) {
  const created = await call("config/auth/create", { name: CHILD.name });
  await call("config/auth_provider/homeassistant/create", {
    user_id: created.user.id,
    username: CHILD.username,
    password: CHILD.password,
  });
  console.log(`Kindkonto ${CHILD.username} angelegt.`);
}
const anna = (await call("config/auth/list")).find((one) => one.name === CHILD.name);

// 2. Die Integration mit dem Kind als Untereintrag.
const entries = await call("config_entries/get");
const entry = entries.find((one) => one.domain === "lerntausch");
if (!entry) {
  throw new Error("Die Integration ist nicht eingerichtet.");
}
const hasChild = (entry.num_subentries ?? 0) > 0;
if (!hasChild) {
  const flow = await api("/api/config/config_entries/subentries/flow", token, {
    method: "POST",
    body: JSON.stringify({ handler: [entry.entry_id, "child"] }),
  });
  const step = await api(
    `/api/config/config_entries/subentries/flow/${flow.flow_id}`,
    token,
    {
      method: "POST",
      body: JSON.stringify({
        ha_user_id: anna.id,
        birth_year: 2016,
        school_type: "mittelschule",
        // "none" ist der Eintrag "kein Notify-Ziel" (v0.18.0).
        notify_service: "none",
      }),
    },
  );
  console.log(`Kind angelegt: ${step.type}`);
}

// 3. Aufgaben importieren und eine Aufgabe stellen.
const document = readFileSync(
  new URL("../../docs/beispiele/aufgaben.json", import.meta.url),
  "utf-8",
);
const imported = await call("lerntausch/import_tasks", { document });
console.log(`Aufgaben importiert: ${imported.tasks}`);
const offered = await call("lerntausch/offer_challenge", {
  child_id: anna.name.toLowerCase(),
});
console.log(`Aufgabe gestellt: ${offered.challenge_id}`);
socket.close();

// 4. Der Zustand fuer den Sicht-Test: Punkte, Serie, Abzeichen und eine
//    wartende Freigabe. Das ist **Testaufbau**, kein Code.
const store = JSON.parse(readFileSync(PATH, "utf-8"));
const state = store.data;
const now = new Date();
const dateOf = (offset) =>
  new Date(now.getTime() - offset * 86400000).toISOString().slice(0, 10);
const stamp = (offset, time) => `${dateOf(offset)}T${time}+00:00`;

state.challenges = (state.challenges || []).filter(
  (one) => !String(one.challenge_id).startsWith("ch-anna-"),
);
state.results = (state.results || []).filter(
  (one) => !String(one.challenge_id).startsWith("ch-anna-"),
);

const child = state.children.find((one) => one.name === CHILD.name);
child.points = 165;
child.total_solved = 14;
child.total_correct = 11;
child.day_streak = 3;
child.last_active_day = dateOf(0);
child.badges = ["first_task", "ten_tasks", "ten_correct", "streak_3"];

const results = [];
const challenges = [];
for (const [offset, correct] of [
  [0, true],
  [0, true],
  [1, true],
  [1, false],
  [2, true],
  [3, true],
  [4, false],
  [5, true],
  [6, true],
]) {
  const challengeId = `ch-anna-hist-${offset}-${results.length}`;
  challenges.push({
    challenge_id: challengeId,
    child_id: child.child_id,
    task: {
      task_id: "bruch-viertel",
      kind: "math",
      payload: { question: "Schreibe 1/4 als Dezimalzahl.", target: 0.25, grade: 5 },
    },
    max_attempts: 2,
    expiry_minutes: 30,
    attempts_used: correct ? 1 : 2,
    issued_at: stamp(offset, "15:50:00"),
  });
  results.push({
    challenge_id: challengeId,
    child_id: child.child_id,
    task_id: "bruch-viertel",
    correct,
    attempts: correct ? 1 : 2,
    given_answer: correct ? 0.25 : 0.5,
    resolved_at: stamp(offset, "16:00:00"),
    approval: "auto",
  });
}

// Die wartende Freigabe: die richtige Antwort wartet auf die Eltern.
const pending = {
  challenge_id: "ch-anna-pending-0",
  child_id: child.child_id,
  task: {
    task_id: "rechnen-7x8",
    kind: "math",
    payload: { question: "7 · 8 = ?", target: 56, grade: 5 },
  },
  max_attempts: 2,
  expiry_minutes: 30,
  attempts_used: 1,
  issued_at: stamp(0, "15:50:00"),
};
challenges.push(pending);
results.push({
  challenge_id: pending.challenge_id,
  child_id: child.child_id,
  task_id: "rechnen-7x8",
  correct: true,
  attempts: 1,
  given_answer: 56,
  resolved_at: stamp(0, "16:01:00"),
  approval: "pending",
});
state.challenges = [...(state.challenges || []), ...challenges];
state.results = results;

writeFileSync(PATH, JSON.stringify(store, null, 2));
console.log(
  `Zustand: ${child.points} Punkte, Serie ${child.day_streak}, ${child.badges.length} Abzeichen, 1 Freigabe.`,
);
console.log(`Die Instanz laeuft unter ${BASE}.`);
