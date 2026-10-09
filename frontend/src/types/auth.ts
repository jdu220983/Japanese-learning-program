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
