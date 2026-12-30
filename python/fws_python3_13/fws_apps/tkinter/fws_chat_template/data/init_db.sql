-- fws_chat_template データベース初期化SQL
-- 設計方針: 単一主キー（ticket_number）＋論理削除（is_deleted）、revision 世代管理なし、FOREIGN KEY 不使用

-- ============================================================================
-- fws_master_r マスタテーブル DDL
-- ============================================================================

-- 機器機種マスタテーブル
CREATE TABLE IF NOT EXISTS fws_master_r.master_device_models (
    model_id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- タスクテンプレートマスタテーブル
CREATE TABLE IF NOT EXISTS fws_master_r.master_task_templates (
    task_template_id TEXT PRIMARY KEY,
    category_name TEXT NOT NULL,
    task_name TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- 交換パーツマスタテーブル
CREATE TABLE IF NOT EXISTS fws_master_r.master_parts (
    part_id TEXT PRIMARY KEY,
    part_name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime'))
);

-- R指定予備品マスタテーブル
CREATE TABLE IF NOT EXISTS fws_master_r.master_r_spares (
    rm_number TEXT NOT NULL,
    model_name TEXT NOT NULL DEFAULT '',
    item_name TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (rm_number, model_name)
);

-- ============================================================================
-- 自アプリ 12テーブル DDL（単一PK: ticket_number ＋ is_deleted）
-- ============================================================================

-- 1. チケット基本情報テーブル
CREATE TABLE IF NOT EXISTS tickets (
    ticket_number TEXT NOT NULL,
    urgency TEXT NOT NULL DEFAULT '',
    prefecture TEXT NOT NULL DEFAULT '',
    building_name TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number)
);

-- 2. チケット機器明細情報テーブル
CREATE TABLE IF NOT EXISTS ticket_devices (
    ticket_number TEXT NOT NULL,
    item_number INTEGER NOT NULL DEFAULT 0,
    rack_name TEXT NOT NULL DEFAULT '',
    hostname TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, item_number)
);

-- 3. チケット交換予定パーツ情報テーブル
CREATE TABLE IF NOT EXISTS ticket_planned_parts (
    ticket_number TEXT NOT NULL,
    device_item_number INTEGER NOT NULL DEFAULT 0,
    item_number INTEGER NOT NULL DEFAULT 0,
    part_name TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    manual_file_name TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, device_item_number, item_number)
);

-- 4. チケット指定予備品情報テーブル
CREATE TABLE IF NOT EXISTS ticket_r_spares (
    ticket_number TEXT NOT NULL,
    device_item_number INTEGER NOT NULL DEFAULT 0,
    planned_part_item_number INTEGER NOT NULL DEFAULT 0,
    item_number INTEGER NOT NULL DEFAULT 0,
    rm_number TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    item_name TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, device_item_number, planned_part_item_number, item_number)
);

-- 5. チケットオンサイト報告予備品情報テーブル
CREATE TABLE IF NOT EXISTS ticket_onsite_spares (
    ticket_number TEXT NOT NULL,
    item_number INTEGER NOT NULL DEFAULT 0,
    rm_number TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, item_number)
);

-- 6. チケットオンサイト報告日付情報テーブル
CREATE TABLE IF NOT EXISTS ticket_onsite_dates (
    ticket_number TEXT NOT NULL,
    scheduled_arrival_at TEXT NOT NULL DEFAULT '',
    pre_departure_at TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number)
);

-- 7. チケットオンサイト報告連絡先（電話番号）情報テーブル
CREATE TABLE IF NOT EXISTS ticket_onsite_contacts (
    ticket_number TEXT NOT NULL,
    item_number INTEGER NOT NULL DEFAULT 0,
    phone_number TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, item_number)
);

-- 8. チケットオンサイト報告所属情報テーブル
CREATE TABLE IF NOT EXISTS ticket_onsite_affiliations (
    ticket_number TEXT NOT NULL,
    item_number INTEGER NOT NULL DEFAULT 0,
    affiliation_name TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, item_number)
);

-- 9. チケットオンサイト報告所属保守員情報テーブル
CREATE TABLE IF NOT EXISTS ticket_onsite_affiliation_members (
    ticket_number TEXT NOT NULL,
    affiliation_item_number INTEGER NOT NULL DEFAULT 0,
    item_number INTEGER NOT NULL DEFAULT 0,
    engineer_name TEXT NOT NULL DEFAULT '',
    furigana TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, affiliation_item_number, item_number)
);

-- 10. チケット時系列タスクカードテーブル
CREATE TABLE IF NOT EXISTS ticket_timeline_tasks (
    ticket_number TEXT NOT NULL,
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
    PRIMARY KEY (ticket_number, item_number)
);

-- 11. チケット時系列タスクカードメモテーブル
CREATE TABLE IF NOT EXISTS ticket_timeline_task_memos (
    ticket_number TEXT NOT NULL,
    task_item_number INTEGER NOT NULL DEFAULT 0,
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, task_item_number)
);

-- 12. チケット時系列タスクカード明細項目テーブル
CREATE TABLE IF NOT EXISTS ticket_timeline_task_items (
    ticket_number TEXT NOT NULL,
    task_item_number INTEGER NOT NULL DEFAULT 0,
    section_key TEXT NOT NULL DEFAULT '',
    block_path TEXT NOT NULL DEFAULT '',
    part_key TEXT NOT NULL DEFAULT '',
    value_type TEXT NOT NULL DEFAULT 'str',
    item_value TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
    PRIMARY KEY (ticket_number, task_item_number, section_key, block_path, part_key)
);

-- ============================================================================
-- fws_master_r 初期マスタデータ投入（INSERT OR IGNORE）
-- ============================================================================

-- 機器機種マスタ
INSERT OR IGNORE INTO fws_master_r.master_device_models (model_id, model_name, sort_order) VALUES
('M0001', 'RTX1210', 10),
('M0002', 'RTX1220', 20),
('M0003', 'Catalyst 2960', 30),
('M0004', 'Catalyst 9200', 40),
('M0005', 'SRX300', 50),
('M0006', 'FortiGate 60F', 60);

-- タスクテンプレートマスタ
INSERT OR IGNORE INTO fws_master_r.master_task_templates (task_template_id, category_name, task_name, sort_order) VALUES
('T0006', '手配', '手配受領', 10),
('T0007', '手配', '保守員報告', 15),
('T0014', '現地対応', '事前ブリーフィング', 20),
('T0013', '現地対応', '現地対応(準備)', 31),
('T0015', '現地対応', '現地対応(作業)', 40);

