import { useEffect, useMemo, useState } from 'react';
import { Language } from '../types/auth';
import { fetchVisibleLevels } from '../levelAccess';
import { JlptLevel } from '../types/lessons';
import { VocabularyItem, VocabularyLesson, VocabularyStatus } from '../types/vocabulary';
import { FlashcardSession } from './FlashcardsPage';

type VocabularyPageProps = { language: Language };
type View = { level: JlptLevel | null; lessonId: string | null };
type Labels = Record<string, string>;

const levels: JlptLevel[] = ['n5', 'n4', 'n3', 'n2', 'n1'];
const apiUrl = '/api/v1/vocabulary';

const copy: Record<Language, Labels> = {
  ru: { flashcards: 'Учить по карточкам', title: 'Слова', subtitle: 'Изучайте японские слова шаг за шагом', levelSub: 'Изучить японскую лексику', start: 'Начать', continue: 'Продолжить', back: 'Назад', search: 'Поиск по словам и урокам', all: 'Все', notStarted: 'Не начато', inProgress: 'В процессе', completed: 'Завершено', lesson: 'Урок', minutes: 'мин', words: 'слов', learned: 'Изучено', markLearned: 'Отметить как изученное', reveal: 'Показать перевод', hide: 'Скрыть перевод', review: 'Только неизученные', mark: 'Отметить урок завершённым', previous: 'Предыдущий урок', next: 'Следующий урок', error: 'Не удалось загрузить слова.', empty: 'Уроки не найдены', correct: 'Верно', incorrect: 'Неверно', exercise: 'Практика' },
  uz: { flashcards: 'Kartochkalar bilan o‘rganish', title: 'So‘zlar', subtitle: 'Yaponcha so‘zlarni bosqichma-bosqich o‘rganing', levelSub: 'Yaponcha lug‘atni o‘rganish', start: 'Boshlash', continue: 'Davom etish', back: 'Orqaga', search: 'So‘z va darslarni qidirish', all: 'Barchasi', notStarted: 'Boshlanmagan', inProgress: 'Jarayonda', completed: 'Tugallangan', lesson: 'Dars', minutes: 'daq', words: 'so‘z', learned: 'O‘rganildi', markLearned: 'O‘rganildi deb belgilash', reveal: 'Tarjimani ko‘rsatish', hide: 'Tarjimani yashirish', review: 'Faqat o‘rganilmaganlar', mark: 'Darsni tugallangan deb belgilash', previous: 'Oldingi dars', next: 'Keyingi dars', error: 'So‘zlarni yuklab bo‘lmadi.', empty: 'Darslar topilmadi', correct: 'To‘g‘ri', incorrect: 'Noto‘g‘ri', exercise: 'Mashq' },
  en: { flashcards: 'Study with flashcards', title: 'Vocabulary', subtitle: 'Learn Japanese words step by step', levelSub: 'Learn Japanese vocabulary', start: 'Start', continue: 'Continue', back: 'Back', search: 'Search words and lessons', all: 'All', notStarted: 'Not started', inProgress: 'In progress', completed: 'Completed', lesson: 'Lesson', minutes: 'min', words: 'words', learned: 'Learned', markLearned: 'Mark as learned', reveal: 'Show translation', hide: 'Hide translation', review: 'Unlearned only', mark: 'Mark lesson complete', previous: 'Previous lesson', next: 'Next lesson', error: 'Could not load vocabulary.', empty: 'No lessons found', correct: 'Correct', incorrect: 'Incorrect', exercise: 'Practice' },
  ja: { flashcards: 'カードで学ぶ', title: '単語', subtitle: '日本語の単語を一歩ずつ学びましょう', levelSub: '日本語の語彙を学ぶ', start: '開始', continue: '続ける', back: '戻る', search: '単語とレッスンを検索', all: 'すべて', notStarted: '未開始', inProgress: '進行中', completed: '完了', lesson: 'レッスン', minutes: '分', words: '単語', learned: '学習済み', markLearned: '覚えたにする', reveal: '訳を表示', hide: '訳を隠す', review: '未学習のみ', mark: 'レッスンを完了にする', previous: '前のレッスン', next: '次のレッスン', error: '単語を読み込めませんでした。', empty: 'レッスンが見つかりません', correct: '正解', incorrect: '不正解', exercise: '練習' },
};

