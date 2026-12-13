import { useCallback, useEffect, useState } from 'react';

type Example = { position: number; word: string; reading: string; meaning_uz: string | null; meaning_en: string };
type Row = { id: string; character: string; meaning_uz: string | null; meaning_en: string; uz_verified: boolean; onyomi: string; kunyomi: string; examples: Example[] };

// Review of the Uzbek kanji translations (machine-assisted, shown as "not reviewed" until confirmed here).
export function AdminKanji({ token }: { token: string }) {
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
  const [level, setLevel] = useState('n5');
  const [status, setStatus] = useState<'unverified' | 'untranslated' | 'all'>('unverified');
  const [rows, setRows] = useState<Row[]>([]);
  const [drafts, setDrafts] = useState<Record<string, { meaning: string; examples: Record<number, string> }>>({});
  const [message, setMessage] = useState('');

  const load = useCallback(() => {
    fetch(`/api/v1/admin/kanji?level=${level}&status=${status}`, { headers })
      .then((r) => (r.ok ? r.json() as Promise<Row[]> : Promise.reject(new Error(String(r.status)))))
      .then((data) => { setRows(data); setDrafts({}); })
      .catch(() => setMessage('Could not load kanji.'));
  }, [level, status, token]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(load, [load]);

  const draftOf = (row: Row) => drafts[row.id] ?? { meaning: row.meaning_uz ?? '', examples: Object.fromEntries(row.examples.map((e) => [e.position, e.meaning_uz ?? ''])) };

  const save = async (row: Row, verified: boolean) => {
    const draft = draftOf(row);
    const response = await fetch(`/api/v1/admin/kanji/${row.id}`, {
      method: 'PATCH', headers,
      body: JSON.stringify({ meaning_uz: draft.meaning, uz_verified: verified, examples: row.examples.map((e) => ({ position: e.position, meaning_uz: draft.examples[e.position] ?? '' })) }),
    });
    setMessage(response.ok ? `✓ ${row.character}` : `Error ${response.status}`);
    if (response.ok) load();
  };

  return (
    <section className="admin-section admin-kanji">
      <div className="admin-section-title">
        <h2>Kanji tarjimalari</h2>
        <div className="admin-vocab-pickers">
          <select value={level} onChange={(event) => setLevel(event.target.value)}>
            {['n5', 'n4', 'n3', 'n2', 'n1'].map((code) => <option key={code} value={code}>{code.toUpperCase()}</option>)}
          </select>
          <select value={status} onChange={(event) => setStatus(event.target.value as typeof status)}>
            <option value="unverified">Tekshirilmagan</option>
            <option value="untranslated">Tarjima qilinmagan</option>
            <option value="all">Hammasi</option>
          </select>
          <span>{rows.length}</span>
        </div>
      </div>
      {message && <p className="admin-image-message">{message}</p>}
      <div className="admin-kanji-list">
        {rows.slice(0, 60).map((row) => {
          const draft = draftOf(row);
          const update = (change: Partial<typeof draft>) => setDrafts({ ...drafts, [row.id]: { ...draft, ...change } });
          return (
            <article key={row.id} className="admin-kanji-row">
              <span className="admin-kanji-char" lang="ja">{row.character}</span>
              <div className="admin-kanji-fields">
                <small>EN: {row.meaning_en} · {row.onyomi} / {row.kunyomi}</small>
                <input value={draft.meaning} placeholder="O‘zbekcha ma’no" onChange={(event) => update({ meaning: event.target.value })} />
                {row.examples.map((example) => (
                  <label key={example.position}>
                    <span lang="ja">{example.word} ({example.reading})</span>
                    <input value={draft.examples[example.position] ?? ''} placeholder={example.meaning_en}
                      onChange={(event) => update({ examples: { ...draft.examples, [example.position]: event.target.value } })} />
                  </label>
                ))}
                <div className="admin-word-actions">
                  <button type="button" className="secondary-button" onClick={() => void save(row, row.uz_verified)}>Saqlash</button>
                  <button type="button" className="primary-button compact" disabled={!draft.meaning.trim()} onClick={() => void save(row, true)}>✓ Tasdiqlash</button>
                  {row.uz_verified && <span className="fill-badge complete">✓</span>}
                </div>
              </div>
            </article>
          );
        })}
      </div>
      {rows.length > 60 && <p className="admin-hint">Birinchi 60 tasi ko‘rsatilgan — tasdiqlanganlar ro‘yxatdan chiqadi.</p>}
    </section>
  );
}