-- 交換パーツマスタ
INSERT OR IGNORE INTO fws_master_r.master_parts (part_id, part_name, sort_order) VALUES
('P0001', '本体（シャーシ）', 10),
('P0002', '電源ユニット (PSU)', 20),
('P0003', 'ファンユニット (FAN)', 30),
('P0004', 'SFP / SFP+ モジュール', 40),
('P0005', 'ラインカード / 拡張モジュール', 50),
('P0006', 'ACアダプタ', 60),
('P0007', '電源ケーブル', 70),
('P0008', 'LANケーブル', 80),
('P0009', 'コンソールケーブル', 90);

-- R指定予備品マスタ
INSERT OR IGNORE INTO fws_master_r.master_r_spares (rm_number, model_name, item_name, description, sort_order) VALUES
('RM-0001', 'RTX1210', 'YAMAHA RTX1210 本体', 'YAMAHA RTX1210 本体（R指定予備品）', 10),
('RM-0002', 'RTX1220', 'YAMAHA RTX1220 本体', 'YAMAHA RTX1220 本体（R指定予備品）', 20),
('RM-0003', 'Catalyst 2960', 'Cisco Catalyst 2960 スイッチ', 'Cisco Catalyst 2960 スイッチ（R指定予備品）', 30),
('RM-0004', 'Catalyst 9200', 'Cisco Catalyst 9200 スイッチ', 'Cisco Catalyst 9200 スイッチ（R指定予備品）', 40),
('RM-0005', 'SRX300', 'Juniper SRX300 FW', 'Juniper SRX300 FW（R指定予備品）', 50),
('RM-0006', 'FortiGate 60F', 'Fortinet FortiGate 60F FW', 'Fortinet FortiGate 60F FW（R指定予備品）', 60),
('RM-1001', 'Catalyst 2960', 'Catalyst 2960 互換スイッチ', 'Catalyst 2960 互換予備機（R指定）', 70),
('RM-1002', 'RTX1220', '互換ルータ本体 (RTX1220)', 'RTX1210/1220 後継代替互換機（R指定）', 80),
('RM-1002', 'RTX1210', '互換ルータ本体 (RTX1210)', 'RTX1210/1220 互換設定済み予備機（R指定）', 81);

-- ============================================================================
-- fws_master_common 初期マスタデータ投入（INSERT OR IGNORE）
-- 既存のユーザー変更値を保持するため INSERT OR IGNORE を使用する
-- ============================================================================

-- 共通ツールマスタ
INSERT OR IGNORE INTO fws_master_common.master_tools (
    tool_id, start_date, end_date, tool_code, tool_name, description
) VALUES
('T0000', '2026-01-01', '9999-12-31', 'fws_common', '全アプリ共通', '全アプリケーション共通マスタ'),
('T0004', '2026-01-01', '9999-12-31', 'fws_chat_template', 'FWS チャットテンプレート作成ツール', '運用手順・チャット報告テンプレート作成支援ツール');

-- 共通メッセージ・語句マスタ（T0004）
INSERT OR IGNORE INTO fws_master_common.master_messages (
    tool_id, message_id, start_date, end_date, message_text, description
) VALUES
('T0004', 'I001', '2026-01-01', '9999-12-31', '待機中', '待機中ステータスメッセージ'),
('T0004', 'I002', '2026-01-01', '9999-12-31', '{0}を起動しました。', '外部ツール起動完了メッセージ'),
('T0004', 'I003', '2026-01-01', '9999-12-31', '{0} [{1}] を{2}しました。', '対象付き操作完了メッセージ（保存・削除・時系列追加・作業完了）'),
('T0004', 'I004', '2026-01-01', '9999-12-31', '{0} [{1}] の完了を解除しました。', 'タスク作業完了解除メッセージ'),
('T0004', 'I005', '2026-01-01', '9999-12-31', 'ロックを解除し、入力内容をクリアしました。', 'ロック解除・クリア完了メッセージ'),
('T0004', 'I007', '2026-01-01', '9999-12-31', '{0}を [{1}] に切り替えました。', '設定切替完了メッセージ'),
('T0004', 'I008', '2026-01-01', '9999-12-31', '該当する候補を絞り込みました。', 'チケット候補絞り込み完了メッセージ'),
('T0004', 'I009', '2026-01-01', '9999-12-31', '{0}を更新しました。', '更新完了メッセージ'),
('T0004', 'I010', '2026-01-01', '9999-12-31', '{0} [{1}] を読み込みました。', '対象読み込み完了メッセージ'),
('T0004', 'W001', '2026-01-01', '9999-12-31', '{0}は必須入力です。', '必須入力チェック警告メッセージ'),
('T0004', 'W002', '2026-01-01', '9999-12-31', '{0}は必須入力です（特定されていません）。', '必須入力（未特定）警告メッセージ'),
('T0004', 'W003', '2026-01-01', '9999-12-31', '{0}が確定・ロックされていません。', '未確定・未ロック警告メッセージ'),
('T0004', 'W004', '2026-01-01', '9999-12-31', '{0}が確定・ロックされていません。先に{0}を確定または{1}してください。', '未確定・未ロック（事前保存促し）警告メッセージ'),
('T0004', 'W005', '2026-01-01', '9999-12-31', '条件に一致するチケット情報は存在しません。', '検索条件不一致メッセージ'),
('T0004', 'W006', '2026-01-01', '9999-12-31', '{0} [{1}] は存在しません。', '対象未存在メッセージ'),
('T0004', 'W007', '2026-01-01', '9999-12-31', '{0} [{1}] を{2}しますか？\n（県域: {3} / ビル名: {4}）', 'チケット削除確認ダイアログ本文'),
('T0004', 'E002', '2026-01-01', '9999-12-31', '比較対象となる保存済みデータがデータベースに存在しません。', '比較対象DBレコード未存在エラーメッセージ'),
('T0004', 'E003', '2026-01-01', '9999-12-31', 'フォントサイズには {0}〜{1} の正の整数値を入力してください。', '不正フォントサイズ入力エラーメッセージ'),
('T0004', 'P001', '2026-01-01', '9999-12-31', 'チケット', '埋め込み語句: チケット'),
('T0004', 'P002', '2026-01-01', '9999-12-31', 'タスク', '埋め込み語句: タスク'),
('T0004', 'P003', '2026-01-01', '9999-12-31', 'チケット番号・県域・ビル名', '埋め込み語句: チケットキー項目'),
('T0004', 'P004', '2026-01-01', '9999-12-31', '保存', '埋め込み語句: 保存'),
('T0004', 'P005', '2026-01-01', '9999-12-31', '更新', '埋め込み語句: 更新'),
('T0004', 'P006', '2026-01-01', '9999-12-31', '削除', '埋め込み語句: 削除'),
('T0004', 'P007', '2026-01-01', '9999-12-31', '時系列に追加', '埋め込み語句: 時系列に追加'),
('T0004', 'P008', '2026-01-01', '9999-12-31', '作業完了に', '埋め込み語句: 作業完了に'),
('T0004', 'P009', '2026-01-01', '9999-12-31', '削除確認', '埋め込み語句: 削除確認（ダイアログタイトル）'),
('T0004', 'P011', '2026-01-01', '9999-12-31', 'カラーモード', '埋め込み語句: カラーモード'),
('T0004', 'P012', '2026-01-01', '9999-12-31', 'ダークモード', '埋め込み語句: ダークモード'),
('T0004', 'P013', '2026-01-01', '9999-12-31', 'ライトモード', '埋め込み語句: ライトモード'),
('T0004', 'P014', '2026-01-01', '9999-12-31', '時系列カードの並び順', '埋め込み語句: 時系列カードの並び順');

