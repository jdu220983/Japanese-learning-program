from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1", tags=["learning"])
DB_PATH = Path(__file__).resolve().parents[3] / "data" / "learning.db"

SEED_LESSONS = (
    ("n5-grammar-1", "n5", 1, "grammar", "～です / ～ます", "Polite sentence endings", 20),
    ("n5-grammar-2", "n5", 2, "grammar", "は and が", "Topic and subject particles", 25),
    ("n5-grammar-3", "n5", 3, "grammar", "を and に", "Object and destination particles", 25),
    ("n5-grammar-4", "n5", 4, "grammar", "これ・それ・あれ", "Demonstratives", 20),
    ("n5-grammar-5", "n5", 5, "grammar", "の", "Possession and relationships", 20),
    ("n5-grammar-6", "n5", 6, "grammar", "じゃありません", "Polite negative statements", 20),
    ("n5-grammar-7", "n5", 7, "grammar", "ます", "Polite verb forms", 25),
    ("n5-grammar-8", "n5", 8, "grammar", "を", "Object particle", 20),
    ("n5-grammar-9", "n5", 9, "grammar", "に", "Time and destination", 25),
    ("n5-grammar-10", "n5", 10, "grammar", "で", "Location and means", 25),
    ("n5-kanji-1", "n5", 1, "kanji", "Numbers", "一、二、三、四、五", 15),
    ("n5-kanji-2", "n5", 2, "kanji", "Days and time", "日、月、火、水、木", 20),
    ("n5-kanji-3", "n5", 3, "kanji", "People and family", "人、子、父、母", 20),
    ("n5-kanji-4", "n5", 4, "kanji", "Nature", "山、川、木、田", 20),
    ("n5-kanji-5", "n5", 5, "kanji", "School and study", "学、生、先、校", 20),
    ("n4-grammar-1", "n4", 1, "grammar", "～と思います", "Expressing thoughts", 25),
    ("n4-kanji-1", "n4", 1, "kanji", "Everyday actions", "今、行、来、見", 20),
    ("n3-grammar-1", "n3", 1, "grammar", "～ように", "Purpose and manner", 30),
    ("n3-kanji-1", "n3", 1, "kanji", "Society", "社、会、業、員", 25),
    ("n2-grammar-1", "n2", 1, "grammar", "～わけではない", "Partial negation", 30),
    ("n2-kanji-1", "n2", 1, "kanji", "Work and change", "経、済、変、化", 25),
    ("n1-grammar-1", "n1", 1, "grammar", "～に至るまで", "Advanced range expressions", 35),
    ("n1-kanji-1", "n1", 1, "kanji", "Abstract ideas", "概、念、価、値", 30),
)

