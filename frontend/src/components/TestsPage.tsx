import { useEffect, useRef, useState } from 'react';
import { apiFetch } from '../api';
import { Language } from '../types/auth';

type TestsPageProps = { language: Language };

type TestSummary = { id: string; jlpt_level: string; title: string; question_count: number; best_percentage: number | null; attempts: number };
type TestDetail = TestSummary & { questions: { question: string; options: string[] }[] };
type AttemptResult = { correct: number; total: number; percentage: number; results: { selected: number | null; answer: number; correct: boolean }[] };

const copy: Record<Language, Record<string, string>> = {
  uz: { title: 'Testlar', subtitle: 'Bilimingizni tekshiring', start: 'Testni boshlash', retry: 'Qayta topshirish', previous: 'Oldingi savol', next: 'Keyingi savol', submit: 'Testni yakunlash', correct: 'To‘g‘ri', incorrect: 'Noto‘g‘ri', answer: 'Javobni tanlang', back: 'Testlarga qaytish', questions: 'savol', best: 'Eng yaxshi natija', attempts: 'urinish', score: 'Natija', empty: 'Hozircha testlar yo‘q.', error: 'Testlarni yuklab bo‘lmadi.', unanswered: 'Javob berilmagan savollar xato hisoblanadi.' },
  ru: { title: 'Тесты', subtitle: 'Проверьте свои знания', start: 'Начать тест', retry: 'Пройти ещё раз', previous: 'Предыдущий вопрос', next: 'Следующий вопрос', submit: 'Завершить тест', correct: 'Верно', incorrect: 'Неверно', answer: 'Выберите ответ', back: 'К тестам', questions: 'вопр.', best: 'Лучший результат', attempts: 'попыток', score: 'Результат', empty: 'Тестов пока нет.', error: 'Не удалось загрузить тесты.', unanswered: 'Вопросы без ответа засчитываются как неверные.' },
  en: { title: 'Tests', subtitle: 'Check your knowledge', start: 'Start test', retry: 'Try again', previous: 'Previous question', next: 'Next question', submit: 'Submit test', correct: 'Correct', incorrect: 'Incorrect', answer: 'Choose an answer', back: 'Back to tests', questions: 'questions', best: 'Best score', attempts: 'attempts', score: 'Score', empty: 'No tests yet.', error: 'Could not load tests.', unanswered: 'Unanswered questions count as incorrect.' },
  ja: { title: 'テスト', subtitle: '学習内容を確認しましょう', start: 'テストを開始', retry: 'もう一度', previous: '前の問題', next: '次の問題', submit: 'テストを終了', correct: '正解', incorrect: '不正解', answer: '答えを選択', back: 'テスト一覧へ', questions: '問', best: 'ベストスコア', attempts: '回', score: '結果', empty: 'テストはまだありません。', error: 'テストを読み込めません。', unanswered: '未回答の問題は不正解になります。' },
};

