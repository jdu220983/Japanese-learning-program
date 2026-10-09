import { Language } from '../types/auth';

export const levelOptionsByLanguage: Record<Language, string[]> = {
  ru: ['Новичок', 'Начальный', 'Средний', 'Продвинутый'],
  uz: ['Boshlang’ich', 'Boshlang’ichdan', 'O’rta', 'Murakkab'],
  en: ['Beginner', 'Elementary', 'Intermediate', 'Advanced'],
  ja: ['初級', '中級', '上級', '上級以上'],
};

export const textByLanguage: Record<Language, {
  brand: string;
  title: string;
  lead: string;
  headline: string;
  subtitle: string;
  fullName: string;
  email: string;
  password: string;
  confirm: string;
  level: string;
  terms: string;
  create: string;
  login: string;
  loginPrompt: string;
  switchToLogin: string;
  switchToRegister: string;
  benefits: string[];
}> = {
  ru: {
    brand: 'Japanese Learning Platform',
    title: 'Ежедневно развивайте японский язык.',
    lead: 'Изучайте словарный запас, грамматику и кандзи через короткие уроки и отслеживание прогресса.',
    headline: 'Создайте аккаунт',
    subtitle: 'Присоединяйтесь к вашему пути изучения',
    fullName: 'Полное имя',
    email: 'Электронная почта',
    password: 'Пароль',
    confirm: 'Подтвердить',
    level: 'Текущий уровень',
    terms: 'Я согласен с правилами и политикой конфиденциальности.',
    create: 'Создать аккаунт',
    login: 'Войти',
    loginPrompt: 'Уже есть аккаунт?',
    switchToLogin: 'Войти',
    switchToRegister: 'Зарегистрироваться',
    benefits: [
      'Ежедневные задания по словарю',
      'Уроки грамматики с примерами',
      'Отслеживание каны и кандзи',
      'Дашборд прогресса и streak',
    ],
  },
  uz: {
    brand: 'Japanese Learning Platform',
    title: 'Yapon tilini har kuni rivojlantiring.',
    lead: 'So‘z boyligi, grammatika va kanjini qisqa darslar va progress kuzatuvi bilan o‘rganing.',
    headline: 'Hisob yarating',
    subtitle: 'O’qingish yo’lingizga qo’shiling',
    fullName: 'To’liq ism',
    email: 'Elektron pochta',
    password: 'Parol',
    confirm: 'Tasdiqlash',
    level: 'Hozirgi daraja',
    terms: 'Men shartlar va maxfiylik siyosatiga roziman.',
    create: 'Hisob yaratish',
    login: 'Kirish',
    loginPrompt: 'Hisobingiz bormi?',
    switchToLogin: 'Kirish',
    switchToRegister: 'Ro’yxatdan o’tish',
    benefits: [
      'Kunlik so’z boyligi mashqlari',
      'Namuna bilan grammatika darslari',
      'Kana va kanji kuzatuvi',
      'Progress va streak paneli',
    ],
  },
  en: {
    brand: 'Japanese Learning Platform',
    title: 'Improve your Japanese every day.',
    lead: 'Learn vocabulary, grammar, and kanji through short lessons and progress tracking.',
    headline: 'Create an account',
    subtitle: 'Join your Japanese learning journey',
    fullName: 'Full name',
    email: 'Email address',
    password: 'Password',
    confirm: 'Confirm password',
    level: 'Current level',
    terms: 'I agree to the terms and privacy policy.',
    create: 'Create account',
    login: 'Log in',
    loginPrompt: 'Already have an account?',
    switchToLogin: 'Log in',
    switchToRegister: 'Register',
    benefits: [
      'Daily vocabulary practice',
      'Grammar lessons with examples',
      'Kana and kanji tracking',
      'Progress dashboard and streaks',
    ],
  },
  ja: {
    brand: 'Japanese Learning Platform',
    title: '毎日日本語力を伸ばしましょう。',
    lead: '短いレッスンと進捗管理で語彙、文法、漢字を学びましょう。',
    headline: 'アカウントを作成',
    subtitle: '学習の旅に参加しましょう',
    fullName: '氏名',
    email: 'メールアドレス',
    password: 'パスワード',
    confirm: '確認',
    level: '現在のレベル',
    terms: '利用規約とプライバシーポリシーに同意します。',
    create: 'アカウント作成',
    login: 'ログイン',
    loginPrompt: 'すでにアカウントをお持ちですか？',
    switchToLogin: 'ログイン',
    switchToRegister: '登録',
    benefits: [
      '毎日の語彙チャレンジ',
      '例文付きの文法レッスン',
      'かな・漢字の進捗管理',
      '学習進捗と継続記録',
    ],
  },
};
