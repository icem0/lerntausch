/**
 * The **design tokens** of the dashboard.
 *
 * The two cards of the dashboard and the config panel share one look. The
 * tokens are the **Home Assistant theme variables** -- so a card follows the
 * theme of the installation (light, dark, a coloured one) -- plus a handful of
 * own values for the things a theme does not name: the radius of a card, the
 * space between two blocks, the size of a touch target.
 *
 * The values live here and nowhere else: a card that invents its own colour
 * stops following the theme, and a theme that names a colour nobody uses is
 * a colour nobody sees.
 */

import { css } from "lit";

/** The tokens every card of the dashboard uses. */
export const tokens = css`
  :host {
    /* The colours of the Home Assistant theme. */
    --lt-primary: var(--primary-color, #03a9f4);
    --lt-on-primary: var(--text-primary-color, #ffffff);
    --lt-text: var(--primary-text-color, #212121);
    --lt-text-muted: var(--secondary-text-color, #727272);
    --lt-surface: var(--card-background-color, #ffffff);
    --lt-surface-alt: var(--secondary-background-color, #f1f1f1);
    --lt-border: var(--divider-color, #e0e0e0);
    --lt-error: var(--error-color, #db4437);
    --lt-success: var(--success-color, #43a047);
    --lt-warning: var(--warning-color, #ffa726);
    --lt-accent: var(--accent-color, var(--lt-primary));

    /* The shape of the cards. */
    --lt-radius: 18px;
    --lt-radius-small: 12px;
    --lt-gap: 12px;
    --lt-gap-small: 8px;
    --lt-touch: 48px;
    --lt-shadow: 0 1px 2px rgba(0, 0, 0, 0.08), 0 4px 16px rgba(0, 0, 0, 0.06);
  }
`;

/** The styles every card of the dashboard shares. */
export const base = css`
  * {
    box-sizing: border-box;
  }

  ha-card {
    overflow: hidden;
    border-radius: var(--lt-radius);
    box-shadow: var(--lt-shadow);
  }

  .lt {
    display: flex;
    flex-direction: column;
    gap: var(--lt-gap);
    padding: 16px;
  }

  /* The buttons: a touch target of 48px (WCAG 2.5.8 asks for 44px). */
  button {
    min-height: var(--lt-touch);
    min-width: var(--lt-touch);
    padding: 12px 18px;
    border: 1px solid var(--lt-primary);
    border-radius: var(--lt-radius-small);
    background: var(--lt-primary);
    color: var(--lt-on-primary);
    font: inherit;
    font-weight: 600;
    cursor: pointer;
    transition:
      transform 120ms ease,
      box-shadow 120ms ease,
      opacity 120ms ease;
  }

  button:hover:not(:disabled) {
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18);
  }

  button:active:not(:disabled) {
    transform: scale(0.97);
  }

  button:focus-visible {
    outline: 2px solid var(--lt-accent);
    outline-offset: 2px;
  }

  button:disabled {
    opacity: 0.55;
    cursor: default;
  }

  button.secondary {
    background: transparent;
    color: var(--lt-primary);
  }

  button.danger {
    border-color: var(--lt-error);
    background: transparent;
    color: var(--lt-error);
  }

  button.ghost {
    border-color: transparent;
    background: transparent;
    color: var(--lt-text-muted);
  }

  input {
    flex: 1;
    min-width: 0;
    min-height: var(--lt-touch);
    padding: 12px 14px;
    border: 1px solid var(--lt-border);
    border-radius: var(--lt-radius-small);
    background: var(--lt-surface);
    color: var(--lt-text);
    font: inherit;
    font-size: 1.1rem;
  }

  input:focus-visible {
    outline: 2px solid var(--lt-accent);
    outline-offset: 1px;
  }

  .muted {
    color: var(--lt-text-muted);
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--lt-gap-small);
  }

  .wrap {
    display: flex;
    flex-wrap: wrap;
    gap: var(--lt-gap-small);
  }

  .grow {
    flex: 1;
  }

  .error {
    color: var(--lt-error);
    font-weight: 600;
  }

  @media (prefers-reduced-motion: reduce) {
    * {
      animation-duration: 0.001ms !important;
      transition-duration: 0.001ms !important;
    }
  }
`;
