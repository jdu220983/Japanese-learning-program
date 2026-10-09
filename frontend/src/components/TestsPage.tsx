import { useState } from 'react';
import { Language } from '../types/auth';

type TestsPageProps = { language: Language };

type TestContent = {
  id: string;
  question: string;
  options: string[];
  correctOptionId: number;
};

const testContent: TestContent = {
  id: 'n5-reading-1',
  question: '「学生」の読み方は何ですか。',
  options: ['がくせい', 'せんせい', 'がっこう', 'せいと'],
  correctOptionId: 0,
};

const copy: Record<Language, Record<string, string>> = {
  uz: { title: 'Testlar', subtitle: 'Bilimingizni tekshiring', catalogTitle: 'JLPT N5 o‘qish testi', catalogDescription: '「学生」 so‘zining o‘qilishini tekshiring.', start: 'Testni boshlash', previous: 'Oldingi savol', next: 'Keyingi savol', submit: 'Testni yakunlash', results: 'Natijalarni ko‘rish', correct: 'To‘g‘ri', incorrect: 'Noto‘g‘ri', answer: 'Javobni tanlang', back: 'Testlarga qaytish' },
  ru: { title: 'Тесты', subtitle: 'Проверьте свои знания', catalogTitle: 'Тест чтения JLPT N5', catalogDescription: 'Проверьте чтение слова «学生».', start: 'Начать тест', previous: 'Предыдущий вопрос', next: 'Следующий вопрос', submit: 'Завершить тест', results: 'Посмотреть результаты', correct: 'Верно', incorrect: 'Неверно', answer: 'Выберите ответ', back: 'К тестам' },
  en: { title: 'Tests', subtitle: 'Check your knowledge', catalogTitle: 'JLPT N5 reading test', catalogDescription: 'Check the reading of 学生.', start: 'Start test', previous: 'Previous question', next: 'Next question', submit: 'Submit test', results: 'View results', correct: 'Correct', incorrect: 'Incorrect', answer: 'Choose an answer', back: 'Back to tests' },
  ja: { title: 'テスト', subtitle: '学習内容を確認しましょう', catalogTitle: 'JLPT N5 読み方テスト', catalogDescription: '「学生」の読み方を確認します。', start: 'テストを開始', previous: '前の問題', next: '次の問題', submit: 'テストを終了', results: '結果を見る', correct: '正解', incorrect: '不正解', answer: '答えを選択', back: 'テスト一覧へ' },
};

export function TestsPage({ language }: TestsPageProps) {
  const labels = copy[language];
  const [started, setStarted] = useState(false);
  const [selectedOptionId, setSelectedOptionId] = useState<number | null>(null);
  const [submitted, setSubmitted] = useState(false);

  if (!started) return <section className="tests-page"><div className="lessons-heading"><div><p className="lessons-eyebrow">JLPT TESTS</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div><article className="test-catalog-card"><span className="jlpt-badge">JLPT N5</span><h3>{labels.catalogTitle}</h3><p>{labels.catalogDescription}</p><button type="button" className="primary-button compact" onClick={() => setStarted(true)}>{labels.start}</button></article></section>;

  return <section className="tests-page"><button type="button" className="lessons-back-button" onClick={() => { setStarted(false); setSubmitted(false); setSelectedOptionId(null); }}>← {labels.back}</button><div className="test-detail-card"><p className="lessons-eyebrow">JLPT N5 · 1 / 1</p><h2>{labels.catalogTitle}</h2><p className="test-question">{testContent.question}</p><p className="test-instruction">{labels.answer}</p><div className="test-options">{testContent.options.map((option, index) => <button type="button" key={option} className={selectedOptionId === index ? 'selected' : ''} onClick={() => setSelectedOptionId(index)}>{option}</button>)}</div>{submitted && selectedOptionId !== null && <p className={selectedOptionId === testContent.correctOptionId ? 'test-feedback correct' : 'test-feedback incorrect'}>{selectedOptionId === testContent.correctOptionId ? labels.correct : labels.incorrect}</p>}<button type="button" className="primary-button compact" disabled={selectedOptionId === null} onClick={() => setSubmitted(true)}>{submitted ? labels.results : labels.submit}</button></div></section>;
}