LESSON_CONTENT = {
    "n5-grammar-1": {
        "meaning": "です — odobli gap oxirida ishlatiladigan ifoda. Ingliz tilidagi am, is yoki are ma'nolariga mos kelishi mumkin.",
        "why": "です gapni odobli va rasmiyroq qiladi. U o'zingizni tanishtirish, biror narsani tasvirlash yoki oddiy faktni aytishda ishlatiladi.",
        "usage": ["O'zingizni tanishtirish", "O'qituvchi bilan odobli gaplashish", "Notanish odam bilan suhbat", "Narsa yoki odamni tasvirlash", "Oddiy faktni aytish"],
        "structure": "Noun + です",
        "reading": {"japanese": "です", "hiragana": "です", "romaji": "desu", "pronunciation": "Tabiiy nutqda oxirgi u ko'pincha eshitilmaydi va des ga yaqin aytiladi, lekin yozilishi doimo です."},
        "examples": [
            {"japanese": "わたしは学生です。", "hiragana": "わたしは がくせいです。", "romaji": "Watashi wa gakusei desu.", "translation": "Men talabaman.", "note": "は bu yerda wa deb o'qiladigan mavzu ko'rsatkichi."},
            {"japanese": "これは本です。", "hiragana": "これは ほんです。", "romaji": "Kore wa hon desu.", "translation": "Bu kitob.", "note": "これは mavzuni, 本 esa kitobni bildiradi."},
            {"japanese": "田中さんは先生です。", "hiragana": "たなかさんは せんせいです。", "romaji": "Tanaka-san wa sensei desu.", "translation": "Tanaka ustoz.", "note": "さん hurmat qo'shimchasi."},
            {"japanese": "日本語は楽しいです。", "hiragana": "にほんごは たのしいです。", "romaji": "Nihongo wa tanoshii desu.", "translation": "Yapon tili qiziqarli.", "note": "Sifat bilan ham odobli gap tuziladi."},
            {"japanese": "今日は月曜日です。", "hiragana": "きょうは げつようびです。", "romaji": "Kyou wa getsuyoubi desu.", "translation": "Bugun dushanba.", "note": "Faktni odobli shaklda aytish."}
        ],
        "mistakes": ["です ni har bir fe'lga qo'shib bo'lmaydi. Fe'lning odobli shakli alohida tuziladi: 食べます.", "は mavzu ko'rsatkichi wa deb o'qiladi, ha deb emas."],
        "exercises": [
            {"question": "わたしは学生___。", "answer": "です", "options": ["です", "ます", "でした"]},
            {"question": "これは本です。 gapining tarjimasi?", "answer": "Bu kitob.", "options": ["Bu kitob.", "Men talabaman.", "Bugun dushanba."]}
        ]
    },
    "n5-kanji-1": {
        "meaning": "Raqamlar: 一 (bir), 二 (ikki), 三 (uch), 四 (to'rt), 五 (besh).",
        "readings": "一: onyomi ichi, kunyomi hito; 二: onyomi ni, kunyomi futa; 三: onyomi san, kunyomi mi.",
        "stroke_count": 1,
        "vocabulary": ["一つ (hitotsu) — bitta", "二人 (futari) — ikki kishi", "三月 (sangatsu) — mart"],
        "examples": [{"japanese": "三人です。", "hiragana": "さんにんです。", "romaji": "Sannin desu.", "translation": "Uch kishi."}],
        "practice": "Raqamlarni tartib bilan yozing: 一、二、三、四、五."
    }
}

VOCABULARY_SEEDS = (
    ("n5-vocab-1", "n5", 1, "Greetings and basic expressions", "Salomlashish va oddiy iboralarni o‘rganing.", 15),
    ("n5-vocab-2", "n5", 2, "Numbers and counting", "Sonlar va sanash usullarini o‘rganing.", 15),
    ("n5-vocab-3", "n5", 3, "People and family", "Odamlar va oila a’zolari haqida so‘zlarni o‘rganing.", 20),
    ("n5-vocab-4", "n5", 4, "Countries and languages", "Mamlakatlar va tillar nomlarini o‘rganing.", 20),
    ("n5-vocab-5", "n5", 5, "School and study", "Maktab va o‘qishga oid so‘zlarni o‘rganing.", 20),
    ("n5-vocab-6", "n5", 6, "Everyday objects", "Kundalik buyumlar nomlarini o‘rganing.", 20),
    ("n5-vocab-7", "n5", 7, "Food and drinks", "Ovqat va ichimliklar haqida so‘zlarni o‘rganing.", 20),
    ("n5-vocab-8", "n5", 8, "Time and days", "Vaqt va hafta kunlarini o‘rganing.", 20),
    ("n5-vocab-9", "n5", 9, "Places and directions", "Joylar va yo‘nalishlarni o‘rganing.", 20),
    ("n5-vocab-10", "n5", 10, "Common verbs", "Eng ko‘p ishlatiladigan fe’llarni o‘rganing.", 25),
    ("n5-vocab-11", "n5", 11, "Adjectives", "Oddiy sifatlarni o‘rganing.", 20),
    ("n5-vocab-12", "n5", 12, "Everyday activities", "Kundalik faoliyat so‘zlarini o‘rganing.", 25),
    ("n4-vocab-1", "n4", 1, "Daily conversation", "Kundalik suhbat so‘zlarini mustahkamlang.", 25),
    ("n3-vocab-1", "n3", 1, "Society and work", "Jamiyat va ish mavzusidagi so‘zlarni o‘rganing.", 30),
    ("n2-vocab-1", "n2", 1, "News and abstract ideas", "Yangiliklar va mavhum tushunchalarni o‘rganing.", 30),
    ("n1-vocab-1", "n1", 1, "Advanced expressions", "Murakkab va rasmiy iboralarni o‘rganing.", 35),
)

