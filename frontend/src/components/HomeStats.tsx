import { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { Language, UserSettings } from '../types/auth';
import { UserStats } from '../types/profile';
import '../home.css';

type Section = 'home' | 'lessons' | 'vocabulary' | 'tests' | 'profile';

const text: Record<Language, {
  progress: string; streak: string; days: string; bestToday: string; startToday: string;
  words: string; lessons: string; kanji: string; studyTime: string; accuracy: string;
  today: string; goalWords: string; goalCards: string; goalMinutes: string; done: string; allDone: string; editGoals: string;
  learnWords: string; reviewCards: string; error: string; weekdays: string[];
}> = {
  ru: {
    progress: 'Ваш прогресс', streak: 'Серия', days: 'дн.', bestToday: 'Вы сегодня уже занимались — так держать!', startToday: 'Позанимайтесь сегодня, чтобы не прервать серию.',
    words: 'Выучено слов', lessons: 'Пройдено уроков', kanji: 'Освоено кандзи', studyTime: 'Время учёбы', accuracy: 'Точность в тестах',
    today: 'Цели на сегодня', goalWords: 'Новые слова', goalCards: 'Повторение карточек', goalMinutes: 'Минуты занятий', done: 'Готово', allDone: '🎉 Все цели на сегодня выполнены!', editGoals: 'Изменить цели',
    learnWords: 'Учить слова', reviewCards: 'Повторить', error: 'Не удалось загрузить статистику.', weekdays: ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'],
  },
  uz: {
    progress: 'Sizning natijangiz', streak: 'Ketma-ketlik', days: 'kun', bestToday: 'Bugun shug‘ullandingiz — barakalla!', startToday: 'Ketma-ketlik uzilmasligi uchun bugun shug‘ullaning.',
    words: 'O‘rganilgan so‘zlar', lessons: 'O‘tilgan darslar', kanji: 'O‘zlashtirilgan kanji', studyTime: 'O‘qish vaqti', accuracy: 'Testlardagi aniqlik',
    today: 'Bugungi maqsadlar', goalWords: 'Yangi so‘zlar', goalCards: 'Kartochkalarni takrorlash', goalMinutes: 'Mashg‘ulot daqiqalari', done: 'Bajarildi', allDone: '🎉 Bugungi barcha maqsadlar bajarildi!', editGoals: 'Maqsadlarni o‘zgartirish',
    learnWords: 'So‘z o‘rganish', reviewCards: 'Takrorlash', error: 'Statistikani yuklab bo‘lmadi.', weekdays: ['Ya', 'Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh'],
  },
  en: {
    progress: 'Your progress', streak: 'Streak', days: 'days', bestToday: 'You studied today — keep it up!', startToday: 'Study today to keep your streak going.',
    words: 'Words learned', lessons: 'Lessons completed', kanji: 'Kanji mastered', studyTime: 'Study time', accuracy: 'Test accuracy',
    today: 'Today’s goals', goalWords: 'New words', goalCards: 'Card reviews', goalMinutes: 'Study minutes', done: 'Done', allDone: '🎉 All of today’s goals are done!', editGoals: 'Edit goals',
    learnWords: 'Learn words', reviewCards: 'Review', error: 'Could not load statistics.', weekdays: ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'],
  },
  ja: {
    progress: 'あなたの進捗', streak: '連続学習', days: '日', bestToday: '今日も学習しました。この調子！', startToday: '連続記録を続けるために今日も学習しましょう。',
    words: '覚えた単語', lessons: '完了したレッスン', kanji: '習得した漢字', studyTime: '学習時間', accuracy: 'テストの正答率',
    today: '今日の目標', goalWords: '新しい単語', goalCards: 'カードの復習', goalMinutes: '学習時間（分）', done: '達成', allDone: '🎉 今日の目標をすべて達成しました！', editGoals: '目標を変更',
    learnWords: '単語を学ぶ', reviewCards: '復習する', error: '統計を読み込めません。', weekdays: ['日', '月', '火', '水', '木', '金', '土'],
  },
};

function duration(seconds: number) {
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m`;
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}

type Props = { language: Language; settings: UserSettings; onNavigate: (section: Section) => void };

export function HomeStats({ language, settings, onNavigate }: Props) {
  const t = text[language];
  const [stats, setStats] = useState<UserStats | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    apiFetch<UserStats>('/api/v1/me/stats', { signal: controller.signal })
      .then(setStats)
      .catch((requestError: Error) => { if (requestError.name !== 'AbortError') setError(true); });
    return () => controller.abort();
  }, []);

  if (error) return <p className="home-note">{t.error}</p>;
  if (!stats) return <div className="home-skeleton" aria-busy="true"><span /><span /><span /></div>;

  const sum = (pick: (level: UserStats['levels'][number]) => { completed: number; total: number }) =>
    stats.levels.reduce((acc, level) => ({ completed: acc.completed + pick(level).completed, total: acc.total + pick(level).total }), { completed: 0, total: 0 });
  const words = sum((level) => level.words);
  const lessons = sum((level) => level.lessons);
  const kanji = sum((level) => level.kanji);
  const week = stats.daily_activity.slice(-7);
  const studiedToday = (week[week.length - 1]?.events ?? 0) > 0;

  const goals = [
    { key: 'words', icon: '単', label: t.goalWords, value: stats.today.words_learned, goal: settings.daily_word_goal, action: t.learnWords, section: 'vocabulary' as Section },
    { key: 'cards', icon: '🃏', label: t.goalCards, value: stats.today.cards_reviewed, goal: settings.daily_card_goal, action: t.reviewCards, section: 'vocabulary' as Section },
    { key: 'minutes', icon: '⏱', label: t.goalMinutes, value: Math.floor(stats.today.study_seconds / 60), goal: settings.daily_minutes_goal, action: '', section: 'lessons' as Section },
  ].filter((goal) => goal.goal > 0);
  const allDone = goals.length > 0 && goals.every((goal) => goal.value >= goal.goal);

  const tiles = [
    { icon: '📚', label: t.words, value: words.completed, total: words.total, tone: 'indigo' },
    { icon: '📘', label: t.lessons, value: lessons.completed, total: lessons.total, tone: 'sky' },
    { icon: '漢', label: t.kanji, value: kanji.completed, total: kanji.total, tone: 'violet' },
    { icon: '⏱', label: t.studyTime, value: duration(stats.study_seconds), total: null, tone: 'amber' },
  ];

  return (
    <div className="home-stats">
      <section className="promo-card home-card home-streak">
        <div className="home-streak-main">
          <span className="home-flame" aria-hidden="true">🔥</span>
          <div>
            <p className="home-label">{t.streak}</p>
            <strong className="home-streak-value">{stats.streak} <small>{t.days}</small></strong>
          </div>
        </div>
        <div className="home-week" aria-label={t.streak}>
          {week.map((day) => (
            <div key={day.date} className={day.events ? 'home-day active' : 'home-day'} title={`${day.date}: ${day.events}`}>
              <span>{day.events ? '✓' : ''}</span>
              <small>{t.weekdays[new Date(`${day.date}T12:00:00`).getDay()]}</small>
            </div>
          ))}
        </div>
        <p className="home-note">{studiedToday ? t.bestToday : t.startToday}</p>
      </section>

      <section className="promo-card home-card home-goals">
        <div className="home-card-head">
          <h2>{t.today}</h2>
          <button type="button" className="text-button" onClick={() => onNavigate('profile')}>{t.editGoals}</button>
        </div>
        {goals.map((goal) => {
          const percent = Math.min(100, Math.round((goal.value / goal.goal) * 100));
          const reached = goal.value >= goal.goal;
          return (
            <div key={goal.key} className={reached ? 'home-goal reached' : 'home-goal'}>
              <div className="home-goal-row">
                <span className="home-goal-icon" aria-hidden="true">{goal.icon}</span>
                <span className="home-goal-label">{goal.label}</span>
                <span className="home-goal-value">{reached ? `✓ ${t.done}` : `${goal.value} / ${goal.goal}`}</span>
              </div>
              <div className="home-bar" role="progressbar" aria-valuemin={0} aria-valuemax={goal.goal} aria-valuenow={goal.value} aria-label={goal.label}>
                <span style={{ width: `${percent}%` }} />
              </div>
              {!reached && goal.action && <button type="button" className="home-goal-action" onClick={() => onNavigate(goal.section)}>{goal.action} →</button>}
            </div>
          );
        })}
        {allDone && <p className="home-all-done">{t.allDone}</p>}
      </section>

      <section className="home-tiles" aria-label={t.progress}>
        {tiles.map((tile) => (
          <article key={tile.label} className={`home-tile tone-${tile.tone}`}>
            <span className="home-tile-icon" aria-hidden="true">{tile.icon}</span>
            <strong>{tile.value}{tile.total !== null && <small> / {tile.total}</small>}</strong>
            <span>{tile.label}</span>
            {tile.total !== null && tile.total > 0 && (
              <div className="home-bar thin"><span style={{ width: `${Math.round((Number(tile.value) / tile.total) * 100)}%` }} /></div>
            )}
          </article>
        ))}
      </section>
    </div>
  );
}
