import { FormEvent, useEffect, useMemo, useState } from 'react';
import { Language, ThemeMode } from '../types/auth';
import { LanguageSelector } from './LanguageSelector';
import { ThemeSwitcher } from './ThemeSwitcher';
import { AdminCardImages } from './AdminCardImages';
import { AdminKanji } from './AdminKanji';
import { AdminVocabulary } from './AdminVocabulary';
import { AdminText, adminText, errorMessage, fill } from './adminText';
import '../admin.css';

type AdminPageProps = { language: Language; theme: ThemeMode; onLanguageChange: (language: Language) => void; onThemeChange: (theme: ThemeMode) => void };
type Summary = Record<string, number>;
type Lesson = { id: string; jlpt_level: string; category: string; lesson_number: number; title: string; description: string; published: boolean };
type NewLesson = { id: string; jlpt_level: string; category: string; lesson_number: number; estimated_duration: number; title: string; description: string };
type AdminTab = 'overview' | 'lessons' | 'vocabulary' | 'kanji' | 'images';
type Notice = { kind: 'error' | 'success'; text: string } | null;

const LEVELS = ['n5', 'n4', 'n3', 'n2', 'n1'];
const TAB_ICONS: Record<AdminTab, string> = { overview: '📊', lessons: '📘', vocabulary: '単', kanji: '漢', images: '🖼' };
const emptyLesson: NewLesson = { id: '', jlpt_level: 'n5', category: 'grammar', lesson_number: 1, estimated_duration: 20, title: '', description: '' };

