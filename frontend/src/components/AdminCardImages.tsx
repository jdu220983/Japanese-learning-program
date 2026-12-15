import { ChangeEvent, useEffect, useState } from 'react';
import { Language } from '../types/auth';
import { adminText, errorMessage, fill } from './adminText';

type CardRow = { id: string; lesson_id: string; front: string; meaning: string; image_url: string | null };
type CardType = 'vocabulary' | 'kanji';

const MAX_BYTES = 2 * 1024 * 1024;
const TYPES = ['image/png', 'image/jpeg', 'image/webp'];

// Pictures shown on the back of flashcards. Uses the administrator token (Bearer), like the rest of /admin.
export function AdminCardImages({ token, language }: { token: string; language: Language }) {
  const t = adminText[language];
  const p = t.images;
  const [cardType, setCardType] = useState<CardType>('vocabulary');
  const [rows, setRows] = useState<CardRow[]>([]);
  const [filter, setFilter] = useState('');
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null);

  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    fetch(`/api/v1/admin/cards?card_type=${cardType}`, { headers })
      .then((response) => (response.ok ? response.json() as Promise<CardRow[]> : Promise.reject(new Error(String(response.status)))))
      .then(setRows)
      .catch(() => setMessage({ kind: 'error', text: p.loadError }));
  }, [cardType, token]); // eslint-disable-line react-hooks/exhaustive-deps

  const path = (id: string) => cardType === 'vocabulary' ? `/api/v1/admin/vocabulary/items/${encodeURIComponent(id)}/image` : `/api/v1/admin/kanji/${encodeURIComponent(id)}/image`;

  const upload = async (row: CardRow, event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (!TYPES.includes(file.type)) { setMessage({ kind: 'error', text: p.onlyTypes }); return; }
    if (file.size > MAX_BYTES) { setMessage({ kind: 'error', text: p.tooLarge }); return; }
    const response = await fetch(path(row.id), { method: 'PUT', headers: { ...headers, 'Content-Type': file.type }, body: file });
    const data = await response.json().catch(() => null) as { image_url?: string } | null;
    if (!response.ok) { setMessage({ kind: 'error', text: errorMessage(data, p.uploadFailed) }); return; }
    setRows((current) => current.map((item) => item.id === row.id ? { ...item, image_url: data?.image_url ?? null } : item));
    setMessage({ kind: 'success', text: `✓ ${row.front}` });
  };

  const remove = async (row: CardRow) => {
    const response = await fetch(path(row.id), { method: 'DELETE', headers });
    if (response.ok) setRows((current) => current.map((item) => item.id === row.id ? { ...item, image_url: null } : item));
  };

  const visible = rows.filter((row) => `${row.front} ${row.meaning} ${row.lesson_id}`.toLowerCase().includes(filter.toLowerCase().trim()));
  const withImage = rows.filter((row) => row.image_url).length;

  return (
    <section className="promo-card admin-card">
      <div className="admin-card-head">
        <div><h2>{p.heading}</h2><p className="admin-muted">{p.hint}</p></div>
        <div className="segmented">
          <button type="button" className={cardType === 'vocabulary' ? 'active' : ''} onClick={() => setCardType('vocabulary')}>単語 {p.words}</button>
          <button type="button" className={cardType === 'kanji' ? 'active' : ''} onClick={() => setCardType('kanji')}>漢字 {p.kanji}</button>
        </div>
      </div>
      <div className="admin-toolbar">
        <input className="admin-search" type="search" placeholder={p.search} value={filter} onChange={(event) => setFilter(event.target.value)} />
        <span className="admin-muted">{fill(p.withImage, withImage, rows.length)}</span>
      </div>
      {message && <p className={`admin-inline-note ${message.kind}`}>{message.text}</p>}
      <div className="admin-image-grid">
        {visible.map((row) => (
          <article key={row.id} className={`admin-image-card${row.image_url ? ' has-image' : ''}`}>
            <div className="admin-image-preview">{row.image_url ? <img src={row.image_url} alt={row.meaning} /> : <span lang="ja">{row.front}</span>}</div>
            <strong lang="ja">{row.front}</strong>
            <small>{row.meaning} · {row.lesson_id}</small>
            <div className="admin-image-actions">
              <label className="admin-btn">{row.image_url ? p.replace : `⇪ ${p.upload}`}
                <input type="file" accept={TYPES.join(',')} hidden onChange={(event) => void upload(row, event)} />
              </label>
              {row.image_url && <button type="button" className="admin-btn danger" onClick={() => void remove(row)}>{p.remove}</button>}
            </div>
          </article>
        ))}
      </div>
      {!visible.length && <p className="admin-empty">{p.empty}</p>}
    </section>
  );
}
