import { ChangeEvent, FormEvent, useCallback, useEffect, useState } from 'react';
import { AuthForm } from './components/AuthForm';
import { Dashboard, type Section } from './components/Dashboard';
import { LanguageSelector } from './components/LanguageSelector';
import { ThemeSwitcher } from './components/ThemeSwitcher';
import { AdminPage } from './components/AdminPage';
import { textByLanguage } from './data/translations';
import { ApiError, apiFetch, SESSION_EXPIRED_EVENT } from './api';
import { AuthFormState, AuthMode, Language, ThemeMode, User, UserSettings } from './types/auth';

const initialForm: AuthFormState = {
  fullName: '',
  email: '',
  password: '',
  confirmPassword: '',
  level: 'Beginner',
};

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD = 8;

const authErrors: Record<Language, Record<string, string>> = {
  uz: { invalid_credentials: 'Login yoki parol noto‘g‘ri.', email_taken: 'Bu email bilan akkaunt allaqachon mavjud.', too_many_attempts: 'Juda ko‘p urinish. Birozdan keyin qayta urinib ko‘ring.', network: 'Serverga ulanib bo‘lmadi. Backend ishga tushganini tekshiring.', generic: 'Xatolik yuz berdi.' },
  ru: { invalid_credentials: 'Неверный логин или пароль.', email_taken: 'Аккаунт с таким email уже существует.', too_many_attempts: 'Слишком много попыток. Попробуйте позже.', network: 'Нет связи с сервером. Проверьте, что backend запущен.', generic: 'Произошла ошибка.' },
  en: { invalid_credentials: 'Wrong email/username or password.', email_taken: 'An account with this email already exists.', too_many_attempts: 'Too many attempts. Try again later.', network: 'Cannot reach the server. Check that the backend is running.', generic: 'Something went wrong.' },
  ja: { invalid_credentials: 'ログインまたはパスワードが違います。', email_taken: 'このメールアドレスは既に登録されています。', too_many_attempts: '試行回数が多すぎます。しばらくしてから再試行してください。', network: 'サーバーに接続できません。バックエンドが起動しているか確認してください。', generic: 'エラーが発生しました。' },
};

function validateField(field: string, value: string, mode: AuthMode, agree: boolean, passwordValue = '') {
  switch (field) {
    case 'fullName':
      if (!value.trim()) return 'Full name is required.';
      if (value.trim().length < 2) return 'Name must be at least 2 characters.';
      return '';
    case 'email':
      if (!value.trim()) return mode === 'login' ? 'Email or username is required.' : 'Email is required.';
      if (mode === 'register' && !emailPattern.test(value)) return 'Please enter a valid email.';
      return '';
    case 'password':
      if (!value) return 'Password is required.';
      if (mode === 'register' && value.length < MIN_PASSWORD) return `Password must be at least ${MIN_PASSWORD} characters.`;
      if (mode === 'register' && (/^\d+$/.test(value) || /^[A-Za-z]+$/.test(value))) return 'Use letters together with digits or symbols.';
      return '';
    case 'confirmPassword':
      if (!value) return 'Please confirm your password.';
      if (value !== passwordValue) return 'Passwords do not match.';
      return '';
    case 'level':
      if (!value.trim()) return 'Please select your level.';
      return '';
    case 'agree':
      if (!agree) return 'You must agree to continue.';
      return '';
    default:
      return '';
  }
}

function validateForm(form: AuthFormState, mode: AuthMode, agree: boolean) {
  const errors: Record<string, string> = {};
  if (mode === 'register') {
    errors.fullName = validateField('fullName', form.fullName, mode, agree);
    errors.email = validateField('email', form.email, mode, agree);
    errors.password = validateField('password', form.password, mode, agree);
    errors.confirmPassword = validateField('confirmPassword', form.confirmPassword, mode, agree, form.password);
    errors.level = validateField('level', form.level, mode, agree);
    errors.agree = validateField('agree', '', mode, agree);
  } else {
    errors.email = validateField('email', form.email, mode, agree);
    errors.password = validateField('password', form.password, mode, agree);
  }
  return Object.fromEntries(Object.entries(errors).filter(([, value]) => value && value.length > 0));
}

