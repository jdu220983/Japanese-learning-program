import { LanguageSelector } from './LanguageSelector';
import { ThemeSwitcher } from './ThemeSwitcher';
import { LessonsPage } from './LessonsPage';
import { ProfilePage } from './ProfilePage';
import { FlashcardDecks } from './FlashcardsPage';
import { VocabularyBrowser } from './VocabularyBrowser';
import { useState } from 'react';
import { TestsPage } from './TestsPage';
import { HomeStats } from './HomeStats';
import { Language, ThemeMode, User, UserSettings } from '../types/auth';

export type Section = 'home' | 'lessons' | 'vocabulary' | 'tests' | 'profile';

type DashboardProps = {
  user: User;
  language: Language;
  theme: ThemeMode;
  activeSection: Section;
  onSectionChange: (section: Section) => void;
  onUserChange: (user: User) => void;
  onSettingsChange: (changes: Partial<UserSettings>) => void;
  onLanguageChange: (value: Language) => void;
  onThemeChange: (value: ThemeMode) => void;
  onStartNow: () => void;
  onLogout: () => void;
};

const dashboardText: Record<Language, {
  headerTitle: string;
  welcome: string;
  nav: {
    home: string;
    lessons: string;
    vocabulary: string;
    tests: string;
    profile: string;
  };
  title: string;
  subtitle: string;
  bulletTitle: string;
  bullets: string[];
  button: string;
}> = {
  ru: {
    headerTitle: 'Панель управления',
    welcome: 'С возвращением',
    nav: {
      home: 'Главная',
      lessons: 'Уроки',
      vocabulary: 'Словарь',
      tests: 'Тесты',
      profile: 'Профиль',
    },
    title: 'Ежедневно развивайте японский язык.',
    subtitle: 'Присоединяйтесь к вашему пути обучения',
    bulletTitle: 'Преимущества',
    bullets: [
      'Ежедневные задания по словарю',
      'Уроки грамматики с примерами',
      'Отслеживание каны и кандзи',
      'Дашборд прогресса и streak',
      'Практика разговорных фраз',
    ],
    button: 'Начать сейчас',
  },
  uz: {
    headerTitle: 'Boshqaruv paneli',
    welcome: 'Xush kelibsiz',
    nav: {
      home: 'Asosiy',
      lessons: 'Darslar',
      vocabulary: 'So‘zlar',
      tests: 'Testlar',
      profile: 'Profil',
    },
    title: 'Yapon tilini har kuni rivojlantiring.',
    subtitle: 'O’qingishni yo’lga qo’shiling',
    bulletTitle: 'Afzalliklar',
    bullets: [
      'Kunlik so’z boyligi mashqlari',
      'Namuna bilan grammatika darslari',
      'Kana va kanji kuzatuvi',
      'Progress va streak paneli',
      'Nutq iboralari mashqlari',
    ],
    button: 'Hozir boshlash',
  },
  en: {
    headerTitle: 'Dashboard',
    welcome: 'Welcome back',
    nav: { home: 'Home', lessons: 'Lessons', vocabulary: 'Vocabulary', tests: 'Tests', profile: 'Profile' },
    title: 'Improve your Japanese every day.',
    subtitle: 'Join your Japanese learning journey',
    bulletTitle: 'Benefits',
    bullets: ['Daily vocabulary practice', 'Grammar lessons with examples', 'Kana and kanji tracking', 'Progress dashboard and streaks', 'Conversation phrase practice'],
    button: 'Start now',
  },
  ja: {
    headerTitle: 'ダッシュボード',
    welcome: 'おかえりなさい',
    nav: {
      home: 'ホーム',
      lessons: 'レッスン',
      vocabulary: '単語',
      tests: 'テスト',
      profile: 'プロフィール',
    },
    title: '毎日日本語力を伸ばしましょう。',
    subtitle: '学習の旅に参加しましょう',
    bulletTitle: '特徴',
    bullets: [
      '毎日の語彙チャレンジ',
      '例文付きの文法レッスン',
      'かな・漢字の進捗管理',
      '学習進捗と継続記録',
      '会話フレーズの練習',
    ],
    button: '今すぐ開始',
  },
};

