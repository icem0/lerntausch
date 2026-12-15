/**
 * The card strings of the exercise line and the exercise statistics (v0.17.2).
 *
 * Kept apart from ``card-exercise.ts`` so that ``card-model.ts`` can merge
 * them into its fallback trees without an import cycle.
 */

/** The strings of the exercise line and the exercise statistics. */
export interface ExerciseCardStrings {
  exerciseProgress: string;
  exercisePassed: string;
  exerciseReward: string;
  exerciseFailed: string;
  exerciseRetry: string;
  exerciseExpired: string;
  statExercise: string;
  statPassed: string;
  statFailed: string;
  statExpired: string;
}

export const EXERCISE_CARD_DE: ExerciseCardStrings = {
  exerciseProgress: "%name%: %right% von %required% richtig, noch %left% Aufgaben",
  exercisePassed: "%name%: Geschafft!",
  exerciseReward: "Belohnung: %reward%",
  exerciseFailed: "%name%: Nicht geschafft.",
  exerciseRetry: "Neuer Anlauf ab %time%",
  exerciseExpired: "%name%: Zeit abgelaufen, die nächste Runde startet neu.",
  statExercise: "Übung",
  statPassed: "bestanden",
  statFailed: "nicht bestanden",
  statExpired: "verfallen",
};

export const EXERCISE_CARD_EN: ExerciseCardStrings = {
  exerciseProgress: "%name%: %right% of %required% right, %left% tasks to go",
  exercisePassed: "%name%: Done!",
  exerciseReward: "Reward: %reward%",
  exerciseFailed: "%name%: Not passed.",
  exerciseRetry: "New try from %time%",
  exerciseExpired: "%name%: time is up, the next round starts anew.",
  statExercise: "Exercise",
  statPassed: "passed",
  statFailed: "not passed",
  statExpired: "expired",
};

/** The names of these strings in the backend translations (``selector.card.options``). */
export const EXERCISE_CARD_NAMES: Record<keyof ExerciseCardStrings, string> = {
  exerciseProgress: "exercise_progress",
  exercisePassed: "exercise_passed",
  exerciseReward: "exercise_reward",
  exerciseFailed: "exercise_failed",
  exerciseRetry: "exercise_retry",
  exerciseExpired: "exercise_expired",
  statExercise: "stat_exercise",
  statPassed: "stat_passed",
  statFailed: "stat_failed",
  statExpired: "stat_expired",
};

