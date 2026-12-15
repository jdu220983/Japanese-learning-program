import { useEffect, useMemo, useState } from 'react';
import { Language } from '../types/auth';
import { fetchVisibleLevels } from '../levelAccess';
import { JlptLevel, Lesson, LessonCategory } from '../types/lessons';
import { KanjiPage } from './KanjiPage';
import { KanaPage } from './KanaPage';

type LessonsPageProps = { language: Language };
type View = { category: LessonCategory | null; level: JlptLevel | null; lessonId: string | null };

type Labels = {
  title: string;
  subtitle: string;
  grammar: string;
  kanji: string;
  grammarSubtitle: string;
  kanjiSubtitle: string;
  grammarAction: string;
  kanjiAction: string;
  kana: string;
  kanaSubtitle: string;
  kanaAction: string;
  back: string;
  search: string;
  lesson: string;
  minutes: string;
  start: string;
  continue: string;
  completed: string;
  inProgress: string;
  notStarted: string;
  previous: string;
  next: string;
  mark: string;
  error: string;
  empty: string;
};

const levels: JlptLevel[] = ['n5', 'n4', 'n3', 'n2', 'n1'];
const apiUrl = '/api/v1/lessons';

const copy: Record<Language, Labels> = {
  ru: { kana: 'Алфавит (仮名)', kanaSubtitle: 'Хирагана и катакана: каждый знак и его чтение.', kanaAction: 'Учить алфавит', title: 'Уроки', subtitle: 'Изучайте японский шаг за шагом', grammar: 'Грамматика (文法)', kanji: 'Кандзи (漢字)', grammarSubtitle: 'Изучайте японскую грамматику шаг за шагом.', kanjiSubtitle: 'Изучайте японские кандзи шаг за шагом.', grammarAction: 'Изучать грамматику', kanjiAction: 'Изучать кандзи', back: 'Назад', search: 'Поиск уроков', lesson: 'Урок', minutes: 'мин', start: 'Начать', continue: 'Продолжить', completed: 'Завершено', inProgress: 'В процессе', notStarted: 'Не начато', previous: 'Предыдущий урок', next: 'Следующий урок', mark: 'Отметить завершённым', error: 'Не удалось загрузить уроки.', empty: 'Уроки не найдены' },
  uz: { kana: 'Alifbo (仮名)', kanaSubtitle: 'Hiragana va katakana: har bir belgi va uning o‘qilishi.', kanaAction: 'Alifboni o‘rganish', title: 'Darslar', subtitle: 'Yapon tilini bosqichma-bosqich o‘rganing', grammar: 'Grammatika (文法)', kanji: 'Kanji (漢字)', grammarSubtitle: 'Yapon grammatikasini bosqichma-bosqich o‘rganing.', kanjiSubtitle: 'Yapon kanjilarini bosqichma-bosqich o‘rganing.', grammarAction: 'Grammatikani o‘rganish', kanjiAction: 'Kanjini o‘rganish', back: 'Orqaga', search: 'Darslarni qidirish', lesson: 'Dars', minutes: 'daq', start: 'Boshlash', continue: 'Davom etish', completed: 'Tugallangan', inProgress: 'Jarayonda', notStarted: 'Boshlanmagan', previous: 'Oldingi dars', next: 'Keyingi dars', mark: 'Tugallangan deb belgilash', error: 'Darslarni yuklab bo‘lmadi.', empty: 'Darslar topilmadi' },
  en: { kana: 'Alphabet (仮名)', kanaSubtitle: 'Hiragana and katakana: every character and its reading.', kanaAction: 'Learn the alphabet', title: 'Lessons', subtitle: 'Learn Japanese step by step', grammar: 'Grammar (文法)', kanji: 'Kanji (漢字)', grammarSubtitle: 'Learn Japanese grammar step by step.', kanjiSubtitle: 'Learn Japanese kanji step by step.', grammarAction: 'Learn grammar', kanjiAction: 'Learn kanji', back: 'Back', search: 'Search lessons', lesson: 'Lesson', minutes: 'min', start: 'Start', continue: 'Continue', completed: 'Completed', inProgress: 'In progress', notStarted: 'Not started', previous: 'Previous lesson', next: 'Next lesson', mark: 'Mark as completed', error: 'Could not load lessons.', empty: 'No lessons found' },
  ja: { kana: '仮名 (Kana)', kanaSubtitle: 'ひらがなとカタカナ：一つずつの文字と読み方。', kanaAction: '五十音を学ぶ', title: 'レッスン', subtitle: '一歩ずつ日本語を学びましょう', grammar: '文法 (Grammar)', kanji: '漢字 (Kanji)', grammarSubtitle: '日本語の文法を一歩ずつ学びましょう。', kanjiSubtitle: '日本語の漢字を一歩ずつ学びましょう。', grammarAction: '文法を学ぶ', kanjiAction: '漢字を学ぶ', back: '戻る', search: 'レッスンを検索', lesson: 'レッスン', minutes: '分', start: '開始', continue: '続ける', completed: '完了', inProgress: '進行中', notStarted: '未開始', previous: '前のレッスン', next: '次のレッスン', mark: '完了としてマーク', error: 'レッスンを読み込めませんでした。', empty: 'レッスンが見つかりません' },
};

