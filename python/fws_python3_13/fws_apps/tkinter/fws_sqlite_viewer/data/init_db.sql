-- 共通メッセージ・語句マスタテーブル
CREATE TABLE IF NOT EXISTS fws_mst_common.mst_messages (
    message_id TEXT PRIMARY KEY,
    message_text TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);
