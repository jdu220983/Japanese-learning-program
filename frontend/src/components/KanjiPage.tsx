import { useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../api';
import { Language } from '../types/auth';
import { FlashCard, KanjiLevel, KanjiSummary } from '../types/flashcards';
import { FlashcardSession } from './FlashcardsPage';

const LEVELS = ['n5', 'n4', 'n3', 'n2', 'n1'];

const copy: Record<Language, Record<string, string>> = {
  uz: {
    eyebrow: 'KANJI · 漢字', title: 'Kanji', subtitle: 'JLPT darajalari bo‘yicha barcha kanjilar', back: 'Orqaga', search: 'Kanji, ma’no yoki o‘qilish bo‘yicha qidirish',
    study: 'Kartochkalar bilan o‘rganish', continue: 'Davom etish', kanji: 'kanji', mastered: 'o‘rganildi', onyomi: 'Onyomi', kunyomi: 'Kunyomi', strokes: 'Chiziqlar',
    meaning: 'Ma’nosi', examples: 'So‘z misollari', unverified: 'Tarjima hali tekshirilmagan', english: 'O‘zbekcha tarjima hali yo‘q — inglizcha ma’no', none: 'Hech narsa topilmadi.',
    uzbekCoverage: 'o‘zbekcha tarjima', close: 'Yopish', all: 'Hammasi', learned: 'O‘rganilgan', notLearned: 'O‘rganilmagan', error: 'Kanjilarni yuklab bo‘lmadi.',
    source: 'Manba: KANJIDIC2 / JMdict (EDRDG, CC BY-SA 3.0); JLPT darajalari: J. Waller (tanos.co.uk).',
  },
  ru: {
    eyebrow: 'КАНДЗИ · 漢字', title: 'Кандзи', subtitle: 'Все кандзи по уровням JLPT', back: 'Назад', search: 'Поиск по кандзи, значению или чтению',
    study: 'Учить по карточкам', continue: 'Продолжить', kanji: 'кандзи', mastered: 'изучено', onyomi: 'Онъёми', kunyomi: 'Кунъёми', strokes: 'Черт',
    meaning: 'Значение', examples: 'Примеры слов', unverified: 'Перевод ещё не проверен', english: 'Узбекского перевода пока нет — значение на английском', none: 'Ничего не найдено.',
    uzbekCoverage: 'с узбекским переводом', close: 'Закрыть', all: 'Все', learned: 'Изученные', notLearned: 'Не изученные', error: 'Не удалось загрузить кандзи.',
    source: 'Источник: KANJIDIC2 / JMdict (EDRDG, CC BY-SA 3.0); уровни JLPT: J. Waller (tanos.co.uk).',
  },
  en: {
    eyebrow: 'KANJI · 漢字', title: 'Kanji', subtitle: 'Every kanji, organised by JLPT level', back: 'Back', search: 'Search by kanji, meaning or reading',
    study: 'Study with flashcards', continue: 'Continue', kanji: 'kanji', mastered: 'mastered', onyomi: 'On’yomi', kunyomi: 'Kun’yomi', strokes: 'Strokes',
    meaning: 'Meaning', examples: 'Example words', unverified: 'Translation not reviewed yet', english: 'No Uzbek translation yet — English meaning', none: 'Nothing found.',
    uzbekCoverage: 'with Uzbek translation', close: 'Close', all: 'All', learned: 'Learned', notLearned: 'Not learned', error: 'Could not load kanji.',
    source: 'Source: KANJIDIC2 / JMdict (EDRDG, CC BY-SA 3.0); JLPT levels: J. Waller (tanos.co.uk).',
  },
  ja: {
    eyebrow: '漢字', title: '漢字', subtitle: 'JLPTレベル別のすべての漢字', back: '戻る', search: '漢字・意味・読みで検索',
    study: 'カードで学ぶ', continue: '続ける', kanji: '字', mastered: '習得', onyomi: '音読み', kunyomi: '訓読み', strokes: '画数',
    meaning: '意味', examples: '語例', unverified: '翻訳は未確認です', english: 'ウズベク語訳はまだありません（英語）', none: '見つかりません。',
    uzbekCoverage: 'ウズベク語訳あり', close: '閉じる', all: 'すべて', learned: '習得済み', notLearned: '未習得', error: '漢字を読み込めません。',
    source: '出典：KANJIDIC2 / JMdict（EDRDG, CC BY-SA 3.0）；JLPTレベル：J. Waller（tanos.co.uk）',
  },
};

type KanjiDetail = FlashCard & { jlpt_level: string; meaning_en: string; progress: { reviews: number; mastered: boolean; last_rating: string | null } | null };

export function KanjiPage({ language, onBack }: { language: Language; onBack: () => void }) {
  const labels = copy[language];
  const [levels, setLevels] = useState<KanjiLevel[]>([]);
  const [level, setLevel] = useState('n5');
  const [items, setItems] = useState<KanjiSummary[] | null>(null);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState<'all' | 'learned' | 'notLearned'>('all');
  const [detail, setDetail] = useState<KanjiDetail | null>(null);
  const [studying, setStudying] = useState(false);
  const [error, setError] = useState('');

  const loadLevels = () => apiFetch<KanjiLevel[]>('/api/v1/kanji/levels').then(setLevels).catch(() => setError(labels.error));
  useEffect(() => { void loadLevels(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setItems(null);
      const query = new URLSearchParams({ level });
      if (search.trim()) query.set('search', search.trim());
      apiFetch<KanjiSummary[]>(`/api/v1/kanji?${query}`, { signal: controller.signal })
        .then(setItems)
        .catch((requestError: Error) => { if (requestError.name !== 'AbortError') setError(labels.error); });
    }, search ? 250 : 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [level, search, labels.error, studying]);

  const visible = useMemo(() => (items ?? []).filter((item) => filter === 'all' || (filter === 'learned' ? item.mastered : !item.mastered)), [items, filter]);
  const current = levels.find((row) => row.level === level);

  const open = (id: string) => apiFetch<KanjiDetail>(`/api/v1/kanji/${id}`).then(setDetail).catch(() => setError(labels.error));

  if (studying) {
    return <FlashcardSession language={language} deckType="kanji" deckId={level} onExit={() => { setStudying(false); void loadLevels(); }} />;
  }

  return (
    <section className="kanji-page">
      <button type="button" className="lessons-back-button" onClick={onBack}>← {labels.back}</button>
      <div className="lessons-heading"><div><p className="lessons-eyebrow">{labels.eyebrow}</p><h2>{labels.title}</h2><p>{labels.subtitle}</p></div></div>

      <div className="kanji-level-tabs" role="tablist">
        {LEVELS.map((code) => {
          const row = levels.find((item) => item.level === code);
          return (
            <button key={code} type="button" role="tab" aria-selected={level === code} className={level === code ? 'kanji-level-tab active' : 'kanji-level-tab'}
              onClick={() => { setLevel(code); setDetail(null); }}>
              <strong>{code.toUpperCase()}</strong>
              <small>{row ? `${row.mastered}/${row.total}` : '…'}</small>
            </button>
          );
        })}
      </div>

      {current && (
        <div className="kanji-level-summary">
          <div>
            <strong>JLPT {level.toUpperCase()}</strong> · {current.total} {labels.kanji} · {current.mastered} {labels.mastered}
            <div className="progress-track"><span style={{ width: `${current.total ? (current.mastered / current.total) * 100 : 0}%` }} /></div>
            <small>{current.uzbek}/{current.total} {labels.uzbekCoverage}</small>
          </div>
          <button type="button" className="primary-button compact" onClick={() => setStudying(true)}>🃏 {labels.study} ({current.total})</button>
        </div>
      )}

      <div className="kanji-toolbar">
        <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder={labels.search} aria-label={labels.search} />
        <div className="segmented">
          {(['all', 'learned', 'notLearned'] as const).map((key) => (
            <button key={key} type="button" className={filter === key ? 'active' : ''} onClick={() => setFilter(key)}>{labels[key]}</button>
          ))}
        </div>
      </div>

      {error && <p className="lessons-state error">{error}</p>}
      {items === null ? <p className="lessons-state">Loading…</p> : !visible.length ? <p className="lessons-state">{labels.none}</p> : (
        <div className="kanji-grid">
          {visible.map((item) => (
            <button key={item.id} type="button" className={`kanji-tile ${item.mastered ? 'mastered' : ''}`} onClick={() => void open(item.id)}
              title={item.meaning}>
              <span className="kanji-tile-char" lang="ja">{item.character}</span>
              <span className="kanji-tile-meaning">{item.meaning}</span>
              {item.meaning_lang === 'en' && <span className="lang-badge">EN</span>}
            </button>
          ))}
        </div>
      )}
      <p className="data-source">{labels.source}</p>

      {detail && (
        <div className="kanji-detail-backdrop" role="presentation" onClick={() => setDetail(null)}>
          <article className="kanji-detail" role="dialog" aria-modal="true" aria-label={detail.front} onClick={(event) => event.stopPropagation()}>
            <button type="button" className="kanji-detail-close" onClick={() => setDetail(null)} aria-label={labels.close}>×</button>
            <div className="kanji-detail-head">
              <span className="kanji-detail-char" lang="ja">{detail.front}</span>
              <div>
                <span className="jlpt-badge">JLPT {detail.jlpt_level.toUpperCase()}</span>
                <h3>{detail.meaning}</h3>
                {detail.meaning_lang === 'en' ? <p className="translation-note">{labels.english}</p>
                  : !detail.uz_verified && <p className="translation-note">{labels.unverified} · EN: {detail.meaning_en}</p>}
              </div>
            </div>
            <dl className="kanji-facts">
              <div><dt>{labels.onyomi}</dt><dd lang="ja">{detail.onyomi || '—'}</dd></div>
              <div><dt>{labels.kunyomi}</dt><dd lang="ja">{detail.kunyomi || '—'}</dd></div>
              <div><dt>{labels.strokes}</dt><dd>{detail.stroke_count}</dd></div>
            </dl>
            {!!detail.examples?.length && (
              <div className="kanji-examples">
                <h4>{labels.examples}</h4>
                <ul>
                  {detail.examples.map((example) => (
                    <li key={example.word}>
                      <span className="kanji-example-word" lang="ja">{example.word}</span>
                      <span className="kanji-example-reading" lang="ja">{example.reading}</span>
                      <span className="kanji-example-meaning">{example.meaning}{example.lang === 'en' && <span className="lang-badge">EN</span>}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </article>
        </div>
      )}
    </section>
  );
}
