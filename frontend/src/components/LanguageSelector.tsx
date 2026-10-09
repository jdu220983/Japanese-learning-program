import { Language } from '../types/auth';

type LanguageSelectorProps = {
  value: Language;
  onChange: (value: Language) => void;
};

function GlobeIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="selector-icon globe-icon">
      <circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" strokeWidth="1.8" />
      <path d="M3.5 12h17M12 3.5c3 2.4 4.5 5.3 4.5 8.5S15 18.1 12 20.5C9 18.1 7.5 15.2 7.5 12S9 5.9 12 3.5Z" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function LanguageSelector({ value, onChange }: LanguageSelectorProps) {
  const labels: Record<Language, string> = {
    ru: 'Русский',
    uz: 'O‘zbek',
    en: 'English',
    ja: '日本語',
  };

  return (
    <div className="language-selector" aria-label="Language selector">
      <GlobeIcon />
      <select
        aria-label="Language"
        value={value}
        onChange={(event) => onChange(event.target.value as Language)}
        className="language-select"
      >
        <option value="ru">Русский</option>
        <option value="uz">O‘zbek</option>
        <option value="en">English</option>
        <option value="ja">日本語</option>
      </select>
    </div>
  );
}
