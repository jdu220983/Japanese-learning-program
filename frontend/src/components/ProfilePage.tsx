import { ChangeEvent, FormEvent, useEffect, useRef, useState, type CSSProperties } from 'react';
import { ApiError, apiFetch } from '../api';
import { Language, ThemeMode, User, UserSettings } from '../types/auth';
import { UserStats } from '../types/profile';
import { JLPT_LEVEL_ORDER } from '../levelAccess';
import { LanguageSelector } from './LanguageSelector';
import { ThemeSwitcher } from './ThemeSwitcher';
import { ProgressPage } from './ProgressPage';
import type { Section } from './Dashboard';

type ProfileTab = 'info' | 'account' | 'interface' | 'stats';

type ProfilePageProps = {
  user: User;
  language: Language;
  theme: ThemeMode;
  onUserChange: (user: User) => void;
  onLanguageChange: (language: Language) => void;
  onThemeChange: (theme: ThemeMode) => void;
  onSettingsChange: (changes: Partial<UserSettings>) => void;
  onNavigate: (section: Section) => void;
  onLogout: () => void;
};

const MAX_AVATAR_BYTES = 2 * 1024 * 1024;
const AVATAR_TYPES = ['image/png', 'image/jpeg', 'image/webp'];

const copy: Record<Language, Record<string, string>> = {
  uz: {
    eyebrow: 'PROFIL', title: 'Profil', subtitle: 'Shaxsiy ma’lumotlar, sozlamalar va natijalar',
    tabInfo: 'Shaxsiy ma’lumotlar', tabAccount: 'Akkaunt', tabInterface: 'Interfeys', tabStats: 'Statistika',
    avatar: 'Avatar', upload: 'Rasm yuklash', replace: 'Almashtirish', remove: 'O‘chirish', avatarHint: 'PNG, JPEG yoki WebP, 2 MB gacha',
    username: 'Foydalanuvchi nomi', usernameHint: '3–30 belgi: harflar, raqamlar, _ . -', displayName: 'Ko‘rinadigan ism', studyLevel: 'Daraja', save: 'Saqlash', saved: 'Saqlandi',
    loginTitle: 'Login (email)', currentEmail: 'Joriy login', newEmail: 'Yangi email', currentPassword: 'Joriy parol', changeLogin: 'Loginni o‘zgartirish',
    passwordTitle: 'Parolni o‘zgartirish', newPassword: 'Yangi parol', confirmPassword: 'Yangi parolni tasdiqlang', changePassword: 'Parolni o‘zgartirish',
    passwordHint: 'Kamida 8 belgi, harf va raqam/belgi aralash. Boshqa qurilmalardagi seanslar yopiladi.', passwordChanged: 'Parol o‘zgartirildi',
    logout: 'Chiqish', language: 'Interfeys tili', theme: 'Mavzu', notifications: 'Bildirishnomalar', notificationsHint: 'Kunlik maqsad va eslatmalar haqida xabarlar',
    goals: 'Kunlik maqsad', goalWords: 'So‘zlar', goalCards: 'Kartochkalar', goalMinutes: 'Daqiqalar',
    streak: 'Kunlik seriya', days: 'kun', studyTime: 'O‘qish vaqti', accuracy: 'To‘g‘ri javoblar', wordsLearned: 'O‘rganilgan so‘zlar',
    activity14: 'So‘nggi 14 kun faolligi', levels: 'JLPT darajalari bo‘yicha', words: 'So‘zlar', kanji: 'O‘rganilgan kanji', lessons: 'Tugallangan darslar',
    tests: 'O‘tilgan testlar', overall: 'Umumiy progress', noData: 'Hali ma’lumot yo‘q', recent: 'So‘nggi harakatlar', reports: 'Batafsil hisobot',
    mismatch: 'Parollar mos kelmadi.', wrong_password: 'Joriy parol noto‘g‘ri.', email_taken: 'Bu email band.', username_taken: 'Bu foydalanuvchi nomi band.',
    file_too_large: 'Fayl 2 MB dan katta.', unsupported_type: 'Faqat PNG, JPEG yoki WebP.', invalid_image: 'Fayl rasm emas yoki buzilgan.', bad_dimensions: 'Rasm o‘lchami juda katta.', generic: 'Xatolik yuz berdi.',
  },
  ru: {
    eyebrow: 'ПРОФИЛЬ', title: 'Профиль', subtitle: 'Личные данные, настройки и результаты',
    tabInfo: 'Личная информация', tabAccount: 'Аккаунт', tabInterface: 'Интерфейс', tabStats: 'Статистика',
    avatar: 'Аватар', upload: 'Загрузить фото', replace: 'Заменить', remove: 'Удалить', avatarHint: 'PNG, JPEG или WebP, до 2 МБ',
    username: 'Имя пользователя', usernameHint: '3–30 символов: буквы, цифры, _ . -', displayName: 'Отображаемое имя', studyLevel: 'Уровень', save: 'Сохранить', saved: 'Сохранено',
    loginTitle: 'Логин (email)', currentEmail: 'Текущий логин', newEmail: 'Новый email', currentPassword: 'Текущий пароль', changeLogin: 'Изменить логин',
    passwordTitle: 'Смена пароля', newPassword: 'Новый пароль', confirmPassword: 'Подтвердите новый пароль', changePassword: 'Изменить пароль',
    passwordHint: 'Минимум 8 символов, буквы вместе с цифрами или символами. Сеансы на других устройствах будут завершены.', passwordChanged: 'Пароль изменён',
    logout: 'Выйти', language: 'Язык интерфейса', theme: 'Тема', notifications: 'Уведомления', notificationsHint: 'Сообщения о дневной цели и напоминания',
    goals: 'Дневная цель', goalWords: 'Слова', goalCards: 'Карточки', goalMinutes: 'Минуты',
    streak: 'Серия дней', days: 'дн.', studyTime: 'Время обучения', accuracy: 'Правильные ответы', wordsLearned: 'Изучено слов',
    activity14: 'Активность за 14 дней', levels: 'По уровням JLPT', words: 'Слова', kanji: 'Изучено кандзи', lessons: 'Завершённые уроки',
    tests: 'Пройденные тесты', overall: 'Общий прогресс', noData: 'Пока нет данных', recent: 'Последние действия', reports: 'Подробный отчёт',
    mismatch: 'Пароли не совпадают.', wrong_password: 'Текущий пароль неверен.', email_taken: 'Этот email уже занят.', username_taken: 'Это имя пользователя занято.',
    file_too_large: 'Файл больше 2 МБ.', unsupported_type: 'Только PNG, JPEG или WebP.', invalid_image: 'Файл не является изображением или повреждён.', bad_dimensions: 'Слишком большое разрешение.', generic: 'Произошла ошибка.',
  },
  en: {
    eyebrow: 'PROFILE', title: 'Profile', subtitle: 'Personal details, settings and results',
    tabInfo: 'Personal info', tabAccount: 'Account', tabInterface: 'Interface', tabStats: 'Statistics',
    avatar: 'Avatar', upload: 'Upload photo', replace: 'Replace', remove: 'Remove', avatarHint: 'PNG, JPEG or WebP, up to 2 MB',
    username: 'Username', usernameHint: '3–30 characters: letters, digits, _ . -', displayName: 'Display name', studyLevel: 'Level', save: 'Save', saved: 'Saved',
    loginTitle: 'Login (email)', currentEmail: 'Current login', newEmail: 'New email', currentPassword: 'Current password', changeLogin: 'Change login',
    passwordTitle: 'Change password', newPassword: 'New password', confirmPassword: 'Confirm new password', changePassword: 'Change password',
    passwordHint: 'At least 8 characters, letters together with digits or symbols. Other devices will be signed out.', passwordChanged: 'Password changed',
    logout: 'Sign out', language: 'Interface language', theme: 'Theme', notifications: 'Notifications', notificationsHint: 'Daily goal messages and reminders',
    goals: 'Daily goal', goalWords: 'Words', goalCards: 'Cards', goalMinutes: 'Minutes',
    streak: 'Day streak', days: 'days', studyTime: 'Study time', accuracy: 'Correct answers', wordsLearned: 'Words learned',
    activity14: 'Activity, last 14 days', levels: 'By JLPT level', words: 'Words', kanji: 'Kanji learned', lessons: 'Lessons completed',
    tests: 'Tests passed', overall: 'Overall progress', noData: 'No data yet', recent: 'Recent activity', reports: 'Detailed report',
    mismatch: 'Passwords do not match.', wrong_password: 'Current password is incorrect.', email_taken: 'This email is already used.', username_taken: 'This username is taken.',
    file_too_large: 'The file is larger than 2 MB.', unsupported_type: 'Only PNG, JPEG or WebP.', invalid_image: 'The file is not a valid image.', bad_dimensions: 'The image is too large.', generic: 'Something went wrong.',
  },
  ja: {
    eyebrow: 'プロフィール', title: 'プロフィール', subtitle: '個人情報・設定・学習結果',
    tabInfo: '個人情報', tabAccount: 'アカウント', tabInterface: '表示設定', tabStats: '統計',
    avatar: 'アバター', upload: '画像をアップロード', replace: '変更', remove: '削除', avatarHint: 'PNG・JPEG・WebP、2MBまで',
    username: 'ユーザー名', usernameHint: '3〜30文字：英数字と _ . -', displayName: '表示名', studyLevel: 'レベル', save: '保存', saved: '保存しました',
    loginTitle: 'ログイン（メール）', currentEmail: '現在のログイン', newEmail: '新しいメール', currentPassword: '現在のパスワード', changeLogin: 'ログインを変更',
    passwordTitle: 'パスワード変更', newPassword: '新しいパスワード', confirmPassword: '新しいパスワード（確認）', changePassword: 'パスワードを変更',
    passwordHint: '8文字以上、英字と数字または記号を含めてください。他の端末はログアウトされます。', passwordChanged: 'パスワードを変更しました',
    logout: 'ログアウト', language: '表示言語', theme: 'テーマ', notifications: '通知', notificationsHint: '毎日の目標とリマインダー',
    goals: '毎日の目標', goalWords: '単語', goalCards: 'カード', goalMinutes: '分',
    streak: '連続学習日数', days: '日', studyTime: '学習時間', accuracy: '正答率', wordsLearned: '覚えた単語',
    activity14: '過去14日間の学習', levels: 'JLPTレベル別', words: '単語', kanji: '覚えた漢字', lessons: '完了したレッスン',
    tests: '合格したテスト', overall: '全体の進捗', noData: 'まだデータがありません', recent: '最近の学習', reports: '詳細レポート',
    mismatch: 'パスワードが一致しません。', wrong_password: '現在のパスワードが違います。', email_taken: 'このメールは使用中です。', username_taken: 'このユーザー名は使用中です。',
    file_too_large: 'ファイルが2MBを超えています。', unsupported_type: 'PNG・JPEG・WebPのみ。', invalid_image: '有効な画像ではありません。', bad_dimensions: '画像が大きすぎます。', generic: 'エラーが発生しました。',
  },
};

