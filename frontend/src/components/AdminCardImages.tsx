import { ChangeEvent, useEffect, useState } from 'react';

type CardRow = { id: string; lesson_id: string; front: string; meaning: string; image_url: string | null };
type CardType = 'vocabulary' | 'kanji';

const MAX_BYTES = 2 * 1024 * 1024;
const TYPES = ['image/png', 'image/jpeg', 'image/webp'];

// Pictures shown on the back of flashcards. Uses the administrator token (Bearer), like the rest of /admin.
export function AdminCardImages({ token }: { token: string }) {
  const [cardType, setCardType] = useState<CardType>('vocabulary');
  const [rows, setRows] = useState<CardRow[]>([]);
  const [filter, setFilter] = useState('');
  const [message, setMessage] = useState('');

  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    fetch(`/api/v1/admin/cards?card_type=${cardType}`, { headers })
      .then((response) => (response.ok ? response.json() as Promise<CardRow[]> : Promise.reject(new Error(String(response.status)))))
      .then(setRows)
      .catch(() => setMessage('Could not load cards.'));
  }, [cardType, token]); // eslint-disable-line react-hooks/exhaustive-deps

  const path = (id: string) => cardType === 'vocabulary' ? `/api/v1/admin/vocabulary/items/${encodeURIComponent(id)}/image` : `/api/v1/admin/kanji/${encodeURIComponent(id)}/image`;

  const upload = async (row: CardRow, event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (!TYPES.includes(file.type)) { setMessage('Only PNG, JPEG or WebP.'); return; }
    if (file.size > MAX_BYTES) { setMessage('The file is larger than 2 MB.'); return; }
    const response = await fetch(path(row.id), { method: 'PUT', headers: { ...headers, 'Content-Type': file.type }, body: file });
    const data = await response.json().catch(() => null) as { image_url?: string; detail?: { message?: string } | string } | null;
    if (!response.ok) { setMessage(typeof data?.detail === 'string' ? data.detail : data?.detail?.message ?? 'Upload failed.'); return; }
    setRows((current) => current.map((item) => item.id === row.id ? { ...item, image_url: data?.image_url ?? null } : item));
    setMessage(`✓ ${row.front}`);
  };

  const remove = async (row: CardRow) => {
    const response = await fetch(path(row.id), { method: 'DELETE', headers });
    if (response.ok) setRows((current) => current.map((item) => item.id === row.id ? { ...item, image_url: null } : item));
  };

  const visible = rows.filter((row) => `${row.front} ${row.meaning} ${row.lesson_id}`.toLowerCase().includes(filter.toLowerCase().trim()));

  return (
    <section className="admin-section">
      <div className="admin-section-title">
        <h2>Flashcard pictures</h2>
        <div className="segmented">
          <button type="button" className={cardType === 'vocabulary' ? 'active' : ''} onClick={() => setCardType('vocabulary')}>単語 Words</button>
          <button type="button" className={cardType === 'kanji' ? 'active' : ''} onClick={() => setCardType('kanji')}>漢字 Kanji</button>
        </div>
      </div>
      <input className="admin-filter" placeholder="Search" value={filter} onChange={(event) => setFilter(event.target.value)} />
      {message && <p className="admin-image-message">{message}</p>}
      <div className="admin-image-grid">
        {visible.map((row) => (
          <article key={row.id} className="admin-image-card">
            <div className="admin-image-preview">{row.image_url ? <img src={row.image_url} alt={row.meaning} /> : <span lang="ja">{row.front}</span>}</div>
            <strong lang="ja">{row.front}</strong>
            <small>{row.meaning} · {row.lesson_id}</small>
            <div className="admin-image-actions">
              <label className="secondary-button">{row.image_url ? 'Replace' : 'Upload'}
                <input type="file" accept={TYPES.join(',')} hidden onChange={(event) => void upload(row, event)} />
              </label>
              {row.image_url && <button type="button" className="text-button" onClick={() => void remove(row)}>Delete</button>}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
