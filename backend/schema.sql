-- Ne Pişirsem? veritabanı şeması (SQLite)
-- Sorumlu: Mustafa Mert Doğan

CREATE TABLE IF NOT EXISTS recipes (
    id                INTEGER PRIMARY KEY,
    name              TEXT    NOT NULL,
    category          TEXT    NOT NULL DEFAULT 'Diğer',
    ingredients       TEXT    NOT NULL,   -- orijinal malzeme metni (miktarlarla)
    ingredients_clean TEXT    NOT NULL,   -- standart malzeme adları, '|' ile ayrılmış
    instructions      TEXT    NOT NULL,
    category_source   TEXT    NOT NULL DEFAULT 'veri'  -- veri | kural | model (kategori nereden geldi)
);

CREATE INDEX IF NOT EXISTS idx_recipes_name     ON recipes(name);
CREATE INDEX IF NOT EXISTS idx_recipes_category ON recipes(category);

CREATE TABLE IF NOT EXISTS favorites (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id  INTEGER NOT NULL UNIQUE,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
);
