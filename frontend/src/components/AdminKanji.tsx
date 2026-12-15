import { useCallback, useEffect, useState } from 'react';
import { Language } from '../types/auth';
import { adminText, errorMessage, fill } from './adminText';

type Example = { position: number; word: string; reading: string; meaning_uz: string | null; meaning_en: string };
type Row = { id: string; character: string; meaning_uz: string | null; meaning_en: string; uz_verified: boolean; onyomi: string; kunyomi: string; examples: Example[] };
type Status = 'unverified' | 'untranslated' | 'all';

// Review of the Uzbek kanji translations (machine-assisted, shown as "not reviewed" until confirmed here).
export function AdminKanji({ token, language }: { token: string; language: Language }) {
  const t = adminText[language];
  const k = t.kanjiReview;
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
  const [level, setLevel] = useState('n5');
  const [status, setStatus] = useState<Status>('unverified');
  const [rows, setRows] = useState<Row[]>([]);
  const [drafts, setDrafts] = useState<Record<string, { meaning: string; examples: Record<number, string> }>>({});
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null);

  const load = useCallback(() => {
    fetch(`/api/v1/admin/kanji?level=${level}&status=${status}`, { headers })
      .then((r) => (r.ok ? r.json() as Promise<Row[]> : Promise.reject(new Error(String(r.status)))))
      .then((data) => { setRows(data); setDrafts({}); })
      .catch(() => setMessage({ kind: 'error', text: k.loadError }));
  }, [level, status, token]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(load, [load]);

  const draftOf = (row: Row) => drafts[row.id] ?? { meaning: row.meaning_uz ?? '', examples: Object.fromEntries(row.examples.map((e) => [e.position, e.meaning_uz ?? ''])) };

  const save = async (row: Row, verified: boolean) => {
    const draft = draftOf(row);
    const response = await fetch(`/api/v1/admin/kanji/${encodeURIComponent(row.id)}`, {
      method: 'PATCH', headers,
      body: JSON.stringify({ meaning_uz: draft.meaning, uz_verified: verified, examples: row.examples.map((e) => ({ position: e.position, meaning_uz: draft.examples[e.position] ?? '' })) }),
    });
    const data = await response.json().catch(() => null);
    setMessage(response.ok ? { kind: 'success', text: `✓ ${row.character}` } : { kind: 'error', text: errorMessage(data, `Error ${response.status}`) });
    if (response.ok) load();
  };

  const statuses: Status[] = ['unverified', 'untranslated', 'all'];

  return (
    <section className="promo-card admin-card">
      <div className="admin-card-head">
        <div><h2>{k.heading} <span className="admin-count">{rows.length}</span></h2><p className="admin-muted">{k.hint}</p></div>
      </div>
      <div className="admin-toolbar">
        <div className="segmented">
          {['n5', 'n4', 'n3', 'n2', 'n1'].map((code) => <button key={code} type="button" className={level === code ? 'active' : ''} onClick={() => setLevel(code)}>{code.toUpperCase()}</button>)}
        </div>
        <div className="segmented">
          {statuses.map((code) => <button key={code} type="button" className={status === code ? 'active' : ''} onClick={() => setStatus(code)}>{k[code]}</button>)}
        </div>
      </div>
      {message && <p className={`admin-inline-note ${message.kind}`}>{message.text}</p>}
      <div className="admin-kanji-grid">
        {rows.slice(0, 60).map((row) => {
          const draft = draftOf(row);
          const update = (change: Partial<typeof draft>) => setDrafts({ ...drafts, [row.id]: { ...draft, ...change } });
          return (
            <article key={row.id} className={`admin-kanji-card${row.uz_verified ? ' verified' : ''}`}>
              <div className="admin-kanji-side">
                <span className="admin-kanji-big" lang="ja">{row.character}</span>
                {row.uz_verified && <span className="admin-status on">✓ {k.verified}</span>}
              </div>
              <div className="admin-kanji-body">
                <p className="admin-kanji-meta"><b>EN</b> {row.meaning_en}<span lang="ja">{row.onyomi} / {row.kunyomi}</span></p>
                <label className="admin-field"><span>{k.meaning}</span>
                  <input value={draft.meaning} onChange={(event) => update({ meaning: event.target.value })} />
                </label>
                {row.examples.length > 0 && <p className="admin-kanji-examples-title">{k.examples}</p>}
                {row.examples.map((example) => (
                  <label key={example.position} className="admin-kanji-example">
                    <span lang="ja">{example.word} <small>({example.reading})</small></span>
                    <input value={draft.examples[example.position] ?? ''} placeholder={example.meaning_en}
                      onChange={(event) => update({ examples: { ...draft.examples, [example.position]: event.target.value } })} />
                  </label>
                ))}
                <div className="admin-actions">
                  <button type="button" className="primary-button compact" disabled={!draft.meaning.trim()} onClick={() => void save(row, true)}>✓ {k.verify}</button>
                  <button type="button" className="secondary-button" onClick={() => void save(row, row.uz_verified)}>{t.save}</button>
                </div>
              </div>
            </article>
          );
        })}
      </div>
      {!rows.length && <p className="admin-empty">{k.empty}</p>}
      {rows.length > 60 && <p className="admin-muted">{fill(k.firstShown, rows.length)}</p>}
    </section>
  );
}
