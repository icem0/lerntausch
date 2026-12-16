/**
 * The **editor of the card of the child** -- ``lerntausch-child-card-editor``.
 *
 * Home Assistant's form editor (``getConfigForm``) is static: it cannot list
 * the children of this installation. It offered the entity picker instead,
 * and that listed every LernTausch sensor under the name "Status" -- the
 * exercise sensors too -- so choosing "Anna" meant guessing which "Status"
 * was hers. A sample dashboard that named ``sensor.anna_status`` did not work
 * either: the entity is called after the entry *and* the child
 * (``sensor.<entry>_anna_status``).
 *
 * This editor lists the children **by name**, starts with "automatic" (a child
 * that logs in with its own account sees its own card anyway) and stores the
 * status sensor of the chosen child, the option the card always had.
 *
 * It uses plain form controls on purpose: Home Assistant's own ``ha-form`` is
 * loaded lazily, and an editor that depends on it shows nothing the first time
 * the dialog opens.
 */

import { css, html, LitElement, nothing, type TemplateResult } from "lit";

import type { Hass } from "../card-model";
import { tokens } from "../ui/theme";
import { childChoices, configLabel, isGerman } from "./dashboard-config";

/** The tag of the editor element. */
export const CHILD_CARD_EDITOR = "lerntausch-child-card-editor";

/** The editor of the card of the child. */
export class LernTauschChildCardEditor extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  /** The Home Assistant object, handed in by the card editor. */
  declare hass?: Hass;

  /** The configuration being edited. */
  private _config: Record<string, unknown> = {};

  static override styles = [
    tokens,
    css`
      :host {
        display: block;
      }
      .field {
        display: flex;
        flex-direction: column;
        gap: 4px;
        margin-bottom: 16px;
      }
      label {
        font-weight: 500;
        color: var(--lt-text);
      }
      select,
      input {
        min-height: 48px;
        padding: 0 12px;
        border: 1px solid var(--lt-border);
        border-radius: 8px;
        background: var(--lt-surface);
        color: var(--lt-text);
        font: inherit;
      }
      .help {
        color: var(--lt-text-muted);
        font-size: 0.85rem;
      }
      .warning {
        color: var(--lt-error);
        font-size: 0.85rem;
      }
    `,
  ];

  /** Called by the card editor with the configuration of the card. */
  setConfig(config: Record<string, unknown>): void {
    this._config = { ...(config || {}) };
  }

  private _german(): boolean {
    return isGerman(this.hass?.language || navigator.language);
  }

  /** Write one field and tell the card editor. */
  private _set(name: string, value: string): void {
    const next = { ...this._config };
    if (value) next[name] = value;
    else delete next[name];
    this._config = next;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: next },
        bubbles: true,
        composed: true,
      }),
    );
  }

  override render(): TemplateResult {
    const german = this._german();
    const label = (name: string): string => configLabel(name, german);
    const choices = childChoices(this.hass);
    const current = typeof this._config.child_entity === "string" ? this._config.child_entity : "";
    const unknown = current && !choices.some((one) => one.entity === current);
    const value = (name: string): string =>
      typeof this._config[name] === "string" ? (this._config[name] as string) : "";
    return html`
      <div class="field">
        <label for="child">${label("child_entity")}</label>
        <select
          id="child"
          data-field="child_entity"
          @change=${(event: Event) =>
            this._set("child_entity", (event.target as HTMLSelectElement).value)}
        >
          <option value="" ?selected=${!current}>${label("automatic")}</option>
          ${choices.map(
            (one) =>
              html`<option value=${one.entity} ?selected=${one.entity === current}>
                ${one.name}
              </option>`,
          )}
          ${unknown
            ? html`<option value=${current} selected>${current} ⚠</option>`
            : nothing}
        </select>
        ${choices.length
          ? html`<div class="help">${label("child_help")}</div>`
          : html`<div class="warning">${label("no_children")}</div>`}
        ${unknown ? html`<div class="warning">${label("unknown_entity")}</div>` : nothing}
      </div>
      <div class="field">
        <label for="pin">${label("pin")}</label>
        <input
          id="pin"
          data-field="pin"
          type="password"
          inputmode="numeric"
          autocomplete="off"
          .value=${value("pin")}
          @change=${(event: Event) => this._set("pin", (event.target as HTMLInputElement).value)}
        />
        <div class="help">${label("pin_help")}</div>
      </div>
      <div class="field">
        <label for="title">${label("title")}</label>
        <input
          id="title"
          data-field="title"
          .value=${value("title")}
          @change=${(event: Event) => this._set("title", (event.target as HTMLInputElement).value)}
        />
      </div>
    `;
  }
}