export function AdminPage({ language, theme, onLanguageChange, onThemeChange }: AdminPageProps) {
  const t = adminText[language];
  const [token, setToken] = useState(() => window.sessionStorage.getItem('admin-token') ?? '');
  const [tab, setTab] = useState<AdminTab>(() => (window.sessionStorage.getItem('admin-tab') as AdminTab | null) ?? 'overview');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [summary, setSummary] = useState<Summary | null>(null);
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [notice, setNotice] = useState<Notice>(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => { window.sessionStorage.setItem('admin-tab', tab); }, [tab]);

  const fail = (requestError: unknown) => setNotice({ kind: 'error', text: requestError instanceof Error ? requestError.message : t.error });

  const forgetToken = () => {
    window.sessionStorage.removeItem('admin-token');
    setToken('');
    setSummary(null);
    setLessons([]);
  };

  // "Sign out" also revokes the token on the server, so a copied token stops working too.
  const signOut = () => {
    if (token) void fetch('/api/v1/admin/logout', { method: 'POST', headers: { Authorization: `Bearer ${token}` } }).catch(() => undefined);
    forgetToken();
  };

  const request = async (path: string, options: RequestInit = {}, authToken = token) => {
    const response = await fetch(`/api/v1/admin${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${authToken}`, ...(options.headers ?? {}) },
    });
    if (response.status === 401) forgetToken(); // expired or invalid session: show the sign-in form again
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(errorMessage(data, t.error));
    return data;
  };

  const load = async (authToken = token) => {
    if (!authToken) return;
    setIsLoading(true);
    try {
      const [nextSummary, nextLessons] = await Promise.all([request('/summary', {}, authToken), request('/lessons', {}, authToken)]);
      setSummary(nextSummary);
      setLessons(nextLessons);
      setNotice(null);
    } catch (requestError) {
      fail(requestError);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { if (token) void load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const login = async (event: FormEvent) => {
    event.preventDefault();
    setIsLoading(true);
    setNotice(null);
    try {
      const response = await fetch('/api/v1/admin/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(errorMessage(data, t.error));
      const accessToken = (data as { access_token: string }).access_token;
      setPassword('');
      setToken(accessToken);
      window.sessionStorage.setItem('admin-token', accessToken);
      await load(accessToken);
    } catch (requestError) {
      fail(requestError);
    } finally {
      setIsLoading(false);
    }
  };

  const header = (
    <header className="dashboard-header">
      <div className="dashboard-header-copy">
        <span className="admin-badge">🛡 {t.badge}</span>
        <h1 className="dashboard-title">{t.title}</h1>
        <p className="dashboard-subtitle">{t.subtitle}</p>
      </div>
      <div className="dashboard-header-actions">
        <LanguageSelector value={language} onChange={onLanguageChange} />
        <ThemeSwitcher language={language} theme={theme} onChange={onThemeChange} />
        {token && (
          <button type="button" className="admin-logout" onClick={signOut} title={t.logout} aria-label={t.logout}>
            <svg viewBox="0 0 24 24" aria-hidden="true" className="selector-icon"><path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 16l-4-4 4-4M6 12h10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </button>
        )}
      </div>
    </header>
  );

  const noticeBar = notice && (
    <div className={`admin-alert ${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}>
      <span>{notice.kind === 'error' ? '⚠️' : '✓'} {notice.text}</span>
      <button type="button" onClick={() => setNotice(null)} aria-label={t.dismiss} title={t.dismiss}>×</button>
    </div>
  );

  if (!token) {
    return (
      <main className="dashboard-page admin-shell">
        <div className="promo-wrapper">
          {header}
          <form className="promo-card admin-login-card" onSubmit={(event) => void login(event)}>
            <div className="admin-login-icon" aria-hidden="true">🔐</div>
            <h2>{t.signInTitle}</h2>
            <p className="admin-muted">{t.signInHint}</p>
            {noticeBar}
            <label className="admin-field"><span>{t.username}</span>
              <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required autoFocus />
            </label>
            <label className="admin-field"><span>{t.password}</span>
              <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required />
            </label>
            <button type="submit" className="primary-button" disabled={isLoading || !username || !password}>{isLoading ? t.loading : t.connect}</button>
          </form>
        </div>
      </main>
    );
  }

  const tabs: AdminTab[] = ['overview', 'lessons', 'vocabulary', 'kanji', 'images'];

  return (
    <main className="dashboard-page admin-shell">
      <div className="promo-wrapper">
        {header}
        <nav className="section-tabs admin-tabs" aria-label={t.title}>
          {tabs.map((key) => (
            <button key={key} type="button" className={tab === key ? 'tab-button active' : 'tab-button'} onClick={() => setTab(key)} aria-current={tab === key ? 'page' : undefined}>
              <span className="admin-tab-icon" aria-hidden="true">{TAB_ICONS[key]}</span>{t.tabs[key]}
              {key === 'lessons' && lessons.length > 0 && <span className="admin-tab-count">{lessons.length}</span>}
            </button>
          ))}
        </nav>
        {noticeBar}
        {isLoading && !summary && <div className="promo-card admin-loading">{t.loading}</div>}

        {tab === 'overview' && summary && <Overview t={t} summary={summary} isLoading={isLoading} onRefresh={() => void load()} onOpen={setTab} />}
        {tab === 'lessons' && <LessonsAdmin t={t} lessons={lessons} setLessons={setLessons} request={request} onNotice={setNotice} />}
        {tab === 'vocabulary' && <AdminVocabulary token={token} language={language} />}
        {tab === 'kanji' && <AdminKanji token={token} language={language} />}
        {tab === 'images' && <AdminCardImages token={token} language={language} />}
      </div>
    </main>
  );
}

function Overview({ t, summary, isLoading, onRefresh, onOpen }: { t: AdminText; summary: Summary; isLoading: boolean; onRefresh: () => void; onOpen: (tab: AdminTab) => void }) {
  const stats = [
    { icon: '文', label: t.grammar, value: summary.grammar_lessons, tone: 'indigo' },
    { icon: '漢', label: t.kanji, value: summary.kanji_lessons, tone: 'violet' },
    { icon: '単', label: t.vocabularyLessons, value: summary.vocabulary_lessons, tone: 'sky' },
    { icon: '📚', label: t.words, value: summary.vocabulary_items, tone: 'amber' },
    { icon: '✓', label: t.completed, value: (summary.completed_lesson_records ?? 0) + (summary.completed_vocabulary_records ?? 0), tone: 'green' },
  ];
  const actions: { tab: AdminTab; label: string; icon: string }[] = [
    { tab: 'lessons', label: t.quickLesson, icon: '➕' },
    { tab: 'vocabulary', label: t.quickWords, icon: '単' },
    { tab: 'kanji', label: t.quickKanji, icon: '漢' },
    { tab: 'images', label: t.quickImages, icon: '🖼' },
  ];
  return (
    <>
      <section className="promo-card admin-card">
        <div className="admin-card-head">
          <h2>{t.summary}</h2>
          <button type="button" className="secondary-button" onClick={onRefresh} disabled={isLoading}>↻ {isLoading ? t.loading : t.refresh}</button>
        </div>
        <div className="admin-stats">
          {stats.map((stat) => (
            <article key={stat.label} className={`admin-stat tone-${stat.tone}`}>
              <span className="admin-stat-icon" aria-hidden="true">{stat.icon}</span>
              <strong>{stat.value ?? 0}</strong>
              <span>{stat.label}</span>
            </article>
          ))}
        </div>
      </section>
      <section className="promo-card admin-card">
        <div className="admin-card-head"><h2>{t.quickActions}</h2></div>
        <div className="admin-quick-grid">
          {actions.map((action) => (
            <button key={action.tab} type="button" className="admin-quick" onClick={() => onOpen(action.tab)}>
              <span aria-hidden="true">{action.icon}</span>{action.label}<em aria-hidden="true">→</em>
            </button>
          ))}
        </div>
      </section>
    </>
  );
}

type LessonsAdminProps = {
  t: AdminText;
  lessons: Lesson[];
  setLessons: (update: (current: Lesson[]) => Lesson[]) => void;
  request: (path: string, options?: RequestInit) => Promise<unknown>;
  onNotice: (notice: Notice) => void;
};

function LessonsAdmin({ t, lessons, setLessons, request, onNotice }: LessonsAdminProps) {
  const [newLesson, setNewLesson] = useState<NewLesson>(emptyLesson);
  const [editing, setEditing] = useState<string | null>(null);
  const [draft, setDraft] = useState<Partial<Lesson>>({});
  const [query, setQuery] = useState('');
  const [level, setLevel] = useState('all');
  const [isSaving, setIsSaving] = useState(false);

  const fail = (requestError: unknown) => onNotice({ kind: 'error', text: requestError instanceof Error ? requestError.message : t.error });
  const categoryLabel = (category: string) => category === 'grammar' ? t.catGrammar : category === 'kanji' ? t.catKanji : category;

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return lessons
      .filter((lesson) => level === 'all' || lesson.jlpt_level === level)
      .filter((lesson) => !needle || `${lesson.id} ${lesson.title}`.toLowerCase().includes(needle));
  }, [lessons, level, query]);

  const createLesson = async (event: FormEvent) => {
    event.preventDefault();
    setIsSaving(true);
    try {
      const created = await request('/lessons', { method: 'POST', body: JSON.stringify({ ...newLesson, id: newLesson.id.trim(), title: newLesson.title.trim() }) }) as Lesson;
      setLessons((current) => [...current, created]);
      setNewLesson(emptyLesson);
      onNotice({ kind: 'success', text: `${t.created}: ${created.title}` });
    } catch (requestError) { fail(requestError); } finally { setIsSaving(false); }
  };

  const saveLesson = async (lessonId: string) => {
    try {
      const updated = await request(`/lessons/${encodeURIComponent(lessonId)}`, { method: 'PATCH', body: JSON.stringify(draft) }) as Lesson;
      setLessons((current) => current.map((lesson) => lesson.id === lessonId ? updated : lesson));
      setEditing(null);
      setDraft({});
      onNotice({ kind: 'success', text: t.saved });
    } catch (requestError) { fail(requestError); }
  };

  const deleteLesson = async (lesson: Lesson) => {
    if (!window.confirm(fill(t.confirmDelete, lesson.title))) return;
    try {
      await request(`/lessons/${encodeURIComponent(lesson.id)}`, { method: 'DELETE' });
      // the API hides the lesson (published = false) instead of erasing it
      setLessons((current) => current.map((item) => item.id === lesson.id ? { ...item, published: false } : item));
    } catch (requestError) { fail(requestError); }
  };

  const set = (change: Partial<NewLesson>) => setNewLesson({ ...newLesson, ...change });

  return (
    <>
      <form className="promo-card admin-card" onSubmit={(event) => void createLesson(event)}>
        <div className="admin-card-head">
          <div><h2>{t.create}</h2><p className="admin-muted">{t.createHint}</p></div>
        </div>
        <div className="admin-form-grid">
          <label className="admin-field"><span>{t.lessonId} *</span>
            <input value={newLesson.id} placeholder={t.lessonIdHint} required minLength={2} pattern="[a-z0-9-]+" title="a-z, 0-9, -"
              onChange={(event) => set({ id: event.target.value.toLowerCase().replace(/\s+/g, '-') })} />
          </label>
          <label className="admin-field"><span>{t.level}</span>
            <select value={newLesson.jlpt_level} onChange={(event) => set({ jlpt_level: event.target.value })}>
              {LEVELS.map((code) => <option key={code} value={code}>{code.toUpperCase()}</option>)}
            </select>
          </label>
          <label className="admin-field"><span>{t.category}</span>
            <select value={newLesson.category} onChange={(event) => set({ category: event.target.value })}>
              <option value="grammar">{t.catGrammar}</option>
              <option value="kanji">{t.catKanji}</option>
            </select>
          </label>
          <label className="admin-field"><span>{t.number}</span>
            <input type="number" min="1" value={newLesson.lesson_number} onChange={(event) => set({ lesson_number: Number(event.target.value) })} />
          </label>
          <label className="admin-field"><span>{t.minutes}</span>
            <input type="number" min="1" max="300" value={newLesson.estimated_duration} onChange={(event) => set({ estimated_duration: Number(event.target.value) })} />
          </label>
          <label className="admin-field span-3"><span>{t.lessonTitle} *</span>
            <input value={newLesson.title} required onChange={(event) => set({ title: event.target.value })} />
          </label>
          <label className="admin-field span-all"><span>{t.description} *</span>
            <textarea rows={3} value={newLesson.description} required minLength={2} onChange={(event) => set({ description: event.target.value })} />
          </label>
        </div>
        <div className="admin-actions">
          <button type="submit" className="primary-button compact" disabled={isSaving || newLesson.id.trim().length < 2 || newLesson.title.trim().length < 2 || newLesson.description.trim().length < 2}>＋ {t.createLesson}</button>
          <button type="button" className="secondary-button" onClick={() => setNewLesson(emptyLesson)}>{t.clear}</button>
        </div>
      </form>

      <section className="promo-card admin-card">
        <div className="admin-card-head">
          <h2>{t.lessons} <span className="admin-count">{visible.length}</span></h2>
          <div className="admin-toolbar">
            <input className="admin-search" type="search" placeholder={t.search} value={query} onChange={(event) => setQuery(event.target.value)} />
            <div className="segmented">
              {['all', ...LEVELS].map((code) => (
                <button key={code} type="button" className={level === code ? 'active' : ''} onClick={() => setLevel(code)}>{code === 'all' ? t.all : code.toUpperCase()}</button>
              ))}
            </div>
          </div>
        </div>
        <div className="admin-table-wrap">
          <table className="admin-table admin-table--v2">
            <thead><tr><th>{t.colLevel}</th><th>{t.colCategory}</th><th>{t.colNumber}</th><th>{t.colTitle}</th><th>{t.colStatus}</th><th className="align-right">{t.colActions}</th></tr></thead>
            <tbody>
              {visible.map((lesson) => {
                const isEditing = editing === lesson.id;
                const published = isEditing ? draft.published ?? lesson.published : lesson.published;
                return (
                  <tr key={lesson.id} className={isEditing ? 'is-editing' : undefined}>
                    <td><span className="admin-pill level">{lesson.jlpt_level.toUpperCase()}</span></td>
                    <td><span className={`admin-pill cat-${lesson.category}`}>{categoryLabel(lesson.category)}</span></td>
                    <td>{lesson.lesson_number}</td>
                    <td className="admin-title-cell">
                      {isEditing ? (
                        <div className="admin-edit-fields">
                          <input value={draft.title ?? lesson.title} aria-label={t.lessonTitle} onChange={(event) => setDraft({ ...draft, title: event.target.value })} />
                          <textarea value={draft.description ?? lesson.description} aria-label={t.description} onChange={(event) => setDraft({ ...draft, description: event.target.value })} />
                        </div>
                      ) : (
                        <><strong lang="ja">{lesson.title}</strong>{lesson.description && <small>{lesson.description}</small>}<code>{lesson.id}</code></>
                      )}
                    </td>
                    <td>
                      {isEditing ? (
                        <label className="admin-switch">
                          <input type="checkbox" checked={published} onChange={(event) => setDraft({ ...draft, published: event.target.checked })} />
                          <span>{published ? t.published : t.unpublished}</span>
                        </label>
                      ) : (
                        <span className={`admin-status ${published ? 'on' : 'off'}`}>{published ? t.published : t.unpublished}</span>
                      )}
                    </td>
                    <td className="align-right">
                      <div className="admin-row-actions">
                        {isEditing ? (
                          <>
                            <button type="button" className="admin-btn primary" onClick={() => void saveLesson(lesson.id)}>{t.save}</button>
                            <button type="button" className="admin-btn" onClick={() => { setEditing(null); setDraft({}); }}>{t.cancel}</button>
                          </>
                        ) : (
                          <>
                            <button type="button" className="admin-btn" onClick={() => { setEditing(lesson.id); setDraft({}); }}>✎ {t.edit}</button>
                            <button type="button" className="admin-btn danger" onClick={() => void deleteLesson(lesson)} disabled={!lesson.published}>🗑 {t.delete}</button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
              {!visible.length && <tr><td colSpan={6} className="admin-empty">{t.noLessons}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
