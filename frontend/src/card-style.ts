/**
 * The styles of the LernTausch card.
 *
 * Kept apart from the types and strings (`card-model.ts`) so both files stay
 * under the line budget. The touch targets are 44px tall (WCAG 2.5.8).
 */

export const STYLE = `
  ha-card { overflow: hidden; }
  .lt { padding: 16px; display: flex; flex-direction: column; gap: 12px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .who { display: flex; align-items: baseline; gap: 8px; min-width: 0; }
  .name { font-size: 1.2rem; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .grade { color: var(--secondary-text-color); font-size: 0.9rem; }
  .school { color: var(--secondary-text-color); font-size: 0.9rem; }
  .badge { font-size: 0.8rem; padding: 2px 8px; border-radius: 12px; background: var(--secondary-background-color); color: var(--primary-text-color); white-space: nowrap; }
  .badge.bad { background: var(--error-color); color: var(--text-primary-color); }
  .meta { display: flex; flex-wrap: wrap; gap: 12px; color: var(--secondary-text-color); font-size: 0.9rem; }
  .question { font-size: 1.35rem; font-weight: 500; margin: 4px 0; }
  .options { display: flex; flex-direction: column; gap: 8px; }
  .options button { text-align: left; }
  form { display: flex; gap: 8px; }
  input { flex: 1; min-width: 0; min-height: 44px; padding: 10px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font-size: 1rem; }
  /* Touch targets: WCAG 2.5.8 asks for 44px, the buttons were 38px (AP50). */
  button { min-height: 44px; min-width: 44px; padding: 10px 14px; border-radius: 8px; border: 1px solid var(--primary-color); background: var(--primary-color); color: var(--text-primary-color); font-size: 1rem; cursor: pointer; }
  button.secondary { background: transparent; color: var(--primary-color); }
  button:disabled { opacity: 0.6; cursor: default; }
  .verdict.ok { color: var(--success-color, #2e7d32); font-weight: 600; }
  .verdict.no { color: var(--error-color); font-weight: 600; }
  .decision { font-weight: 600; }
  .approvals { display: flex; flex-direction: column; gap: 12px; border-top: 1px solid var(--divider-color); padding-top: 12px; }
  .approvals-head { font-weight: 600; }
  .approval-group { display: flex; flex-direction: column; gap: 8px; }
  .approval-child { font-weight: 600; }
  .approval { display: flex; flex-direction: column; gap: 6px; }
  .approval-question { font-size: 1.05rem; }
  .approval-meta { display: flex; flex-wrap: wrap; gap: 12px; color: var(--secondary-text-color); font-size: 0.9rem; }
  .approval-actions { display: flex; gap: 8px; }
  .locked, .error { color: var(--error-color); font-size: 0.95rem; }
  .exercise { margin: 6px 0; padding: 6px 10px; border-radius: 8px; background: var(--secondary-background-color, rgba(127,127,127,0.1)); font-size: 0.95rem; }
  .exercise.ok { color: var(--success-color, #2e7d32); font-weight: 600; }
  .exercise.no { color: var(--error-color); }
  .muted { color: var(--secondary-text-color); }
  .stats { display: flex; flex-direction: column; gap: 8px; border-top: 1px solid var(--divider-color); padding-top: 12px; }
  .stats-head { font-weight: 600; }
  .stats table { width: 100%; border-collapse: collapse; font-size: 0.95rem; font-variant-numeric: tabular-nums; }
  .stats th, .stats td { padding: 4px 6px; text-align: right; white-space: nowrap; }
  .stats th:first-child, .stats td:first-child { text-align: left; white-space: normal; }
  .stats thead th { color: var(--secondary-text-color); font-weight: 500; font-size: 0.85rem; border-bottom: 1px solid var(--divider-color); }
  .stats-note { color: var(--secondary-text-color); font-size: 0.85rem; }
`;
