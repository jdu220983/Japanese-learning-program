import { ChangeEvent, FormEvent, useCallback, useEffect, useState } from 'react';
import { Language } from '../types/auth';
import { adminText, errorMessage, fill } from './adminText';

type Lesson = { id: string; lesson_number: number; title: string; word_count: number; complete: boolean; expected_count: number | null };
type Book = { id: string; title: string; jlpt_level: string; kind: string; lessons: Lesson[] };
type Word = { id: string; japanese: string; hiragana: string; romaji: string | null; meaning: string; usage: string;
  example: string; example_reading: string; example_romaji: string | null; example_translation: string };
type ImportReport = { valid: number; errors: { row: number; errors: string[] }[]; saved: number; dry_run: boolean };
type FieldKey = 'japanese' | 'hiragana' | 'romaji' | 'meaning' | 'example' | 'example_reading' | 'example_translation';

const FIELDS: { key: FieldKey; label: 'japanese' | 'hiragana' | 'romaji' | 'meaning' | 'example' | 'exampleReading' | 'exampleTranslation'; required?: boolean; ja?: boolean }[] = [
  { key: 'japanese', label: 'japanese', required: true, ja: true },
  { key: 'hiragana', label: 'hiragana', required: true, ja: true },
  { key: 'romaji', label: 'romaji' },
  { key: 'meaning', label: 'meaning', required: true },
  { key: 'example', label: 'example', ja: true },
  { key: 'example_reading', label: 'exampleReading', ja: true },
  { key: 'example_translation', label: 'exampleTranslation' },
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

export function AdminVocabulary({ token, language }: { token: string; language: Language }) {
  const t = adminText[language];
  const v = t.vocab;
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
  const [books, setBooks] = useState<Book[]>([]);
  const [bookId, setBookId] = useState('mnn-1');
  const [lessonId, setLessonId] = useState('');
  const [words, setWords] = useState<Word[]>([]);
  const [form, setForm] = useState<Record<string, string>>(EMPTY);
  const [editing, setEditing] = useState<string | null>(null);
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null);
  const [importRows, setImportRows] = useState<Record<string, string>[] | null>(null);
  const [report, setReport] = useState<ImportReport | null>(null);

  const call = useCallback(async <T,>(path: string, init: RequestInit = {}): Promise<T> => {
    const response = await fetch(path, { ...init, headers: { ...headers, ...(init.headers ?? {}) } });
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(errorMessage(data, `Error ${response.status}`));
    return data as T;
  }, [token]); // eslint-disable-line react-hooks/exhaustive-deps

  const fail = (e: Error) => setMessage({ kind: 'error', text: e.message });
  const loadBooks = useCallback(() => call<Book[]>('/api/v1/admin/textbooks').then(setBooks).catch(fail), [call]);
  const loadWords = useCallback(() => {
    if (!lessonId) { setWords([]); return; }
    call<Word[]>(`/api/v1/admin/vocabulary/lessons/${encodeURIComponent(lessonId)}/items`).then(setWords).catch(fail);
  }, [call, lessonId]);
  useEffect(() => { void loadBooks(); }, [loadBooks]);
  useEffect(loadWords, [loadWords]);

  const book = books.find((item) => item.id === bookId);
  const lesson = book?.lessons.find((item) => item.id === lessonId);
  useEffect(() => { if (book && !book.lessons.some((l) => l.id === lessonId)) setLessonId(book.lessons[0]?.id ?? ''); }, [book, lessonId]);

  const cancelEdit = () => { setEditing(null); setForm(EMPTY); };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    try {
      if (editing) await call(`/api/v1/admin/vocabulary/items/${encodeURIComponent(editing)}`, { method: 'PATCH', body: JSON.stringify(form) });
      else await call(`/api/v1/admin/vocabulary/lessons/${encodeURIComponent(lessonId)}/items`, { method: 'POST', body: JSON.stringify({ ...form, romaji: form.romaji || null }) });
      setMessage({ kind: 'success', text: `✓ ${form.japanese}` });
      cancelEdit();
      loadWords(); void loadBooks();
    } catch (e) { fail(e as Error); }
  };

  const remove = async (word: Word) => {
    if (!window.confirm(fill(v.confirmDelete, word.japanese))) return;
    await call(`/api/v1/admin/vocabulary/items/${encodeURIComponent(word.id)}`, { method: 'DELETE' }).catch(fail);
    loadWords(); void loadBooks();
  };

  const setComplete = async (complete: boolean) => {
    // optimistic: the checkbox reacts at once; the server state is reloaded afterwards (and wins on error)
    setBooks((current) => current.map((item) => ({ ...item, lessons: item.lessons.map((l) => l.id === lessonId ? { ...l, complete } : l) })));
    await call(`/api/v1/admin/vocabulary/lessons/${encodeURIComponent(lessonId)}`, { method: 'PATCH', body: JSON.stringify({ complete }) }).catch(fail);
    void loadBooks();
  };

  const readFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > 900_000) { setMessage({ kind: 'error', text: v.fileTooLarge }); return; }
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
    } catch (e) { setMessage({ kind: 'error', text: fill(v.fileReadError, (e as Error).message) }); return; }
    setImportRows(rows);
    try {
      setReport(await call<ImportReport>(`/api/v1/admin/vocabulary/lessons/${encodeURIComponent(lessonId)}/import`, { method: 'POST', body: JSON.stringify({ items: rows, dry_run: true }) }));
    } catch (e) { fail(e as Error); }
  };

  const confirmImport = async () => {
    if (!importRows) return;
    try {
      const result = await call<ImportReport>(`/api/v1/admin/vocabulary/lessons/${encodeURIComponent(lessonId)}/import`, { method: 'POST', body: JSON.stringify({ items: importRows, dry_run: false }) });
      setMessage({ kind: 'success', text: fill(v.wordsSaved, result.saved) });
      setImportRows(null); setReport(null); loadWords(); void loadBooks();
    } catch (e) { fail(e as Error); }
  };

  return (
    <>
      <section className="promo-card admin-card">
        <div className="admin-card-head">
          <div><h2>{v.heading}</h2><p className="admin-muted">{v.hint}</p></div>
        </div>
        <div className="admin-form-grid">
          <label className="admin-field span-2"><span>{v.textbook}</span>
            <select value={bookId} onChange={(event) => { setBookId(event.target.value); setLessonId(''); }}>
              {books.map((item) => <option key={item.id} value={item.id}>{item.jlpt_level.toUpperCase()} · {item.title}</option>)}
            </select>
          </label>
          <label className="admin-field span-2"><span>{v.lesson}</span>
            <select value={lessonId} onChange={(event) => setLessonId(event.target.value)}>
              {book?.lessons.map((item) => <option key={item.id} value={item.id}>{book.kind === 'topics' ? item.title : fill(v.lessonN, item.lesson_number)} ({item.word_count}){item.complete ? ' ✓' : ''}</option>)}
            </select>
          </label>
        </div>
        {lesson && (
          <label className="admin-switch admin-switch--row">
            <input type="checkbox" checked={lesson.complete} disabled={!lesson.word_count} onChange={(event) => void setComplete(event.target.checked)} />
            <span>{v.lessonComplete}</span>
          </label>
        )}
        {message && <p className={`admin-inline-note ${message.kind}`}>{message.text}</p>}
      </section>

      <form className={`promo-card admin-card${editing ? ' is-editing' : ''}`} onSubmit={(event) => void save(event)}>
        <div className="admin-card-head">
          <h2>{editing ? `✎ ${v.editWord}` : `＋ ${v.addWord}`}</h2>
          <label className="secondary-button admin-file-button">⇪ {v.importBtn}
            <input type="file" accept=".csv,.tsv,.txt,.json" hidden disabled={!lessonId} onChange={(event) => void readFile(event)} />
          </label>
        </div>
        <div className="admin-form-grid">
          {FIELDS.map((field) => (
            <label key={field.key} className="admin-field"><span>{v[field.label]}{field.required ? ' *' : ''}</span>
              <input lang={field.ja ? 'ja' : undefined} value={form[field.key] ?? ''} required={field.required} maxLength={300}
                onChange={(event) => setForm({ ...form, [field.key]: event.target.value })} />
            </label>
          ))}
        </div>
        <div className="admin-actions">
          <button type="submit" className="primary-button compact" disabled={!lessonId}>{editing ? t.save : v.addWord}</button>
          {editing && <button type="button" className="secondary-button" onClick={cancelEdit}>{t.cancel}</button>}
        </div>
        <small className="admin-muted">{fill(v.csvHint, CSV_COLUMNS.join(', '))}</small>

        {report && (
          <div className="admin-import-report">
            <strong>{fill(v.importCheck, report.valid, report.errors.length)}</strong>
            {report.errors.length > 0 && <ul>{report.errors.slice(0, 20).map((e) => <li key={e.row}>{fill(v.row, e.row)}: {e.errors.join('; ')}</li>)}</ul>}
            <div className="admin-actions">
              <button type="button" className="primary-button compact" disabled={report.errors.length > 0 || !report.valid} onClick={() => void confirmImport()}>{fill(v.saveN, report.valid)}</button>
              <button type="button" className="secondary-button" onClick={() => { setReport(null); setImportRows(null); }}>{t.cancel}</button>
            </div>
          </div>
        )}
      </form>

      <section className="promo-card admin-card">
        <div className="admin-card-head"><h2>{lesson ? (book?.kind === 'topics' ? lesson.title : fill(v.lessonN, lesson.lesson_number)) : v.lesson} <span className="admin-count">{words.length}</span></h2></div>
        <div className="admin-table-wrap">
          <table className="admin-table admin-table--v2">
            <thead><tr><th>#</th><th>{v.colWord}</th><th>{v.colReading}</th><th>{v.colMeaning}</th><th>{v.colExample}</th><th className="align-right">{t.colActions}</th></tr></thead>
            <tbody>
              {words.map((word, index) => (
                <tr key={word.id} className={editing === word.id ? 'is-editing' : undefined}>
                  <td>{index + 1}</td>
                  <td lang="ja"><strong className="admin-jp">{word.japanese}</strong></td>
                  <td lang="ja">{word.hiragana}{word.romaji ? <small>{word.romaji}</small> : null}</td>
                  <td>{word.meaning}</td>
                  <td><span lang="ja">{word.example}</span>{word.example_translation && <small>{word.example_translation}</small>}</td>
                  <td className="align-right">
                    <div className="admin-row-actions">
                      <button type="button" className="admin-btn" onClick={() => { setEditing(word.id); setForm(Object.fromEntries(FIELDS.map((f) => [f.key, (word[f.key] as string | null) ?? '']))); window.scrollTo({ top: 0, behavior: 'smooth' }); }}>✎ {t.edit}</button>
                      <button type="button" className="admin-btn danger" onClick={() => void remove(word)}>🗑 {t.delete}</button>
                    </div>
                  </td>
                </tr>
              ))}
              {!words.length && <tr><td colSpan={6} className="admin-empty">{v.noWords}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
