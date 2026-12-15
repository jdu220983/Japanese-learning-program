import { useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../api';
import { Language } from '../types/auth';
import { FlashcardSession } from './FlashcardsPage';
import '../kana.css';

type Script = 'hiragana' | 'katakana';
type KanaItem = { id: string; script: Script; row: string; character: string; romaji: string; mastered: boolean };

const copy: Record<Language, Record<string, string>> = {
  uz: { eyebrow: 'ALIFBO · 仮名', title: 'Hiragana va katakana', subtitle: 'Yapon alifbosi: har bir belgi va uning o‘qilishi', back: 'Orqaga', hiragana: 'Hiragana', katakana: 'Katakana', study: 'Kartochkalar bilan o‘rganish', learned: 'o‘rganildi', loading: 'Yuklanmoqda...', error: 'Alifboni yuklab bo‘lmadi.' },
  ru: { eyebrow: 'АЛФАВИТ · 仮名', title: 'Хирагана и катакана', subtitle: 'Японская азбука: каждый знак и его чтение', back: 'Назад', hiragana: 'Хирагана', katakana: 'Катакана', study: 'Учить по карточкам', learned: 'изучено', loading: 'Загрузка...', error: 'Не удалось загрузить алфавит.' },
  en: { eyebrow: 'ALPHABET · 仮名', title: 'Hiragana and katakana', subtitle: 'The Japanese syllabary: every character and its reading', back: 'Back', hiragana: 'Hiragana', katakana: 'Katakana', study: 'Study with flashcards', learned: 'mastered', loading: 'Loading...', error: 'Could not load the alphabet.' },
  ja: { eyebrow: '仮名', title: 'ひらがなとカタカナ', subtitle: '五十音：一つずつの文字と読み方', back: '戻る', hiragana: 'ひらがな', katakana: 'カタカナ', study: 'カードで学ぶ', learned: '習得', loading: '読み込み中...', error: '五十音を読み込めません。' },
};

export function KanaPage({ language, onBack }: { language: Language; onBack: () => void }) {
  const labels = copy[language];
  const [script, setScript] = useState<Script>('hiragana');
  const [items, setItems] = useState<KanaItem[] | null>(null);
  const [error, setError] = useState('');
  const [studying, setStudying] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setItems(null);
    setError('');
    apiFetch<KanaItem[]>(`/api/v1/kana?script=${script}`, { signal: controller.signal })
      .then(setItems)
      .catch((requestError: Error) => { if (requestError.name !== 'AbortError') setError(labels.error); });
    return () => controller.abort();
  }, [script, studying, labels.error]);

  // Group the characters into their rows (a, ka, sa ... then the dakuten rows).
  const rows = useMemo(() => {
    const groups: { row: string; items: KanaItem[] }[] = [];
    for (const item of items ?? []) {
      const last = groups[groups.length - 1];
      if (last && last.row === item.row) last.items.push(item);
      else groups.push({ row: item.row, items: [item] });
    }
    return groups;
  }, [items]);

  if (studying) {
    return <FlashcardSession language={language} deckType="kana" deckId={script} onExit={() => setStudying(false)} />;
  }

  const learned = (items ?? []).filter((item) => item.mastered).length;

  return (
    <section className="kana-page">
      <button type="button" className="lessons-back-button" onClick={onBack}>← {labels.back}</button>
      <div className="lessons-heading">
        <div><p className="lessons-eyebrow">{labels.eyebrow}</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div>
      </div>
      <div className="kana-toolbar">
        <div className="kana-script-switch" role="tablist">
          {(['hiragana', 'katakana'] as const).map((value) => (
            <button key={value} type="button" role="tab" aria-selected={value === script}
              className={value === script ? 'primary-button compact' : 'secondary-button'} onClick={() => setScript(value)}>
              {labels[value]}
            </button>
          ))}
        </div>
        <button type="button" className="primary-button compact" disabled={!items?.length} onClick={() => setStudying(true)}>{labels.study}</button>
      </div>
      {items && <p className="kana-progress">{learned} / {items.length} {labels.learned}</p>}
      {!items && !error && <p className="lessons-state">{labels.loading}</p>}
      {error && <p className="lessons-state error">{error}</p>}
      <div className="kana-rows">
        {rows.map((group) => (
          <div className="kana-row" key={group.row}>
            <span className="kana-row-label">{group.row}</span>
            <div className="kana-row-cells">
              {group.items.map((item) => (
                <div key={item.id} className={`kana-cell ${item.mastered ? 'is-learned' : ''}`} title={item.romaji}>
                  <strong lang="ja">{item.character}</strong>
                  <small>{item.romaji}</small>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
