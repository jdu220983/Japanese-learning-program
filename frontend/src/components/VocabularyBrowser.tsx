import { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { Language } from '../types/auth';
import { Textbook, TextbookLesson } from '../types/flashcards';
import { VocabularyItem, VocabularyLesson } from '../types/vocabulary';
import { FlashcardSession } from './FlashcardsPage';

const LEVELS = ['n5', 'n4', 'n3', 'n2', 'n1'];

const copy: Record<Language, Record<string, string>> = {
  uz: {
    eyebrow: 'SO‘ZLAR · 単語', title: 'So‘zlar', subtitle: 'Darslik va darslar bo‘yicha so‘z boyligi', back: 'Orqaga', lesson: 'dars', lessons: 'dars',
    words: 'so‘z', learned: 'o‘rganildi', empty: 'Bo‘sh', filling: 'To‘ldirilmoqda', complete: 'To‘liq', of: 'dan', noLessons: 'Bu darajada hali darsliklar yo‘q.',
    study: 'Kartochkalar bilan o‘rganish', reveal: 'Ko‘rsatish', hide: 'Yashirish', markLearned: 'O‘rganildi deb belgilash', isLearned: 'O‘rganildi',
    emptyLesson: 'Bu darsga hali so‘zlar kiritilmagan.', incomplete: 'Diqqat: bu dars hali to‘liq kiritilmagan — ro‘yxat to‘liq emas.',
    markLesson: 'Darsni tugallangan deb belgilash', lessonDone: 'Dars tugallangan', topics: 'Mavzular', error: 'So‘zlarni yuklab bo‘lmadi.', example: 'Misol',
  },
  ru: {
    eyebrow: 'СЛОВА · 単語', title: 'Слова', subtitle: 'Лексика по учебникам и урокам', back: 'Назад', lesson: 'урок', lessons: 'уроков',
    words: 'слов', learned: 'изучено', empty: 'Пусто', filling: 'Заполняется', complete: 'Полный', of: 'из', noLessons: 'Для этого уровня учебников пока нет.',
    study: 'Учить по карточкам', reveal: 'Показать', hide: 'Скрыть', markLearned: 'Отметить как изученное', isLearned: 'Изучено',
    emptyLesson: 'В этот урок ещё не добавлены слова.', incomplete: 'Внимание: урок заполнен не полностью — список неполный.',
    markLesson: 'Отметить урок завершённым', lessonDone: 'Урок завершён', topics: 'Темы (Mavzular)', error: 'Не удалось загрузить слова.', example: 'Пример',
  },
  en: {
    eyebrow: 'VOCABULARY · 単語', title: 'Vocabulary', subtitle: 'Words by textbook and lesson', back: 'Back', lesson: 'lesson', lessons: 'lessons',
    words: 'words', learned: 'learned', empty: 'Empty', filling: 'Being filled', complete: 'Complete', of: 'of', noLessons: 'No textbooks for this level yet.',
    study: 'Study with flashcards', reveal: 'Show', hide: 'Hide', markLearned: 'Mark as learned', isLearned: 'Learned',
    emptyLesson: 'No words have been added to this lesson yet.', incomplete: 'Note: this lesson is not fully entered yet — the list is incomplete.',
    markLesson: 'Mark lesson complete', lessonDone: 'Lesson completed', topics: 'Topics (Mavzular)', error: 'Could not load the vocabulary.', example: 'Example',
  },
  ja: {
    eyebrow: '単語', title: '単語', subtitle: '教科書・課ごとの語彙', back: '戻る', lesson: '課', lessons: '課',
    words: '語', learned: '習得', empty: '空', filling: '入力中', complete: '完成', of: '/', noLessons: 'このレベルの教科書はまだありません。',
    study: 'カードで学ぶ', reveal: '表示', hide: '隠す', markLearned: '覚えたにする', isLearned: '覚えた',
    emptyLesson: 'この課にはまだ単語がありません。', incomplete: '注意：この課はまだすべて入力されていません。',
    markLesson: '課を完了にする', lessonDone: '完了', topics: 'テーマ別（Mavzular）', error: '単語を読み込めません。', example: '例文',
  },
};

function lessonName(lesson: { lesson_number: number; title: string }, book: Textbook, labels: Record<string, string>, language: Language) {
  if (book.kind === 'topics') return lesson.title;
  return language === 'uz' ? `${lesson.lesson_number}-dars` : language === 'ja' ? `第${lesson.lesson_number}課` : language === 'ru' ? `Урок ${lesson.lesson_number}` : `Lesson ${lesson.lesson_number}`;
}

function StateBadge({ lesson, labels }: { lesson: TextbookLesson; labels: Record<string, string> }) {
  if (!lesson.word_count) return <span className="fill-badge empty">{labels.empty}</span>;
  if (!lesson.complete) return <span className="fill-badge filling">{labels.filling}</span>;
  return <span className="fill-badge complete">✓ {labels.complete}</span>;
}

export function VocabularyBrowser({ language }: { language: Language }) {
  const labels = copy[language];
  const [level, setLevel] = useState('n5');
  const [books, setBooks] = useState<Textbook[] | null>(null);
  const [bookId, setBookId] = useState<string | null>(null);
  const [lessonId, setLessonId] = useState<string | null>(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    apiFetch<Textbook[]>(`/api/v1/textbooks?level=${level}`).then(setBooks).catch(() => setError(labels.error));
  }, [level, labels.error]);
  useEffect(() => { setBooks(null); load(); }, [load]);

  const book = books?.find((item) => item.id === bookId) ?? null;
  const lesson = book?.lessons.find((item) => item.id === lessonId) ?? null;

  if (book && lesson) {
    return <LessonWords language={language} labels={labels} book={book} lesson={lesson}
      onBack={() => { setLessonId(null); load(); }}
      onOpen={(id) => setLessonId(id)} />;
  }

  if (book) {
    return (
      <section className="vocab-browser">
        <button type="button" className="lessons-back-button" onClick={() => setBookId(null)}>← {labels.back}</button>
        <div className="lessons-heading"><div><p className="lessons-eyebrow">JLPT {book.jlpt_level.toUpperCase()}</p>
          <h2>{book.kind === 'topics' ? labels.topics : book.title}</h2><p>{book.lessons.length} {labels.lessons} · {book.word_count} {labels.words}</p></div></div>
        <div className="vocab-lesson-grid">
          {book.lessons.map((item) => (
            <button key={item.id} type="button" className={`vocab-lesson-card ${item.word_count ? '' : 'is-empty'}`} onClick={() => setLessonId(item.id)}>
              <span className="vocab-lesson-number">{book.kind === 'topics' ? '単' : item.lesson_number}</span>
              <span className="vocab-lesson-body">
                <strong>{lessonName(item, book, labels, language)}</strong>
                <small>{item.word_count} {labels.words}{item.word_count ? ` · ${item.learned} ${labels.learned}` : ''}</small>
                {!!item.word_count && <span className="progress-track"><span style={{ width: `${(item.learned / item.word_count) * 100}%` }} /></span>}
              </span>
              <StateBadge lesson={item} labels={labels} />
            </button>
          ))}
        </div>
      </section>
    );
  }

  return (
    <section className="vocab-browser">
      <div className="lessons-heading"><div><p className="lessons-eyebrow">{labels.eyebrow}</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div>
      <div className="level-filter" role="tablist">
        {LEVELS.map((code) => (
          <button key={code} type="button" role="tab" aria-selected={level === code} className={level === code ? 'tab-button active' : 'tab-button'}
            onClick={() => setLevel(code)}>JLPT {code.toUpperCase()}</button>
        ))}
      </div>
      {error && <p className="lessons-state error">{error}</p>}
      {books === null ? <p className="lessons-state">Loading…</p> : !books.length ? <p className="lessons-state">{labels.noLessons}</p> : (
        <div className="textbook-grid">
          {books.map((item) => {
            const filled = item.lessons.filter((l) => l.word_count > 0).length;
            const complete = item.lessons.filter((l) => l.complete).length;
            const learned = item.lessons.reduce((sum, l) => sum + l.learned, 0);
            return (
              <button key={item.id} type="button" className={`textbook-card textbook-card--${item.kind}`} onClick={() => setBookId(item.id)}>
                <span className="textbook-cover" aria-hidden="true">{item.kind === 'topics' ? '話' : '本'}</span>
                <span className="textbook-body">
                  <span className="jlpt-badge">JLPT {item.jlpt_level.toUpperCase()}</span>
                  <strong>{item.kind === 'topics' ? labels.topics : item.title}</strong>
                  <small>{item.lessons.length} {labels.lessons} · {item.word_count} {labels.words} · {learned} {labels.learned}</small>
                  <small>{labels.complete}: {complete}/{item.lessons.length} · {labels.filling}: {filled - complete}</small>
                </span>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}

function LessonWords({ language, labels, book, lesson, onBack, onOpen }: {
  language: Language; labels: Record<string, string>; book: Textbook; lesson: TextbookLesson; onBack: () => void; onOpen: (id: string) => void;
}) {
  const [detail, setDetail] = useState<VocabularyLesson | null>(null);
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});
  const [studying, setStudying] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    apiFetch<VocabularyLesson>(`/api/v1/vocabulary/${encodeURIComponent(lesson.id)}`).then(setDetail).catch(() => setError(labels.error));
  }, [lesson.id, labels.error]);
  useEffect(() => { setDetail(null); setRevealed({}); load(); }, [load]);

  const toggleLearned = async (item: VocabularyItem) => {
    try {
      await apiFetch(`/api/v1/vocabulary/items/${encodeURIComponent(item.id)}/progress`, { method: 'PATCH', json: { learned: !item.learned } });
      load();
    } catch { setError(labels.error); }
  };
  const markLesson = async () => {
    try {
      await apiFetch(`/api/v1/vocabulary/${encodeURIComponent(lesson.id)}/progress`, { method: 'PATCH', json: { status: 'completed' } });
      load();
    } catch { setError(labels.error); }
  };

  if (studying) return <FlashcardSession language={language} deckType="vocabulary" deckId={lesson.id} onExit={() => { setStudying(false); load(); }} />;

  const index = book.lessons.findIndex((item) => item.id === lesson.id);
  const previous = book.lessons[index - 1];
  const next = book.lessons[index + 1];
  const items = detail?.items ?? [];
  return (
    <section className="vocab-browser">
      <button type="button" className="lessons-back-button" onClick={onBack}>← {labels.back}</button>
      <header className="vocab-lesson-header">
        <div>
          <p className="lessons-eyebrow">JLPT {book.jlpt_level.toUpperCase()} · {book.kind === 'topics' ? labels.topics : book.title}</p>
          <h2>{lessonName(lesson, book, labels, language)}</h2>
          <p>{items.length} {labels.words} · {detail?.learned_items ?? 0} {labels.learned} <StateBadge lesson={{ ...lesson, word_count: items.length }} labels={labels} /></p>
          {!!items.length && <div className="progress-track"><span style={{ width: `${((detail?.learned_items ?? 0) / items.length) * 100}%` }} /></div>}
        </div>
        {!!items.length && <button type="button" className="primary-button compact" onClick={() => setStudying(true)}>🃏 {labels.study} ({items.length})</button>}
      </header>
      {error && <p className="lessons-state error">{error}</p>}
      {detail && !items.length && <p className="lessons-state">{labels.emptyLesson}</p>}
      {!!items.length && !lesson.complete && <p className="incomplete-note">{labels.incomplete}</p>}
      <ol className="word-list">
        {items.map((item) => (
          <li key={item.id} className={`word-row ${item.learned ? 'learned' : ''}`}>
            <div className="word-main">
              <strong lang="ja">{item.japanese}</strong>
              <span lang="ja">{item.hiragana}{item.romaji && <em> · {item.romaji}</em>}</span>
            </div>
            <div className="word-meaning">
              {revealed[item.id] ? <span>{item.meaning}</span> : <span className="word-hidden">••••••</span>}
              <button type="button" className="text-button" onClick={() => setRevealed((current) => ({ ...current, [item.id]: !current[item.id] }))}>
                {revealed[item.id] ? labels.hide : labels.reveal}
              </button>
            </div>
            {item.example && (
              <div className="word-example">
                <span lang="ja">{item.example}</span>
                {item.example_reading && <small lang="ja">{item.example_reading}</small>}
                {revealed[item.id] && item.example_translation && <small className="word-example-translation">{item.example_translation}</small>}
              </div>
            )}
            <button type="button" className={`learned-toggle ${item.learned ? 'on' : ''}`} onClick={() => void toggleLearned(item)}>
              {item.learned ? `✓ ${labels.isLearned}` : labels.markLearned}
            </button>
          </li>
        ))}
      </ol>
      <div className="lesson-navigation">
        <button type="button" className="secondary-button" disabled={!previous} onClick={() => previous && onOpen(previous.id)}>← {previous ? lessonName(previous, book, labels, language) : ''}</button>
        {!!items.length && <button type="button" className="primary-button compact" disabled={detail?.status === 'completed'} onClick={() => void markLesson()}>
          {detail?.status === 'completed' ? labels.lessonDone : labels.markLesson}</button>}
        <button type="button" className="secondary-button" disabled={!next} onClick={() => next && onOpen(next.id)}>{next ? lessonName(next, book, labels, language) : ''} →</button>
      </div>
    </section>
  );
}
