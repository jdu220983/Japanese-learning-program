<<<<<<< HEAD
# Japanese-learning-program
=======
# Japanese Language Learning Application

Это стартовый каркас приложения для изучения иностранных языков, в первую очередь японского.

## Что включено

- Backend API на FastAPI
- Frontend на React + TypeScript + Vite
- Модульная структура для уроков, слов, грамматики, kanji и прогресса
- Готовый шаблон для расширения под требования ТЗ

## Структура проекта

```text
.
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── utils/
│   │   └── main.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── .env.example
├── docs/
│   └── architecture.md
├── .gitignore
└── docker-compose.yml
```

## Как запускать

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Архитектура по слоям

### Backend

- app.main — точка входа FastAPI
- app.api.routes — маршруты API
- app.schemas — входные/выходные DTO
- app.models — таблицы и сущности базы данных
- app.services — бизнес-логика
- app.db — подключение к БД и миграции
- app.core — конфигурация, безопасность, константы

### Frontend

- src/pages — страницы приложения
- src/components — переиспользуемые UI-компоненты
- src/features — модульные части функциональности
- src/services — работа с API
- src/store — состояние приложения
- src/hooks — кастомные hooks
- src/types — типы TypeScript

## Рекомендуемое наполнение функционала

- Авторизация и профиль пользователя
- Курсы: beginner, intermediate, advanced
- Лексика по темам
- Грамматика и упражнения
- Kanji / hiragana / katakana
- Система повторений (Spaced repetition)
- Статистика и прогресс
- Ежедневные задания и streak
- Тесты и мини-игры

## Рекомендации по стеку

- Backend: Python + FastAPI + SQLAlchemy + SQLite/PostgreSQL
- Frontend: React + TypeScript + Vite + Tailwind CSS
- Auth: JWT
- База: SQLite для локальной разработки, PostgreSQL для продакшна
- Deployment: Docker + Docker Compose

## Следующий шаг

Для проекта под конкретное ТЗ можно отдельно добавить:

1. список сущностей и таблиц,
2. описание API-роутов,
3. структуру UI-экранов,
4. модель прогресса и системы повторения.
>>>>>>> 3e5f442 (first version)
