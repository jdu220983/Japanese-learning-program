# Architecture plan

## 1. Frontend

Use React + TypeScript for dashboards, test pages, vocabulary lists, and study calendar.

Main application areas:
- pages: home, profile, courses, lessons, dictionary, tests, stats
- components: cards, lesson blocks, quiz card, progress bar, modal forms
- services: API client and data loaders

## 2. Backend

Use FastAPI for all business logic and data APIs.

Core domains:
- auth
- users
- vocabularies
- grammar
- kanji
- exercises
- learning progress
- reminders

## 3. Database

Start with SQLite for local development and switch to PostgreSQL in production.

Suggested tables:
- users
- user_progress
- courses
- lessons
- vocabulary
- grammar_points
- kanji_entries
- quiz_attempts
- study_sessions

## 4. Learning logic

Add a spaced repetition system for review scheduling.

Recommended formula:
- new word -> daily review
- correct answer -> next review date increases
- wrong answer -> reset to short interval

## 5. Production deployment

- frontend: Vite build + static hosting
- backend: FastAPI + Docker
- database: PostgreSQL
- environment variables in .env files
