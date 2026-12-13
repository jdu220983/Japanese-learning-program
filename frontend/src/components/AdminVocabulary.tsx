import { ChangeEvent, FormEvent, useCallback, useEffect, useState } from 'react';

type Lesson = { id: string; lesson_number: number; title: string; word_count: number; complete: boolean; expected_count: number | null };
type Book = { id: string; title: string; jlpt_level: string; kind: string; lessons: Lesson[] };
type Word = { id: string; japanese: string; hiragana: string; romaji: string | null; meaning: string; usage: string;
  example: string; example_reading: string; example_romaji: string | null; example_translation: string };
type ImportReport = { valid: number; errors: { row: number; errors: string[] }[]; saved: number; dry_run: boolean };

const FIELDS: { key: keyof Word; label: string; required?: boolean; ja?: boolean }[] = [
  { key: 'japanese', label: 'Japanese (kanji/kana)', required: true, ja: true },
  { key: 'hiragana', label: 'Hiragana', required: true, ja: true },
  { key: 'romaji', label: 'Romaji' },
  { key: 'meaning', label: 'O‘zbekcha tarjima', required: true },
  { key: 'example', label: 'Misol (yaponcha)', ja: true },
  { key: 'example_reading', label: 'Misol o‘qilishi', ja: true },
  { key: 'example_translation', label: 'Misol tarjimasi' },
];
const CSV_COLUMNS = ['japanese', 'hiragana', 'romaji', 'meaning', 'example', 'example_reading', 'example_translation'];
const EMPTY: Record<string, string> = Object.fromEntries(FIELDS.map((f) => [f.key, '']));

// Minimal RFC 4180 CSV parser (quotes, commas, newlines inside quotes).
function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [], cell = '', quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { cell += '"'; i += 1; }
      else if (ch === '"') quoted = false;
      else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ',' || ch === ';' || ch === '\t') { row.push(cell); cell = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i += 1;
      row.push(cell); cell = '';
      if (row.some((value) => value.trim())) rows.push(row);
      row = [];
    } else cell += ch;
  }
  row.push(cell);
  if (row.some((value) => value.trim())) rows.push(row);
  return rows;
}

