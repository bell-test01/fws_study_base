-- 共通メッセージ・語句マスタテーブル
CREATE TABLE IF NOT EXISTS fws_mst_common.mst_messages (
    message_id TEXT PRIMARY KEY,
    message_text TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- 機器機種マスタテーブル
CREATE TABLE IF NOT EXISTS fws_mst_r.mst_device_models (
    model_id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- タスクテンプレートマスタテーブル
CREATE TABLE IF NOT EXISTS fws_mst_r.mst_task_templates (
    task_template_id TEXT PRIMARY KEY,
    category_name TEXT NOT NULL,
    task_name TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- 交換パーツマスタテーブル
CREATE TABLE IF NOT EXISTS fws_mst_r.mst_parts (
    part_id TEXT PRIMARY KEY,
    part_name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- R指定予備品マスタテーブル
CREATE TABLE IF NOT EXISTS fws_mst_r.mst_r_spares (
    rm_number TEXT NOT NULL,
    model_name TEXT NOT NULL DEFAULT '',
    item_name TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (rm_number, model_name)
);

-- 画面定数・表示文言マスタテーブル
CREATE TABLE IF NOT EXISTS code_const (
    code TEXT PRIMARY KEY,
    const TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- チケット基本情報テーブル（ヘッダ）
CREATE TABLE IF NOT EXISTS tickets (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT '',
    revision INTEGER NOT NULL DEFAULT 1,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name)
);

-- チケット詳細テキストテーブル（本文・世代管理）
CREATE TABLE IF NOT EXISTS ticket_descriptions (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    description TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision)
);

-- チケット機器明細情報テーブル（世代管理・リスト順序インデックスPK）
CREATE TABLE IF NOT EXISTS ticket_devices (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    item_number INTEGER NOT NULL DEFAULT 0,
    rack_name TEXT NOT NULL DEFAULT '',
    hostname TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, item_number)
);

-- チケット時系列タスクカードテーブル（ヘッダ・世代管理・リスト順序インデックスPK）
CREATE TABLE IF NOT EXISTS ticket_timeline_tasks (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    item_number INTEGER NOT NULL DEFAULT 0,
    display_order INTEGER NOT NULL DEFAULT 0,
    task_template_id TEXT NOT NULL DEFAULT '',
    category_name TEXT NOT NULL DEFAULT '',
    task_name TEXT NOT NULL DEFAULT '',
    task_time TEXT NOT NULL DEFAULT '',
    is_completed INTEGER NOT NULL DEFAULT 0,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, item_number)
);

-- チケット時系列タスクカードメモテーブル（1カード＝1レコード・世代管理）
CREATE TABLE IF NOT EXISTS ticket_timeline_task_memos (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    task_item_number INTEGER NOT NULL DEFAULT 0,
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, task_item_number)
);

-- チケット時系列タスクカード明細項目テーブル（左ペイン項目・作業ブロック対応・世代管理）
CREATE TABLE IF NOT EXISTS ticket_timeline_task_items (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    task_item_number INTEGER NOT NULL DEFAULT 0,
    section_key TEXT NOT NULL DEFAULT '',
    block_path TEXT NOT NULL DEFAULT '',
    part_key TEXT NOT NULL DEFAULT '',
    value_type TEXT NOT NULL DEFAULT 'str',
    item_value TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, task_item_number, section_key, block_path, part_key)
);

-- チケット交換予定パーツ情報テーブル（世代管理・複合PK）
CREATE TABLE IF NOT EXISTS ticket_planned_parts (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    device_item_number INTEGER NOT NULL DEFAULT 0,
    item_number INTEGER NOT NULL DEFAULT 0,
    part_name TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    manual_file_name TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, device_item_number, item_number)
);

-- チケット指定予備品情報テーブル（世代管理・複合PK）
CREATE TABLE IF NOT EXISTS ticket_r_spares (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    device_item_number INTEGER NOT NULL DEFAULT 0,
    planned_part_item_number INTEGER NOT NULL DEFAULT 0,
    item_number INTEGER NOT NULL DEFAULT 0,
    rm_number TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    item_name TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, device_item_number, planned_part_item_number, item_number)
);

-- チケットオンサイト報告予備品情報テーブル（世代管理・リスト順序インデックスPK）
CREATE TABLE IF NOT EXISTS ticket_onsite_spares (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    item_number INTEGER NOT NULL DEFAULT 0,
    rm_number TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, item_number)
);

-- チケットオンサイト報告日付情報テーブル（世代管理・複合PK）
CREATE TABLE IF NOT EXISTS ticket_onsite_dates (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    scheduled_arrival_at TEXT NOT NULL DEFAULT '',
    pre_departure_at TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision)
);

-- チケットオンサイト報告連絡先（電話番号）情報テーブル（世代管理・リスト順序インデックスPK）
CREATE TABLE IF NOT EXISTS ticket_onsite_contacts (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    item_number INTEGER NOT NULL DEFAULT 0,
    phone_number TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, item_number)
);

-- チケットオンサイト報告所属情報テーブル（世代管理・リスト順序インデックスPK）
CREATE TABLE IF NOT EXISTS ticket_onsite_affiliations (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    item_number INTEGER NOT NULL DEFAULT 0,
    affiliation_name TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, item_number)
);

-- チケットオンサイト報告所属保守員情報テーブル（世代管理・複合PK）
CREATE TABLE IF NOT EXISTS ticket_onsite_affiliation_members (
    ticket_number TEXT NOT NULL,
    prefecture TEXT NOT NULL,
    building_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    affiliation_item_number INTEGER NOT NULL DEFAULT 0,
    item_number INTEGER NOT NULL DEFAULT 0,
    engineer_name TEXT NOT NULL DEFAULT '',
    furigana TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, prefecture, building_name, revision, affiliation_item_number, item_number)
);
