import { JlptLevel } from './lessons';

export type ProgressMetric = { total: number; completed: number; percentage: number };
export type ProgressLevel = { level: JlptLevel; grammar: ProgressMetric; kanji: ProgressMetric; vocabulary: ProgressMetric };
export type ProgressActivity = { title: string; category: string; jlpt_level: JlptLevel; status: string; updated_at: string };

export type ProgressSnapshot = {
  overall: ProgressMetric;
  categories: { grammar: ProgressMetric; kanji: ProgressMetric; vocabulary: ProgressMetric };
  levels: ProgressLevel[];
  vocabulary: { learned: number; total: number };
  answers: { available: boolean; correct: number; incorrect: number; skipped: number; attempted: number; accuracy: number | null };
  study_time: { available: boolean; seconds: number; average_session_seconds: number | null };
  difficulty: { available: boolean; easy: number; medium: number; hard: number };
  activity: ProgressActivity[];
};
