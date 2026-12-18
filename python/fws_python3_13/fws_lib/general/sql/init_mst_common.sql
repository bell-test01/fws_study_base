-- 共通メッセージ・語句マスタテーブル
CREATE TABLE IF NOT EXISTS mst_messages (
    message_id TEXT PRIMARY KEY,
    message_text TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- 共通汎用設定値マスタテーブル
CREATE TABLE IF NOT EXISTS mst_common_values (
    value_key TEXT PRIMARY KEY,
    value_text TEXT NOT NULL,
    value_type TEXT NOT NULL DEFAULT 'str',
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);
