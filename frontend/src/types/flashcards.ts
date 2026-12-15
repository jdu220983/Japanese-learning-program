export type DeckType = 'vocabulary' | 'kanji' | 'kana';
export type Rating = 'easy' | 'hard' | 'again';

export type FlashCard = {
  id: string;
  type: DeckType;
  front: string;
  reading: string | null;
  romaji: string | null;
  meaning: string;
  usage?: string;
  onyomi?: string;
  kunyomi?: string;
  stroke_count?: number;
  example_word?: string;
  example_word_reading?: string;
  example_word_translation?: string;
  example: string;
  example_reading: string;
  example_romaji: string | null;
  example_translation: string;
  image_url: string | null;
  meaning_lang?: 'uz' | 'en';
  uz_verified?: boolean;
  examples?: KanjiExample[];
};

export type KanjiExample = { word: string; reading: string; meaning: string; lang: 'uz' | 'en' };

export type FlashSession = {
  id: number;
  deck_type: DeckType;
  deck_id: string;
  title: string;
  textbook?: string | null;
  lesson_number?: number;
  jlpt_level: string;
  status: 'active' | 'paused' | 'completed';
  total: number;
  learned: number;
  remaining: number;
  counts: Record<Rating, number>;
  seconds: number;
  current: FlashCard | null;
  summary: { reviews: number; first_try_easy: number; hardest: { id: string; front: string; again: number }[] } | null;
};

export type Deck = {
  deck_type: DeckType;
  deck_id: string;
  title: string;
  jlpt_level: string;
  lesson_number: number;
  total: number;
  mastered: number;
  open_session: { id: number; status: string; remaining: number; learned: number } | null;
  textbook_id: string | null;
  textbook: string | null;
  complete: boolean;
};

export type KanjiSummary = {
  id: string; character: string; meaning: string; meaning_lang: 'uz' | 'en'; uz_verified: boolean;
  onyomi: string; kunyomi: string; stroke_count: number; mastered: boolean; last_rating: string | null;
};

export type KanjiLevel = { level: string; total: number; mastered: number; uzbek: number; verified: number };

export type TextbookLesson = {
  id: string; lesson_number: number; title: string; description: string; word_count: number; learned: number;
  status: string; complete: boolean; expected_count: number | null;
};

export type Textbook = { id: string; title: string; jlpt_level: string; kind: 'textbook' | 'topics'; lessons: TextbookLesson[]; word_count: number };