VOCABULARY_ITEMS = {
    "n5-vocab-1": [
        {"id": "n5-vocab-1-ohayou", "japanese": "おはよう", "hiragana": "おはよう", "romaji": "ohayou", "meaning": "Xayrli tong", "usage": "Ertalab salomlashishda ishlatiladi.", "example": "おはようございます。", "example_reading": "おはようございます。", "example_romaji": "Ohayou gozaimasu.", "example_translation": "Xayrli tong."},
        {"id": "n5-vocab-1-konnichiwa", "japanese": "こんにちは", "hiragana": "こんにちは", "romaji": "konnichiwa", "meaning": "Salom", "usage": "Kunduzi salomlashishda ishlatiladi.", "example": "こんにちは、田中さん。", "example_reading": "こんにちは、たなかさん。", "example_romaji": "Konnichiwa, Tanaka-san.", "example_translation": "Salom, Tanaka."},
        {"id": "n5-vocab-1-arigatou", "japanese": "ありがとう", "hiragana": "ありがとう", "romaji": "arigatou", "meaning": "Rahmat", "usage": "Minnatdorchilik bildirish uchun ishlatiladi.", "example": "ありがとうございます。", "example_reading": "ありがとうございます。", "example_romaji": "Arigatou gozaimasu.", "example_translation": "Katta rahmat."}
    ],
    "n5-vocab-2": [
        {"id": "n5-vocab-2-ichi", "japanese": "一", "hiragana": "いち", "romaji": "ichi", "meaning": "Bir", "usage": "Birinchi raqam.", "example": "一人です。", "example_reading": "ひとりです。", "example_romaji": "Hitori desu.", "example_translation": "Bir kishiman."},
        {"id": "n5-vocab-2-ni", "japanese": "二", "hiragana": "に", "romaji": "ni", "meaning": "Ikki", "usage": "Ikkinchi raqam.", "example": "二つあります。", "example_reading": "ふたつあります。", "example_romaji": "Futatsu arimasu.", "example_translation": "Ikkita bor."}
    ],
    "n5-vocab-3": [
        {"id": "n5-vocab-3-gakusei", "japanese": "学生", "hiragana": "がくせい", "romaji": "gakusei", "meaning": "Talaba, o‘quvchi", "usage": "Maktab yoki universitetda o‘qiydigan odam.", "example": "わたしは学生です。", "example_reading": "わたしは がくせいです。", "example_romaji": "Watashi wa gakusei desu.", "example_translation": "Men talabaman."}
    ]
}


def connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(DB_PATH)
    database.row_factory = sqlite3.Row
    database.executescript(
        """
        CREATE TABLE IF NOT EXISTS lessons (
            id TEXT PRIMARY KEY,
            jlpt_level TEXT NOT NULL,
            lesson_number INTEGER NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('grammar', 'kanji')),
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            estimated_duration INTEGER NOT NULL,
            content TEXT NOT NULL DEFAULT '{}',
            published INTEGER NOT NULL DEFAULT 1,
            UNIQUE(jlpt_level, category, lesson_number)
        );
        CREATE TABLE IF NOT EXISTS lesson_progress (
            user_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL REFERENCES lessons(id),
            status TEXT NOT NULL CHECK(status IN ('not_started', 'in_progress', 'completed')),
            last_position INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY(user_id, lesson_id)
        );
        CREATE TABLE IF NOT EXISTS vocabulary_lessons (
            id TEXT PRIMARY KEY,
            jlpt_level TEXT NOT NULL,
            lesson_number INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            estimated_duration INTEGER NOT NULL,
            published INTEGER NOT NULL DEFAULT 1,
            UNIQUE(jlpt_level, lesson_number)
        );
        CREATE TABLE IF NOT EXISTS vocabulary_items (
            id TEXT PRIMARY KEY,
            lesson_id TEXT NOT NULL REFERENCES vocabulary_lessons(id),
            japanese TEXT NOT NULL,
            hiragana TEXT NOT NULL,
            romaji TEXT,
            meaning TEXT NOT NULL,
            usage TEXT NOT NULL,
            example TEXT NOT NULL,
            example_reading TEXT NOT NULL,
            example_romaji TEXT,
            example_translation TEXT NOT NULL,
            published INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS vocabulary_progress (
            user_id TEXT NOT NULL,
            vocabulary_item_id TEXT NOT NULL REFERENCES vocabulary_items(id),
            learned INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY(user_id, vocabulary_item_id)
        );
        CREATE TABLE IF NOT EXISTS vocabulary_lesson_progress (
            user_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL REFERENCES vocabulary_lessons(id),
            status TEXT NOT NULL CHECK(status IN ('not_started', 'in_progress', 'completed')),
            updated_at TEXT NOT NULL,
            PRIMARY KEY(user_id, lesson_id)
        );
        """
    )
    if database.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 0:
        database.executemany(
            """INSERT INTO lessons
            (id, jlpt_level, lesson_number, category, title, description, estimated_duration, content)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [(*lesson, json.dumps(LESSON_CONTENT.get(lesson[0], {}), ensure_ascii=False)) for lesson in SEED_LESSONS],
        )
        database.commit()
    for lesson_id, content in LESSON_CONTENT.items():
        database.execute(
            "UPDATE lessons SET content = ? WHERE id = ? AND (content = '{}' OR content IS NULL)",
            (json.dumps(content, ensure_ascii=False), lesson_id),
        )
    database.commit()
    database.executemany(
        """INSERT OR IGNORE INTO lessons
        (id, jlpt_level, lesson_number, category, title, description, estimated_duration, content)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        [(*lesson, json.dumps(LESSON_CONTENT.get(lesson[0], {}), ensure_ascii=False)) for lesson in SEED_LESSONS],
    )
    database.commit()
    database.executemany(
        """INSERT OR IGNORE INTO vocabulary_lessons
        (id, jlpt_level, lesson_number, title, description, estimated_duration)
        VALUES (?, ?, ?, ?, ?, ?)""",
        VOCABULARY_SEEDS,
    )
    for lesson_id, items in VOCABULARY_ITEMS.items():
        database.executemany(
            """INSERT OR IGNORE INTO vocabulary_items
            (id, lesson_id, japanese, hiragana, romaji, meaning, usage, example,
             example_reading, example_romaji, example_translation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [(item["id"], lesson_id, item["japanese"], item["hiragana"], item.get("romaji"), item["meaning"], item["usage"], item["example"], item["example_reading"], item.get("example_romaji"), item["example_translation"]) for item in items],
        )
    database.commit()
    return database


class LessonCreate(BaseModel):
    id: str = Field(min_length=2, max_length=80)
    jlpt_level: Literal["n5", "n4", "n3", "n2", "n1"]
    lesson_number: int = Field(ge=1)
    category: Literal["grammar", "kanji"]
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=500)
    estimated_duration: int = Field(ge=1, le=300)
    content: dict = Field(default_factory=dict)


class ProgressUpdate(BaseModel):
    status: Literal["not_started", "in_progress", "completed"]
    last_position: int = Field(default=0, ge=0)


class VocabularyLessonCreate(BaseModel):
    id: str = Field(min_length=2, max_length=80)
    jlpt_level: Literal["n5", "n4", "n3", "n2", "n1"]
    lesson_number: int = Field(ge=1)
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=500)
    estimated_duration: int = Field(ge=1, le=300)
    items: list[dict] = Field(default_factory=list)


class VocabularyLessonProgress(BaseModel):
    status: Literal["not_started", "in_progress", "completed"]


class VocabularyItemProgress(BaseModel):
    learned: bool


def as_lesson(row: sqlite3.Row) -> dict:
    lesson = dict(row) | {"published": bool(row["published"])}
    try:
        lesson["content"] = json.loads(lesson["content"] or "{}")
    except json.JSONDecodeError:
        lesson["content"] = {}
    return lesson


@router.get("/lessons")
def get_lessons(
    level: str | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    user_id: str = Query(default="demo_user"),
):
    database = connection()
    clauses = ["l.published = 1"]
    values: list[str] = [user_id]
    if level:
        clauses.append("l.jlpt_level = ?")
        values.append(level.lower())
    if category in {"grammar", "kanji"}:
        clauses.append("l.category = ?")
        values.append(category)
    if search:
        clauses.append("(l.title LIKE ? OR l.description LIKE ?)")
        values.extend([f"%{search}%", f"%{search}%"])
    rows = database.execute(
        f"""SELECT l.*, COALESCE(p.status, 'not_started') AS status,
        COALESCE(p.last_position, 0) AS last_position
        FROM lessons l LEFT JOIN lesson_progress p
        ON p.lesson_id = l.id AND p.user_id = ?
        WHERE {' AND '.join(clauses)}
        ORDER BY l.jlpt_level, l.category, l.lesson_number""",
        values,
    ).fetchall()
    database.close()
    return [as_lesson(row) for row in rows]


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: str, user_id: str = "demo_user"):
    database = connection()
    row = database.execute(
        """SELECT l.*, COALESCE(p.status, 'not_started') AS status,
        COALESCE(p.last_position, 0) AS last_position
        FROM lessons l LEFT JOIN lesson_progress p
        ON p.lesson_id = l.id AND p.user_id = ? WHERE l.id = ?""",
        (user_id, lesson_id),
    ).fetchone()
    database.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return as_lesson(row)


@router.post("/lessons", status_code=201)
def create_lesson(lesson: LessonCreate):
    database = connection()
    try:
        database.execute(
            """INSERT INTO lessons
            (id, jlpt_level, lesson_number, category, title, description, estimated_duration, content)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (lesson.id, lesson.jlpt_level, lesson.lesson_number, lesson.category,
             lesson.title, lesson.description, lesson.estimated_duration,
             json.dumps(lesson.content)),
        )
        database.commit()
    except sqlite3.IntegrityError as error:
        database.close()
        raise HTTPException(status_code=409, detail="Lesson ID or sequence already exists") from error
    database.close()
    return lesson.model_dump() | {"published": True, "status": "not_started", "last_position": 0}


