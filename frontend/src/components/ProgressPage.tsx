import { useEffect, useState, type CSSProperties, type ReactNode } from 'react';
import { Language } from '../types/auth';
import { ProgressSnapshot } from '../types/progress';

type ProgressPageProps = {
  language: Language;
  onNavigate: (section: 'lessons' | 'vocabulary') => void;
  embedded?: boolean;
};

const copy: Record<Language, Record<string, string>> = {
  ru: { title: 'Прогресс', subtitle: 'Ваши результаты изучения японского', overall: 'Общий прогресс', completed: 'Завершено', correct: 'Правильные ответы', incorrect: 'Неправильные ответы', skipped: 'Пропущенные вопросы', study: 'Время обучения', analytics: 'Аналитика', topic: 'Точность по темам', activity: 'Учебная активность', difficulty: 'Сложность упражнений', levels: 'Прогресс JLPT', recent: 'Последняя активность', empty: 'Здесь появятся ваши результаты после первых занятий.', unavailable: 'Недостаточно данных для расчёта.', lessons: 'уроков', words: 'слов', continue: 'Продолжить', grammar: 'Грамматика', kanji: 'Кандзи', vocabulary: 'Слова', start: 'Начать обучение' },
  uz: { title: 'Progress', subtitle: 'Yapon tilini o‘rganish natijalaringiz', overall: 'Umumiy progress', completed: 'Tugallangan', correct: 'To‘g‘ri javoblar', incorrect: 'Noto‘g‘ri javoblar', skipped: 'O‘tkazib yuborilganlar', study: 'O‘qish vaqti', analytics: 'Tahlil', topic: 'Mavzular bo‘yicha aniqlik', activity: 'O‘qish faolligi', difficulty: 'Mashq qiyinligi', levels: 'JLPT progressi', recent: 'So‘nggi faoliyat', empty: 'Birinchi darslardan keyin natijalaringiz shu yerda ko‘rinadi.', unavailable: 'Hisoblash uchun ma’lumot yetarli emas.', lessons: 'dars', words: 'so‘z', continue: 'Davom etish', grammar: 'Grammatika', kanji: 'Kanji', vocabulary: 'So‘zlar', start: 'O‘rganishni boshlash' },
  en: { title: 'Progress', subtitle: 'Your Japanese learning performance', overall: 'Overall progress', completed: 'Completed', correct: 'Correct answers', incorrect: 'Incorrect answers', skipped: 'Skipped questions', study: 'Study time', analytics: 'Performance analytics', topic: 'Accuracy by topic', activity: 'Study activity', difficulty: 'Exercise difficulty', levels: 'JLPT progress', recent: 'Recent activity', empty: 'Your results will appear after your first lessons.', unavailable: 'Not enough data yet.', lessons: 'lessons', words: 'words', continue: 'Continue learning', grammar: 'Grammar', kanji: 'Kanji', vocabulary: 'Vocabulary', start: 'Start learning' },
  ja: { title: '進捗', subtitle: '日本語学習のパフォーマンス', overall: '全体の進捗', completed: '完了', correct: '正解', incorrect: '不正解', skipped: 'スキップ', study: '学習時間', analytics: '分析', topic: 'トピック別正確率', activity: '学習アクティビティ', difficulty: '問題の難易度', levels: 'JLPT進捗', recent: '最近のアクティビティ', empty: '最初のレッスン後に結果が表示されます。', unavailable: '計算できるデータがありません。', lessons: 'レッスン', words: '単語', continue: '続ける', grammar: '文法', kanji: '漢字', vocabulary: '単語', start: '学習を始める' },
};

function formatDuration(seconds: number | null) {
  if (seconds === null) return '—';
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return hours ? `${hours}h ${minutes}m` : `${minutes}m`;
}