function levelLabel(level: JlptLevel) {
  return `JLPT ${level.toUpperCase()}`;
}

function statusLabel(status: Lesson['status'], labels: Labels) {
  if (status === 'completed') return labels.completed;
  if (status === 'in_progress') return labels.inProgress;
  return labels.notStarted;
}

export function LessonsPage({ language }: LessonsPageProps) {
  const [visibleLevels, setVisibleLevels] = useState<string[]>(['n5']);
  useEffect(() => { fetchVisibleLevels().then(setVisibleLevels); }, []);
  const labels = copy[language];
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [view, setView] = useState<View>({ category: null, level: null, lessonId: null });
  const [search, setSearch] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    setError('');
    fetch(apiUrl, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(labels.error);
        return response.json() as Promise<Lesson[]>;
      })
      .then(setLessons)
      .catch((requestError: Error) => {
        if (requestError.name !== 'AbortError') setError(labels.error);
      })
      .finally(() => setIsLoading(false));
    return () => controller.abort();
  }, [labels.error]);

  const selectedLesson = lessons.find((lesson) => lesson.id === view.lessonId);
  const categoryLessons = lessons
    .filter((lesson) => lesson.category === view.category && lesson.jlpt_level === view.level)
    .sort((left, right) => left.lesson_number - right.lesson_number);
  const selectedIndex = selectedLesson ? categoryLessons.findIndex((lesson) => lesson.id === selectedLesson.id) : -1;
  const filteredLessons = useMemo(() => categoryLessons.filter((lesson) => `${lesson.title} ${lesson.description}`.toLowerCase().includes(search.toLowerCase().trim())), [categoryLessons, search]);

  const openCategory = (category: LessonCategory) => setView({ category, level: null, lessonId: null });
  const openLevel = (level: JlptLevel) => setView((current) => ({ ...current, level, lessonId: null }));
  const goBack = () => setView((current) => current.lessonId ? { ...current, lessonId: null } : current.level ? { ...current, level: null } : { category: null, level: null, lessonId: null });

  const updateStatus = async (lesson: Lesson, status: Lesson['status']) => {
    try {
      const response = await fetch(`${apiUrl}/${lesson.id}/progress`, { method: 'PATCH', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'fetch' }, body: JSON.stringify({ status, last_position: lesson.last_position }) });
      if (!response.ok) throw new Error(labels.error);
    } catch {
      setError(labels.error);
      return;
    }
    setLessons((current) => current.map((item) => item.id === lesson.id ? { ...item, status } : item));
  };

  // Kana (hiragana, katakana) is one alphabet page; it is not tied to a JLPT level.
  if (view.category === 'kana') {
    return <KanaPage language={language} onBack={() => setView({ category: null, level: null, lessonId: null })} />;
  }

  // Kanji are organised by JLPT level only (no lessons): they have their own page.
  if (view.category === 'kanji') {
    return <KanjiPage language={language} onBack={() => setView({ category: null, level: null, lessonId: null })} />;
  }

  if (selectedLesson) {
    const nextLesson = categoryLessons[selectedIndex + 1];
    const previousLesson = categoryLessons[selectedIndex - 1];
    const content = selectedLesson.content;
    return <section className="lessons-page lesson-detail-page">
      <button type="button" className="lessons-back-button" onClick={goBack}>← {labels.back}</button>
      <div className="lesson-detail-header">
        <span className={`lesson-category-badge ${selectedLesson.category}`}>{selectedLesson.category === 'grammar' ? labels.grammar : labels.kanji}</span>
        <p>{levelLabel(selectedLesson.jlpt_level)} · {labels.lesson} {selectedLesson.lesson_number}</p>
        <h2>{selectedLesson.title}</h2>
        <p>{selectedLesson.description}</p>
      </div>
      <div className="lesson-content-panel">
        <div className="lesson-placeholder-symbol">{selectedLesson.category === 'kanji' ? '漢字' : '文法'}</div>
        <h3>{selectedLesson.category === 'kanji' ? labels.kanji : labels.grammar}</h3>
        {content.meaning && <div className="lesson-content-section"><h4>Meaning</h4><p>{content.meaning}</p></div>}
        {content.why && <div className="lesson-content-section"><h4>Why is it used?</h4><p>{content.why}</p></div>}
        {content.usage && <div className="lesson-content-section"><h4>When and where?</h4><ul>{content.usage.map((item) => <li key={item}>{item}</li>)}</ul></div>}
        {content.structure && <div className="lesson-content-section"><h4>Sentence structure</h4><code>{content.structure}</code></div>}
        {content.reading && <div className="lesson-content-section reading-grid"><h4>Reading and pronunciation</h4><span>{content.reading.japanese}</span><span>{content.reading.hiragana}</span><span>{content.reading.romaji}</span><p>{content.reading.pronunciation}</p></div>}
        {content.readings && <div className="lesson-content-section"><h4>Readings</h4><p>{content.readings}</p><p>Stroke count: {content.stroke_count ?? 'n/a'}</p></div>}
        {content.vocabulary && <div className="lesson-content-section"><h4>Vocabulary</h4><ul>{content.vocabulary.map((item) => <li key={item}>{item}</li>)}</ul></div>}
        {content.examples && <div className="lesson-content-section"><h4>Examples</h4>{content.examples.map((example) => <div className="example-row" key={example.japanese}><strong>{example.japanese}</strong><span>{example.hiragana}</span><span>{example.romaji}</span><p>{example.translation}</p><small>{example.note}</small></div>)}</div>}
        {content.mistakes && <div className="lesson-content-section"><h4>Common mistakes</h4><ul>{content.mistakes.map((item) => <li key={item}>{item}</li>)}</ul></div>}
        {content.practice && <div className="lesson-content-section"><h4>Practice</h4><p>{content.practice}</p></div>}
        {content.exercises && <LessonExercises exercises={content.exercises} />}
        <button type="button" className="primary-button compact" onClick={() => updateStatus(selectedLesson, 'completed')}>{selectedLesson.status === 'completed' ? labels.completed : labels.mark}</button>
      </div>
      <div className="lesson-navigation">
        <button type="button" className="secondary-button" disabled={!previousLesson} onClick={() => previousLesson && setView({ ...view, lessonId: previousLesson.id })}>{labels.previous}</button>
        <button type="button" className="primary-button compact" disabled={!nextLesson} onClick={() => nextLesson && setView({ ...view, lessonId: nextLesson.id })}>{labels.next}</button>
      </div>
    </section>;
  }

  if (view.category && view.level) {
    return <section className="lessons-page">
      <div className="lessons-heading">
        <div><p className="lessons-eyebrow">{view.category === 'grammar' ? labels.grammar : labels.kanji}</p><h2>{levelLabel(view.level)}</h2><p>{view.category === 'grammar' ? labels.grammarSubtitle : labels.kanjiSubtitle}</p></div>
        <button type="button" className="secondary-button" onClick={goBack}>← {labels.back}</button>
      </div>
      <div className="lessons-toolbar"><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder={labels.search} aria-label={labels.search} /></div>
      {isLoading && <p className="lessons-state">Loading lessons...</p>}
      {error && <p className="lessons-state error">{error}</p>}
      {!isLoading && !error && !filteredLessons.length && <p className="lessons-state">{labels.empty}</p>}
      <div className="lesson-columns single-category-column"><div className="lesson-category"><div className="lesson-category-heading"><h3>{view.category === 'grammar' ? labels.grammar : labels.kanji}</h3><span>{filteredLessons.length}</span></div>{filteredLessons.map((lesson) => <article className="lesson-card" key={lesson.id}><div className="lesson-card-number">{String(lesson.lesson_number).padStart(2, '0')}</div><div className="lesson-card-body"><span className={`status-badge ${lesson.status}`}>{statusLabel(lesson.status, labels)}</span><h4>{lesson.title}</h4><p>{lesson.description}</p><small>{lesson.estimated_duration} {labels.minutes}</small></div><button type="button" className="secondary-button" onClick={() => { setView({ ...view, lessonId: lesson.id }); updateStatus(lesson, 'in_progress'); }}>{lesson.status === 'not_started' ? labels.start : labels.continue}</button></article>)}</div></div>
    </section>;
  }

  if (view.category) {
    return <section className="lessons-page"><div className="lessons-heading"><div><p className="lessons-eyebrow">{view.category === 'grammar' ? labels.grammar : labels.kanji}</p><h2>{view.category === 'grammar' ? labels.grammarSubtitle : labels.kanjiSubtitle}</h2></div><button type="button" className="secondary-button" onClick={goBack}>← {labels.back}</button></div><div className="jlpt-level-grid">{levels.filter((level) => visibleLevels.includes(level)).map((level) => <button type="button" className="jlpt-level-card" key={level} onClick={() => openLevel(level)}><span>{levelLabel(level)}</span><strong>{view.category === 'grammar' ? labels.grammar : labels.kanji}</strong><b>→</b></button>)}</div></section>;
  }

  return <section className="lessons-page"><div className="lessons-heading"><div><p className="lessons-eyebrow">JLPT CURRICULUM</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div><div className="learning-track-grid"><article className="learning-track-card grammar-track"><div className="track-icon">文</div><div><h3>{labels.grammar}</h3><p>{labels.grammarSubtitle}</p></div><button type="button" className="primary-button compact" onClick={() => openCategory('grammar')}>{labels.grammarAction}</button></article><article className="learning-track-card kanji-track"><div className="track-icon">漢</div><div><h3>{labels.kanji}</h3><p>{labels.kanjiSubtitle}</p></div><button type="button" className="primary-button compact" onClick={() => openCategory('kanji')}>{labels.kanjiAction}</button></article><article className="learning-track-card kana-track"><div className="track-icon">あ</div><div><h3>{labels.kana}</h3><p>{labels.kanaSubtitle}</p></div><button type="button" className="primary-button compact" onClick={() => openCategory('kana')}>{labels.kanaAction}</button></article></div></section>;
}

function LessonExercises({ exercises }: { exercises: NonNullable<Lesson['content']['exercises']> }) {
  const [answers, setAnswers] = useState<Record<number, string>>({});
  return <div className="lesson-content-section exercise-list"><h4>Practice exercises</h4>{exercises.map((exercise, index) => <div className="exercise-item" key={exercise.question}><p>{exercise.question}</p><div>{exercise.options.map((option) => <button type="button" key={option} className={answers[index] === option ? 'selected' : ''} onClick={() => setAnswers((current) => ({ ...current, [index]: option }))}>{option}</button>)}</div>{answers[index] && <small className={answers[index] === exercise.answer ? 'correct' : 'incorrect'}>{answers[index] === exercise.answer ? 'Correct' : `Correct answer: ${exercise.answer}`}</small>}</div>)}</div>;
}
