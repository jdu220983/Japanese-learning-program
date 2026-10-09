import { ChangeEvent, FormEvent, useEffect, useState } from 'react';
import { AuthForm } from './components/AuthForm';
import { Dashboard } from './components/Dashboard';
import { LanguageSelector } from './components/LanguageSelector';
import { ThemeSwitcher } from './components/ThemeSwitcher';
import { AdminPage } from './components/AdminPage';
import { textByLanguage } from './data/translations';
import { AuthFormState, AuthMode, Language, ThemeMode } from './types/auth';

const initialForm: AuthFormState = {
  fullName: '',
  email: '',
  password: '',
  confirmPassword: '',
  level: 'Beginner',
};

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function validateField(
  field: string,
  value: string,
  mode: AuthMode,
  agree: boolean,
  passwordValue: string = '',
) {
  switch (field) {
    case 'fullName':
      if (!value.trim()) return 'Full name is required.';
      if (value.trim().length < 2) return 'Name must be at least 2 characters.';
      return '';
    case 'email':
      if (!value.trim()) return 'Email is required.';
      if (!emailPattern.test(value)) return 'Please enter a valid email.';
      return '';
    case 'password':
      if (!value) return 'Password is required.';
      if (value.length < 6) return 'Password must be at least 6 characters.';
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
    errors.fullName = validateField('fullName', form.fullName, mode, agree, form.password);
    errors.email = validateField('email', form.email, mode, agree, form.password);
    errors.password = validateField('password', form.password, mode, agree, form.password);
    errors.confirmPassword = validateField(
      'confirmPassword',
      form.confirmPassword,
      mode,
      agree,
      form.password,
    );
    errors.level = validateField('level', form.level, mode, agree, form.password);
    errors.agree = validateField('agree', '', mode, agree, form.password);
  } else {
    errors.email = validateField('email', form.email, mode, agree, form.password);
    errors.password = validateField('password', form.password, mode, agree, form.password);
  }

  return Object.fromEntries(
    Object.entries(errors).filter(([, value]) => value && value.length > 0),
  );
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
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [activeSection, setActiveSection] = useState<'home' | 'lessons' | 'vocabulary' | 'tests' | 'progress'>('home');

  useEffect(() => {
    window.localStorage.setItem('app-language', language);
  }, [language]);

  useEffect(() => {
    window.localStorage.setItem('app-theme', theme);
  }, [theme]);

  useEffect(() => {
    const root = document.documentElement;
    const systemDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

    root.setAttribute('data-theme', theme === 'system' ? (systemDark ? 'dark' : 'light') : theme);
  }, [theme]);

  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');

    const handleSystemThemeChange = () => {
      if (theme === 'system') {
        document.documentElement.setAttribute(
          'data-theme',
          mediaQuery.matches ? 'dark' : 'light',
        );
      }
    };

    mediaQuery.addEventListener('change', handleSystemThemeChange);
    return () => mediaQuery.removeEventListener('change', handleSystemThemeChange);
  }, [theme]);

  const handleChange = (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value, type } = event.target;
    const checked = 'checked' in event.target ? event.target.checked : false;
    const nextValue = type === 'checkbox' ? checked : value;

    setForm((current) => ({
      ...current,
      [name]: nextValue,
    }));

    setErrors((current) => {
      const next = { ...current };
      const field = name === 'agree' ? 'agree' : name;
      const fieldValue = type === 'checkbox' ? checked : value;
      const basePassword = name === 'password' ? (fieldValue as string) : form.password;
      const error = validateField(
        field,
        fieldValue as string,
        mode,
        type === 'checkbox' ? checked : agree,
        basePassword,
      );

      if (!error) {
        delete next[field];
      } else {
        next[field] = error;
      }

      if (field === 'password' && form.confirmPassword) {
        const confirmError = validateField(
          'confirmPassword',
          form.confirmPassword,
          mode,
          agree,
          fieldValue as string,
        );
        if (confirmError) {
          next.confirmPassword = confirmError;
        } else {
          delete next.confirmPassword;
        }
      }

      return next;
    });
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const validationErrors = validateForm(form, mode, agree);
    setErrors(validationErrors);

    if (Object.keys(validationErrors).length > 0) {
      return;
    }

    setIsAuthenticated(true);
    setActiveSection('home');
    console.log('Submitted auth data:', { ...form, language, mode });
  };

  const currentLabels = textByLanguage[language];

  if (window.location.pathname === '/admin') {
    return (
      <AdminPage
        language={language}
        theme={theme}
        onLanguageChange={setLanguage}
        onThemeChange={setTheme}
      />
    );
  }

  if (isAuthenticated) {
    return (
      <Dashboard
        name={form.fullName.trim() || 'Student'}
        level={form.level || 'Beginner'}
        language={language}
        theme={theme}
        activeSection={activeSection}
        onSectionChange={setActiveSection}
        onLanguageChange={setLanguage}
        onThemeChange={setTheme}
        onStartNow={() => {
          setActiveSection('lessons');
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }}
        onLogout={() => {
          setIsAuthenticated(false);
          setMode('login');
          setErrors({});
          setForm(initialForm);
        }}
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
            {currentLabels.benefits.map((item) => (
              <li key={item}>{item}</li>
            ))}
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
            onChange={handleChange}
            onSubmit={handleSubmit}
            onToggleMode={() => {
              setMode((current) => (current === 'register' ? 'login' : 'register'));
              setErrors({});
            }}
            onAgreeChange={(checked) => {
              setAgree(checked);
              setErrors((current) => {
                const next = { ...current };
                if (!checked) {
                  next.agree = 'You must agree to continue.';
                } else {
                  delete next.agree;
                }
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