const levelSubtitles: Record<Language, Record<JlptLevel, string>> = {
  ru: { n5: 'Начните изучение', n4: 'Расширяйте словарный запас', n3: 'Увеличивайте словарный запас', n2: 'Развивайте продвинутую лексику', n1: 'Освойте сложную лексику' },
  uz: { n5: 'O‘rganishni boshlang', n4: 'Lug‘atni kengaytiring', n3: 'So‘z boyligini oshiring', n2: 'Murakkab so‘zlarni o‘rganing', n1: 'Yuqori darajani egallang' },
  en: { n5: 'Start learning', n4: 'Explore vocabulary', n3: 'Expand your vocabulary', n2: 'Build advanced vocabulary', n1: 'Master advanced vocabulary' },
  ja: { n5: '学習を始める', n4: '語彙を広げる', n3: '語彙力を伸ばす', n2: '高度な語彙を学ぶ', n1: '上級語彙を身につける' },
};

function statusLabel(status: VocabularyStatus, labels: Labels) {
  return status === 'completed' ? labels.completed : status === 'in_progress' ? labels.inProgress : labels.notStarted;
}

export function VocabularyPage({ language }: VocabularyPageProps) {
  const [visibleLevels, setVisibleLevels] = useState<string[]>(['n5']);
  useEffect(() => { fetchVisibleLevels().then(setVisibleLevels); }, []);
  const labels = copy[language];
  const [lessons, setLessons] = useState<VocabularyLesson[]>([]);
  const [detail, setDetail] = useState<VocabularyLesson | null>(null);
  const [view, setView] = useState<View>({ level: null, lessonId: null });
  const [studyingCards, setStudyingCards] = useState(false);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<'all' | VocabularyStatus>('all');
  const [reviewOnly, setReviewOnly] = useState(false);
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    setError('');
    fetch(apiUrl, { signal: controller.signal })
      .then((response) => { if (!response.ok) throw new Error(labels.error); return response.json() as Promise<VocabularyLesson[]>; })
      .then(setLessons)
      .catch((requestError: Error) => { if (requestError.name !== 'AbortError') setError(labels.error); })
      .finally(() => setIsLoading(false));
    return () => controller.abort();
  }, [labels.error]);

  useEffect(() => {
    if (!view.lessonId) { setDetail(null); return; }
    const controller = new AbortController();
    fetch(`${apiUrl}/${view.lessonId}`, { signal: controller.signal })
      .then((response) => { if (!response.ok) throw new Error(labels.error); return response.json() as Promise<VocabularyLesson>; })
      .then(setDetail)
      .catch((requestError: Error) => {
        if (requestError.name === 'AbortError') return;
        setError(labels.error);
        setView((current) => ({ ...current, lessonId: null }));
      });
    return () => controller.abort();
  }, [labels.error, view.lessonId]);

  const levelLessons = lessons.filter((lesson) => lesson.jlpt_level === view.level);
  const visibleLessons = useMemo(() => levelLessons.filter((lesson) => {
    const query = search.trim().toLowerCase();
    return (!query || `${lesson.title} ${lesson.description}`.toLowerCase().includes(query)) && (status === 'all' || lesson.status === status) && (!reviewOnly || lesson.status !== 'completed');
  }), [levelLessons, reviewOnly, search, status]);

  const openLevel = (level: JlptLevel) => setView({ level, lessonId: null });
  const openLesson = (lessonId: string) => { setRevealed({}); setView((current) => ({ ...current, lessonId })); };
  const back = () => setView((current) => current.lessonId ? { ...current, lessonId: null } : { level: null, lessonId: null });

  const updateLessonStatus = async (lessonId: string, nextStatus: VocabularyStatus) => {
    try {
      const response = await fetch(`${apiUrl}/${lessonId}/progress`, { method: 'PATCH', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'fetch' }, body: JSON.stringify({ status: nextStatus }) });
      if (!response.ok) throw new Error(labels.error);
    } catch {
      setError(labels.error);
      return;
    }
    setLessons((current) => current.map((lesson) => lesson.id === lessonId ? { ...lesson, status: nextStatus } : lesson));
    setDetail((current) => current?.id === lessonId ? { ...current, status: nextStatus } : current);
  };

  const updateItemLearned = async (item: VocabularyItem) => {
    const learned = !item.learned;
    try {
      const response = await fetch(`${apiUrl}/items/${item.id}/progress`, { method: 'PATCH', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'fetch' }, body: JSON.stringify({ learned }) });
      if (!response.ok) throw new Error(labels.error);
    } catch {
      setError(labels.error);
      return;
    }
    if (!detail) return;
    setDetail({ ...detail, items: detail.items?.map((current) => current.id === item.id ? { ...current, learned } : current), learned_items: detail.learned_items + (learned ? 1 : -1) });
  };

  if (detail && view.lessonId && studyingCards) {
    return <FlashcardSession language={language} deckType="vocabulary" deckId={detail.id} onExit={() => {
      setStudyingCards(false);
      // reload the lesson: words answered "Oson" are now marked as learned
      fetch(`${apiUrl}/${detail.id}`).then((response) => response.ok ? response.json() as Promise<VocabularyLesson> : null).then((fresh) => { if (fresh) setDetail(fresh); }).catch(() => undefined);
    }} />;
  }

  if (detail && view.lessonId) {
    const ordered = [...levelLessons].sort((a, b) => a.lesson_number - b.lesson_number);
    const index = ordered.findIndex((lesson) => lesson.id === detail.id);
    return <section className="vocabulary-page vocabulary-detail-page">
      <button type="button" className="lessons-back-button" onClick={back}>← {labels.back}</button>
      {!!detail.items?.length && <button type="button" className="primary-button compact flash-start-button" onClick={() => setStudyingCards(true)}>🃏 {labels.flashcards}</button>}
      <div className="vocabulary-detail-heading"><p className="lessons-eyebrow">JLPT {detail.jlpt_level.toUpperCase()} · {labels.lesson} {detail.lesson_number}</p><h2>{detail.title}</h2><p>{detail.description}</p><div className="vocabulary-progress-line"><span>{detail.learned_items}/{detail.total_items} {labels.learned}</span><div className="progress-track"><span style={{ width: `${detail.total_items ? detail.learned_items / detail.total_items * 100 : 0}%` }} /></div></div></div>
      <div className="vocabulary-item-grid">{detail.items?.map((item) => <article className={`vocabulary-item-card ${item.learned ? 'learned' : ''}`} key={item.id}><div className="vocabulary-word-row"><h3>{item.japanese}</h3><button type="button" className="learned-toggle" onClick={() => updateItemLearned(item)}>{item.learned ? labels.learned : labels.markLearned}</button></div><p className="vocabulary-reading">{item.hiragana}{item.romaji && ` · ${item.romaji}`}</p><div className="vocabulary-meaning"><strong>{revealed[item.id] ? item.meaning : '••••••'}</strong><button type="button" className="text-button" onClick={() => setRevealed((current) => ({ ...current, [item.id]: !current[item.id] }))}>{revealed[item.id] ? labels.hide : labels.reveal}</button></div><p>{item.usage}</p><div className="vocabulary-example"><strong>{item.example}</strong><span>{item.example_reading}</span>{item.example_romaji && <span>{item.example_romaji}</span>}{revealed[item.id] && <p>{item.example_translation}</p>}</div></article>)}</div>
      {detail.items && detail.items.length > 0 && <VocabularyExercise items={detail.items} labels={labels} />}
      <div className="lesson-navigation"><button type="button" className="secondary-button" disabled={index <= 0} onClick={() => index > 0 && openLesson(ordered[index - 1].id)}>{labels.previous}</button><button type="button" className="primary-button compact" onClick={() => updateLessonStatus(detail.id, 'completed')}>{detail.status === 'completed' ? labels.completed : labels.mark}</button><button type="button" className="primary-button compact" disabled={index === ordered.length - 1} onClick={() => index < ordered.length - 1 && openLesson(ordered[index + 1].id)}>{labels.next}</button></div>
    </section>;
  }

  if (view.level) {
    return <section className="vocabulary-page"><div className="lessons-heading"><div><p className="lessons-eyebrow">So‘zlar · JLPT {view.level.toUpperCase()}</p><h2>JLPT {view.level.toUpperCase()} — Yaponcha so‘zlar</h2><p>{view.level.toUpperCase()} darajasidagi yaponcha so‘zlarni bosqichma-bosqich o‘rganing.</p></div><button type="button" className="secondary-button" onClick={back}>← {labels.back}</button></div><div className="vocabulary-toolbar"><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder={labels.search} aria-label={labels.search} /><select value={status} onChange={(event) => setStatus(event.target.value as typeof status)} aria-label="Status filter"><option value="all">{labels.all}</option><option value="not_started">{labels.notStarted}</option><option value="in_progress">{labels.inProgress}</option><option value="completed">{labels.completed}</option></select><label className="review-toggle"><input type="checkbox" checked={reviewOnly} onChange={(event) => setReviewOnly(event.target.checked)} /> {labels.review}</label></div>{isLoading && <p className="lessons-state">Loading...</p>}{error && <p className="lessons-state error">{error}</p>}{!isLoading && !error && !visibleLessons.length && <p className="lessons-state">{labels.empty}</p>}<div className="vocabulary-lesson-list">{visibleLessons.map((lesson) => <article className="vocabulary-lesson-row" key={lesson.id}><div className="lesson-card-number">{String(lesson.lesson_number).padStart(2, '0')}</div><div className="lesson-card-body"><span className={`status-badge ${lesson.status}`}>{statusLabel(lesson.status, labels)}</span><h3>{lesson.title}</h3><p>{lesson.description}</p><small>{lesson.total_items} {labels.words} · {lesson.estimated_duration} {labels.minutes}</small></div><button type="button" className="secondary-button" onClick={() => openLesson(lesson.id)}>{lesson.status === 'not_started' ? labels.start : labels.continue}</button></article>)}</div></section>;
  }

  return <section className="vocabulary-page"><div className="lessons-heading"><div><p className="lessons-eyebrow">VOCABULARY · SO‘ZLAR</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div>{isLoading && <p className="lessons-state">Loading...</p>}{error && <p className="lessons-state error">{error}</p>}<div className="vocabulary-level-grid">{levels.filter((level) => visibleLevels.includes(level)).map((level) => <button type="button" className="jlpt-level-card" key={level} onClick={() => openLevel(level)}><span>JLPT {level.toUpperCase()}</span><strong>{levelSubtitles[language][level]}</strong><b>→</b></button>)}</div></section>;
}

function VocabularyExercise({ items, labels }: { items: VocabularyItem[]; labels: Labels }) {
  const [selected, setSelected] = useState('');
  const target = items[0];
  const options = items.slice(0, 3).map((item) => item.meaning);
  return <div className="vocabulary-exercise"><h3>{labels.exercise}</h3><p>{target.japanese} — {labels.reveal}</p><div>{options.map((option) => <button type="button" key={option} className={selected === option ? 'selected' : ''} onClick={() => setSelected(option)}>{option}</button>)}</div>{selected && <small className={selected === target.meaning ? 'correct' : 'incorrect'}>{selected === target.meaning ? labels.correct : labels.incorrect}</small>}</div>;
}
