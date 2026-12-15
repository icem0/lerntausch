/**
 * The markup of the learning statistics (AP20).
 *
 * A pure function: it receives the already-counted statistics and returns the
 * HTML of the section, the way ``card-approvals-view.ts`` does for the
 * waiting answers. The numbers sit in a real table with column headers, so a
 * screen reader reads every cell with its column.
 */

import type { ChildStatistics, StatisticsView, Tally } from "./card-statistics";
import { type Strings, escapeHtml } from "./card-model";

/**
 * Render the section of the statistics.
 *
 * Nothing is rendered without a history: a child document carries none, and
 * a card that does not show the statistics says nothing about them either.
 */
export function renderStatistics(
  statistics: StatisticsView | undefined,
  strings: Strings,
  language?: string,
): string {
  if (!statistics || !statistics.present) return "";
  const head = `<div class="stats-head">${escapeHtml(strings.statistics)}</div>`;
  const withResults = statistics.children.some((row) => row.total.solved > 0 || row.open > 0);
  if (!withResults) {
    return `<div class="stats">${head}<div class="muted">${escapeHtml(
      strings.noStatistics,
    )}</div></div>`;
  }
  const columns = [
    strings.statChild,
    strings.statToday,
    strings.statWeek,
    strings.statTotal,
    strings.statRate,
    strings.statAttempts,
    strings.statOpen,
  ]
    .map((label) => `<th scope="col">${escapeHtml(label)}</th>`)
    .join("");
  const rows = statistics.children.map((row) => renderRow(row, language)).join("");
  return `<div class="stats">
      ${head}
      <table>
        <thead><tr>${columns}</tr></thead>
        <tbody>${rows}</tbody>
      </table>
      ${renderExerciseTable(statistics, strings)}
      <div class="stats-note">${escapeHtml(strings.statNote)}</div>
    </div>`;
}

/** The finished runs per exercise (v0.17.2); nothing without one. */
function renderExerciseTable(statistics: StatisticsView, strings: Strings): string {
  const rows = statistics.exercises ?? [];
  if (!rows.length) return "";
  const head = [strings.statExercise, strings.statPassed, strings.statFailed, strings.statExpired]
    .map((label) => `<th scope="col">${escapeHtml(label)}</th>`)
    .join("");
  const body = rows
    .map(
      (row) =>
        `<tr><th scope="row">${escapeHtml(row.name)}</th><td>${row.passed}</td><td>${row.failed}</td><td>${row.expired}</td></tr>`,
    )
    .join("");
  return `<table class="stats-exercises"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

/** Render the row of one child. */
function renderRow(row: ChildStatistics, language?: string): string {
  const cells = [
    tallyText(row.today),
    tallyText(row.week),
    tallyText(row.total),
    row.rate === undefined ? "–" : `${row.rate} %`,
    row.attempts === undefined ? "–" : formatNumber(row.attempts, language),
    String(row.open),
  ]
    .map((cell) => `<td>${escapeHtml(cell)}</td>`)
    .join("");
  return `<tr><th scope="row">${escapeHtml(row.name)}</th>${cells}</tr>`;
}

/** Return "correct/solved", or a dash when nothing was solved. */
function tallyText(tally: Tally): string {
  return tally.solved > 0 ? `${tally.correct}/${tally.solved}` : "–";
}

/** Format a number with one decimal in the language of the card. */
function formatNumber(value: number, language?: string): string {
  try {
    return value.toLocaleString(language, { maximumFractionDigits: 1 });
  } catch {
    return String(value);
  }
}