export function Dashboard({
  user,
  theme,
  activeSection,
  onSectionChange,
  onLanguageChange,
  onThemeChange,
  onUserChange,
  onSettingsChange,
  onStartNow,
  onLogout,
  language,
}: DashboardProps) {
  const name = user.display_name;
  const labels = dashboardText[language];

  const navItems = [
    { key: 'home', label: labels.nav.home },
    { key: 'lessons', label: labels.nav.lessons },
    { key: 'vocabulary', label: labels.nav.vocabulary },
    { key: 'tests', label: labels.nav.tests },
    { key: 'profile', label: labels.nav.profile },
  ] as const;

  return (
    <main className="dashboard-page">
      <div className="promo-wrapper">
        <header className="dashboard-header">
          <div className="dashboard-header-copy">
            <h1 className="dashboard-title">{labels.headerTitle}</h1>
            <p className="dashboard-subtitle">{labels.welcome}, {name}!</p>
          </div>

          <div className="dashboard-header-actions">
            <LanguageSelector value={language} onChange={onLanguageChange} />
            <ThemeSwitcher language={language} theme={theme} onChange={onThemeChange} />
            <button type="button" className="header-avatar" onClick={() => onSectionChange('profile')} aria-label={labels.nav.profile} title={labels.nav.profile}>
              {user.avatar_url ? <img src={user.avatar_url} alt="" /> : <span>{name.trim().charAt(0).toUpperCase() || '?'}</span>}
            </button>
            <button type="button" className="notification-button" aria-label="Notifications" title={user.settings.notifications ? 'Notifications: on' : 'Notifications: off'} data-muted={!user.settings.notifications} onClick={() => onSectionChange('profile')}>
              <svg viewBox="0 0 24 24" aria-hidden="true" className="selector-icon notification-icon">
                <path d="M15 17h5l-1.4-1.4A2 2 0 0 1 18 14.2V11a6 6 0 1 0-12 0v3.2a2 2 0 0 1-.6 1.4L4 17h5m6 0a3 3 0 0 1-6 0" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
          </div>
        </header>

        <nav className="section-tabs" aria-label="Dashboard sections">
          {navItems.map((item) => (
            <button
              key={item.key}
              type="button"
              className={activeSection === item.key ? 'tab-button active' : 'tab-button'}
              onClick={() => onSectionChange(item.key)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        {activeSection === 'lessons' ? <LessonsPage language={language} /> : activeSection === 'vocabulary' ? <VocabularySection language={language} /> : activeSection === 'tests' ? <TestsPage language={language} /> : activeSection === 'profile' ? <ProfilePage user={user} language={language} theme={theme} onUserChange={onUserChange} onLanguageChange={onLanguageChange} onThemeChange={onThemeChange} onSettingsChange={onSettingsChange} onNavigate={onSectionChange} onLogout={onLogout} /> : <>
          <HomeStats language={language} settings={user.settings} onNavigate={onSectionChange} />
          <div className="promo-card" id="home-section">
          <div className="promo-topbar">
            <div className="brand-mark small" aria-label="Japanese learning icon">にほんご</div>
          </div>

          <div className="promo-grid">
            <div className="promo-column promo-column--left">
              <h1>{labels.title}</h1>
              <ul className="promo-bullets">
                {labels.bullets.slice(0, 3).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>

            <div className="promo-column promo-column--right">
              <h2>{labels.subtitle}</h2>
              <ul className="promo-list">
                {labels.bullets.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <button type="button" className="primary-button compact" onClick={onStartNow}>
                {labels.button}
              </button>
            </div>
          </div>
        </div>
        </>}
      </div>
    </main>
  );
}

const vocabularyTabs: Record<Language, { words: string; cards: string }> = {
  uz: { words: 'So‘zlar', cards: 'Kartochkalar' },
  ru: { words: 'Слова', cards: 'Карточки' },
  en: { words: 'Words', cards: 'Flashcards' },
  ja: { words: '単語', cards: 'フラッシュカード' },
};

function VocabularySection({ language }: { language: Language }) {
  const [tab, setTab] = useState<'words' | 'cards'>('words');
  const labels = vocabularyTabs[language];
  return (
    <div className="section-with-switch">
      <div className="segmented" role="tablist">
        <button type="button" role="tab" aria-selected={tab === 'words'} className={tab === 'words' ? 'active' : ''} onClick={() => setTab('words')}>単語 · {labels.words}</button>
        <button type="button" role="tab" aria-selected={tab === 'cards'} className={tab === 'cards' ? 'active' : ''} onClick={() => setTab('cards')}>🃏 {labels.cards}</button>
      </div>
      {tab === 'words' ? <VocabularyBrowser language={language} /> : <FlashcardDecks language={language} />}
    </div>
  );
}