const kindLabels: Record<Language, Record<string, string>> = {
  uz: { lesson_completed: 'Dars tugallandi', vocabulary_lesson_completed: 'So‘zlar darsi tugallandi', word_learned: 'So‘z o‘rganildi', test_completed: 'Test topshirildi', card_reviewed: 'Kartochka takrorlandi' },
  ru: { lesson_completed: 'Урок завершён', vocabulary_lesson_completed: 'Урок слов завершён', word_learned: 'Слово изучено', test_completed: 'Тест пройден', card_reviewed: 'Карточка повторена' },
  en: { lesson_completed: 'Lesson completed', vocabulary_lesson_completed: 'Vocabulary lesson completed', word_learned: 'Word learned', test_completed: 'Test completed', card_reviewed: 'Card reviewed' },
  ja: { lesson_completed: 'レッスン完了', vocabulary_lesson_completed: '単語レッスン完了', word_learned: '単語を覚えた', test_completed: 'テスト完了', card_reviewed: 'カード復習' },
};

export function formatDuration(seconds: number) {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.round((seconds % 3600) / 60);
  return hours ? `${hours}h ${minutes}m` : `${minutes}m`;
}

function errorText(labels: Record<string, string>, error: unknown) {
  if (error instanceof ApiError) return labels[error.code] ?? error.message ?? labels.generic;
  return labels.generic;
}