-- 共通固定値マスタ（T0000: APP_FONT / T0004: GC0001, UI_SETTINGS, APP_SETTINGS, DEVICE_NOTE_IMAGE_EXTENSIONS）
-- code_id はツール内で一意採番とする（GC0001: C0001〜 / UI_SETTINGS: C0101〜 / APP_SETTINGS: C0201〜 / 拡張子: C0301〜）
INSERT OR IGNORE INTO fws_master_common.master_code_value (
    tool_id, code_group_id, code_id, start_date, end_date, display_order, value_type, value_text, value_display_text, description
) VALUES
('T0000', 'APP_FONT', 'FONT_NAME', '2026-01-01', '9999-12-31', 1, 'str', 'Meiryo UI', '標準フォント名', '共通UI標準フォント名'),
('T0000', 'APP_FONT', 'FONT_SIZE', '2026-01-01', '9999-12-31', 2, 'int', '9', '標準フォントサイズ', '共通UI標準フォントサイズ'),
('T0000', 'APP_FONT', 'MIN_FONT_SIZE', '2026-01-01', '9999-12-31', 3, 'int', '6', '最小フォントサイズ', '共通UIフォントサイズ下限'),
('T0000', 'APP_FONT', 'MAX_FONT_SIZE', '2026-01-01', '9999-12-31', 4, 'int', '32', '最大フォントサイズ', '共通UIフォントサイズ上限'),
('T0004', 'GC0001', 'C0001', '2026-01-01', '9999-12-31', 1, 'str', 'TKT-', 'チケット番号プレフィックス', 'Description取込時のチケット番号開始文字列'),
('T0004', 'GC0001', 'C0002', '2026-01-01', '9999-12-31', 2, 'int', '18', 'チケット番号文字数', 'Description取込時のチケット番号抽出文字数'),
('T0004', 'GC0001', 'C0003', '2026-01-01', '9999-12-31', 3, 'str', '[メンテナンス詳細]', '取込開始文字列', 'Description取込開始判定用の固定文字列'),
('T0004', 'GC0001', 'C0004', '2026-01-01', '9999-12-31', 4, 'str', '080-5070-xxxx', '取込終了文字列', 'Description取込終了判定用の固定文字列（EOF）'),
('T0004', 'UI_SETTINGS', 'C0101', '2026-01-01', '9999-12-31', 1, 'int', '1280', 'メイン画面初期幅', 'メインウィンドウ初期幅（px）'),
('T0004', 'UI_SETTINGS', 'C0102', '2026-01-01', '9999-12-31', 2, 'int', '820', 'メイン画面初期高さ', 'メインウィンドウ初期高さ（px）'),
('T0004', 'UI_SETTINGS', 'C0103', '2026-01-01', '9999-12-31', 3, 'int', '960', 'メイン画面最小幅', 'メインウィンドウ最小幅（px）'),
('T0004', 'UI_SETTINGS', 'C0104', '2026-01-01', '9999-12-31', 4, 'int', '600', 'メイン画面最小高さ', 'メインウィンドウ最小高さ（px）'),
('T0004', 'UI_SETTINGS', 'C0105', '2026-01-01', '9999-12-31', 5, 'int', '640', 'Description取込画面初期幅', 'Description取込子画面初期幅（px）'),
('T0004', 'UI_SETTINGS', 'C0106', '2026-01-01', '9999-12-31', 6, 'int', '560', 'Description取込画面初期高さ', 'Description取込子画面初期高さ（px）'),
('T0004', 'UI_SETTINGS', 'C0107', '2026-01-01', '9999-12-31', 7, 'int', '420', 'Description取込画面最小幅', 'Description取込子画面最小幅（px）'),
('T0004', 'UI_SETTINGS', 'C0108', '2026-01-01', '9999-12-31', 8, 'int', '320', 'Description取込画面最小高さ', 'Description取込子画面最小高さ（px）'),
('T0004', 'UI_SETTINGS', 'C0109', '2026-01-01', '9999-12-31', 9, 'int', '520', 'フォルダ選択画面初期幅', '作業フォルダ選択子画面初期幅（px）'),
('T0004', 'UI_SETTINGS', 'C0110', '2026-01-01', '9999-12-31', 10, 'int', '320', 'フォルダ選択画面初期高さ', '作業フォルダ選択子画面初期高さ（px）'),
('T0004', 'UI_SETTINGS', 'C0111', '2026-01-01', '9999-12-31', 11, 'float', '0.42', 'メイン分割サッシュ比率', 'メイン画面左右分割の初期サッシュ比率'),
('T0004', 'UI_SETTINGS', 'C0112', '2026-01-01', '9999-12-31', 12, 'float', '0.30', '時系列分割サッシュ比率', '時系列ペイン上下分割の初期サッシュ比率'),
('T0004', 'UI_SETTINGS', 'C0113', '2026-01-01', '9999-12-31', 13, 'float', '0.52', 'Description分割サッシュ比率', 'Description領域分割の初期サッシュ比率'),
('T0004', 'UI_SETTINGS', 'C0114', '2026-01-01', '9999-12-31', 14, 'float', '0.62', '機器分割サッシュ比率', '機器・パーツ領域分割の初期サッシュ比率'),
('T0004', 'UI_SETTINGS', 'C0115', '2026-01-01', '9999-12-31', 15, 'float', '0.68', 'ワークスペース分割サッシュ比率', 'ワークスペース分割の初期サッシュ比率'),
('T0004', 'APP_SETTINGS', 'C0201', '2026-01-01', '9999-12-31', 1, 'str', 'https://example.com/tickets/{ticket_number}', '', 'チケット番号埋め込み用URLテンプレート'),
('T0004', 'APP_SETTINGS', 'C0202', '2026-01-01', '9999-12-31', 2, 'str', 'https://example.com/onsite_behavior_notice', '', '現地対応行動注意事項参照URL'),
('T0004', 'APP_SETTINGS', 'C0203', '2026-01-01', '9999-12-31', 3, 'str', 'C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\work_folders', '', '作業フォルダ検索起点パス'),
('T0004', 'APP_SETTINGS', 'C0204', '2026-01-01', '9999-12-31', 4, 'str', 'C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\manuals', '', '手順書フォルダ検索起点パス'),
('T0004', 'APP_SETTINGS', 'C0205', '2026-01-01', '9999-12-31', 5, 'str', 'C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\checksheets', '', 'チェックシートフォルダ検索起点パス'),
('T0004', 'APP_SETTINGS', 'C0206', '2026-01-01', '9999-12-31', 6, 'str', 'C:\Users\bell\FugashiWorkShop\tools\develop\fws_develop_python\fws_python3_13\fws_apps\tkinter\fws_chat_template\BehaviorVerification\device_notes', '', '機種注意事項画像フォルダ検索起点パス'),
('T0004', 'DEVICE_NOTE_IMAGE_EXTENSIONS', 'C0301', '2026-01-01', '9999-12-31', 1, 'str', '.png', 'PNG画像', '機種注意事項画像対応拡張子: PNG'),
('T0004', 'DEVICE_NOTE_IMAGE_EXTENSIONS', 'C0302', '2026-01-01', '9999-12-31', 2, 'str', '.gif', 'GIF画像', '機種注意事項画像対応拡張子: GIF'),
('T0004', 'DEVICE_NOTE_IMAGE_EXTENSIONS', 'C0303', '2026-01-01', '9999-12-31', 3, 'str', '.ppm', 'PPM画像', '機種注意事項画像対応拡張子: PPM'),
('T0004', 'DEVICE_NOTE_IMAGE_EXTENSIONS', 'C0304', '2026-01-01', '9999-12-31', 4, 'str', '.pgm', 'PGM画像', '機種注意事項画像対応拡張子: PGM');

