export type LessonCategory = 'grammar' | 'kanji' | 'kana';
export type LessonStatus = 'not_started' | 'in_progress' | 'completed';
export type JlptLevel = 'n5' | 'n4' | 'n3' | 'n2' | 'n1';

export type Lesson = {
  id: string;
  jlpt_level: JlptLevel;
  lesson_number: number;
  category: LessonCategory;
  title: string;
  description: string;
  estimated_duration: number;
  status: LessonStatus;
  last_position: number;
  published: boolean;
  content: LessonContent;
};

export type LessonExample = {
  japanese: string;
  hiragana?: string;
  romaji?: string;
  translation: string;
  note?: string;
};

export type LessonExercise = {
  question: string;
  answer: string;
  options: string[];
};

export type LessonContent = {
  meaning?: string;
  why?: string;
  usage?: string[];
  structure?: string;
  reading?: {
    japanese: string;
    hiragana: string;
    romaji: string;
    pronunciation: string;
  };
  examples?: LessonExample[];
  mistakes?: string[];
  exercises?: LessonExercise[];
  readings?: string;
  stroke_count?: number;
  vocabulary?: string[];
  practice?: string;
};

export type LevelSummary = {
  id: JlptLevel;
  name: string;
  description: string;
};
