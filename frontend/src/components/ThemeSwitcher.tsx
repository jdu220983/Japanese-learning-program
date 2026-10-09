import { Language, ThemeMode } from '../types/auth';

type ThemeSwitcherProps = {
  language: Language;
  theme: ThemeMode;
  onChange: (value: ThemeMode) => void;
};

const themeLabels: Record<Language, { light: string; dark: string; system: string }> = {
  ru: { light: 'Светлая', dark: 'Тёмная', system: 'Системная' },
  uz: { light: 'Yorug‘', dark: 'Tungi', system: 'Tizim' },
  en: { light: 'Light', dark: 'Dark', system: 'System' },
  ja: { light: 'ライト', dark: 'ダーク', system: 'システム' },
};

function SunIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="selector-icon">
      <circle cx="12" cy="12" r="4.2" fill="currentColor" />
      <g stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <path d="M12 2.5v2.4M12 19.1v2.4M21.5 12h-2.4M4.9 12H2.5M18.6 5.4l-1.7 1.7M7.1 16.9l-1.7 1.7M18.6 18.6l-1.7-1.7M7.1 7.1L5.4 5.4" />
      </g>
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="selector-icon">
      <path d="M19 15.2A7.8 7.8 0 0 1 8.8 5a8.2 8.2 0 1 0 10.2 10.2Z" fill="currentColor" />
    </svg>
  );
}

function SystemIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="selector-icon">
      <rect x="3" y="4" width="18" height="12" rx="2.5" fill="none" stroke="currentColor" strokeWidth="1.8" />
      <path d="M8 20h8M12 16v4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function ThemeSwitcher({ language, theme, onChange }: ThemeSwitcherProps) {
  const labels = themeLabels[language];
  return (
    <div className="theme-toggle" aria-label="Theme switcher">
      <button
        type="button"
        className={theme === 'light' ? 'theme-btn active' : 'theme-btn'}
        onClick={() => onChange('light')}
      >
        <SunIcon />
        <span>{labels.light}</span>
      </button>
      <button
        type="button"
        className={theme === 'dark' ? 'theme-btn active' : 'theme-btn'}
        onClick={() => onChange('dark')}
      >
        <MoonIcon />
        <span>{labels.dark}</span>
      </button>
      <button
        type="button"
        className={theme === 'system' ? 'theme-btn active' : 'theme-btn'}
        onClick={() => onChange('system')}
      >
        <SystemIcon />
        <span>{labels.system}</span>
      </button>
    </div>
  );
}
