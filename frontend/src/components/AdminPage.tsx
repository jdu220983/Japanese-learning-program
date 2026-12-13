import { useEffect, useState } from 'react';
import { Language, ThemeMode } from '../types/auth';
import { LanguageSelector } from './LanguageSelector';
import { ThemeSwitcher } from './ThemeSwitcher';
import { AdminCardImages } from './AdminCardImages';
import { AdminKanji } from './AdminKanji';
import { AdminVocabulary } from './AdminVocabulary';

type AdminPageProps = { language: Language; theme: ThemeMode; onLanguageChange: (language: Language) => void; onThemeChange: (theme: ThemeMode) => void };
type Summary = Record<string, number>;
type Lesson = { id: string; jlpt_level: string; category: string; lesson_number: number; title: string; description: string; published: boolean };
type NewLesson = { id: string; jlpt_level: string; category: string; lesson_number: number; estimated_duration: number; title: string; description: string };

const labels: Record<Language, Record<string, string>> = {
  uz: { title: 'Admin panel', subtitle: 'Platformani boshqarish', username: 'Admin foydalanuvchi nomi', password: 'Parol', connect: 'Kirish', refresh: 'Yangilash', summary: 'Umumiy ko‘rsatkichlar', grammar: 'Grammatika darslari', kanji: 'Kanji darslari', vocabulary: 'So‘zlar darslari', words: 'Lug‘at so‘zlari', completed: 'Tugallangan yozuvlar', lessons: 'Darslar', create: 'Yangi dars', createLesson: 'Dars yaratish', delete: 'O‘chirish', edit: 'Tahrirlash', save: 'Saqlash', cancel: 'Bekor qilish', published: 'Nashr qilingan', unpublished: 'Nashr qilinmagan', error: 'Admin API ga ulanish amalga oshmadi.' },
  ru: { title: 'Админ-панель', subtitle: 'Управление платформой', username: 'Имя администратора', password: 'Пароль', connect: 'Войти', refresh: 'Обновить', summary: 'Общая статистика', grammar: 'Уроки грамматики', kanji: 'Уроки кандзи', vocabulary: 'Уроки слов', words: 'Слова словаря', completed: 'Завершённые записи', lessons: 'Уроки', create: 'Новый урок', createLesson: 'Создать урок', delete: 'Удалить', edit: 'Изменить', save: 'Сохранить', cancel: 'Отмена', published: 'Опубликовано', unpublished: 'Не опубликовано', error: 'Не удалось подключиться к Admin API.' },
  en: { title: 'Admin Panel', subtitle: 'Manage the platform', username: 'Admin username', password: 'Password', connect: 'Sign in', refresh: 'Refresh', summary: 'Summary', grammar: 'Grammar lessons', kanji: 'Kanji lessons', vocabulary: 'Vocabulary lessons', words: 'Vocabulary items', completed: 'Completed records', lessons: 'Lessons', create: 'New lesson', createLesson: 'Create lesson', delete: 'Delete', edit: 'Edit', save: 'Save', cancel: 'Cancel', published: 'Published', unpublished: 'Unpublished', error: 'Could not connect to the Admin API.' },
  ja: { title: '管理パネル', subtitle: 'プラットフォームを管理', username: '管理者ユーザー名', password: 'パスワード', connect: 'ログイン', refresh: '更新', summary: '概要', grammar: '文法レッスン', kanji: '漢字レッスン', vocabulary: '単語レッスン', words: '単語項目', completed: '完了記録', lessons: 'レッスン', create: '新しいレッスン', createLesson: 'レッスンを作成', delete: '削除', edit: '編集', save: '保存', cancel: 'キャンセル', published: '公開済み', unpublished: '非公開', error: 'Admin APIに接続できません。' },
};

const emptyLesson: NewLesson = { id: '', jlpt_level: 'n5', category: 'grammar', lesson_number: 1, estimated_duration: 20, title: '', description: '' };

