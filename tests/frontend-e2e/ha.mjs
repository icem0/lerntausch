/**
 * Die kleinen Helfer des Sicht-Tests: anmelden, WebSocket, REST.
 *
 * Der Sicht-Test braucht eine **echte** Home-Assistant-Instanz: die Karten
 * sind Web Components, und nur im Browser sieht man, ob sie wirklich etwas
 * anzeigen. Diese Datei ist der Klient, mit dem die Test-Instanz
 * eingerichtet wird (ein Kind anlegen, Aufgaben importieren, eine Aufgabe
 * stellen).
 *
 * Run them with ``npm test`` (vitest); ``npm run check`` type-checks them
 * together with the sources.
 */

import WebSocket from "ws";

export const BASE = process.env.HA_URL || "http://127.0.0.1:8123";

/** Ein REST-Aufruf mit dem Token. */
export async function api(path, token, options = {}) {
  const response = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      "content-type": "application/json",
      ...(token ? { authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  const text = await response.text();
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    data = text;
  }
  if (!response.ok) {
    throw new Error(`${path} -> ${response.status}: ${JSON.stringify(data)}`);
  }
  return data;
}

/** Das Token eines Kontos (der Anmeldefluss ist ein REST-Fluss). */
export async function login(username, password) {
  const step = await api("/auth/login_flow", null, {
    method: "POST",
    body: JSON.stringify({
      client_id: `${BASE}/`,
      handler: ["homeassistant", null],
      redirect_uri: `${BASE}/`,
      type: "authorize",
    }),
  });
  const result = await api(`/auth/login_flow/${step.flow_id}`, null, {
    method: "POST",
    body: JSON.stringify({ client_id: `${BASE}/`, username, password }),
  });
  const token = await api("/auth/token", null, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      code: result.result,
      client_id: `${BASE}/`,
    }).toString(),
  });
  return token.access_token;
}

/** Eine WebSocket-Verbindung mit dem Token. */
export async function connect(token) {
  const socket = new WebSocket(`${BASE.replace("http", "ws")}/api/websocket`);
  const pending = new Map();
  let nextId = 1;
  await new Promise((resolve, reject) => {
    socket.on("open", () =>
      socket.send(JSON.stringify({ type: "auth", access_token: token })),
    );
    socket.on("message", (raw) => {
      const message = JSON.parse(raw.toString());
      if (message.type === "auth_ok") {
        resolve();
        return;
      }
      if (message.type === "auth_invalid") {
        reject(new Error("auth_invalid"));
        return;
      }
      if (message.id && pending.has(message.id)) {
        const { resolve: done, reject: fail } = pending.get(message.id);
        pending.delete(message.id);
        if (message.success) done(message.result);
        else fail(new Error(`${message.error?.code}: ${message.error?.message}`));
      }
    });
    socket.on("error", reject);
  });
  function call(type, payload = {}) {
    const id = nextId++;
    return new Promise((done, fail) => {
      pending.set(id, { resolve: done, reject: fail });
      socket.send(JSON.stringify({ id, type, ...payload }));
    });
  }
  return { socket, call };
}
