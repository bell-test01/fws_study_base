-- ツールマスタテーブル
CREATE TABLE IF NOT EXISTS master_tools (
    tool_id TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL DEFAULT '9999-12-31',
    tool_code TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (tool_id, start_date)
);

-- メッセージマスタテーブル
CREATE TABLE IF NOT EXISTS master_messages (
    tool_id TEXT NOT NULL,
    message_id TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL DEFAULT '9999-12-31',
    message_text TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (tool_id, message_id, start_date)
);

-- 固定値マスタテーブル（単一値・複数要素兼用）
CREATE TABLE IF NOT EXISTS master_code_value (
    tool_id TEXT NOT NULL,
    code_group_id TEXT NOT NULL,
    code_id TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL DEFAULT '9999-12-31',
    display_order INTEGER NOT NULL DEFAULT 0,
    value_type TEXT NOT NULL DEFAULT 'str',
    value_text TEXT NOT NULL DEFAULT '',
    value_display_text TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (tool_id, code_group_id, code_id, start_date)
);