export function AdminPage({ language, theme, onLanguageChange, onThemeChange }: AdminPageProps) {
  const copy = labels[language];
  const [token, setToken] = useState(() => window.sessionStorage.getItem('admin-token') ?? '');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [summary, setSummary] = useState<Summary | null>(null);
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [editing, setEditing] = useState<string | null>(null);
  const [draft, setDraft] = useState<Partial<Lesson>>({});
  const [newLesson, setNewLesson] = useState<NewLesson>(emptyLesson);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const request = async (path: string, options: RequestInit = {}, authToken = token) => {
    const response = await fetch(`/api/v1/admin${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${authToken}`, ...(options.headers ?? {}) },
    });
    if (response.status === 401) {
      // Expired or invalid session: forget the token and show the login form again.
      window.sessionStorage.removeItem('admin-token');
      setToken('');
    }
    if (!response.ok) throw new Error((await response.json().catch(() => null))?.detail ?? copy.error);
    return response.json();
  };

  const load = async (authToken = token) => {
    if (!authToken) return;
    setIsLoading(true);
    setError('');
    try {
      const [nextSummary, nextLessons] = await Promise.all([
        request('/summary', {}, authToken),
        request('/lessons', {}, authToken),
      ]);
      setSummary(nextSummary);
      setLessons(nextLessons);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : copy.error);
      setSummary(null);
      setLessons([]);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { if (token) void load(); }, []);

  const login = async () => {
    setIsLoading(true);
    setError('');
    try {
      const response = await fetch('/api/v1/admin/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      if (!response.ok) throw new Error((await response.json().catch(() => null))?.detail ?? copy.error);
      const data = await response.json() as { access_token: string };
      setToken(data.access_token);
      window.sessionStorage.setItem('admin-token', data.access_token);
      await load(data.access_token);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : copy.error);
    } finally {
      setIsLoading(false);
    }
  };

  const createLesson = async () => {
    try {
      const created = await request('/lessons', { method: 'POST', body: JSON.stringify(newLesson) });
      setLessons((current) => [...current, created]);
      setNewLesson(emptyLesson);
    } catch (requestError) { setError(requestError instanceof Error ? requestError.message : copy.error); }
  };

  const saveLesson = async (lessonId: string) => {
    try {
      const updated = await request(`/lessons/${lessonId}`, { method: 'PATCH', body: JSON.stringify(draft) });
      setLessons((current) => current.map((lesson) => lesson.id === lessonId ? updated : lesson));
      setEditing(null);
      setDraft({});
    } catch (requestError) { setError(requestError instanceof Error ? requestError.message : copy.error); }
  };

  const deleteLesson = async (lessonId: string) => {
    if (!window.confirm(`${copy.delete}?`)) return;
    try {
      await request(`/lessons/${lessonId}`, { method: 'DELETE' });
      setLessons((current) => current.map((lesson) => lesson.id === lessonId ? { ...lesson, published: false } : lesson));
    } catch (requestError) { setError(requestError instanceof Error ? requestError.message : copy.error); }
  };

  if (!token) return <main className="admin-page"><AdminHeader {...{ language, theme, onLanguageChange, onThemeChange }} copy={copy} /><section className="admin-access-card"><label><span>{copy.username}</span><input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" /></label><label><span>{copy.password}</span><input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" /></label><button type="button" className="primary-button compact" onClick={() => void login()}>{copy.connect}</button>{error && <p className="admin-error">{error}</p>}</section></main>;

  return <main className="admin-page"><AdminHeader {...{ language, theme, onLanguageChange, onThemeChange }} copy={copy} />{error && <p className="admin-error">{error}</p>}{isLoading && <p className="lessons-state">Loading...</p>}{summary && <><section className="admin-section"><div className="admin-section-title"><h2>{copy.summary}</h2><button type="button" className="secondary-button" onClick={() => void load()}>{copy.refresh}</button></div><div className="admin-stat-grid"><AdminStat label={copy.grammar} value={summary.grammar_lessons} /><AdminStat label={copy.kanji} value={summary.kanji_lessons} /><AdminStat label={copy.vocabulary} value={summary.vocabulary_lessons} /><AdminStat label={copy.words} value={summary.vocabulary_items} /><AdminStat label={copy.completed} value={summary.completed_lesson_records + summary.completed_vocabulary_records} /></div></section><section className="admin-section"><h2>{copy.create}</h2><div className="admin-create-grid"><input placeholder="id" value={newLesson.id} onChange={(event) => setNewLesson({ ...newLesson, id: event.target.value })} /><select value={newLesson.jlpt_level} onChange={(event) => setNewLesson({ ...newLesson, jlpt_level: event.target.value })}><option value="n5">N5</option><option value="n4">N4</option><option value="n3">N3</option><option value="n2">N2</option><option value="n1">N1</option></select><select value={newLesson.category} onChange={(event) => setNewLesson({ ...newLesson, category: event.target.value })}><option value="grammar">Grammar</option><option value="kanji">Kanji</option></select><input type="number" min="1" value={newLesson.lesson_number} onChange={(event) => setNewLesson({ ...newLesson, lesson_number: Number(event.target.value) })} /><input type="number" min="1" max="300" title="Minutes" aria-label="Minutes" value={newLesson.estimated_duration} onChange={(event) => setNewLesson({ ...newLesson, estimated_duration: Number(event.target.value) })} /><input placeholder="Title" value={newLesson.title} onChange={(event) => setNewLesson({ ...newLesson, title: event.target.value })} /><input placeholder="Description" value={newLesson.description} onChange={(event) => setNewLesson({ ...newLesson, description: event.target.value })} /><button type="button" className="primary-button compact" onClick={() => void createLesson()}>{copy.createLesson}</button></div></section><section className="admin-section"><h2>{copy.lessons}</h2><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>JLPT</th><th>Category</th><th>#</th><th>Title</th><th>Status</th><th /></tr></thead><tbody>{lessons.map((lesson) => <tr key={lesson.id}>{editing === lesson.id ? <><td>{lesson.jlpt_level.toUpperCase()}</td><td>{lesson.category}</td><td>{lesson.lesson_number}</td><td><input value={draft.title ?? lesson.title} onChange={(event) => setDraft({ ...draft, title: event.target.value })} /><textarea value={draft.description ?? lesson.description} onChange={(event) => setDraft({ ...draft, description: event.target.value })} /></td><td><label className="admin-publish"><input type="checkbox" checked={draft.published ?? lesson.published} onChange={(event) => setDraft({ ...draft, published: event.target.checked })} /> {draft.published ?? lesson.published ? copy.published : copy.unpublished}</label></td><td><button type="button" className="text-button" onClick={() => void saveLesson(lesson.id)}>{copy.save}</button><button type="button" className="text-button" onClick={() => setEditing(null)}>{copy.cancel}</button></td></> : <><td>{lesson.jlpt_level.toUpperCase()}</td><td>{lesson.category}</td><td>{lesson.lesson_number}</td><td><strong>{lesson.title}</strong><small>{lesson.description}</small></td><td>{lesson.published ? copy.published : copy.unpublished}</td><td><button type="button" className="text-button" onClick={() => { setEditing(lesson.id); setDraft(lesson); }}>{copy.edit}</button><button type="button" className="text-button" onClick={() => void deleteLesson(lesson.id)}>{copy.delete}</button></td></>}</tr>)}</tbody></table></div></section></>}{summary && <><AdminVocabulary token={token} /><AdminKanji token={token} /><AdminCardImages token={token} /></>}</main>;
}

function AdminHeader({ language, theme, onLanguageChange, onThemeChange, copy }: AdminPageProps & { copy: Record<string, string> }) {
  return <header className="admin-header"><div><p className="lessons-eyebrow">ADMINISTRATION</p><h1>{copy.title}</h1><p>{copy.subtitle}</p></div><div className="admin-header-controls"><LanguageSelector value={language} onChange={onLanguageChange} /><ThemeSwitcher language={language} theme={theme} onChange={onThemeChange} /></div></header>;
}

function AdminStat({ label, value }: { label: string; value: number }) {
  return <article className="admin-stat-card"><span>{label}</span><strong>{value}</strong></article>;
}