export function TestsPage({ language }: TestsPageProps) {
  const labels = copy[language];
  const [tests, setTests] = useState<TestSummary[] | null>(null);
  const [active, setActive] = useState<TestDetail | null>(null);
  const [answers, setAnswers] = useState<(number | null)[]>([]);
  const [index, setIndex] = useState(0);
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const startedAt = useRef(0);

  const loadTests = () => apiFetch<TestSummary[]>('/api/v1/tests').then(setTests).catch(() => setError(labels.error));
  useEffect(() => { void loadTests(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const start = async (testId: string) => {
    setError('');
    try {
      const detail = await apiFetch<TestDetail>(`/api/v1/tests/${encodeURIComponent(testId)}`);
      setActive(detail);
      setAnswers(detail.questions.map(() => null));
      setIndex(0);
      setResult(null);
      startedAt.current = Date.now();
    } catch {
      setError(labels.error);
    }
  };

  const submit = async () => {
    if (!active) return;
    setBusy(true);
    try {
      const seconds = Math.min(6 * 3600, Math.round((Date.now() - startedAt.current) / 1000));
      setResult(await apiFetch<AttemptResult>(`/api/v1/tests/${encodeURIComponent(active.id)}/attempts`, { method: 'POST', json: { answers, seconds } }));
      void loadTests();
    } catch {
      setError(labels.error);
    } finally {
      setBusy(false);
    }
  };

  if (!active) {
    return (
      <section className="tests-page">
        <div className="lessons-heading"><div><p className="lessons-eyebrow">JLPT TESTS</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div>
        {error && <p className="lessons-state error">{error}</p>}
        {tests && !tests.length && <p className="lessons-state">{labels.empty}</p>}
        <div className="test-catalog-grid">
          {tests?.map((test) => (
            <article className="test-catalog-card" key={test.id}>
              <span className="jlpt-badge">JLPT {test.jlpt_level.toUpperCase()}</span>
              <h3>{test.title}</h3>
              <p>{test.question_count} {labels.questions}{test.attempts ? ` · ${test.attempts} ${labels.attempts}` : ''}</p>
              {test.best_percentage !== null && <p className="test-best">{labels.best}: <strong>{test.best_percentage}%</strong></p>}
              <button type="button" className="primary-button compact" onClick={() => void start(test.id)}>{test.attempts ? labels.retry : labels.start}</button>
            </article>
          ))}
        </div>
      </section>
    );
  }

  const back = <button type="button" className="lessons-back-button" onClick={() => { setActive(null); setResult(null); }}>← {labels.back}</button>;

  if (result) {
    return (
      <section className="tests-page">
        {back}
        <div className="test-detail-card">
          <p className="lessons-eyebrow">JLPT {active.jlpt_level.toUpperCase()} · {labels.score}</p>
          <h2>{active.title}</h2>
          <p className="test-score"><strong>{result.percentage}%</strong> · {result.correct}/{result.total}</p>
          <ol className="test-review">
            {active.questions.map((question, questionIndex) => {
              const item = result.results[questionIndex];
              return (
                <li key={questionIndex} className={item.correct ? 'correct' : 'incorrect'}>
                  <p>{question.question}</p>
                  <span>{item.correct ? `✓ ${labels.correct}` : `✗ ${labels.incorrect}`} — {question.options[item.answer]}</span>
                </li>
              );
            })}
          </ol>
          <button type="button" className="primary-button compact" onClick={() => void start(active.id)}>{labels.retry}</button>
        </div>
      </section>
    );
  }

  const question = active.questions[index];
  const isLast = index === active.questions.length - 1;
  return (
    <section className="tests-page">
      {back}
      <div className="test-detail-card">
        <p className="lessons-eyebrow">JLPT {active.jlpt_level.toUpperCase()} · {index + 1} / {active.questions.length}</p>
        <div className="progress-track"><span style={{ width: `${((index + 1) / active.questions.length) * 100}%` }} /></div>
        <h2>{active.title}</h2>
        <p className="test-question">{question.question}</p>
        <p className="test-instruction">{labels.answer}</p>
        <div className="test-options">
          {question.options.map((option, optionIndex) => (
            <button type="button" key={option} className={answers[index] === optionIndex ? 'selected' : ''}
              onClick={() => setAnswers((current) => current.map((value, i) => (i === index ? optionIndex : value)))}>
              {option}
            </button>
          ))}
        </div>
        {error && <p className="lessons-state error">{error}</p>}
        {isLast && answers.includes(null) && <p className="test-instruction">{labels.unanswered}</p>}
        <div className="lesson-navigation">
          <button type="button" className="secondary-button" disabled={index === 0} onClick={() => setIndex(index - 1)}>{labels.previous}</button>
          {isLast
            ? <button type="button" className="primary-button compact" disabled={busy} onClick={() => void submit()}>{labels.submit}</button>
            : <button type="button" className="primary-button compact" onClick={() => setIndex(index + 1)}>{labels.next}</button>}
        </div>
      </div>
    </section>
  );
}
