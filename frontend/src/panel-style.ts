/**
 * The style of the config panel: the settings page look, in the panel's own
 * shadow root. Since December 2026 the panel has pages (a tab bar) and a task
 * page with a toolbar, groups and paging.
 *
 * Since **AP93** the panel shares the **design tokens** of the two cards of
 * the dashboard (``src/ui/theme.ts``): the same radius, the same touch
 * targets and the same colours -- so the page under *Settings* looks like the
 * dashboard and not like a table of a different program.
 */
export const PANEL_STYLE = `
  :host { display: block; }
  .panel { max-width: 1100px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: 16px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  h1 { font-size: 1.5rem; font-weight: 600; margin: 0; }
  h2 { font-size: 1.1rem; font-weight: 600; margin: 0 0 8px; }
  h3 { font-size: 1rem; font-weight: 600; margin: 0; }
  .hint { color: var(--secondary-text-color); margin: 0; }
  .block { background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 18px; padding: 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.06); }
  .scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 0.95rem; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--divider-color); vertical-align: top; }
  th { color: var(--secondary-text-color); font-weight: 500; }
  tr:last-child td { border-bottom: none; }
  tr.group td { background: var(--secondary-background-color); font-weight: 600; padding-top: 10px; }
  .count { color: var(--secondary-text-color); font-weight: 400; margin-left: 6px; }
  .muted { color: var(--secondary-text-color); }
  .small { font-size: 0.8rem; }
  .error { color: var(--error-color); }
  .notes { margin: 8px 0 0; padding-left: 20px; color: var(--secondary-text-color); font-size: 0.9rem; }
  .list { margin: 0; padding-left: 20px; color: var(--secondary-text-color); font-size: 0.95rem; }
  .chip { display: inline-block; padding: 1px 8px; margin: 1px 4px 1px 0; border-radius: 10px; background: var(--secondary-background-color); font-size: 0.8rem; }
  button { min-height: 44px; min-width: 44px; padding: 10px 16px; border-radius: 12px; border: 1px solid var(--primary-color); background: var(--primary-color); color: var(--text-primary-color); font-size: 0.95rem; font-weight: 600; cursor: pointer; transition: transform 120ms ease, box-shadow 120ms ease; }
  button:hover:not(:disabled) { box-shadow: 0 4px 14px rgba(0,0,0,0.16); }
  button:active:not(:disabled) { transform: scale(0.97); }
  button:focus-visible { outline: 2px solid var(--accent-color, var(--primary-color)); outline-offset: 2px; }
  button.plain { background: transparent; color: var(--primary-color); }
  button:disabled { opacity: 0.5; cursor: default; }
  a.settings { color: var(--primary-color); }
  .tabs { display: flex; gap: 4px; flex-wrap: wrap; border-bottom: 1px solid var(--divider-color); }
  .tabs button { background: transparent; color: var(--primary-text-color); border: none; border-bottom: 3px solid transparent; border-radius: 0; font-weight: 500; }
  .tabs button[aria-selected="true"] { color: var(--primary-color); border-bottom-color: var(--primary-color); font-weight: 600; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; }
  .tiles button { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 18px; background: var(--card-background-color); color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 18px; text-align: left; box-shadow: 0 1px 2px rgba(0,0,0,0.06); }
  .tiles button .number { font-size: 1.8rem; font-weight: 600; color: var(--primary-color); }
  .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; }
  .toolbar label { display: flex; flex-direction: column; gap: 2px; font-size: 0.8rem; color: var(--secondary-text-color); }
  .toolbar input, .toolbar select { min-height: 36px; padding: 4px 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font-size: 0.95rem; }
  .toolbar input { min-width: 220px; }
  .pager { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
  .pager .buttons { display: flex; gap: 8px; align-items: center; }
  .task-exchange { display: flex; flex-direction: column; gap: 8px; }
  .exchange-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .exchange-text, .file { display: flex; flex-direction: column; gap: 2px; font-size: 0.8rem; color: var(--secondary-text-color); }
  .exchange-text textarea { font-family: var(--code-font-family, monospace); font-size: 0.85rem; padding: 6px 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  pre.error { white-space: pre-wrap; margin: 0; }
  .ok { color: var(--success-color, var(--primary-color)); margin: 0; }
  .task-sets { display: flex; flex-direction: column; gap: 8px; }
  .set-editor { display: flex; flex-direction: column; gap: 8px; padding: 12px; border: 1px dashed var(--divider-color); border-radius: 8px; }
  .bulk { margin-bottom: 8px; }
  .bulk select { min-height: 32px; padding: 4px 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  .confirm { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 10px 12px; margin: 8px 0; border-radius: 8px; border: 1px solid var(--error-color); }
  .confirm .buttons { display: flex; gap: 8px; }
  button.danger { background: var(--error-color); border-color: var(--error-color); color: var(--text-primary-color); }
  button.small { min-height: 32px; padding: 4px 10px; font-size: 0.85rem; }
  td.actions { white-space: nowrap; }
  tr.inactive td { color: var(--secondary-text-color); }
  .chip.off { opacity: 0.55; text-decoration: line-through; }
  .task-pick { max-height: 260px; overflow-y: auto; padding: 8px; border: 1px solid var(--divider-color); border-radius: 6px; }
  details.block summary { cursor: pointer; font-weight: 600; }
  ol.list li { margin-bottom: 4px; }
  label.check { display: inline-flex; flex-direction: row; align-items: center; gap: 4px; }
  td.center, th.center { text-align: center; }
  /* The score of a child (AP87): the level and the points next to its name. */
  .score { display: inline-flex; align-items: center; gap: 6px; margin-left: 8px; }
  .score .level { padding: 1px 8px; border-radius: 999px; background: var(--primary-color); color: var(--text-primary-color); font-size: 0.75rem; font-weight: 700; }
  .score .points { color: var(--secondary-text-color); font-size: 0.8rem; font-variant-numeric: tabular-nums; }
  /* The form of the children: the "Jetzt verbinden" button leads here (v0.18.8).
     The block is the target of the jump, so it is focusable, and a jump that
     cannot scroll marks it instead -- a click with no answer looked broken. */
  #rw-children { scroll-margin-top: 12px; }
  #rw-children:focus { outline: none; }
  /* One approver row of one parent account (v0.19.2): under the default, tight. */
  .approver-row { display: flex; align-items: center; gap: 6px; margin-top: 6px; font-size: 0.85rem; }
  .approver-row label { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .approver-row input { min-width: 120px; }
  #rw-children.mark { animation: rw-jump 1.6s ease-out 1; }
  @keyframes rw-jump {
    0%, 45% { border-color: var(--accent-color, var(--primary-color)); box-shadow: 0 0 0 3px var(--accent-color, var(--primary-color)); }
    100% { box-shadow: 0 1px 2px rgba(0,0,0,0.06); }
  }
  @media (prefers-reduced-motion: reduce) {
    #rw-children.mark { animation: none; border-color: var(--accent-color, var(--primary-color)); }
  }
`;
