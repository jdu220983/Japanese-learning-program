import { Language } from '../types/auth';

// All texts of the admin panel, in the four interface languages.
// Strings with {n} / {m} are filled in with fill().
export type AdminText = {
  badge: string; title: string; subtitle: string; logout: string;
  signInTitle: string; signInHint: string; username: string; password: string; connect: string;
  refresh: string; loading: string; dismiss: string; error: string;
  tabs: { overview: string; lessons: string; vocabulary: string; kanji: string; images: string };
  summary: string; grammar: string; kanji: string; vocabularyLessons: string; words: string; completed: string;
  quickActions: string; quickLesson: string; quickWords: string; quickKanji: string; quickImages: string;
  create: string; createHint: string; createLesson: string; lessonId: string; lessonIdHint: string;
  level: string; category: string; catGrammar: string; catKanji: string; number: string; minutes: string;
  lessonTitle: string; description: string; clear: string; created: string; saved: string;
  lessons: string; search: string; all: string; noLessons: string;
  colLevel: string; colCategory: string; colNumber: string; colTitle: string; colStatus: string; colActions: string;
  edit: string; delete: string; save: string; cancel: string; published: string; unpublished: string; confirmDelete: string;
  vocab: {
    heading: string; hint: string; textbook: string; lesson: string; lessonN: string; lessonComplete: string;
    addWord: string; editWord: string; importBtn: string; csvHint: string; importCheck: string; saveN: string; wordsSaved: string;
    fileTooLarge: string; fileReadError: string; row: string; noWords: string; confirmDelete: string;
    japanese: string; hiragana: string; romaji: string; meaning: string; example: string; exampleReading: string; exampleTranslation: string;
    colWord: string; colReading: string; colMeaning: string; colExample: string;
  };
  kanjiReview: {
    heading: string; hint: string; unverified: string; untranslated: string; all: string;
    meaning: string; examples: string; verify: string; verified: string; firstShown: string; loadError: string; empty: string;
  };
  images: {
    heading: string; hint: string; words: string; kanji: string; search: string; upload: string; replace: string; remove: string;
    onlyTypes: string; tooLarge: string; uploadFailed: string; loadError: string; withImage: string; empty: string;
  };
};

