"""Initial course content inserted into an empty database."""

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

# Tests are graded on the server. The first question is the one that existed in the
# frontend before; the others reuse words from the N5 lessons above.
SEED_TESTS = (
    ("n5-reading-1", "n5", "JLPT N5 reading test", [
        {"question": "「学生」の読み方は何ですか。", "options": ["がくせい", "せんせい", "がっこう", "せいと"], "answer": 0},
        {"question": "「先生」の読み方は何ですか。", "options": ["せんせい", "がくせい", "せいせん", "さきせい"], "answer": 0},
        {"question": "「本」の読み方は何ですか。", "options": ["もと", "ほん", "き", "ひ"], "answer": 1},
        {"question": "「日本語」の読み方は何ですか。", "options": ["にほんご", "にっぽんじん", "にちほんご", "ひほんご"], "answer": 0},
        {"question": "「月曜日」の読み方は何ですか。", "options": ["かようび", "にちようび", "げつようび", "すいようび"], "answer": 2},
    ]),
)

# Individual kanji for the kanji lessons above (used by kanji cards and flashcards).
# (character, meaning in Uzbek, on'yomi, kun'yomi, strokes,
#  example word, its reading, its translation, example sentence, its reading, its translation)
KANJI_ITEMS = {
    "n5-kanji-1": [
        ("一", "bir", "イチ, イツ", "ひと(つ)", 1, "一つ", "ひとつ", "bitta", "りんごを一つください。", "りんごを ひとつ ください。", "Bitta olma bering."),
        ("二", "ikki", "ニ", "ふた(つ)", 2, "二人", "ふたり", "ikki kishi", "二人で行きます。", "ふたりで いきます。", "Ikki kishi bo‘lib boramiz."),
        ("三", "uch", "サン", "み(つ)", 3, "三月", "さんがつ", "mart", "三月は春です。", "さんがつは はるです。", "Mart — bahor."),
        ("四", "to‘rt", "シ", "よ(つ), よん", 5, "四月", "しがつ", "aprel", "四月に学校が始まります。", "しがつに がっこうが はじまります。", "Aprelda maktab boshlanadi."),
        ("五", "besh", "ゴ", "いつ(つ)", 4, "五日", "いつか", "oyning 5-kuni; besh kun", "五日に会いましょう。", "いつかに あいましょう。", "Beshinchi kuni uchrashaylik."),
    ],
    "n5-kanji-2": [
        ("日", "kun; quyosh", "ニチ, ジツ", "ひ, か", 4, "日本", "にほん", "Yaponiya", "日本に行きたいです。", "にほんに いきたいです。", "Yaponiyaga borgim keladi."),
        ("月", "oy", "ゲツ, ガツ", "つき", 4, "月曜日", "げつようび", "dushanba", "月曜日に日本語を勉強します。", "げつようびに にほんごを べんきょうします。", "Dushanba kuni yapon tilini o‘rganaman."),
        ("火", "olov", "カ", "ひ", 4, "火曜日", "かようび", "seshanba", "火曜日は休みです。", "かようびは やすみです。", "Seshanba — dam olish kuni."),
        ("水", "suv", "スイ", "みず", 4, "水", "みず", "suv", "水を飲みます。", "みずを のみます。", "Suv ichaman."),
        ("木", "daraxt", "モク, ボク", "き", 4, "木曜日", "もくようび", "payshanba", "木曜日にテストがあります。", "もくようびに テストが あります。", "Payshanba kuni test bor."),
    ],
    "n5-kanji-3": [
        ("人", "odam, kishi", "ジン, ニン", "ひと", 2, "日本人", "にほんじん", "yapon (kishi)", "あの人は日本人です。", "あのひとは にほんじんです。", "U kishi yapon."),
        ("子", "bola", "シ, ス", "こ", 3, "子ども", "こども", "bola", "子どもが公園で遊んでいます。", "こどもが こうえんで あそんでいます。", "Bola bog‘da o‘ynayapti."),
        ("父", "ota", "フ", "ちち", 4, "お父さん", "おとうさん", "ota", "父は会社員です。", "ちちは かいしゃいんです。", "Otam ofis xodimi."),
        ("母", "ona", "ボ", "はは", 5, "お母さん", "おかあさん", "ona", "母は料理が上手です。", "ははは りょうりが じょうずです。", "Onam ovqatni yaxshi pishiradi."),
    ],
    "n5-kanji-4": [
        ("山", "tog‘", "サン", "やま", 3, "富士山", "ふじさん", "Fuji tog‘i", "山に登ります。", "やまに のぼります。", "Tog‘ga chiqaman."),
        ("川", "daryo", "セン", "かわ", 3, "川", "かわ", "daryo", "川で泳ぎます。", "かわで およぎます。", "Daryoda suzaman."),
        ("木", "daraxt", "モク, ボク", "き", 4, "木", "き", "daraxt", "大きい木があります。", "おおきい きが あります。", "Katta daraxt bor."),
        ("田", "sholipoya, dala", "デン", "た", 5, "田んぼ", "たんぼ", "sholipoya", "田んぼで米を作ります。", "たんぼで こめを つくります。", "Sholipoyada guruch yetishtiriladi."),
    ],
    "n5-kanji-5": [
        ("学", "o‘qish, ilm", "ガク", "まな(ぶ)", 8, "学校", "がっこう", "maktab", "毎日学校に行きます。", "まいにち がっこうに いきます。", "Har kuni maktabga boraman."),
        ("生", "hayot; tug‘ilmoq", "セイ, ショウ", "い(きる), う(まれる), なま", 5, "学生", "がくせい", "talaba", "私は学生です。", "わたしは がくせいです。", "Men talabaman."),
        ("先", "oldin, oldingi", "セン", "さき", 6, "先生", "せんせい", "o‘qituvchi", "先生に質問します。", "せんせいに しつもんします。", "O‘qituvchiga savol beraman."),
        ("校", "maktab", "コウ", "—", 10, "校長", "こうちょう", "maktab direktori", "校長先生は優しいです。", "こうちょうせんせいは やさしいです。", "Maktab direktori mehribon."),
    ],
    "n4-kanji-1": [
        ("今", "hozir", "コン, キン", "いま", 4, "今日", "きょう", "bugun", "今日は暑いです。", "きょうは あついです。", "Bugun issiq."),
        ("行", "bormoq", "コウ, ギョウ", "い(く), おこな(う)", 6, "行く", "いく", "bormoq", "駅へ行きます。", "えきへ いきます。", "Bekatga boraman."),
        ("来", "kelmoq", "ライ", "く(る)", 7, "来年", "らいねん", "kelasi yil", "来年日本に行きます。", "らいねん にほんに いきます。", "Kelasi yil Yaponiyaga boraman."),
        ("見", "ko‘rmoq", "ケン", "み(る)", 7, "見る", "みる", "ko‘rmoq", "映画を見ます。", "えいがを みます。", "Kino ko‘raman."),
    ],
    "n3-kanji-1": [
        ("社", "jamiyat; kompaniya", "シャ", "やしろ", 7, "会社", "かいしゃ", "kompaniya", "会社で働いています。", "かいしゃで はたらいています。", "Kompaniyada ishlayman."),
        ("会", "uchrashuv, yig‘ilish", "カイ, エ", "あ(う)", 6, "会う", "あう", "uchrashmoq", "友だちに会います。", "ともだちに あいます。", "Do‘stim bilan uchrashaman."),
        ("業", "ish, kasb", "ギョウ, ゴウ", "わざ", 13, "授業", "じゅぎょう", "dars (mashg‘ulot)", "授業は九時に始まります。", "じゅぎょうは くじに はじまります。", "Dars soat to‘qqizda boshlanadi."),
        ("員", "a’zo, xodim", "イン", "—", 10, "会社員", "かいしゃいん", "ofis xodimi", "兄は会社員です。", "あには かいしゃいんです。", "Akam ofis xodimi."),
    ],
    "n2-kanji-1": [
        ("経", "o‘tmoq; boshqarmoq", "ケイ, キョウ", "へ(る)", 11, "経済", "けいざい", "iqtisodiyot", "経済を勉強しています。", "けいざいを べんきょうしています。", "Iqtisodiyotni o‘rganyapman."),
        ("済", "tugamoq, hal bo‘lmoq", "サイ", "す(む)", 11, "済む", "すむ", "tugamoq", "宿題はもう済みました。", "しゅくだいは もう すみました。", "Uy vazifasi allaqachon tugadi."),
        ("変", "o‘zgarmoq; g‘alati", "ヘン", "か(わる)", 9, "変化", "へんか", "o‘zgarish", "天気が変わりました。", "てんきが かわりました。", "Ob-havo o‘zgardi."),
        ("化", "o‘zgarish, aylanish", "カ, ケ", "ば(ける)", 4, "文化", "ぶんか", "madaniyat", "日本の文化に興味があります。", "にほんの ぶんかに きょうみが あります。", "Yapon madaniyatiga qiziqaman."),
    ],
    "n1-kanji-1": [
        ("概", "umumiy, taxminiy", "ガイ", "—", 14, "概念", "がいねん", "tushuncha", "この概念は難しいです。", "この がいねんは むずかしいです。", "Bu tushuncha qiyin."),
        ("念", "fikr; xotira", "ネン", "—", 8, "記念", "きねん", "esdalik", "記念に写真を撮りましょう。", "きねんに しゃしんを とりましょう。", "Esdalik uchun suratga tushaylik."),
        ("価", "qiymat", "カ", "あたい", 8, "価格", "かかく", "narx", "価格が上がりました。", "かかくが あがりました。", "Narx oshdi."),
        ("値", "narx, qiymat", "チ", "ね, あたい", 10, "値段", "ねだん", "narx", "この本の値段はいくらですか。", "この ほんの ねだんは いくらですか。", "Bu kitobning narxi qancha?"),
    ],
}