-- 画面定数・表示文言マスタ（T0004: CODE_CONST 全156件）
INSERT OR IGNORE INTO fws_master_common.master_code_value (
    tool_id, code_group_id, code_id, start_date, end_date, display_order, value_type, value_text, value_display_text, description
) VALUES
('T0004', 'CODE_CONST', 'C0000_001', '2026-01-01', '9999-12-31', 1, 'str', 'スキップする。', '', '共通 セクションスキップチェックラベル'),
('T0004', 'CODE_CONST', 'C0000_002', '2026-01-01', '9999-12-31', 2, 'str', '未定義のタスクテンプレートです', '', '共通 未定義テンプレート案内ラベル'),
('T0004', 'CODE_CONST', 'C0000_003', '2026-01-01', '9999-12-31', 3, 'str', '未定義のタスクテンプレートです ({task_template_id})', '', '共通 ID付き未定義テンプレート案内ラベル'),
('T0004', 'CODE_CONST', 'T0006_001', '2026-01-01', '9999-12-31', 4, 'str', '手配開始報告', '', 'T0006 手配開始報告セクション見出し'),
('T0004', 'CODE_CONST', 'T0006_002', '2026-01-01', '9999-12-31', 5, 'str', '手配開始報告実施した。', '', 'T0006 手配開始報告完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0006_003', '2026-01-01', '9999-12-31', 6, 'str', '[時刻] NOC ⇒ R\n・手配開始報告実施', '', 'T0006 手配開始報告完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0006_004', '2026-01-01', '9999-12-31', 7, 'str', '手配開始報告実施', '', 'T0006 手配開始報告テーブル 項目名'),
('T0004', 'CODE_CONST', 'T0006_005', '2026-01-01', '9999-12-31', 8, 'str', '手配開始いたします', '', 'T0006 手配開始報告テーブル 内容定型文'),
('T0004', 'CODE_CONST', 'T0006_006', '2026-01-01', '9999-12-31', 9, 'str', '次のアクション指示', '', 'T0006 次のアクション指示セクション見出し'),
('T0004', 'CODE_CONST', 'T0006_007', '2026-01-01', '9999-12-31', 10, 'str', '故障票に次のアクションを転記した。', '', 'T0006 次のアクション指示完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0006_008', '2026-01-01', '9999-12-31', 11, 'str', '■次のアクション\n・', '', 'T0006 次のアクション指示 初期テンプレート'),
('T0004', 'CODE_CONST', 'T0006_009', '2026-01-01', '9999-12-31', 12, 'str', '手順書確認', '', 'T0006 手順書確認セクション見出し'),
('T0004', 'CODE_CONST', 'T0006_010', '2026-01-01', '9999-12-31', 13, 'str', '手順書確認を実施した', '', 'T0006 手順書確認完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0006_011', '2026-01-01', '9999-12-31', 14, 'str', '[時刻] 手順書確認実施\n----------------------\n{manual_check_text}\n----------------------', '', 'T0006 手順書確認完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0006_012', '2026-01-01', '9999-12-31', 15, 'str', '手順書確認', '', 'T0006 手順書確認テーブル 項目名'),
('T0004', 'CODE_CONST', 'T0006_013', '2026-01-01', '9999-12-31', 16, 'str', '本件で利用する手順書は以下で相違無いでしょうか。\n「{manual_files}」', '', 'T0006 手順書確認 初期テンプレート'),
('T0004', 'CODE_CONST', 'T0006_014', '2026-01-01', '9999-12-31', 17, 'str', '次のアクション', '', 'T0006 次のアクション指示テーブル 項目名'),
('T0004', 'CODE_CONST', 'T0007_001', '2026-01-01', '9999-12-31', 18, 'str', '保守員報告内容', '', 'T0007 保守員報告セクション見出し'),
('T0004', 'CODE_CONST', 'T0007_002', '2026-01-01', '9999-12-31', 19, 'str', '保守員報告を完了した。', '', 'T0007 保守員報告完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0007_003', '2026-01-01', '9999-12-31', 20, 'str', '[時刻] オンサイト報告実施\n----------------------\n{report_text}\n----------------------', '', 'T0007 保守員報告完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0007_004', '2026-01-01', '9999-12-31', 21, 'str', '確認事項', '', 'T0007 保守員報告テーブル 確認事項項目名'),
('T0004', 'CODE_CONST', 'T0007_005', '2026-01-01', '9999-12-31', 22, 'str', '作業ビルはDC？', '', 'T0007 作業ビルはDC？チェックラベル'),
('T0004', 'CODE_CONST', 'T0007_006', '2026-01-01', '9999-12-31', 23, 'str', '報告内容', '', 'T0007 保守員報告テーブル 報告内容項目名'),
('T0004', 'CODE_CONST', 'T0007_007', '2026-01-01', '9999-12-31', 24, 'str', '【保守員情報共有】', '', 'T0007 保守員報告文 冒頭見出し'),
('T0004', 'CODE_CONST', 'T0007_008', '2026-01-01', '9999-12-31', 25, 'str', '添付ファイル参照願う', '', 'T0007 保守員報告文 DCビル時案内文言'),
('T0004', 'CODE_CONST', 'T0007_009', '2026-01-01', '9999-12-31', 26, 'str', '所属:{affiliation_name}', '', 'T0007 保守員報告文 所属行テンプレート'),
('T0004', 'CODE_CONST', 'T0007_010', '2026-01-01', '9999-12-31', 27, 'str', '氏名:{engineer_name}({furigana})', '', 'T0007 保守員報告文 氏名行テンプレート'),
('T0004', 'CODE_CONST', 'T0007_011', '2026-01-01', '9999-12-31', 28, 'str', '電話:{phone_number}', '', 'T0007 保守員報告文 電話行テンプレート'),
('T0004', 'CODE_CONST', 'T0007_012', '2026-01-01', '9999-12-31', 29, 'str', '到着予定日時:{scheduled_arrival_at}', '', 'T0007 保守員報告文 到着予定日時行テンプレート'),
('T0004', 'CODE_CONST', 'T0014_001', '2026-01-01', '9999-12-31', 30, 'str', '事前ブリーフィング', '', 'T0014 事前ブリーフィングセクション見出し'),
('T0004', 'CODE_CONST', 'T0014_002', '2026-01-01', '9999-12-31', 31, 'str', '事前ブリーフィングを完了した。', '', 'T0014 事前ブリーフィング完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0014_003', '2026-01-01', '9999-12-31', 32, 'str', '[時刻] 確認者:{confirmer}\n{briefing_confirm_text}', '', 'T0014 事前ブリーフィング完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0014_004', '2026-01-01', '9999-12-31', 33, 'str', '確認者', '', 'T0014 確認者項目名'),
('T0004', 'CODE_CONST', 'T0014_005', '2026-01-01', '9999-12-31', 34, 'str', '・ブリーフィング内容確認', '', 'T0014 ブリーフィング内容確認見出し'),
('T0004', 'CODE_CONST', 'T0014_007', '2026-01-01', '9999-12-31', 35, 'str', '・確認者', '', 'T0014 確認者グリッド見出し'),
('T0004', 'CODE_CONST', 'T0014_008', '2026-01-01', '9999-12-31', 36, 'str', '・ブリーフィング明細', '', 'T0014 ブリーフィング明細グリッド見出し'),
('T0004', 'CODE_CONST', 'T0014_009', '2026-01-01', '9999-12-31', 37, 'str', '確認内容', '', 'T0014 確認内容項目名'),
('T0004', 'CODE_CONST', 'T0013_001', '2026-01-01', '9999-12-31', 38, 'str', '入局連絡', '', 'T0013 入局連絡セクション見出し'),
('T0004', 'CODE_CONST', 'T0013_002', '2026-01-01', '9999-12-31', 39, 'str', '入局連絡報告を完了した。', '', 'T0013 入局連絡完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_003', '2026-01-01', '9999-12-31', 40, 'str', '[時刻] 入局完了', '', 'T0013 入局連絡完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0013_004', '2026-01-01', '9999-12-31', 41, 'str', '宿舎前到着した？', '', 'T0013 宿舎前到着チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_005', '2026-01-01', '9999-12-31', 42, 'str', '入局した？', '', 'T0013 入局完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_007', '2026-01-01', '9999-12-31', 43, 'str', '【宿舎前到着/入局完了】\n{building_name}に入局しました。', '', 'T0013 入局連絡報告文（宿舎前到着かつ入局完了）'),
('T0004', 'CODE_CONST', 'T0013_008', '2026-01-01', '9999-12-31', 44, 'str', '【宿舎前到着】\n{building_name}の宿舎前に到着しました。', '', 'T0013 入局連絡報告文（宿舎前到着のみ）'),
('T0004', 'CODE_CONST', 'T0013_009', '2026-01-01', '9999-12-31', 45, 'str', '【入局完了】\n{building_name}に入局しました。', '', 'T0013 入局連絡報告文（入局完了のみ）'),
('T0004', 'CODE_CONST', 'T0013_010', '2026-01-01', '9999-12-31', 46, 'str', '事前打ち合わせ', '', 'T0013 事前打ち合わせセクション見出し'),
('T0004', 'CODE_CONST', 'T0013_011', '2026-01-01', '9999-12-31', 47, 'str', '事前打ち合わせを完了した。', '', 'T0013 事前打ち合わせ完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_012', '2026-01-01', '9999-12-31', 48, 'str', '入局者の変更は無し？', '', 'T0013 入局者変更無しチェックラベル'),
('T0004', 'CODE_CONST', 'T0013_013', '2026-01-01', '9999-12-31', 49, 'str', '今日の工程の確認をした？', '', 'T0013 当日工程確認チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_014', '2026-01-01', '9999-12-31', 50, 'str', 'マーキング/マスキングは完了している？', '', 'T0013 マーキング・マスキング完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_015', '2026-01-01', '9999-12-31', 51, 'str', '・行動注意事項確認', '', 'T0013 行動注意事項確認見出し'),
('T0004', 'CODE_CONST', 'T0013_016', '2026-01-01', '9999-12-31', 52, 'str', 'N:', '', 'T0013 行動注意事項 N欄ラベル'),
('T0004', 'CODE_CONST', 'T0013_017', '2026-01-01', '9999-12-31', 53, 'str', 'O:', '', 'T0013 行動注意事項 O欄ラベル'),
('T0004', 'CODE_CONST', 'T0013_018', '2026-01-01', '9999-12-31', 54, 'str', '行動注意事項の共有を完了した。', '', 'T0013 行動注意事項共有完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_019', '2026-01-01', '9999-12-31', 55, 'str', '・機種注意事項', '', 'T0013 機種注意事項見出し'),
('T0004', 'CODE_CONST', 'T0013_020', '2026-01-01', '9999-12-31', 56, 'str', '注意事項無し', '', 'T0013 機種注意事項なし案内ラベル'),
('T0004', 'CODE_CONST', 'T0013_021', '2026-01-01', '9999-12-31', 57, 'str', '機種注意事項の確認を完了した。', '', 'T0013 機種注意事項確認完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_022', '2026-01-01', '9999-12-31', 58, 'str', '事前準備', '', 'T0013 事前準備セクション見出し'),
('T0004', 'CODE_CONST', 'T0013_023', '2026-01-01', '9999-12-31', 59, 'str', '事前準備報告を完了した', '', 'T0013 事前準備報告完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_024', '2026-01-01', '9999-12-31', 60, 'str', '[時刻] 事前準備完了', '', 'T0013 事前準備完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0013_025', '2026-01-01', '9999-12-31', 61, 'str', '事前LED確認が必要？', '', 'T0013 事前LED確認要否チェックラベル'),
('T0004', 'CODE_CONST', 'T0013_026', '2026-01-01', '9999-12-31', 62, 'str', '・現行機確認', '', 'T0013 現行機確認見出し'),
('T0004', 'CODE_CONST', 'T0013_027', '2026-01-01', '9999-12-31', 63, 'str', '現行機確認内容生成', '', 'T0013 現行機確認内容生成ボタンラベル'),
('T0004', 'CODE_CONST', 'T0013_029', '2026-01-01', '9999-12-31', 64, 'str', '・LED確認', '', 'T0013 LED確認見出し'),
('T0004', 'CODE_CONST', 'T0013_030', '2026-01-01', '9999-12-31', 65, 'str', 'LED確認箇所生成', '', 'T0013 LED確認箇所生成ボタンラベル'),
('T0004', 'CODE_CONST', 'T0013_032', '2026-01-01', '9999-12-31', 66, 'str', '事前準備を報告します。引き続きLEDの確認を実施します。', '', 'T0013 事前準備報告冒頭文（LED確認あり）'),
('T0004', 'CODE_CONST', 'T0013_033', '2026-01-01', '9999-12-31', 67, 'str', '事前準備を報告します。', '', 'T0013 事前準備報告冒頭文（LED確認なし）'),
('T0004', 'CODE_CONST', 'T0013_034', '2026-01-01', '9999-12-31', 68, 'str', '・現行機確認結果', '', 'T0013 事前準備報告 現行機確認結果見出し'),
('T0004', 'CODE_CONST', 'T0013_035', '2026-01-01', '9999-12-31', 69, 'str', 'ラック:', '', 'T0013 事前準備報告 ラック見出し'),
('T0004', 'CODE_CONST', 'T0013_036', '2026-01-01', '9999-12-31', 70, 'str', 'ホスト名:', '', 'T0013 事前準備報告 ホスト名見出し'),
('T0004', 'CODE_CONST', 'T0013_037', '2026-01-01', '9999-12-31', 71, 'str', '筐体シリアル:', '', 'T0013 事前準備報告 筐体シリアル見出し'),
('T0004', 'CODE_CONST', 'T0013_038', '2026-01-01', '9999-12-31', 72, 'str', 'パーツシリアル:', '', 'T0013 事前準備報告 パーツシリアル見出し'),
('T0004', 'CODE_CONST', 'T0013_039', '2026-01-01', '9999-12-31', 73, 'str', 'パーツ', '', 'T0013 事前準備報告 パーツ名未設定時フォールバック'),
('T0004', 'CODE_CONST', 'T0013_040', '2026-01-01', '9999-12-31', 74, 'str', '・予備機確認結果', '', 'T0013 事前準備報告 予備機確認結果見出し'),
('T0004', 'CODE_CONST', 'T0013_041', '2026-01-01', '9999-12-31', 75, 'str', '背番号:', '', 'T0013 事前準備報告 予備機背番号見出し'),
('T0004', 'CODE_CONST', 'T0013_042', '2026-01-01', '9999-12-31', 76, 'str', 'シリアル', '', 'T0013 事前準備報告 予備機シリアル見出し'),
('T0004', 'CODE_CONST', 'T0013_043', '2026-01-01', '9999-12-31', 77, 'str', 'ホスト:', '', 'T0013 LED情報報告 ホスト見出し'),
('T0004', 'CODE_CONST', 'T0013_044', '2026-01-01', '9999-12-31', 78, 'str', 'LED状態', '', 'T0013 LED情報報告 LED状態見出し'),
('T0004', 'CODE_CONST', 'T0013_045', '2026-01-01', '9999-12-31', 79, 'str', '・予備機確認', '', 'T0013 予備機確認グリッド見出し'),
('T0004', 'CODE_CONST', 'T0013_046', '2026-01-01', '9999-12-31', 80, 'str', 'チェックシート:', '', 'T0013 LED確認箇所 チェックシート見出しラベル'),
('T0004', 'CODE_CONST', 'T0013_047', '2026-01-01', '9999-12-31', 81, 'str', 'チェックシートフォルダの選択', '', 'T0013 チェックシートフォルダ複数候補ダイアログタイトル'),
('T0004', 'CODE_CONST', 'T0013_048', '2026-01-01', '9999-12-31', 82, 'str', '該当するチェックシートフォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。', '', 'T0013 チェックシートフォルダ複数候補ダイアログ本文'),
('T0004', 'CODE_CONST', 'T0013_049', '2026-01-01', '9999-12-31', 83, 'str', '宿舎前到着', '', 'T0013 宿舎前到着項目名'),
('T0004', 'CODE_CONST', 'T0013_050', '2026-01-01', '9999-12-31', 84, 'str', '入局', '', 'T0013 入局項目名'),
('T0004', 'CODE_CONST', 'T0013_051', '2026-01-01', '9999-12-31', 85, 'str', '報告内容', '', 'T0013 報告内容項目名'),
('T0004', 'CODE_CONST', 'T0013_052', '2026-01-01', '9999-12-31', 86, 'str', '入局者変更', '', 'T0013 事前打ち合わせ 入局者変更項目名'),
('T0004', 'CODE_CONST', 'T0013_053', '2026-01-01', '9999-12-31', 87, 'str', '工程確認', '', 'T0013 事前打ち合わせ 工程確認項目名'),
('T0004', 'CODE_CONST', 'T0013_054', '2026-01-01', '9999-12-31', 88, 'str', 'マーキング', '', 'T0013 事前打ち合わせ マーキング項目名'),
('T0004', 'CODE_CONST', 'T0013_055', '2026-01-01', '9999-12-31', 89, 'str', '参照URL', '', 'T0013 事前打ち合わせ 参照URL項目名'),
('T0004', 'CODE_CONST', 'T0013_056', '2026-01-01', '9999-12-31', 90, 'str', '共有完了', '', 'T0013 事前打ち合わせ 共有完了項目名'),
('T0004', 'CODE_CONST', 'T0013_057', '2026-01-01', '9999-12-31', 91, 'str', '注意事項', '', 'T0013 事前打ち合わせ 機種注意事項画像項目名'),
('T0004', 'CODE_CONST', 'T0013_058', '2026-01-01', '9999-12-31', 92, 'str', '確認完了', '', 'T0013 事前打ち合わせ 機種注意事項確認完了項目名'),
('T0004', 'CODE_CONST', 'T0013_059', '2026-01-01', '9999-12-31', 93, 'str', '事前LED確認', '', 'T0013 事前準備 事前LED確認項目名'),
('T0004', 'CODE_CONST', 'T0013_060', '2026-01-01', '9999-12-31', 94, 'str', '現行機確認', '', 'T0013 事前準備 現行機確認取込項目名'),
('T0004', 'CODE_CONST', 'T0013_061', '2026-01-01', '9999-12-31', 95, 'str', '対象機器報告', '', 'T0013 事前準備 対象機器報告項目名'),
('T0004', 'CODE_CONST', 'T0013_062', '2026-01-01', '9999-12-31', 96, 'str', 'LED確認箇所', '', 'T0013 事前準備 LED確認箇所取込項目名'),
('T0004', 'CODE_CONST', 'T0013_063', '2026-01-01', '9999-12-31', 97, 'str', 'LED情報報告', '', 'T0013 事前準備 LED情報報告項目名'),
('T0004', 'CODE_CONST', 'T0013_064', '2026-01-01', '9999-12-31', 98, 'str', '・入局報告', '', 'T0013 入局連絡フォーム見出し'),
('T0004', 'CODE_CONST', 'T0013_065', '2026-01-01', '9999-12-31', 99, 'str', '・基本確認', '', 'T0013 事前打ち合わせ 基本確認フォーム見出し'),
('T0004', 'CODE_CONST', 'T0013_066', '2026-01-01', '9999-12-31', 100, 'str', '・事前LED確認', '', 'T0013 事前準備 事前LED確認要否フォーム見出し'),
('T0004', 'CODE_CONST', 'T0013_067', '2026-01-01', '9999-12-31', 101, 'str', '・交換予定パーツ', '', 'T0013 事前準備 交換予定パーツ子グリッド見出し'),
('T0004', 'CODE_CONST', 'T0013_068', '2026-01-01', '9999-12-31', 102, 'str', '・LED確認明細', '', 'T0013 事前準備 LED確認明細子グリッド見出し'),
('T0004', 'CODE_CONST', 'T0015_001', '2026-01-01', '9999-12-31', 103, 'str', '作業開始', '', 'T0015 作業開始セクション見出し'),
('T0004', 'CODE_CONST', 'T0015_002', '2026-01-01', '9999-12-31', 104, 'str', '全行程の作業完了を報告した。', '', 'T0015 全行程完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_004', '2026-01-01', '9999-12-31', 105, 'str', '作業 #', '', 'T0015 作業工程ブロックタイトル接頭辞'),
('T0004', 'CODE_CONST', 'T0015_005', '2026-01-01', '9999-12-31', 106, 'str', '通常作業', '', 'T0015 作業種別選択肢（通常作業）'),
('T0004', 'CODE_CONST', 'T0015_006', '2026-01-01', '9999-12-31', 107, 'str', '工程外作業', '', 'T0015 作業種別選択肢（工程外作業）'),
('T0004', 'CODE_CONST', 'T0015_007', '2026-01-01', '9999-12-31', 108, 'str', 'ヒューズ', '', 'T0015 抜去対象種別名（ヒューズ）'),
('T0004', 'CODE_CONST', 'T0015_008', '2026-01-01', '9999-12-31', 109, 'str', '電源ケーブル', '', 'T0015 抜去対象種別名（電源ケーブル）'),
('T0004', 'CODE_CONST', 'T0015_009', '2026-01-01', '9999-12-31', 110, 'str', '通信ケーブル', '', 'T0015 抜去対象種別名（通信ケーブル）'),
('T0004', 'CODE_CONST', 'T0015_010', '2026-01-01', '9999-12-31', 111, 'str', '・作業種類選択', '', 'T0015 作業種類選択見出し'),
('T0004', 'CODE_CONST', 'T0015_011', '2026-01-01', '9999-12-31', 112, 'str', '・作業内容入力', '', 'T0015 作業内容入力見出し'),
('T0004', 'CODE_CONST', 'T0015_012', '2026-01-01', '9999-12-31', 113, 'str', '作業枝番が存在する？', '', 'T0015 作業枝番有無チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_013', '2026-01-01', '9999-12-31', 114, 'str', '{item_label}抜去が必要？', '', 'T0015 抜去要否チェックラベルテンプレート'),
('T0004', 'CODE_CONST', 'T0015_014', '2026-01-01', '9999-12-31', 115, 'str', '{item_label}の読み合わせ完了\n抜去作業に移ります。', '', 'T0015 抜去開始報告初期テンプレート'),
('T0004', 'CODE_CONST', 'T0015_015', '2026-01-01', '9999-12-31', 116, 'str', '{item_label}抜去作業開始報告を完了した。', '', 'T0015 抜去作業開始報告完了チェックラベルテンプレート'),
('T0004', 'CODE_CONST', 'T0015_016', '2026-01-01', '9999-12-31', 117, 'str', 'パーツ交換が必要？', '', 'T0015 パーツ交換要否チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_017', '2026-01-01', '9999-12-31', 118, 'str', '・作業内容確認', '', 'T0015 作業内容確認見出し'),
('T0004', 'CODE_CONST', 'T0015_019', '2026-01-01', '9999-12-31', 119, 'str', '作業内容確認を完了した。', '', 'T0015 作業内容確認完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_020', '2026-01-01', '9999-12-31', 120, 'str', '・作業開始報告', '', 'T0015 作業開始報告見出し'),
('T0004', 'CODE_CONST', 'T0015_021', '2026-01-01', '9999-12-31', 121, 'str', '作業開始報告を完了した。', '', 'T0015 作業開始報告完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_022', '2026-01-01', '9999-12-31', 122, 'str', '[時刻] {work_content_input}の開始報告実施', '', 'T0015 作業開始報告完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0015_023', '2026-01-01', '9999-12-31', 123, 'str', '・作業完了報告', '', 'T0015 作業完了報告見出し'),
('T0004', 'CODE_CONST', 'T0015_024', '2026-01-01', '9999-12-31', 124, 'str', '作業完了報告を完了した。', '', 'T0015 作業完了報告完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_025', '2026-01-01', '9999-12-31', 125, 'str', '[時刻] {work_content_input}の完了報告実施', '', 'T0015 作業完了報告完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0015_026', '2026-01-01', '9999-12-31', 126, 'str', '【作業内容確認】', '', 'T0015 作業内容確認報告見出し'),
('T0004', 'CODE_CONST', 'T0015_027', '2026-01-01', '9999-12-31', 127, 'str', '【作業開始報告】', '', 'T0015 作業開始報告見出し'),
('T0004', 'CODE_CONST', 'T0015_028', '2026-01-01', '9999-12-31', 128, 'str', 'を開始します。', '', 'T0015 作業開始・内容確認報告末尾文言'),
('T0004', 'CODE_CONST', 'T0015_029', '2026-01-01', '9999-12-31', 129, 'str', '以下枝番作業を順次実施していきます。', '', 'T0015 作業開始・内容確認報告 枝番案内文言'),
('T0004', 'CODE_CONST', 'T0015_030', '2026-01-01', '9999-12-31', 130, 'str', '【作業完了報告】', '', 'T0015 作業完了報告見出し'),
('T0004', 'CODE_CONST', 'T0015_031', '2026-01-01', '9999-12-31', 131, 'str', 'を完了しました。', '', 'T0015 作業完了報告末尾文言'),
('T0004', 'CODE_CONST', 'T0015_032', '2026-01-01', '9999-12-31', 132, 'str', '以下枝番作業を順次実施しました。', '', 'T0015 作業完了報告 枝番案内文言'),
('T0004', 'CODE_CONST', 'T0015_033', '2026-01-01', '9999-12-31', 133, 'str', '以下、交換したパーツ情報の報告です。', '', 'T0015 作業完了報告 交換パーツ冒頭案内文言'),
('T0004', 'CODE_CONST', 'T0015_034', '2026-01-01', '9999-12-31', 134, 'str', '・予備品:{spare_rm}:{spare_model}:{spare_serial}(現在搭載品)\n・抜去品:不明:{removed_model}:{removed_serial}(現在搭載品)\n\n抜去品の型番または品名:{removed_model}なので、{assumed_rm}かと想定します。ご確認をお願いします。', '', 'T0015 作業完了報告 交換パーツ明細テンプレート'),
('T0004', 'CODE_CONST', 'T0015_035', '2026-01-01', '9999-12-31', 135, 'str', '作業完了', '', 'T0015 作業完了セクション見出し'),
('T0004', 'CODE_CONST', 'T0015_036', '2026-01-01', '9999-12-31', 136, 'str', '退局報告を完了した。', '', 'T0015 退局報告完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_037', '2026-01-01', '9999-12-31', 137, 'str', '[時刻] 退局完了', '', 'T0015 退局完了メモテンプレート'),
('T0004', 'CODE_CONST', 'T0015_038', '2026-01-01', '9999-12-31', 138, 'str', '対応結果受領内容', '', 'T0015 対応結果受領内容項目名'),
('T0004', 'CODE_CONST', 'T0015_039', '2026-01-01', '9999-12-31', 139, 'str', '退局指示報告', '', 'T0015 退局指示報告項目名'),
('T0004', 'CODE_CONST', 'T0015_040', '2026-01-01', '9999-12-31', 140, 'str', '退局しました。', '', 'T0015 退局指示報告初期文言'),
('T0004', 'CODE_CONST', 'T0015_043', '2026-01-01', '9999-12-31', 141, 'str', '・抜去品情報', '', 'T0015 交換パーツ 抜去品情報見出し'),
('T0004', 'CODE_CONST', 'T0015_049', '2026-01-01', '9999-12-31', 142, 'str', '作業種別', '', 'T0015 作業種別項目名'),
('T0004', 'CODE_CONST', 'T0015_050', '2026-01-01', '9999-12-31', 143, 'str', '作業内容', '', 'T0015 作業内容項目名'),
('T0004', 'CODE_CONST', 'T0015_051', '2026-01-01', '9999-12-31', 144, 'str', '作業枝番', '', 'T0015 作業枝番有無項目名'),
('T0004', 'CODE_CONST', 'T0015_052', '2026-01-01', '9999-12-31', 145, 'str', '枝番詳細', '', 'T0015 作業枝番詳細項目名'),
('T0004', 'CODE_CONST', 'T0015_054', '2026-01-01', '9999-12-31', 146, 'str', '報告内容', '', 'T0015 報告内容項目名'),
('T0004', 'CODE_CONST', 'T0015_055', '2026-01-01', '9999-12-31', 147, 'str', '完了確認', '', 'T0015 完了確認項目名'),
('T0004', 'CODE_CONST', 'T0015_056', '2026-01-01', '9999-12-31', 148, 'str', '完了報告', '', 'T0015 完了報告項目名'),
('T0004', 'CODE_CONST', 'T0015_057', '2026-01-01', '9999-12-31', 149, 'str', '・{item_label}抜去作業', '', 'T0015 抜去作業開始報告グリッド見出しテンプレート'),
('T0004', 'CODE_CONST', 'T0015_058', '2026-01-01', '9999-12-31', 150, 'str', '・交換パーツ', '', 'T0015 交換パーツグリッド見出し'),
('T0004', 'CODE_CONST', 'T0015_059', '2026-01-01', '9999-12-31', 151, 'str', '・退局報告', '', 'T0015 作業完了フォーム見出し'),
('T0004', 'CODE_CONST', 'T0015_061', '2026-01-01', '9999-12-31', 152, 'str', '現地最終工程の登録？', '', 'T0015 現地最終工程完了チェックラベル'),
('T0004', 'CODE_CONST', 'T0015_062', '2026-01-01', '9999-12-31', 153, 'str', '【現地最終作業完了】', '', 'T0015 現地最終作業完了見出し'),
('T0004', 'CODE_CONST', 'T0015_063', '2026-01-01', '9999-12-31', 154, 'str', '対応結果', '', 'T0015 対応結果項目名'),
('T0004', 'CODE_CONST', 'T0015_064', '2026-01-01', '9999-12-31', 155, 'str', 'チケット番号:{ticket_number}\n県域:{prefecture}\nビル名:{building_name}\n対応結果:{result_summary}', '', 'T0015 退局完了先頭メモテンプレート'),
('T0004', 'CODE_CONST', 'T0015_065', '2026-01-01', '9999-12-31', 156, 'str', '確認事項', '', 'T0015 確認事項項目名');
