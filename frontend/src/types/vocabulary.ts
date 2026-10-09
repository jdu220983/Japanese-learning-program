import { JlptLevel } from './lessons';

export type VocabularyStatus = 'not_started' | 'in_progress' | 'completed';

export type VocabularyItem = {
  id: string;
  lesson_id: string;
  japanese: string;
  hiragana: string;
  romaji?: string;
  meaning: string;
  usage: string;
  example: string;
  example_reading: string;
  example_romaji?: string;
  example_translation: string;
  learned: boolean;
};

export type VocabularyLesson = {
  id: string;
  jlpt_level: JlptLevel;
  lesson_number: number;
  title: string;
  description: string;
  estimated_duration: number;
  published: boolean;
  status: VocabularyStatus;
  total_items: number;
  learned_items: number;
  items?: VocabularyItem[];
};