export function AdminVocabulary({ token }: { token: string }) {
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
  const [books, setBooks] = useState<Book[]>([]);
  const [bookId, setBookId] = useState('mnn-1');
  const [lessonId, setLessonId] = useState('');
  const [words, setWords] = useState<Word[]>([]);
  const [form, setForm] = useState<Record<string, string>>(EMPTY);
  const [editing, setEditing] = useState<string | null>(null);
  const [message, setMessage] = useState('');
  const [importRows, setImportRows] = useState<Record<string, string>[] | null>(null);
  const [report, setReport] = useState<ImportReport | null>(null);

  const call = useCallback(async <T,>(path: string, init: RequestInit = {}): Promise<T> => {
    const response = await fetch(path, { ...init, headers: { ...headers, ...(init.headers ?? {}) } });
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = data?.detail;
      throw new Error(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map((d: { msg: string }) => d.msg).join('; ') : detail?.message ?? `Error ${response.status}`);
    }
    return data as T;
  }, [token]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadBooks = useCallback(() => call<Book[]>('/api/v1/admin/textbooks').then(setBooks).catch((e: Error) => setMessage(e.message)), [call]);
  const loadWords = useCallback(() => {
    if (!lessonId) { setWords([]); return; }
    call<Word[]>(`/api/v1/admin/vocabulary/lessons/${lessonId}/items`).then(setWords).catch((e: Error) => setMessage(e.message));
  }, [call, lessonId]);
  useEffect(() => { void loadBooks(); }, [loadBooks]);
  useEffect(loadWords, [loadWords]);

  const book = books.find((item) => item.id === bookId);
  const lesson = book?.lessons.find((item) => item.id === lessonId);
  useEffect(() => { if (book && !book.lessons.some((l) => l.id === lessonId)) setLessonId(book.lessons[0]?.id ?? ''); }, [book, lessonId]);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    try {
      if (editing) await call(`/api/v1/admin/vocabulary/items/${editing}`, { method: 'PATCH', body: JSON.stringify(form) });
      else await call(`/api/v1/admin/vocabulary/lessons/${lessonId}/items`, { method: 'POST', body: JSON.stringify({ ...form, romaji: form.romaji || null }) });
      setMessage(`✓ ${form.japanese}`);
      setForm(EMPTY); setEditing(null);
      loadWords(); void loadBooks();
    } catch (e) { setMessage((e as Error).message); }
  };

  const remove = async (word: Word) => {
    if (!window.confirm(`${word.japanese} — o‘chirilsinmi?`)) return;
    await call(`/api/v1/admin/vocabulary/items/${word.id}`, { method: 'DELETE' }).catch((e: Error) => setMessage(e.message));
    loadWords(); void loadBooks();
  };

  const setComplete = async (complete: boolean) => {
    // optimistic: the checkbox reacts at once; the server state is reloaded afterwards (and wins on error)
    setBooks((current) => current.map((item) => ({ ...item, lessons: item.lessons.map((l) => l.id === lessonId ? { ...l, complete } : l) })));
    await call(`/api/v1/admin/vocabulary/lessons/${lessonId}`, { method: 'PATCH', body: JSON.stringify({ complete }) }).catch((e: Error) => setMessage(e.message));
    void loadBooks();
  };

  const readFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > 900_000) { setMessage('File is too large (max ~900 KB).'); return; }
    const text = await file.text();
    let rows: Record<string, string>[];
    try {
      if (file.name.toLowerCase().endsWith('.json')) {
        rows = JSON.parse(text);
        if (!Array.isArray(rows)) throw new Error('JSON must be an array of words');
      } else {
        const table = parseCsv(text.replace(/^﻿/, ''));
        const header = table[0].map((h) => h.trim().toLowerCase());
        const hasHeader = header.includes('japanese');
        const columns = hasHeader ? header : CSV_COLUMNS;
        rows = table.slice(hasHeader ? 1 : 0).map((cells) => Object.fromEntries(columns.map((c, i) => [c, (cells[i] ?? '').trim()])));
      }
    } catch (e) { setMessage(`Could not read the file: ${(e as Error).message}`); return; }
    setImportRows(rows);
    try {
      setReport(await call<ImportReport>(`/api/v1/admin/vocabulary/lessons/${lessonId}/import`, { method: 'POST', body: JSON.stringify({ items: rows, dry_run: true }) }));
    } catch (e) { setMessage((e as Error).message); }
  };

  const confirmImport = async () => {
    if (!importRows) return;
    try {
      const result = await call<ImportReport>(`/api/v1/admin/vocabulary/lessons/${lessonId}/import`, { method: 'POST', body: JSON.stringify({ items: importRows, dry_run: false }) });
      setMessage(`✓ ${result.saved} words saved`);
      setImportRows(null); setReport(null); loadWords(); void loadBooks();
    } catch (e) { setMessage((e as Error).message); }
  };

  return (
    <section className="admin-section admin-vocab">
      <div className="admin-section-title"><h2>So‘zlar (darslik bo‘yicha)</h2></div>
      <div className="admin-vocab-pickers">
        <label>Darslik
          <select value={bookId} onChange={(event) => { setBookId(event.target.value); setLessonId(''); }}>
            {books.map((item) => <option key={item.id} value={item.id}>{item.jlpt_level.toUpperCase()} · {item.title}</option>)}
          </select>
        </label>
        <label>Dars
          <select value={lessonId} onChange={(event) => setLessonId(event.target.value)}>
            {book?.lessons.map((item) => <option key={item.id} value={item.id}>{book.kind === 'topics' ? item.title : `${item.lesson_number}-dars`} ({item.word_count}){item.complete ? ' ✓' : ''}</option>)}
          </select>
        </label>
        {lesson && (
          <label className="admin-publish"><input type="checkbox" checked={lesson.complete} disabled={!lesson.word_count}
            onChange={(event) => void setComplete(event.target.checked)} /> Dars to‘liq kiritildi</label>
        )}
      </div>
      {message && <p className="admin-image-message">{message}</p>}

      <form className="admin-word-form" onSubmit={(event) => void save(event)}>
        {FIELDS.map((field) => (
          <label key={field.key}><span>{field.label}{field.required ? ' *' : ''}</span>
            <input lang={field.ja ? 'ja' : undefined} value={form[field.key] ?? ''} required={field.required} maxLength={300}
              onChange={(event) => setForm({ ...form, [field.key]: event.target.value })} />
          </label>
        ))}
        <div className="admin-word-actions">
          <button type="submit" className="primary-button compact" disabled={!lessonId}>{editing ? 'Saqlash' : 'So‘z qo‘shish'}</button>
          {editing && <button type="button" className="secondary-button" onClick={() => { setEditing(null); setForm(EMPTY); }}>Bekor qilish</button>}
          <label className="secondary-button">CSV / JSON import
            <input type="file" accept=".csv,.tsv,.txt,.json" hidden onChange={(event) => void readFile(event)} />
          </label>
        </div>
        <small className="admin-hint">CSV ustunlari: {CSV_COLUMNS.join(', ')} (birinchi qator — sarlavha bo‘lishi mumkin)</small>
      </form>

      {report && (
        <div className="admin-import-report">
          <strong>Import tekshiruvi: {report.valid} to‘g‘ri, {report.errors.length} xato</strong>
          {report.errors.length > 0 && <ul>{report.errors.slice(0, 20).map((e) => <li key={e.row}>Qator {e.row}: {e.errors.join('; ')}</li>)}</ul>}
          <div className="admin-word-actions">
            <button type="button" className="primary-button compact" disabled={report.errors.length > 0 || !report.valid} onClick={() => void confirmImport()}>Saqlash ({report.valid})</button>
            <button type="button" className="secondary-button" onClick={() => { setReport(null); setImportRows(null); }}>Bekor qilish</button>
          </div>
        </div>
      )}

      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead><tr><th>#</th><th>So‘z</th><th>O‘qilishi</th><th>Tarjima</th><th>Misol</th><th /></tr></thead>
          <tbody>
            {words.map((word, index) => (
              <tr key={word.id}>
                <td>{index + 1}</td>
                <td lang="ja"><strong>{word.japanese}</strong></td>
                <td lang="ja">{word.hiragana}{word.romaji ? <small> · {word.romaji}</small> : null}</td>
                <td>{word.meaning}</td>
                <td><span lang="ja">{word.example}</span>{word.example_translation && <small>{word.example_translation}</small>}</td>
                <td>
                  <button type="button" className="text-button" onClick={() => { setEditing(word.id); setForm(Object.fromEntries(FIELDS.map((f) => [f.key, (word[f.key] as string) ?? '']))); }}>Tahrirlash</button>
                  <button type="button" className="text-button" onClick={() => void remove(word)}>O‘chirish</button>
                </td>
              </tr>
            ))}
            {!words.length && <tr><td colSpan={6}>Bu darsda hali so‘zlar yo‘q.</td></tr>}
          </tbody>
        </table>
      </div>
    </section>
  );
}
