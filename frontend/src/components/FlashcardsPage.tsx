import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, apiFetch } from '../api';
import { Language } from '../types/auth';
import { Deck, DeckType, FlashCard, FlashSession, Rating } from '../types/flashcards';

const copy: Record<Language, Record<string, string>> = {
  uz: { incomplete: 'Dars hali to‘liq kiritilmagan', english: 'O‘zbekcha tarjima hali yo‘q (inglizcha)', unverified: 'Tarjima hali tekshirilmagan',
    eyebrow: 'KARTOCHKALAR', decksTitle: 'Kartochkalar', decksSubtitle: 'So‘zlar va kanjilarni takrorlash orqali yodlang',
    words: 'So‘zlar', kanji: 'Kanji', cards: 'ta kartochka', mastered: 'o‘rganildi', start: 'Boshlash', resume: 'Davom etish', restart: 'Qaytadan',
    reveal: 'Javobni ko‘rish uchun bosing', flipBack: 'Kartochkani aylantirish', easy: 'Oson', hard: 'Qiyin', again: 'Murakkab',
    easyHint: 'o‘rganildi', hardHint: '6 kartadan keyin', againHint: '1 kartadan keyin', learned: 'O‘rganildi', remaining: 'Qoldi',
    pause: 'Pauza', back: 'Orqaga', meaning: 'Ma’nosi', reading: 'O‘qilishi', example: 'Misol', onyomi: 'Onyomi', kunyomi: 'Kunyomi',
    strokes: 'Chiziqlar soni', word: 'So‘zlar', noImage: 'Rasm hali qo‘shilmagan', doneTitle: 'Dars tugadi!', reviews: 'Javoblar',
    firstTry: 'Birinchi urinishda oson', time: 'Vaqt', hardest: 'Ko‘p takrorlangan', again2: 'yana bir bor', empty: 'Bu darajada kartochkalar hali yo‘q.',
    error: 'Kartochkalarni yuklab bo‘lmadi.', keys: 'Klaviatura: Probel — aylantirish, 1 — Murakkab, 2 — Qiyin, 3 — Oson', all: 'Barchasi',
  },
  ru: { incomplete: 'Урок заполнен не полностью', english: 'Узбекского перевода пока нет (английский)', unverified: 'Перевод ещё не проверен',
    eyebrow: 'КАРТОЧКИ', decksTitle: 'Карточки', decksSubtitle: 'Запоминайте слова и кандзи с интервальным повторением',
    words: 'Слова', kanji: 'Кандзи', cards: 'карточек', mastered: 'изучено', start: 'Начать', resume: 'Продолжить', restart: 'Заново',
    reveal: 'Нажмите, чтобы увидеть ответ', flipBack: 'Перевернуть карточку', easy: 'Oson', hard: 'Qiyin', again: 'Murakkab',
    easyHint: 'изучено', hardHint: 'через 6 карточек', againHint: 'через 1 карточку', learned: 'Изучено', remaining: 'Осталось',
    pause: 'Пауза', back: 'Назад', meaning: 'Значение', reading: 'Чтение', example: 'Пример', onyomi: 'Онъёми', kunyomi: 'Кунъёми',
    strokes: 'Количество черт', word: 'Слова', noImage: 'Изображение ещё не добавлено', doneTitle: 'Урок завершён!', reviews: 'Ответов',
    firstTry: 'С первого раза «Oson»', time: 'Время', hardest: 'Чаще всего повторялись', again2: 'раз «Murakkab»', empty: 'На этом уровне карточек пока нет.',
    error: 'Не удалось загрузить карточки.', keys: 'Клавиатура: Пробел — перевернуть, 1 — Murakkab, 2 — Qiyin, 3 — Oson', all: 'Все',
  },
  en: { incomplete: 'Lesson not fully entered yet', english: 'No Uzbek translation yet (English)', unverified: 'Translation not reviewed yet',
    eyebrow: 'FLASHCARDS', decksTitle: 'Flashcards', decksSubtitle: 'Memorise words and kanji with spaced repetition',
    words: 'Words', kanji: 'Kanji', cards: 'cards', mastered: 'mastered', start: 'Start', resume: 'Continue', restart: 'Restart',
    reveal: 'Click to reveal the answer', flipBack: 'Flip the card', easy: 'Easy', hard: 'Hard', again: 'Again',
    easyHint: 'learned', hardHint: 'after 6 cards', againHint: 'after 1 card', learned: 'Learned', remaining: 'Remaining',
    pause: 'Pause', back: 'Back', meaning: 'Meaning', reading: 'Reading', example: 'Example', onyomi: 'On’yomi', kunyomi: 'Kun’yomi',
    strokes: 'Stroke count', word: 'Words', noImage: 'No picture yet', doneTitle: 'Lesson finished!', reviews: 'Answers',
    firstTry: 'Easy on the first try', time: 'Time', hardest: 'Repeated most', again2: '× again', empty: 'No cards at this level yet.',
    error: 'Could not load the cards.', keys: 'Keyboard: Space — flip, 1 — Again, 2 — Hard, 3 — Easy', all: 'All',
  },
  ja: { incomplete: 'この課はまだ未完成です', english: 'ウズベク語訳はまだありません（英語）', unverified: '翻訳は未確認です',
    eyebrow: 'フラッシュカード', decksTitle: 'フラッシュカード', decksSubtitle: '間隔反復で単語と漢字を覚えましょう',
    words: '単語', kanji: '漢字', cards: '枚', mastered: '習得', start: '開始', resume: '続ける', restart: '最初から',
    reveal: 'クリックして答えを表示', flipBack: 'カードを裏返す', easy: '簡単', hard: '難しい', again: 'もう一度',
    easyHint: '習得', hardHint: '6枚後', againHint: '1枚後', learned: '習得', remaining: '残り',
    pause: '一時停止', back: '戻る', meaning: '意味', reading: '読み', example: '例文', onyomi: '音読み', kunyomi: '訓読み',
    strokes: '画数', word: '語例', noImage: '画像はまだありません', doneTitle: 'レッスン完了！', reviews: '回答数',
    firstTry: '一回目で簡単', time: '時間', hardest: 'よく繰り返したカード', again2: '回 もう一度', empty: 'このレベルのカードはまだありません。',
    error: 'カードを読み込めません。', keys: 'キーボード：スペース — 裏返す、1 — もう一度、2 — 難しい、3 — 簡単', all: 'すべて',
  },
};