@router.patch("/lessons/{lesson_id}/progress")
def update_progress(lesson_id: str, progress: ProgressUpdate, user_id: str = "demo_user"):
    database = connection()
    if database.execute("SELECT 1 FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
        database.close()
        raise HTTPException(status_code=404, detail="Lesson not found")
    now = datetime.now(timezone.utc).isoformat()
    database.execute(
        """INSERT INTO lesson_progress(user_id, lesson_id, status, last_position, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id, lesson_id) DO UPDATE SET status=excluded.status,
        last_position=excluded.last_position, updated_at=excluded.updated_at""",
        (user_id, lesson_id, progress.status, progress.last_position, now),
    )
    database.commit()
    database.close()
    return {"lesson_id": lesson_id, **progress.model_dump(), "updated_at": now}


def vocabulary_lesson(row: sqlite3.Row, total_items: int, completed_items: int) -> dict:
    lesson = dict(row) | {"published": bool(row["published"])}
    lesson["total_items"] = total_items
    lesson["learned_items"] = completed_items
    return lesson


@router.get("/vocabulary")
def get_vocabulary(
    level: str | None = Query(default=None),
    search: str | None = Query(default=None),
    status: str | None = Query(default=None),
    user_id: str = Query(default="demo_user"),
):
    database = connection()
    clauses = ["l.published = 1"]
    values: list[str] = [user_id]
    if level:
        clauses.append("l.jlpt_level = ?")
        values.append(level.lower())
    if status in {"not_started", "in_progress", "completed"}:
        clauses.append("COALESCE(p.status, 'not_started') = ?")
        values.append(status)
    if search:
        clauses.append("EXISTS (SELECT 1 FROM vocabulary_items si WHERE si.lesson_id = l.id AND (si.japanese LIKE ? OR si.hiragana LIKE ? OR COALESCE(si.romaji, '') LIKE ? OR si.meaning LIKE ? OR l.title LIKE ?))")
        values.extend([f"%{search}%"] * 5)
    rows = database.execute(
        f"""SELECT l.*, COALESCE(p.status, 'not_started') AS status
        FROM vocabulary_lessons l LEFT JOIN vocabulary_lesson_progress p
        ON p.lesson_id = l.id AND p.user_id = ? WHERE {' AND '.join(clauses)}
        ORDER BY l.jlpt_level, l.lesson_number""",
        values,
    ).fetchall()
    result = []
    for row in rows:
        total = database.execute("SELECT COUNT(*) FROM vocabulary_items WHERE lesson_id = ? AND published = 1", (row["id"],)).fetchone()[0]
        learned = database.execute("""SELECT COUNT(*) FROM vocabulary_progress p JOIN vocabulary_items i ON i.id = p.vocabulary_item_id
            WHERE p.user_id = ? AND p.learned = 1 AND i.lesson_id = ?""", (user_id, row["id"])).fetchone()[0]
        result.append(vocabulary_lesson(row, total, learned))
    database.close()
    return result


@router.get("/vocabulary/{lesson_id}")
def get_vocabulary_lesson(lesson_id: str, user_id: str = "demo_user"):
    database = connection()
    lesson = database.execute("""SELECT l.*, COALESCE(p.status, 'not_started') AS status
        FROM vocabulary_lessons l LEFT JOIN vocabulary_lesson_progress p
        ON p.lesson_id = l.id AND p.user_id = ? WHERE l.id = ?""", (user_id, lesson_id)).fetchone()
    if lesson is None:
        database.close()
        raise HTTPException(status_code=404, detail="Vocabulary lesson not found")
    items = database.execute("""SELECT i.*, COALESCE(p.learned, 0) AS learned
        FROM vocabulary_items i LEFT JOIN vocabulary_progress p
        ON p.vocabulary_item_id = i.id AND p.user_id = ?
        WHERE i.lesson_id = ? AND i.published = 1 ORDER BY i.id""", (user_id, lesson_id)).fetchall()
    result = vocabulary_lesson(lesson, len(items), sum(int(item["learned"]) for item in items))
    result["items"] = [dict(item) | {"learned": bool(item["learned"])} for item in items]
    database.close()
    return result


@router.post("/vocabulary", status_code=201)
def create_vocabulary_lesson(lesson: VocabularyLessonCreate):
    database = connection()
    try:
        database.execute("""INSERT INTO vocabulary_lessons
            (id, jlpt_level, lesson_number, title, description, estimated_duration)
            VALUES (?, ?, ?, ?, ?, ?)""", (lesson.id, lesson.jlpt_level, lesson.lesson_number, lesson.title, lesson.description, lesson.estimated_duration))
        database.executemany("""INSERT INTO vocabulary_items
            (id, lesson_id, japanese, hiragana, romaji, meaning, usage, example, example_reading, example_romaji, example_translation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", [(item["id"], lesson.id, item["japanese"], item["hiragana"], item.get("romaji"), item["meaning"], item.get("usage", ""), item["example"], item["example_reading"], item.get("example_romaji"), item["example_translation"]) for item in lesson.items])
        database.commit()
    except (sqlite3.IntegrityError, KeyError) as error:
        database.rollback()
        database.close()
        raise HTTPException(status_code=409, detail="Vocabulary lesson or item data is invalid") from error
    database.close()
    return {"id": lesson.id, "published": True, "status": "not_started", "total_items": len(lesson.items)}


@router.patch("/vocabulary/{lesson_id}/progress")
def update_vocabulary_lesson_progress(lesson_id: str, progress: VocabularyLessonProgress, user_id: str = "demo_user"):
    database = connection()
    if database.execute("SELECT 1 FROM vocabulary_lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
        database.close()
        raise HTTPException(status_code=404, detail="Vocabulary lesson not found")
    now = datetime.now(timezone.utc).isoformat()
    database.execute("""INSERT INTO vocabulary_lesson_progress(user_id, lesson_id, status, updated_at)
        VALUES (?, ?, ?, ?) ON CONFLICT(user_id, lesson_id) DO UPDATE SET status=excluded.status, updated_at=excluded.updated_at""", (user_id, lesson_id, progress.status, now))
    database.commit()
    database.close()
    return {"lesson_id": lesson_id, **progress.model_dump(), "updated_at": now}


@router.patch("/vocabulary/items/{item_id}/progress")
def update_vocabulary_item_progress(item_id: str, progress: VocabularyItemProgress, user_id: str = "demo_user"):
    database = connection()
    if database.execute("SELECT 1 FROM vocabulary_items WHERE id = ?", (item_id,)).fetchone() is None:
        database.close()
        raise HTTPException(status_code=404, detail="Vocabulary item not found")
    now = datetime.now(timezone.utc).isoformat()
    database.execute("""INSERT INTO vocabulary_progress(user_id, vocabulary_item_id, learned, updated_at)
        VALUES (?, ?, ?, ?) ON CONFLICT(user_id, vocabulary_item_id) DO UPDATE SET learned=excluded.learned, updated_at=excluded.updated_at""", (user_id, item_id, int(progress.learned), now))
    database.commit()
    database.close()
    return {"item_id": item_id, **progress.model_dump(), "updated_at": now}


@router.get("/progress")
def get_progress(user_id: str = Query(default="demo_user")):
    database = connection()

    def lesson_stats(table: str, progress_table: str, join_column: str) -> dict:
        total = database.execute(f"SELECT COUNT(*) FROM {table} WHERE published = 1").fetchone()[0]
        completed = database.execute(f"""SELECT COUNT(*) FROM {progress_table} p
            JOIN {table} l ON l.id = p.{join_column}
            WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1""", (user_id,)).fetchone()[0]
        return {"total": total, "completed": completed, "percentage": round(completed / total * 100) if total else 0}

    categories = {
        "grammar": lesson_stats("lessons", "lesson_progress", "lesson_id"),
        "kanji": lesson_stats("lessons", "lesson_progress", "lesson_id"),
        "vocabulary": lesson_stats("vocabulary_lessons", "vocabulary_lesson_progress", "lesson_id"),
    }
    grammar_total = database.execute("SELECT COUNT(*) FROM lessons WHERE published = 1 AND category = 'grammar'").fetchone()[0]
    grammar_completed = database.execute("""SELECT COUNT(*) FROM lesson_progress p JOIN lessons l ON l.id = p.lesson_id
        WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1 AND l.category = 'grammar'""", (user_id,)).fetchone()[0]
    kanji_total = database.execute("SELECT COUNT(*) FROM lessons WHERE published = 1 AND category = 'kanji'").fetchone()[0]
    kanji_completed = database.execute("""SELECT COUNT(*) FROM lesson_progress p JOIN lessons l ON l.id = p.lesson_id
        WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1 AND l.category = 'kanji'""", (user_id,)).fetchone()[0]
    categories["grammar"] = {"total": grammar_total, "completed": grammar_completed, "percentage": round(grammar_completed / grammar_total * 100) if grammar_total else 0}
    categories["kanji"] = {"total": kanji_total, "completed": kanji_completed, "percentage": round(kanji_completed / kanji_total * 100) if kanji_total else 0}

    levels = []
    for level in ("n5", "n4", "n3", "n2", "n1"):
        level_data = {"level": level, "grammar": {}, "kanji": {}, "vocabulary": {}}
        for category in ("grammar", "kanji"):
            total = database.execute("SELECT COUNT(*) FROM lessons WHERE published = 1 AND jlpt_level = ? AND category = ?", (level, category)).fetchone()[0]
            completed = database.execute("""SELECT COUNT(*) FROM lesson_progress p JOIN lessons l ON l.id = p.lesson_id
                WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1 AND l.jlpt_level = ? AND l.category = ?""", (user_id, level, category)).fetchone()[0]
            level_data[category] = {"total": total, "completed": completed, "percentage": round(completed / total * 100) if total else 0}
        total = database.execute("SELECT COUNT(*) FROM vocabulary_lessons WHERE published = 1 AND jlpt_level = ?", (level,)).fetchone()[0]
        completed = database.execute("""SELECT COUNT(*) FROM vocabulary_lesson_progress p JOIN vocabulary_lessons l ON l.id = p.lesson_id
            WHERE p.user_id = ? AND p.status = 'completed' AND l.published = 1 AND l.jlpt_level = ?""", (user_id, level)).fetchone()[0]
        level_data["vocabulary"] = {"total": total, "completed": completed, "percentage": round(completed / total * 100) if total else 0}
        levels.append(level_data)

    total_lessons = sum(item["total"] for item in categories.values())
    completed_lessons = sum(item["completed"] for item in categories.values())
    learned_words = database.execute("""SELECT COUNT(*) FROM vocabulary_progress p JOIN vocabulary_items i ON i.id = p.vocabulary_item_id
        WHERE p.user_id = ? AND p.learned = 1 AND i.published = 1""", (user_id,)).fetchone()[0]
    total_words = database.execute("SELECT COUNT(*) FROM vocabulary_items WHERE published = 1").fetchone()[0]
    activity = database.execute("""SELECT title, category, jlpt_level, status, updated_at FROM (
        SELECT l.title, l.category, l.jlpt_level, p.status, p.updated_at FROM lesson_progress p JOIN lessons l ON l.id = p.lesson_id WHERE p.user_id = ?
        UNION ALL
        SELECT l.title, 'vocabulary' AS category, l.jlpt_level, p.status, p.updated_at FROM vocabulary_lesson_progress p JOIN vocabulary_lessons l ON l.id = p.lesson_id WHERE p.user_id = ?
    ) ORDER BY updated_at DESC LIMIT 8""", (user_id, user_id)).fetchall()
    database.close()
    return {
        "overall": {"total": total_lessons, "completed": completed_lessons, "percentage": round(completed_lessons / total_lessons * 100) if total_lessons else 0},
        "categories": categories,
        "levels": levels,
        "vocabulary": {"learned": learned_words, "total": total_words},
        "answers": {"available": False, "correct": 0, "incorrect": 0, "skipped": 0, "attempted": 0, "accuracy": None},
        "study_time": {"available": False, "seconds": 0, "average_session_seconds": None},
        "difficulty": {"available": False, "easy": 0, "medium": 0, "hard": 0},
        "activity": [dict(item) for item in activity],
    }
