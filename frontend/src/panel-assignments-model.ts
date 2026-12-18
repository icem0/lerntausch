/**
 * The assignments page of the panel, as data (v0.20.0).
 *
 * An assignment says **who** gets which exercise, **when** (a date window),
 * **what for** (a reward) and **how good** it has to be (the pass grade). The
 * exercise itself only says which tasks it draws and how many.
 *
 * This module turns the document into the rows the page shows; it is pure, so
 * it is tested without a browser.
 */

import type { PanelDocument } from "./panel-model";

/** One assignment of the entry (v0.20.0), as the document holds it. */
export interface PanelAssignment {
  assignment_id?: string;
  exercise_id?: string;
  child_id?: string;
  reward?: string;
  /** The grade the run has to reach to pass (1 = best, 6 = worst). */
  pass_grade?: number;
  start_date?: string;
  end_date?: string;
  enabled?: boolean;
}

/** One assignment as the page shows and edits it. */
export interface AssignmentItem {
  id: string;
  exerciseId: string;
  childId: string;
  reward: string;
  /** The grade the exercise has to reach (1 = best, 6 = worst) to pass. */
  passGrade: number;
  startDate: string;
  endDate: string;
  enabled: boolean;
}

/** One exercise of the entry, as the assignment form picks it. */
export interface AssignmentExercise {
  id: string;
  name: string;
}

/** One child of the entry, as the assignment form picks it. */
export interface AssignmentChild {
  id: string;
  name: string;
}

/** The subject grades of a child (v0.20.0): the average of its finished runs. */
export interface SubjectGrade {
  subject: string;
  grade: number;
}

/** Everything the assignments page reads from the document. */
export interface AssignmentPage {
  items: AssignmentItem[];
  exercises: AssignmentExercise[];
  children: AssignmentChild[];
  /** The names of the rewards an assignment can give. */
  rewards: string[];
  /** The subject grades of every child, by the id of the child. */
  grades: Record<string, SubjectGrade[]>;
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

function count(value: unknown, fallback = 0): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function item(one: PanelAssignment): AssignmentItem {
  return {
    id: text(one.assignment_id),
    exerciseId: text(one.exercise_id),
    childId: text(one.child_id),
    reward: text(one.reward),
    passGrade: count(one.pass_grade, 3),
    startDate: text(one.start_date),
    endDate: text(one.end_date),
    enabled: one.enabled !== false,
  };
}

/** Resolve the assignments page from the document. */
export function resolveAssignmentPage(document?: PanelDocument): AssignmentPage {
  const items = (Array.isArray(document?.assignments) ? document.assignments : []).map(item);
  const exercises = (Array.isArray(document?.exercises) ? document.exercises : []).map((one) => ({
    id: text(one.exercise_id),
    name: text(one.name) || text(one.exercise_id),
  }));
  const children = (Array.isArray(document?.children) ? document.children : []).map((one) => ({
    id: text(one.child_id),
    name: text(one.name) || text(one.child_id),
  }));
  const grades: Record<string, SubjectGrade[]> = {};
  for (const child of Array.isArray(document?.children) ? document.children : []) {
    const id = text(child.child_id);
    const own = child.subject_grades ?? {};
    grades[id] = Object.entries(own).map(([subject, value]) => ({
      subject,
      grade: count(value),
    }));
  }
  return {
    items,
    exercises,
    children,
    rewards: (Array.isArray(document?.reward_defs) ? document.reward_defs : [])
      .map((one) => text(one))
      .filter((one) => one !== ""),
    grades,
  };
}

/** The name of an exercise, as the page shows it. */
export function exerciseName(page: AssignmentPage, exerciseId: string): string {
  return page.exercises.find((one) => one.id === exerciseId)?.name ?? exerciseId;
}

/** The name of a child, as the page shows it. */
export function childName(page: AssignmentPage, childId: string): string {
  return page.children.find((one) => one.id === childId)?.name ?? childId;
}
