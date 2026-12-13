# Japanese Language Learning Application

Приложение для изучения японского языка: уроки грамматики и кандзи по уровням JLPT, словарь, тесты, прогресс и админ-панель.

## Стек

- Backend: Python 3.12, FastAPI, SQLite (модуль `sqlite3`)
- Frontend: React 18, TypeScript, Vite 7
- Аутентификация администратора: bcrypt + JWT (HS256)

## Структура проекта

```text
.
├── backend/
│   ├── app/
│   │   ├── api/routes/       # learning.py (уроки, словарь, прогресс), admin.py
│   │   ├── core/             # config.py, security.py, hash_password.py
│   │   ├── db.py             # подключение к SQLite, схема, начальные данные
│   │   ├── seed_data.py      # начальный контент курсов
│   │   └── main.py           # точка входа FastAPI
│   ├── tests/                # pytest: API, авторизация, безопасность
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/                  # components/, data/, types/
│   ├── package.json
│   └── vite.config.ts
├── docs/architecture.md
└── docker-compose.yml
```

## Запуск

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

База данных создаётся автоматически в `backend/data/learning.db` (папка не попадает в Git).

### Frontend

Нужен Node.js 20.19+ или 22.12+.

```bash
cd frontend
npm install
npm run dev
```

Откройте http://localhost:5173. Админ-панель: http://localhost:5173/admin.

## Настройка администратора

1. Скопируйте `backend/.env.example` в `backend/.env` (файл `.env` не попадает в Git).
2. Сгенерируйте хеш пароля и секрет JWT:

   ```bash
   cd backend
   python -m app.core.hash_password
   ```

   Скрипт спросит пароль (не менее 12 символов, ввод не отображается) и выведет две строки
   `ADMIN_PASSWORD_HASH=...` и `ADMIN_JWT_SECRET=...`. Вставьте их в `backend/.env`.
3. Перезапустите backend.

Пароль в открытом виде (`ADMIN_PASSWORD`) больше не принимается. Слабые секреты JWT (короче 32 символов
или известные значения по умолчанию) отклоняются. После 5 неудачных попыток входа с одного адреса
вход блокируется на 15 минут.

## Аккаунты учеников и безопасность

- Регистрация и вход: email или имя пользователя + пароль (хранится только bcrypt-хеш).
- Сессия: httpOnly cookie (SameSite=Strict) + запись в таблице `user_sessions`;
  выход и смена пароля отзывают сессию на сервере.
- Изменяющие запросы требуют заголовок `X-Requested-With: fetch` (защита от CSRF).
- Подбор пароля ограничен по аккаунту и по клиенту; проверка текущего пароля в профиле тоже ограничена.
- Тело запроса — не больше 1 МБ (изображения — 2 МБ).
- Структура БД обновляется версионными миграциями (`app/db.py`, таблица `schema_migrations`).

Перед публикацией: `APP_ENV=production`, HTTPS, свой `USER_JWT_SECRET` (см. `backend/.env.example`).

## Тесты

```bash
cd backend
python -m pytest
```

Тесты используют временную базу данных и не трогают `backend/data/learning.db`.

```bash
cd frontend
npm run build   # проверка типов TypeScript + сборка
```

## Ограничения текущей версии

- Раздел «Тесты»: один тест N5 из 5 вопросов; `/api/v1/dashboard` возвращает демо-данные (фронтенд его не использует).
- Нет восстановления пароля по email и подтверждения email.
- Ограничение попыток входа хранится в памяти одного процесса.

## План развития

- Переход на PostgreSQL (SQLAlchemy + Alembic) для продакшна
- Система интервальных повторений (SRS), тесты с сохранением результатов
- Наполнение контентом остальных уроков
