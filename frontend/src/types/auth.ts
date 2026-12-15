export type Language = 'uz' | 'ru' | 'en' | 'ja';
export type ThemeMode = 'light' | 'dark' | 'system';
export type AuthMode = 'login' | 'register';

export type AuthFormState = {
  fullName: string;
  email: string;
  password: string;
  confirmPassword: string;
  level: string;
};

export type UserSettings = {
  language: Language;
  theme: ThemeMode;
  notifications: boolean;
  daily_word_goal: number;
  daily_card_goal: number;
  daily_minutes_goal: number;
  timezone_offset_minutes: number;
};

export type User = {
  id: number;
  email: string;
  username: string;
  display_name: string;
  study_level: string;
  unlocked_level: string;
  visible_levels: string[];
  created_at: string;
  avatar_url: string | null;
  settings: UserSettings;
};