export function ProgressPage({ language, onNavigate, embedded = false }: ProgressPageProps) {
  const labels = copy[language];
  const [snapshot, setSnapshot] = useState<ProgressSnapshot | null>(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    fetch('/api/v1/progress', { signal: controller.signal, credentials: 'same-origin' })
      .then((response) => { if (!response.ok) throw new Error('Progress request failed'); return response.json() as Promise<ProgressSnapshot>; })
      .then(setSnapshot)
      .catch((requestError: Error) => { if (requestError.name !== 'AbortError') setError(labels.empty); })
      .finally(() => setIsLoading(false));
    return () => controller.abort();
  }, [labels.empty]);

  if (isLoading) return <section className="progress-page"><div className="progress-state">Loading progress...</div></section>;
  if (error || !snapshot) return <section className="progress-page"><div className="progress-state"><h2>{labels.title}</h2><p>{error || labels.empty}</p><button type="button" className="primary-button compact" onClick={() => onNavigate('lessons')}>{labels.start}</button></div></section>;

  const progressStyle = { '--progress': `${snapshot.overall.percentage}%` } as CSSProperties;
  const hasActivity = snapshot.activity.length > 0;

  return <section className="progress-page">
    {!embedded && <div className="progress-heading"><div><p className="lessons-eyebrow">LEARNING ANALYTICS</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div>}
    <div className="progress-summary-grid">
      <article className="overall-progress-card"><div className="progress-ring" style={progressStyle}><div><strong>{snapshot.overall.percentage}%</strong><span>{labels.completed}</span></div></div><div><h3>{labels.overall}</h3><p>{snapshot.overall.completed} / {snapshot.overall.total} {labels.lessons}</p><button type="button" className="primary-button compact" onClick={() => onNavigate('lessons')}>{snapshot.overall.total ? labels.continue : labels.start}</button></div></article>
      <StatCard label={labels.correct} value={snapshot.answers.available ? String(snapshot.answers.correct) : '—'} tone="positive" note={snapshot.answers.accuracy === null ? labels.unavailable : `${snapshot.answers.accuracy}%`} />
      <StatCard label={labels.incorrect} value={snapshot.answers.available ? String(snapshot.answers.incorrect) : '—'} tone="negative" note={snapshot.answers.available ? `${snapshot.answers.attempted} attempted` : labels.unavailable} />
      <StatCard label={labels.skipped} value={snapshot.answers.available ? String(snapshot.answers.skipped) : '—'} tone="neutral" note={snapshot.answers.available ? 'Recorded answers' : labels.unavailable} />
      <StatCard label={labels.study} value={formatDuration(snapshot.study_time.available ? snapshot.study_time.seconds : null)} tone="neutral" note={snapshot.study_time.average_session_seconds ? `Avg ${formatDuration(snapshot.study_time.average_session_seconds)}` : labels.unavailable} />
    </div>

    <section className="progress-section"><h3>{labels.analytics}</h3><div className="analytics-grid"><AnalyticsCard title={labels.topic}><div className="progress-empty">{snapshot.answers.available ? 'Topic data will appear here.' : labels.unavailable}</div></AnalyticsCard><AnalyticsCard title={labels.activity}><div className="progress-empty">{snapshot.study_time.available ? 'Study activity chart' : labels.unavailable}</div></AnalyticsCard><AnalyticsCard title={labels.difficulty}><div className="progress-empty">{snapshot.difficulty.available ? 'Difficulty distribution' : labels.unavailable}</div></AnalyticsCard></div></section>

    <section className="progress-section"><div className="progress-section-title"><h3>{labels.levels}</h3><span>{snapshot.vocabulary.learned} / {snapshot.vocabulary.total} {labels.words}</span></div><div className="progress-level-list">{snapshot.levels.map((level) => <article className="progress-level-row" key={level.level}><strong>JLPT {level.level.toUpperCase()}</strong><div className="progress-level-metrics"><span>{labels.grammar}: {level.grammar.completed}/{level.grammar.total}</span><span>{labels.kanji}: {level.kanji.completed}/{level.kanji.total}</span><span>{labels.vocabulary}: {level.vocabulary.completed}/{level.vocabulary.total}</span></div><div className="progress-bar"><span style={{ width: `${Math.max(level.grammar.percentage, level.kanji.percentage, level.vocabulary.percentage)}%` }} /></div><button type="button" className="secondary-button" onClick={() => onNavigate(level.vocabulary.total ? 'vocabulary' : 'lessons')}>{labels.continue}</button></article>)}</div></section>

    <section className="progress-section"><h3>{labels.recent}</h3>{hasActivity ? <div className="activity-list">{snapshot.activity.map((item, index) => <div className="activity-row" key={`${item.title}-${index}`}><span className="activity-dot" /><div><strong>{item.title}</strong><p>{item.category} · JLPT {item.jlpt_level.toUpperCase()}</p></div><small>{item.status}</small></div>)}</div> : <div className="progress-empty">{labels.empty}</div>}</section>
  </section>;
}

function StatCard({ label, value, tone, note }: { label: string; value: string; tone: 'positive' | 'negative' | 'neutral'; note: string }) {
  return <article className={`progress-stat-card ${tone}`}><span className="stat-dot" /><p>{label}</p><strong>{value}</strong><small>{note}</small></article>;
}

function AnalyticsCard({ title, children }: { title: string; children: ReactNode }) {
  return <article className="analytics-card"><h4>{title}</h4>{children}</article>;
}