type Notice = { kind: 'success' | 'error'; text: string } | null;

function NoticeLine({ notice }: { notice: Notice }) {
  if (!notice) return null;
  return <p className={`profile-notice ${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}>{notice.text}</p>;
}

export function ProfilePage({ user, language, theme, onUserChange, onLanguageChange, onThemeChange, onSettingsChange, onNavigate, onLogout }: ProfilePageProps) {
  const labels = copy[language];
  const [tab, setTab] = useState<ProfileTab>('info');
  const tabs: { key: ProfileTab; label: string }[] = [
    { key: 'info', label: labels.tabInfo },
    { key: 'account', label: labels.tabAccount },
    { key: 'interface', label: labels.tabInterface },
    { key: 'stats', label: labels.tabStats },
  ];

  return (
    <section className="profile-page">
      <header className="profile-hero">
        <Avatar user={user} size="large" />
        <div className="profile-hero-copy">
          <p className="lessons-eyebrow">{labels.eyebrow}</p>
          <h2>{user.display_name}</h2>
          <p>@{user.username} · {user.email}</p>
        </div>
      </header>

      <div className="profile-tabs" role="tablist" aria-label={labels.title}>
        {tabs.map((item) => (
          <button key={item.key} type="button" role="tab" aria-selected={tab === item.key}
            className={tab === item.key ? 'profile-tab active' : 'profile-tab'} onClick={() => setTab(item.key)}>
            {item.label}
          </button>
        ))}
      </div>

      {tab === 'info' && <PersonalInfo user={user} labels={labels} onUserChange={onUserChange} />}
      {tab === 'account' && <AccountSettings user={user} labels={labels} onUserChange={onUserChange} onLogout={onLogout} />}
      {tab === 'interface' && (
        <InterfaceSettings user={user} labels={labels} language={language} theme={theme}
          onLanguageChange={onLanguageChange} onThemeChange={onThemeChange} onSettingsChange={onSettingsChange} />
      )}
      {tab === 'stats' && <Statistics labels={labels} language={language} onNavigate={onNavigate} />}
    </section>
  );
}

export function Avatar({ user, size = 'small' }: { user: Pick<User, 'avatar_url' | 'display_name'>; size?: 'small' | 'large' }) {
  return (
    <div className={`avatar avatar--${size}`} aria-hidden="true">
      {user.avatar_url ? <img src={user.avatar_url} alt="" /> : <span>{user.display_name.trim().charAt(0).toUpperCase() || '?'}</span>}
    </div>
  );
}

// ---------- 3.1 personal information ----------

function PersonalInfo({ user, labels, onUserChange }: { user: User; labels: Record<string, string>; onUserChange: (user: User) => void }) {
  const [username, setUsername] = useState(user.username);
  const [displayName, setDisplayName] = useState(user.display_name);
  const [studyLevel, setStudyLevel] = useState(() => {
    const value = (user.study_level || '').toLowerCase();
    return (JLPT_LEVEL_ORDER as readonly string[]).includes(value) ? value : 'n5';
  });
  const unlockedIndex = Math.max(0, JLPT_LEVEL_ORDER.indexOf(((user.unlocked_level || 'n5').toLowerCase()) as typeof JLPT_LEVEL_ORDER[number]));
  const [notice, setNotice] = useState<Notice>(null);
  const [avatarNotice, setAvatarNotice] = useState<Notice>(null);
  const [busy, setBusy] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setNotice(null);
    try {
      const updated = await apiFetch<User>('/api/v1/me/profile', { method: 'PATCH', json: { username, display_name: displayName, study_level: studyLevel } });
      onUserChange(updated);
      setNotice({ kind: 'success', text: labels.saved });
    } catch (error) {
      setNotice({ kind: 'error', text: errorText(labels, error) });
    } finally {
      setBusy(false);
    }
  };

  const upload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    // Checked here for a quick message; the server checks type, content and size again.
    if (!AVATAR_TYPES.includes(file.type)) { setAvatarNotice({ kind: 'error', text: labels.unsupported_type }); return; }
    if (file.size > MAX_AVATAR_BYTES) { setAvatarNotice({ kind: 'error', text: labels.file_too_large }); return; }
    setBusy(true);
    try {
      const { avatar_url } = await apiFetch<{ avatar_url: string }>('/api/v1/me/avatar', { method: 'PUT', body: file, headers: { 'Content-Type': file.type } });
      onUserChange({ ...user, avatar_url });
      setAvatarNotice({ kind: 'success', text: labels.saved });
    } catch (error) {
      setAvatarNotice({ kind: 'error', text: errorText(labels, error) });
    } finally {
      setBusy(false);
    }
  };

  const removeAvatar = async () => {
    setBusy(true);
    try {
      await apiFetch('/api/v1/me/avatar', { method: 'DELETE' });
      onUserChange({ ...user, avatar_url: null });
      setAvatarNotice(null);
    } catch (error) {
      setAvatarNotice({ kind: 'error', text: errorText(labels, error) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="profile-grid">
      <article className="profile-card">
        <h3>{labels.avatar}</h3>
        <div className="avatar-editor">
          <Avatar user={user} size="large" />
          <div className="avatar-actions">
            <input ref={fileInput} type="file" accept={AVATAR_TYPES.join(',')} hidden onChange={(event) => void upload(event)} />
            <button type="button" className="primary-button compact" disabled={busy} onClick={() => fileInput.current?.click()}>
              {user.avatar_url ? labels.replace : labels.upload}
            </button>
            {user.avatar_url && <button type="button" className="secondary-button" disabled={busy} onClick={() => void removeAvatar()}>{labels.remove}</button>}
            <small>{labels.avatarHint}</small>
          </div>
        </div>
        <NoticeLine notice={avatarNotice} />
      </article>

      <form className="profile-card profile-form" onSubmit={(event) => void save(event)}>
        <h3>{labels.tabInfo}</h3>
        <label className="field"><span>{labels.displayName}</span>
          <input value={displayName} onChange={(event) => setDisplayName(event.target.value)} maxLength={80} required minLength={2} autoComplete="name" />
        </label>
        <label className="field"><span>{labels.username}</span>
          <input value={username} onChange={(event) => setUsername(event.target.value)} maxLength={30} required minLength={3} pattern="[A-Za-z0-9_.\-]{3,30}" autoComplete="username" />
          <small className="field-hint">{labels.usernameHint}</small>
        </label>
        <label className="field"><span>{labels.studyLevel}</span>
          <select value={studyLevel} onChange={(event) => setStudyLevel(event.target.value)}>
            {JLPT_LEVEL_ORDER.map((level, index) => <option key={level} value={level} disabled={index > unlockedIndex}>{level.toUpperCase()}</option>)}
          </select>
        </label>
        <NoticeLine notice={notice} />
        <button type="submit" className="primary-button compact" disabled={busy}>{labels.save}</button>
      </form>
    </div>
  );
}

// ---------- 3.2 account settings ----------

function AccountSettings({ user, labels, onUserChange, onLogout }: { user: User; labels: Record<string, string>; onUserChange: (user: User) => void; onLogout: () => void }) {
  const [newEmail, setNewEmail] = useState('');
  const [emailPassword, setEmailPassword] = useState('');
  const [emailNotice, setEmailNotice] = useState<Notice>(null);
  const [passwords, setPasswords] = useState({ current: '', next: '', confirm: '' });
  const [passwordNotice, setPasswordNotice] = useState<Notice>(null);
  const [busy, setBusy] = useState(false);

  const changeEmail = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      const updated = await apiFetch<User>('/api/v1/me/email', { method: 'POST', json: { new_email: newEmail, current_password: emailPassword } });
      onUserChange(updated);
      setNewEmail('');
      setEmailNotice({ kind: 'success', text: labels.saved });
    } catch (error) {
      setEmailNotice({ kind: 'error', text: errorText(labels, error) });
    } finally {
      setEmailPassword('');
      setBusy(false);
    }
  };

  const changePassword = async (event: FormEvent) => {
    event.preventDefault();
    if (passwords.next !== passwords.confirm) { setPasswordNotice({ kind: 'error', text: labels.mismatch }); return; }
    setBusy(true);
    try {
      await apiFetch('/api/v1/me/password', { method: 'POST', json: { current_password: passwords.current, new_password: passwords.next, confirm_password: passwords.confirm } });
      setPasswordNotice({ kind: 'success', text: labels.passwordChanged });
    } catch (error) {
      setPasswordNotice({ kind: 'error', text: errorText(labels, error) });
    } finally {
      setPasswords({ current: '', next: '', confirm: '' });
      setBusy(false);
    }
  };

  return (
    <div className="profile-grid">
      <form className="profile-card profile-form" onSubmit={(event) => void changeEmail(event)}>
        <h3>{labels.loginTitle}</h3>
        <p className="profile-muted">{labels.currentEmail}: <strong>{user.email}</strong></p>
        <label className="field"><span>{labels.newEmail}</span>
          <input type="email" value={newEmail} onChange={(event) => setNewEmail(event.target.value)} required autoComplete="email" />
        </label>
        <label className="field"><span>{labels.currentPassword}</span>
          <input type="password" value={emailPassword} onChange={(event) => setEmailPassword(event.target.value)} required autoComplete="current-password" />
        </label>
        <NoticeLine notice={emailNotice} />
        <button type="submit" className="primary-button compact" disabled={busy}>{labels.changeLogin}</button>
      </form>

      <form className="profile-card profile-form" onSubmit={(event) => void changePassword(event)}>
        <h3>{labels.passwordTitle}</h3>
        <label className="field"><span>{labels.currentPassword}</span>
          <input type="password" value={passwords.current} onChange={(event) => setPasswords({ ...passwords, current: event.target.value })} required autoComplete="current-password" />
        </label>
        <label className="field"><span>{labels.newPassword}</span>
          <input type="password" value={passwords.next} onChange={(event) => setPasswords({ ...passwords, next: event.target.value })} required minLength={8} autoComplete="new-password" />
        </label>
        <label className="field"><span>{labels.confirmPassword}</span>
          <input type="password" value={passwords.confirm} onChange={(event) => setPasswords({ ...passwords, confirm: event.target.value })} required minLength={8} autoComplete="new-password" />
        </label>
        <small className="field-hint">{labels.passwordHint}</small>
        <NoticeLine notice={passwordNotice} />
        <button type="submit" className="primary-button compact" disabled={busy}>{labels.changePassword}</button>
      </form>

      <article className="profile-card profile-card--wide profile-logout">
        <button type="button" className="secondary-button" onClick={onLogout}>{labels.logout}</button>
      </article>
    </div>
  );
}

// ---------- 3.3 interface settings ----------

function InterfaceSettings({ user, labels, language, theme, onLanguageChange, onThemeChange, onSettingsChange }: {
  user: User; labels: Record<string, string>; language: Language; theme: ThemeMode;
  onLanguageChange: (language: Language) => void; onThemeChange: (theme: ThemeMode) => void; onSettingsChange: (changes: Partial<UserSettings>) => void;
}) {
  const goal = (key: 'daily_word_goal' | 'daily_card_goal' | 'daily_minutes_goal', label: string, max: number) => (
    <label className="field goal-field"><span>{label}</span>
      <input type="number" min={1} max={max} value={user.settings[key]}
        onChange={(event) => {
          const value = Math.round(Number(event.target.value));
          if (value >= 1 && value <= max) onSettingsChange({ [key]: value });
        }} />
    </label>
  );

  return (
    <div className="profile-grid">
      <article className="profile-card">
        <h3>{labels.language}</h3>
        <LanguageSelector value={language} onChange={onLanguageChange} />
        <h3>{labels.theme}</h3>
        <ThemeSwitcher language={language} theme={theme} onChange={onThemeChange} />
      </article>
      <article className="profile-card">
        <h3>{labels.notifications}</h3>
        <label className="switch-row">
          <input type="checkbox" checked={user.settings.notifications} onChange={(event) => onSettingsChange({ notifications: event.target.checked })} />
          <span className="switch" aria-hidden="true" />
          <span>{labels.notificationsHint}</span>
        </label>
        <h3>{labels.goals}</h3>
        <div className="goal-grid">
          {goal('daily_word_goal', labels.goalWords, 500)}
          {goal('daily_card_goal', labels.goalCards, 1000)}
          {goal('daily_minutes_goal', labels.goalMinutes, 600)}
        </div>
      </article>
    </div>
  );
}

// ---------- 3.4 statistics (the former Progress section lives here now) ----------

function Bar({ value }: { value: number }) {
  return <div className="progress-track"><span style={{ width: `${Math.min(100, Math.max(0, value))}%` }} /></div>;
}

function Statistics({ labels, language, onNavigate }: { labels: Record<string, string>; language: Language; onNavigate: (section: Section) => void }) {
  const [stats, setStats] = useState<UserStats | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    apiFetch<UserStats>('/api/v1/me/stats', { signal: controller.signal })
      .then(setStats)
      .catch((requestError: Error) => { if (requestError.name !== 'AbortError') setError(labels.generic); });
    return () => controller.abort();
  }, [labels.generic]);

  if (error) return <p className="profile-notice error">{error}</p>;
  if (!stats) return <p className="lessons-state">Loading…</p>;

  const wordsLearned = stats.levels.reduce((sum, level) => sum + level.words.completed, 0);
  const peak = Math.max(1, ...stats.daily_activity.map((day) => day.events));

  return (
    <div className="profile-stats">
      <div className="stats-summary">
        <article className="stat-tile"><span>🔥 {labels.streak}</span><strong>{stats.streak}</strong><small>{labels.days}</small></article>
        <article className="stat-tile"><span>⏱ {labels.studyTime}</span><strong>{formatDuration(stats.study_seconds)}</strong></article>
        <article className="stat-tile"><span>🎯 {labels.accuracy}</span><strong>{stats.accuracy === null ? '—' : `${stats.accuracy}%`}</strong></article>
        <article className="stat-tile"><span>📚 {labels.wordsLearned}</span><strong>{wordsLearned}</strong></article>
      </div>

      <article className="profile-card">
        <h3>{labels.activity14}</h3>
        <div className="activity-chart" role="img" aria-label={labels.activity14}>
          {stats.daily_activity.map((day) => (
            <div key={day.date} className="activity-column" title={`${day.date}: ${day.events}`}>
              <span style={{ '--h': `${(day.events / peak) * 100}%` } as CSSProperties} className={day.events ? '' : 'empty'} />
              <small>{day.date.slice(8)}</small>
            </div>
          ))}
        </div>
      </article>

      <h3 className="profile-section-title">{labels.levels}</h3>
      <div className="level-stats-grid">
        {stats.levels.map((level) => (
          <article key={level.level} className="level-stats-card">
            <header>
              <span className="jlpt-badge">JLPT {level.level.toUpperCase()}</span>
              <strong>{level.overall.percentage}%</strong>
            </header>
            <Bar value={level.overall.percentage} />
            <dl>
              <div><dt>{labels.words}</dt><dd>{level.words.completed}/{level.words.total}</dd></div>
              <div><dt>{labels.kanji}</dt><dd>{level.kanji.completed}/{level.kanji.total}</dd></div>
              <div><dt>{labels.lessons}</dt><dd>{level.lessons.completed}/{level.lessons.total}</dd></div>
              <div><dt>{labels.tests}</dt><dd>{level.tests.passed}</dd></div>
              <div><dt>{labels.accuracy}</dt><dd>{level.tests.accuracy === null ? '—' : `${level.tests.accuracy}%`}</dd></div>
              <div><dt>{labels.studyTime}</dt><dd>{formatDuration(level.study_seconds)}</dd></div>
              <div><dt>{labels.streak}</dt><dd>{level.streak} {labels.days}</dd></div>
            </dl>
          </article>
        ))}
      </div>

      <article className="profile-card">
        <h3>{labels.recent}</h3>
        {stats.recent.length ? (
          <div className="activity-list">
            {stats.recent.map((event, index) => (
              <div className="activity-row" key={`${event.created_at}-${index}`}>
                <span className="activity-dot" />
                <div><strong>{event.title || kindLabels[language][event.kind]}</strong><p>{kindLabels[language][event.kind] ?? event.kind}{event.jlpt_level && ` · JLPT ${event.jlpt_level.toUpperCase()}`}</p></div>
                <small>{new Date(event.created_at).toLocaleDateString()}</small>
              </div>
            ))}
          </div>
        ) : <p className="progress-empty">{labels.noData}</p>}
      </article>

      <h3 className="profile-section-title">{labels.reports}</h3>
      <ProgressPage language={language} onNavigate={onNavigate} embedded />
    </div>
  );
}