export const adminText: Record<Language, AdminText> = {
  ru: {
    badge: 'Администратор', title: 'Админ-панель', subtitle: 'Управление уроками, словами и карточками', logout: 'Выйти',
    signInTitle: 'Вход для администратора', signInHint: 'Введите логин и пароль администратора.', username: 'Имя администратора', password: 'Пароль', connect: 'Войти',
    refresh: 'Обновить', loading: 'Загрузка…', dismiss: 'Закрыть', error: 'Не удалось подключиться к Admin API.',
    tabs: { overview: 'Обзор', lessons: 'Уроки', vocabulary: 'Слова', kanji: 'Кандзи', images: 'Картинки' },
    summary: 'Общая статистика', grammar: 'Уроки грамматики', kanji: 'Уроки кандзи', vocabularyLessons: 'Уроки слов', words: 'Слова словаря', completed: 'Завершённые записи',
    quickActions: 'Быстрые действия', quickLesson: 'Добавить урок', quickWords: 'Добавить слова', quickKanji: 'Проверить переводы кандзи', quickImages: 'Картинки для карточек',
    create: 'Новый урок', createHint: 'Поля со звёздочкой обязательны.', createLesson: 'Создать урок', lessonId: 'ID урока', lessonIdHint: 'например, n5-grammar-21',
    level: 'Уровень JLPT', category: 'Категория', catGrammar: 'Грамматика', catKanji: 'Кандзи', number: 'Номер урока', minutes: 'Длительность, мин',
    lessonTitle: 'Название', description: 'Описание', clear: 'Очистить', created: 'Урок создан', saved: 'Изменения сохранены',
    lessons: 'Все уроки', search: 'Поиск по названию или ID', all: 'Все', noLessons: 'Уроков не найдено.',
    colLevel: 'Уровень', colCategory: 'Категория', colNumber: '№', colTitle: 'Название', colStatus: 'Статус', colActions: 'Действия',
    edit: 'Изменить', delete: 'Удалить', save: 'Сохранить', cancel: 'Отмена', published: 'Опубликован', unpublished: 'Скрыт', confirmDelete: 'Удалить урок «{n}»?',
    vocab: {
      heading: 'Слова по учебникам', hint: 'Выберите учебник и урок, затем добавьте слова вручную или импортом из файла.', textbook: 'Учебник', lesson: 'Урок', lessonN: 'Урок {n}', lessonComplete: 'Урок заполнен полностью',
      addWord: 'Добавить слово', editWord: 'Редактирование слова', importBtn: 'Импорт CSV / JSON', csvHint: 'Столбцы CSV: {n}. Первая строка может быть заголовком.',
      importCheck: 'Проверка импорта: {n} верных, {m} с ошибками', saveN: 'Сохранить ({n})', wordsSaved: 'Сохранено слов: {n}',
      fileTooLarge: 'Файл слишком большой (максимум ~900 КБ).', fileReadError: 'Не удалось прочитать файл: {n}', row: 'Строка {n}', noWords: 'В этом уроке пока нет слов.', confirmDelete: 'Удалить слово «{n}»?',
      japanese: 'Японский (кандзи/кана)', hiragana: 'Хирагана', romaji: 'Ромадзи', meaning: 'Перевод (узбекский)', example: 'Пример (японский)', exampleReading: 'Чтение примера', exampleTranslation: 'Перевод примера',
      colWord: 'Слово', colReading: 'Чтение', colMeaning: 'Перевод', colExample: 'Пример',
    },
    kanjiReview: {
      heading: 'Переводы кандзи', hint: 'Проверьте узбекские переводы и подтвердите их — подтверждённые исчезнут из списка «Не проверено».', unverified: 'Не проверено', untranslated: 'Без перевода', all: 'Все',
      meaning: 'Значение (узбекский)', examples: 'Примеры', verify: 'Подтвердить', verified: 'Подтверждено', firstShown: 'Показаны первые 60 из {n}.', loadError: 'Не удалось загрузить кандзи.', empty: 'Здесь пусто — всё проверено.',
    },
    images: {
      heading: 'Картинки для карточек', hint: 'PNG, JPEG или WebP, до 2 МБ. Картинка показывается на обороте карточки.', words: 'Слова', kanji: 'Кандзи', search: 'Поиск', upload: 'Загрузить', replace: 'Заменить', remove: 'Убрать',
      onlyTypes: 'Только PNG, JPEG или WebP.', tooLarge: 'Файл больше 2 МБ.', uploadFailed: 'Не удалось загрузить.', loadError: 'Не удалось загрузить карточки.', withImage: 'С картинкой: {n} из {m}', empty: 'Ничего не найдено.',
    },
  },
  uz: {
    badge: 'Administrator', title: 'Admin panel', subtitle: 'Darslar, so‘zlar va kartochkalarni boshqarish', logout: 'Chiqish',
    signInTitle: 'Administrator kirishi', signInHint: 'Administrator login va parolini kiriting.', username: 'Admin foydalanuvchi nomi', password: 'Parol', connect: 'Kirish',
    refresh: 'Yangilash', loading: 'Yuklanmoqda…', dismiss: 'Yopish', error: 'Admin API ga ulanish amalga oshmadi.',
    tabs: { overview: 'Umumiy', lessons: 'Darslar', vocabulary: 'So‘zlar', kanji: 'Kanji', images: 'Rasmlar' },
    summary: 'Umumiy ko‘rsatkichlar', grammar: 'Grammatika darslari', kanji: 'Kanji darslari', vocabularyLessons: 'So‘zlar darslari', words: 'Lug‘at so‘zlari', completed: 'Tugallangan yozuvlar',
    quickActions: 'Tezkor amallar', quickLesson: 'Dars qo‘shish', quickWords: 'So‘z qo‘shish', quickKanji: 'Kanji tarjimalarini tekshirish', quickImages: 'Kartochka rasmlari',
    create: 'Yangi dars', createHint: 'Yulduzchali maydonlar majburiy.', createLesson: 'Dars yaratish', lessonId: 'Dars ID', lessonIdHint: 'masalan, n5-grammar-21',
    level: 'JLPT darajasi', category: 'Turkum', catGrammar: 'Grammatika', catKanji: 'Kanji', number: 'Dars raqami', minutes: 'Davomiyligi, daq',
    lessonTitle: 'Nomi', description: 'Tavsif', clear: 'Tozalash', created: 'Dars yaratildi', saved: 'O‘zgarishlar saqlandi',
    lessons: 'Barcha darslar', search: 'Nomi yoki ID bo‘yicha qidirish', all: 'Hammasi', noLessons: 'Darslar topilmadi.',
    colLevel: 'Daraja', colCategory: 'Turkum', colNumber: '№', colTitle: 'Nomi', colStatus: 'Holat', colActions: 'Amallar',
    edit: 'Tahrirlash', delete: 'O‘chirish', save: 'Saqlash', cancel: 'Bekor qilish', published: 'Nashr qilingan', unpublished: 'Yashirilgan', confirmDelete: '«{n}» darsi o‘chirilsinmi?',
    vocab: {
      heading: 'Darsliklar bo‘yicha so‘zlar', hint: 'Darslik va darsni tanlang, so‘ng so‘zlarni qo‘lda yoki fayldan import qiling.', textbook: 'Darslik', lesson: 'Dars', lessonN: '{n}-dars', lessonComplete: 'Dars to‘liq kiritildi',
      addWord: 'So‘z qo‘shish', editWord: 'So‘zni tahrirlash', importBtn: 'CSV / JSON import', csvHint: 'CSV ustunlari: {n}. Birinchi qator sarlavha bo‘lishi mumkin.',
      importCheck: 'Import tekshiruvi: {n} to‘g‘ri, {m} xato', saveN: 'Saqlash ({n})', wordsSaved: 'Saqlangan so‘zlar: {n}',
      fileTooLarge: 'Fayl juda katta (maks. ~900 KB).', fileReadError: 'Faylni o‘qib bo‘lmadi: {n}', row: 'Qator {n}', noWords: 'Bu darsda hali so‘zlar yo‘q.', confirmDelete: '«{n}» o‘chirilsinmi?',
      japanese: 'Yaponcha (kanji/kana)', hiragana: 'Hiragana', romaji: 'Romaji', meaning: 'O‘zbekcha tarjima', example: 'Misol (yaponcha)', exampleReading: 'Misol o‘qilishi', exampleTranslation: 'Misol tarjimasi',
      colWord: 'So‘z', colReading: 'O‘qilishi', colMeaning: 'Tarjima', colExample: 'Misol',
    },
    kanjiReview: {
      heading: 'Kanji tarjimalari', hint: 'O‘zbekcha tarjimalarni tekshiring va tasdiqlang — tasdiqlanganlar «Tekshirilmagan» ro‘yxatidan chiqadi.', unverified: 'Tekshirilmagan', untranslated: 'Tarjima qilinmagan', all: 'Hammasi',
      meaning: 'Ma’nosi (o‘zbekcha)', examples: 'Misollar', verify: 'Tasdiqlash', verified: 'Tasdiqlangan', firstShown: '{n} tadan birinchi 60 tasi ko‘rsatilgan.', loadError: 'Kanjilarni yuklab bo‘lmadi.', empty: 'Bo‘sh — hammasi tekshirilgan.',
    },
    images: {
      heading: 'Kartochka rasmlari', hint: 'PNG, JPEG yoki WebP, 2 MB gacha. Rasm kartochkaning orqa tomonida chiqadi.', words: 'So‘zlar', kanji: 'Kanji', search: 'Qidirish', upload: 'Yuklash', replace: 'Almashtirish', remove: 'Olib tashlash',
      onlyTypes: 'Faqat PNG, JPEG yoki WebP.', tooLarge: 'Fayl 2 MB dan katta.', uploadFailed: 'Yuklab bo‘lmadi.', loadError: 'Kartochkalarni yuklab bo‘lmadi.', withImage: 'Rasmli: {n} / {m}', empty: 'Hech narsa topilmadi.',
    },
  },
  en: {
    badge: 'Administrator', title: 'Admin Panel', subtitle: 'Manage lessons, vocabulary and flashcards', logout: 'Sign out',
    signInTitle: 'Administrator sign-in', signInHint: 'Enter the administrator username and password.', username: 'Admin username', password: 'Password', connect: 'Sign in',
    refresh: 'Refresh', loading: 'Loading…', dismiss: 'Close', error: 'Could not connect to the Admin API.',
    tabs: { overview: 'Overview', lessons: 'Lessons', vocabulary: 'Vocabulary', kanji: 'Kanji', images: 'Pictures' },
    summary: 'Summary', grammar: 'Grammar lessons', kanji: 'Kanji lessons', vocabularyLessons: 'Vocabulary lessons', words: 'Vocabulary items', completed: 'Completed records',
    quickActions: 'Quick actions', quickLesson: 'Add a lesson', quickWords: 'Add words', quickKanji: 'Review kanji translations', quickImages: 'Flashcard pictures',
    create: 'New lesson', createHint: 'Fields marked with an asterisk are required.', createLesson: 'Create lesson', lessonId: 'Lesson ID', lessonIdHint: 'e.g. n5-grammar-21',
    level: 'JLPT level', category: 'Category', catGrammar: 'Grammar', catKanji: 'Kanji', number: 'Lesson number', minutes: 'Duration, min',
    lessonTitle: 'Title', description: 'Description', clear: 'Clear', created: 'Lesson created', saved: 'Changes saved',
    lessons: 'All lessons', search: 'Search by title or ID', all: 'All', noLessons: 'No lessons found.',
    colLevel: 'Level', colCategory: 'Category', colNumber: '#', colTitle: 'Title', colStatus: 'Status', colActions: 'Actions',
    edit: 'Edit', delete: 'Delete', save: 'Save', cancel: 'Cancel', published: 'Published', unpublished: 'Hidden', confirmDelete: 'Delete lesson “{n}”?',
    vocab: {
      heading: 'Vocabulary by textbook', hint: 'Pick a textbook and lesson, then add words by hand or import them from a file.', textbook: 'Textbook', lesson: 'Lesson', lessonN: 'Lesson {n}', lessonComplete: 'Lesson fully entered',
      addWord: 'Add word', editWord: 'Editing word', importBtn: 'Import CSV / JSON', csvHint: 'CSV columns: {n}. The first row may be a header.',
      importCheck: 'Import check: {n} valid, {m} with errors', saveN: 'Save ({n})', wordsSaved: 'Words saved: {n}',
      fileTooLarge: 'File is too large (max ~900 KB).', fileReadError: 'Could not read the file: {n}', row: 'Row {n}', noWords: 'No words in this lesson yet.', confirmDelete: 'Delete “{n}”?',
      japanese: 'Japanese (kanji/kana)', hiragana: 'Hiragana', romaji: 'Romaji', meaning: 'Translation (Uzbek)', example: 'Example (Japanese)', exampleReading: 'Example reading', exampleTranslation: 'Example translation',
      colWord: 'Word', colReading: 'Reading', colMeaning: 'Translation', colExample: 'Example',
    },
    kanjiReview: {
      heading: 'Kanji translations', hint: 'Review the Uzbek translations and confirm them — confirmed ones leave the “Not reviewed” list.', unverified: 'Not reviewed', untranslated: 'Not translated', all: 'All',
      meaning: 'Meaning (Uzbek)', examples: 'Examples', verify: 'Confirm', verified: 'Confirmed', firstShown: 'Showing the first 60 of {n}.', loadError: 'Could not load kanji.', empty: 'Nothing here — all reviewed.',
    },
    images: {
      heading: 'Flashcard pictures', hint: 'PNG, JPEG or WebP, up to 2 MB. The picture appears on the back of the card.', words: 'Words', kanji: 'Kanji', search: 'Search', upload: 'Upload', replace: 'Replace', remove: 'Remove',
      onlyTypes: 'Only PNG, JPEG or WebP.', tooLarge: 'The file is larger than 2 MB.', uploadFailed: 'Upload failed.', loadError: 'Could not load cards.', withImage: 'With picture: {n} of {m}', empty: 'Nothing found.',
    },
  },
  ja: {
    badge: '管理者', title: '管理パネル', subtitle: 'レッスン・単語・カードを管理', logout: 'ログアウト',
    signInTitle: '管理者ログイン', signInHint: '管理者のユーザー名とパスワードを入力してください。', username: '管理者ユーザー名', password: 'パスワード', connect: 'ログイン',
    refresh: '更新', loading: '読み込み中…', dismiss: '閉じる', error: 'Admin APIに接続できません。',
    tabs: { overview: '概要', lessons: 'レッスン', vocabulary: '単語', kanji: '漢字', images: '画像' },
    summary: '概要', grammar: '文法レッスン', kanji: '漢字レッスン', vocabularyLessons: '単語レッスン', words: '単語項目', completed: '完了記録',
    quickActions: 'クイック操作', quickLesson: 'レッスンを追加', quickWords: '単語を追加', quickKanji: '漢字の翻訳を確認', quickImages: 'カードの画像',
    create: '新しいレッスン', createHint: '* は必須項目です。', createLesson: 'レッスンを作成', lessonId: 'レッスンID', lessonIdHint: '例: n5-grammar-21',
    level: 'JLPTレベル', category: 'カテゴリー', catGrammar: '文法', catKanji: '漢字', number: 'レッスン番号', minutes: '所要時間（分）',
    lessonTitle: 'タイトル', description: '説明', clear: 'クリア', created: 'レッスンを作成しました', saved: '保存しました',
    lessons: 'すべてのレッスン', search: 'タイトルまたはIDで検索', all: 'すべて', noLessons: 'レッスンが見つかりません。',
    colLevel: 'レベル', colCategory: 'カテゴリー', colNumber: '#', colTitle: 'タイトル', colStatus: '状態', colActions: '操作',
    edit: '編集', delete: '削除', save: '保存', cancel: 'キャンセル', published: '公開済み', unpublished: '非公開', confirmDelete: '「{n}」を削除しますか？',
    vocab: {
      heading: '教科書別の単語', hint: '教科書とレッスンを選び、単語を手入力するかファイルからインポートします。', textbook: '教科書', lesson: 'レッスン', lessonN: '第{n}課', lessonComplete: 'このレッスンは入力完了',
      addWord: '単語を追加', editWord: '単語を編集中', importBtn: 'CSV / JSON インポート', csvHint: 'CSVの列: {n}。1行目は見出しでも構いません。',
      importCheck: 'インポート確認: 正常 {n} 件、エラー {m} 件', saveN: '保存（{n}）', wordsSaved: '保存した単語: {n}',
      fileTooLarge: 'ファイルが大きすぎます（最大約900KB）。', fileReadError: 'ファイルを読み込めません: {n}', row: '{n}行目', noWords: 'このレッスンにはまだ単語がありません。', confirmDelete: '「{n}」を削除しますか？',
      japanese: '日本語（漢字・かな）', hiragana: 'ひらがな', romaji: 'ローマ字', meaning: '訳（ウズベク語）', example: '例文（日本語）', exampleReading: '例文の読み', exampleTranslation: '例文の訳',
      colWord: '単語', colReading: '読み', colMeaning: '訳', colExample: '例文',
    },
    kanjiReview: {
      heading: '漢字の翻訳', hint: 'ウズベク語訳を確認して承認してください。承認済みは「未確認」から外れます。', unverified: '未確認', untranslated: '未翻訳', all: 'すべて',
      meaning: '意味（ウズベク語）', examples: '例', verify: '承認', verified: '承認済み', firstShown: '{n}件中、最初の60件を表示しています。', loadError: '漢字を読み込めません。', empty: 'すべて確認済みです。',
    },
    images: {
      heading: 'カードの画像', hint: 'PNG・JPEG・WebP、2MBまで。画像はカードの裏面に表示されます。', words: '単語', kanji: '漢字', search: '検索', upload: 'アップロード', replace: '差し替え', remove: '削除',
      onlyTypes: 'PNG・JPEG・WebPのみ対応しています。', tooLarge: 'ファイルが2MBを超えています。', uploadFailed: 'アップロードに失敗しました。', loadError: 'カードを読み込めません。', withImage: '画像あり: {n} / {m}', empty: '見つかりません。',
    },
  },
};

export const fill = (template: string, n: string | number, m: string | number = '') =>
  template.replace('{n}', String(n)).replace('{m}', String(m));

// FastAPI returns `detail` as a string, as {message}, or (422) as a list of {loc, msg}.
// Turning that list straight into a string is what printed "[object Object],[object Object]".
export function errorMessage(data: unknown, fallback: string): string {
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const parts = detail.map((item) => {
      if (typeof item === 'string') return item;
      const entry = item as { loc?: unknown[]; msg?: string };
      const field = Array.isArray(entry.loc) && entry.loc.length ? String(entry.loc[entry.loc.length - 1]) : '';
      return field && field !== 'body' ? `${field}: ${entry.msg ?? ''}` : entry.msg ?? '';
    }).filter(Boolean);
    return parts.length ? parts.join('; ') : fallback;
  }
  if (detail && typeof detail === 'object' && 'message' in detail) return String((detail as { message: unknown }).message);
  return fallback;
}
