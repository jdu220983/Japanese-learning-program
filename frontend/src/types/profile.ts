import { JlptLevel } from './lessons';

export type Metric = { completed: number; total: number; percentage: number };

export type LevelStats = {
  level: JlptLevel;
  words: Metric;
  kanji: Metric;
  grammar: Metric;
  vocabulary_lessons: Metric;
  lessons: Metric;
  tests: { passed: number; attempts: number; accuracy: number | null };
  study_seconds: number;
  overall: Metric;
  streak: number;
};

export type UserStats = {
  streak: number;
  study_seconds: number;
  accuracy: number | null;
  levels: LevelStats[];
  daily_activity: { date: string; events: number }[];
  today: { words_learned: number; cards_reviewed: number; lessons_completed: number; tests_completed: number; study_seconds: number };
  recent: { kind: string; title: string; jlpt_level: string; category: string; created_at: string }[];
};