const getStoredTheme = (): ThemeMode => {
  const saved = window.localStorage.getItem('app-theme');
  return saved === 'light' || saved === 'dark' || saved === 'system' ? saved : 'system';
};

const getStoredLanguage = (): Language => {
  const saved = window.localStorage.getItem('app-language');
  return saved === 'ru' || saved === 'uz' || saved === 'en' || saved === 'ja' ? saved : 'ru';
};

function App() {
  const [form, setForm] = useState<AuthFormState>(initialForm);
  const [agree, setAgree] = useState(false);
  const [language, setLanguage] = useState<Language>(getStoredLanguage);
  const [theme, setTheme] = useState<ThemeMode>(getStoredTheme);
  const [mode, setMode] = useState<AuthMode>('register');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [user, setUser] = useState<User | null>(null);
  const [isCheckingSession, setIsCheckingSession] = useState(window.location.pathname !== '/admin');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeSection, setActiveSection] = useState<Section>('home');

  useEffect(() => { window.localStorage.setItem('app-language', language); }, [language]);
  useEffect(() => { window.localStorage.setItem('app-theme', theme); }, [theme]);

  useEffect(() => {
    const root = document.documentElement;
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    const apply = () => root.setAttribute('data-theme', theme === 'system' ? (mediaQuery.matches ? 'dark' : 'light') : theme);
    apply();
    mediaQuery.addEventListener('change', apply);
    return () => mediaQuery.removeEventListener('change', apply);
  }, [theme]);

  const applyUser = useCallback((next: User) => {
    setUser(next);
    setLanguage(next.settings.language);
    setTheme(next.settings.theme);
    const offset = -new Date().getTimezoneOffset();
    if (next.settings.timezone_offset_minutes !== offset) {
      void apiFetch('/api/v1/me/settings', { method: 'PATCH', json: { timezone_offset_minutes: offset } }).catch(() => undefined);
    }
  }, []);

  // Restore the session after a page reload (the cookie is sent automatically).
  useEffect(() => {
    if (window.location.pathname === '/admin') return;
    apiFetch<User>('/api/v1/auth/me')
      .then(applyUser)
      .catch(() => undefined)
      .finally(() => setIsCheckingSession(false));
  }, [applyUser]);

  useEffect(() => {
    const onExpired = () => { setUser(null); setMode('login'); };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const saveSettings = useCallback((changes: Partial<UserSettings>) => {
    if (!user) return;
    setUser((current) => current ? { ...current, settings: { ...current.settings, ...changes } } : current);
    void apiFetch('/api/v1/me/settings', { method: 'PATCH', json: changes }).catch(() => undefined);
  }, [user]);

  const changeLanguage = (value: Language) => { setLanguage(value); saveSettings({ language: value }); };
  const changeTheme = (value: ThemeMode) => { setTheme(value); saveSettings({ theme: value }); };

  const handleChange = (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
    setErrors((current) => {
      const next = { ...current };
      delete next.form;
      const basePassword = name === 'password' ? value : form.password;
      const error = validateField(name, value, mode, agree, name === 'confirmPassword' ? form.password : basePassword);
      if (error) next[name] = error; else delete next[name];
      if (name === 'password' && form.confirmPassword) {
        const confirmError = validateField('confirmPassword', form.confirmPassword, mode, agree, value);
        if (confirmError) next.confirmPassword = confirmError; else delete next.confirmPassword;
      }
      return next;
    });
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const validationErrors = validateForm(form, mode, agree);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setIsSubmitting(true);
    try {
      const signedIn = mode === 'register'
        ? await apiFetch<User>('/api/v1/auth/register', { method: 'POST', json: { display_name: form.fullName, email: form.email, password: form.password, study_level: form.level } })
        : await apiFetch<User>('/api/v1/auth/login', { method: 'POST', json: { login: form.email, password: form.password } });
      setForm(initialForm); // do not keep the password in memory
      setErrors({});
      setActiveSection('home');
      if (mode === 'register') {
        // A new account starts with the language and theme chosen on this screen.
        applyUser({ ...signedIn, settings: { ...signedIn.settings, language, theme } });
        void apiFetch('/api/v1/me/settings', { method: 'PATCH', json: { language, theme } }).catch(() => undefined);
      } else {
        applyUser(signedIn);
      }
    } catch (requestError) {
      const messages = authErrors[language];
      const message = requestError instanceof ApiError
        ? messages[requestError.code] ?? requestError.message ?? messages.generic
        : messages.network;
      setErrors({ form: message });
    } finally {
      setIsSubmitting(false);
    }
  };

  const logout = async () => {
    await apiFetch('/api/v1/auth/logout', { method: 'POST' }).catch(() => undefined);
    setUser(null);
    setMode('login');
    setErrors({});
    setForm(initialForm);
  };

  const currentLabels = textByLanguage[language];

  if (window.location.pathname === '/admin') {
    return <AdminPage language={language} theme={theme} onLanguageChange={setLanguage} onThemeChange={setTheme} />;
  }

  if (isCheckingSession) {
    return <main className="auth-page"><p className="lessons-state">Loading…</p></main>;
  }

  if (user) {
    return (
      <Dashboard
        user={user}
        language={language}
        theme={theme}
        activeSection={activeSection}
        onSectionChange={setActiveSection}
        onLanguageChange={changeLanguage}
        onThemeChange={changeTheme}
        onUserChange={setUser}
        onSettingsChange={saveSettings}
        onStartNow={() => {
          setActiveSection('lessons');
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }}
        onLogout={() => void logout()}
      />
    );
  }

  return (
    <main className="auth-page">
      <div className="auth-shell">
        <section className="auth-panel auth-panel--brand">
          <div className="top-row">
            <div className="brand-mark" aria-label="Japanese learning icon">🇯🇵</div>
            <LanguageSelector value={language} onChange={setLanguage} />
          </div>
          <p className="eyebrow">{currentLabels.brand}</p>
          <h1>{currentLabels.title}</h1>
          <p className="lead">{currentLabels.lead}</p>
          <ul className="feature-list">
            {currentLabels.benefits.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </section>

        <div className="auth-panel auth-panel--form">
          <ThemeSwitcher language={language} theme={theme} onChange={setTheme} />
          <AuthForm
            language={language}
            form={form}
            mode={mode}
            agree={agree}
            errors={errors}
            isSubmitting={isSubmitting}
            onChange={handleChange}
            onSubmit={(event) => void handleSubmit(event)}
            onToggleMode={() => {
              setMode((current) => (current === 'register' ? 'login' : 'register'));
              setErrors({});
            }}
            onAgreeChange={(checked) => {
              setAgree(checked);
              setErrors((current) => {
                const next = { ...current };
                if (!checked) next.agree = 'You must agree to continue.'; else delete next.agree;
                return next;
              });
            }}
            labels={{
              headline: currentLabels.headline,
              subtitle: currentLabels.subtitle,
              fullName: currentLabels.fullName,
              email: currentLabels.email,
              password: currentLabels.password,
              confirm: currentLabels.confirm,
              level: currentLabels.level,
              terms: currentLabels.terms,
              create: currentLabels.create,
              login: currentLabels.login,
              loginPrompt: currentLabels.loginPrompt,
              switchToLogin: currentLabels.switchToLogin,
              switchToRegister: currentLabels.switchToRegister,
            }}
          />
        </div>
      </div>
    </main>
  );
}

export default App;