const LEVELS = ['n5', 'n4', 'n3', 'n2', 'n1'];

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  return minutes ? `${minutes} min ${seconds % 60} s` : `${seconds} s`;
}

// ---------- deck list ----------

function deckTitle(deck: Pick<Deck, 'deck_type' | 'jlpt_level' | 'title'> & { textbook?: string | null; lesson_number?: number }, language: Language) {
  if (deck.deck_type === 'kana') return `${deck.title} · ${language === 'ja' ? '仮名' : 'Kana'}`;
  if (deck.deck_type === 'kanji') return `JLPT ${deck.jlpt_level.toUpperCase()} · ${language === 'ja' ? '漢字' : 'Kanji'}`;
  if (deck.textbook && deck.textbook !== 'Mavzular' && /^Lesson \d+$/.test(deck.title)) {
    const lesson = language === 'uz' ? `${deck.lesson_number}-dars` : language === 'ru' ? `урок ${deck.lesson_number}` : language === 'ja' ? `第${deck.lesson_number}課` : `lesson ${deck.lesson_number}`;
    return `${deck.textbook} · ${lesson}`;
  }
  return deck.title;
}

export function FlashcardDecks({ language, initialLevel }: { language: Language; initialLevel?: string }) {
  const labels = copy[language];
  const [decks, setDecks] = useState<Deck[] | null>(null);
  const [level, setLevel] = useState(initialLevel ?? 'all');
  const [open, setOpen] = useState<{ deckType: DeckType; deckId: string; restart: boolean } | null>(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    apiFetch<Deck[]>('/api/v1/flashcards/decks').then(setDecks).catch(() => setError(labels.error));
  }, [labels.error]);
  useEffect(load, [load]);

  if (open) {
    return <FlashcardSession language={language} deckType={open.deckType} deckId={open.deckId} restart={open.restart}
      onExit={() => { setOpen(null); load(); }} />;
  }

  const visible = (decks ?? []).filter((deck) => level === 'all' || deck.jlpt_level === level);
  return (
    <section className="flash-decks">
      <div className="lessons-heading"><div><p className="lessons-eyebrow">{labels.eyebrow}</p><h2>{labels.decksTitle}</h2><p>{labels.decksSubtitle}</p></div></div>
      <div className="level-filter" role="tablist">
        {['all', ...LEVELS].map((item) => (
          <button key={item} type="button" role="tab" aria-selected={level === item} className={level === item ? 'tab-button active' : 'tab-button'}
            onClick={() => setLevel(item)}>{item === 'all' ? labels.all : item.toUpperCase()}</button>
        ))}
      </div>
      {error && <p className="lessons-state error">{error}</p>}
      {decks && !visible.length && <p className="lessons-state">{labels.empty}</p>}
      <div className="deck-grid">
        {visible.map((deck) => {
          const percent = Math.round((deck.mastered / deck.total) * 100);
          return (
            <article key={`${deck.deck_type}-${deck.deck_id}`} className="deck-card">
              <div className="deck-card-top">
                <span className="jlpt-badge">{deck.deck_type === 'kana' ? '仮名' : `JLPT ${deck.jlpt_level.toUpperCase()}`}</span>
                <span className={`deck-type deck-type--${deck.deck_type}`}>{deck.deck_type === 'kanji' ? `漢字 · ${labels.kanji}` : deck.deck_type === 'kana' ? '仮名 · Kana' : `単語 · ${labels.words}`}</span>
              </div>
              <h3>{deckTitle(deck, language)}</h3>
              <p>{deck.total} {labels.cards} · {deck.mastered} {labels.mastered}</p>
              {deck.deck_type === 'vocabulary' && !deck.complete && <span className="fill-badge filling">{labels.incomplete}</span>}
              <div className="progress-track"><span style={{ width: `${percent}%` }} /></div>
              <div className="deck-actions">
                <button type="button" className="primary-button compact" onClick={() => setOpen({ deckType: deck.deck_type, deckId: deck.deck_id, restart: false })}>
                  {deck.open_session ? `${labels.resume} (${deck.open_session.remaining})` : labels.start}
                </button>
                {deck.open_session && (
                  <button type="button" className="secondary-button" onClick={() => setOpen({ deckType: deck.deck_type, deckId: deck.deck_id, restart: true })}>{labels.restart}</button>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

// ---------- one study run ----------

type SessionProps = { language: Language; deckType: DeckType; deckId: string; restart?: boolean; onExit: () => void };

export function FlashcardSession({ language, deckType, deckId, restart = false, onExit }: SessionProps) {
  const labels = copy[language];
  const [session, setSession] = useState<FlashSession | null>(null);
  const [flipped, setFlipped] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const shownAt = useRef(Date.now());

  useEffect(() => {
    apiFetch<FlashSession>('/api/v1/flashcards/sessions', { method: 'POST', json: { deck_type: deckType, deck_id: deckId, restart } })
      .then((state) => { setSession(state); shownAt.current = Date.now(); })
      .catch(() => setError(labels.error));
  }, [deckType, deckId, restart, labels.error]);

  const rate = useCallback(async (rating: Rating) => {
    if (!session?.current || busy || !flipped) return;
    setBusy(true);
    const seconds = Math.min(300, Math.round((Date.now() - shownAt.current) / 1000));
    try {
      const next = await apiFetch<FlashSession>(`/api/v1/flashcards/sessions/${session.id}/answer`, {
        method: 'POST', json: { card_id: session.current.id, rating, seconds },
      });
      setSession(next);
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 409) {
        // Answered in another tab meanwhile: continue from the server's state.
        const fresh = await apiFetch<FlashSession>(`/api/v1/flashcards/sessions/${session.id}`).catch(() => null);
        if (fresh) setSession(fresh); else setError(labels.error);
      } else {
        setError(labels.error);
      }
    } finally {
      setFlipped(false);
      shownAt.current = Date.now();
      setBusy(false);
    }
  }, [session, busy, flipped, labels.error]);

  const pause = async () => {
    if (session && session.status !== 'completed') {
      await apiFetch(`/api/v1/flashcards/sessions/${session.id}/pause`, { method: 'POST' }).catch(() => undefined);
    }
    onExit();
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
      if (event.code === 'Space') { event.preventDefault(); setFlipped((value) => !value); }
      if (event.key === '1') void rate('again');
      if (event.key === '2') void rate('hard');
      if (event.key === '3') void rate('easy');
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [rate]);

  if (error) return <section className="flash-session"><button type="button" className="lessons-back-button" onClick={onExit}>← {labels.back}</button><p className="lessons-state error">{error}</p></section>;
  if (!session) return <section className="flash-session"><p className="lessons-state">Loading…</p></section>;

  const percent = session.total ? Math.round((session.learned / session.total) * 100) : 0;
  const header = (
    <header className="flash-header">
      <button type="button" className="lessons-back-button" onClick={() => void pause()}>⏸ {session.status === 'completed' ? labels.back : labels.pause}</button>
      <div className="flash-title">
        <p className="lessons-eyebrow">{session.deck_type === 'kana' ? '仮名 · Kana' : `JLPT ${session.jlpt_level.toUpperCase()} · ${session.deck_type === 'kanji' ? labels.kanji : labels.words}`}</p>
        <h2>{deckTitle(session, language)}</h2>
      </div>
      <div className="flash-counters" aria-live="polite">
        <span><strong>{session.learned}</strong> {labels.learned}</span>
        <span><strong>{session.remaining}</strong> {labels.remaining}</span>
      </div>
      <div className="progress-track flash-progress"><span style={{ width: `${percent}%` }} /></div>
    </header>
  );

  if (session.status === 'completed' || !session.current) {
    const summary = session.summary;
    return (
      <section className="flash-session">
        {header}
        <article className="flash-summary">
          <div className="flash-summary-icon" aria-hidden="true">🎉</div>
          <h3>{labels.doneTitle}</h3>
          <div className="flash-summary-grid">
            <div><strong>{session.learned}/{session.total}</strong><span>{labels.learned}</span></div>
            <div><strong>{summary?.reviews ?? 0}</strong><span>{labels.reviews}</span></div>
            <div><strong>{summary?.first_try_easy ?? 0}</strong><span>{labels.firstTry}</span></div>
            <div><strong>{formatTime(session.seconds)}</strong><span>{labels.time}</span></div>
          </div>
          <div className="flash-rating-totals">
            <span className="again">{labels.again}: {session.counts.again}</span>
            <span className="hard">{labels.hard}: {session.counts.hard}</span>
            <span className="easy">{labels.easy}: {session.counts.easy}</span>
          </div>
          {!!summary?.hardest.length && (
            <div className="flash-hardest"><h4>{labels.hardest}</h4>
              <ul>{summary.hardest.map((card) => <li key={card.id}><span lang="ja">{card.front}</span> — {card.again} {labels.again2}</li>)}</ul>
            </div>
          )}
          <div className="deck-actions">
            <button type="button" className="primary-button compact" onClick={() => {
              setSession(null);
              apiFetch<FlashSession>('/api/v1/flashcards/sessions', { method: 'POST', json: { deck_type: deckType, deck_id: deckId, restart: true } })
                .then((state) => { setSession(state); shownAt.current = Date.now(); }).catch(() => setError(labels.error));
            }}>{labels.restart}</button>
            <button type="button" className="secondary-button" onClick={onExit}>{labels.back}</button>
          </div>
        </article>
      </section>
    );
  }

  const card = session.current;
  return (
    <section className="flash-session">
      {header}
      <div className={`flashcard ${flipped ? 'is-flipped' : ''}`} role="button" tabIndex={0} aria-pressed={flipped}
        aria-label={flipped ? labels.flipBack : labels.reveal}
        onClick={() => setFlipped((value) => !value)}
        onKeyDown={(event) => { if (event.key === 'Enter') setFlipped((value) => !value); }}>
        <div className="flashcard-inner">
          <div className="flashcard-face flashcard-front">
            <span className="flashcard-badge">{card.type === 'kanji' ? '漢字' : card.type === 'kana' ? '仮名' : '単語'}</span>
            <p className={`flashcard-term ${card.type === 'kanji' || card.type === 'kana' ? 'is-kanji' : ''}`} lang="ja">{card.front}</p>
            {card.type === 'vocabulary' && card.reading && card.reading !== card.front && <p className="flashcard-reading" lang="ja">{card.reading}</p>}
            <p className="flashcard-hint">👆 {labels.reveal}</p>
          </div>
          <div className="flashcard-face flashcard-back" aria-hidden={!flipped}>
            <CardBack card={card} labels={labels} />
          </div>
        </div>
      </div>

      <div className="flash-buttons" role="group" aria-label="Rating">
        <button type="button" className="rate-button again" disabled={!flipped || busy} onClick={() => void rate('again')}>
          <strong>{labels.again}</strong><small>{labels.againHint}</small>
        </button>
        <button type="button" className="rate-button hard" disabled={!flipped || busy} onClick={() => void rate('hard')}>
          <strong>{labels.hard}</strong><small>{labels.hardHint}</small>
        </button>
        <button type="button" className="rate-button easy" disabled={!flipped || busy} onClick={() => void rate('easy')}>
          <strong>{labels.easy}</strong><small>{labels.easyHint}</small>
        </button>
      </div>
      <p className="flash-keys">{labels.keys}</p>
    </section>
  );
}

function CardBack({ card, labels }: { card: FlashCard; labels: Record<string, string> }) {
  return (
    <div className="card-back-layout">
      <div className="card-image">
        {card.image_url
          ? <img src={card.image_url} alt={card.meaning} loading="lazy" />
          : <div className="card-image-placeholder"><span lang="ja">{card.front}</span><small>{labels.noImage}</small></div>}
      </div>
      <div className="card-details">
        <p className="card-meaning">{card.meaning}</p>
        {card.type === 'vocabulary' ? (
          <p className="card-reading" lang="ja">{card.reading}{card.romaji && <span> · {card.romaji}</span>}</p>
        ) : (
          <>
            <dl className="card-kanji-facts">
              <div><dt>{labels.onyomi}</dt><dd lang="ja">{card.onyomi || '—'}</dd></div>
              <div><dt>{labels.kunyomi}</dt><dd lang="ja">{card.kunyomi || '—'}</dd></div>
              <div><dt>{labels.strokes}</dt><dd>{card.stroke_count}</dd></div>
            </dl>
            {card.meaning_lang === 'en' && <p className="translation-note">{labels.english}</p>}
            {card.meaning_lang === 'uz' && card.uz_verified === false && <p className="translation-note">{labels.unverified}</p>}
            {!!card.examples?.length && (
              <div className="card-example">
                <span className="card-label">{labels.word}</span>
                <ul className="card-word-list">
                  {card.examples.map((example) => (
                    <li key={example.word}><strong lang="ja">{example.word}</strong> <span className="card-example-reading" lang="ja">{example.reading}</span> — {example.meaning}{example.lang === 'en' && <span className="lang-badge">EN</span>}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
        {card.example && (
          <div className="card-example">
            <span className="card-label">{labels.example}</span>
            <p lang="ja">{card.example}</p>
            <p className="card-example-reading" lang="ja">{card.example_reading}</p>
            {card.example_romaji && <p className="card-example-reading">{card.example_romaji}</p>}
            <p className="card-example-translation">{card.example_translation}</p>
          </div>
        )}
      </div>
    </div>
  );
}
