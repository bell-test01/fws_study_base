-- fws_manual_sheet 自アプリDBスキーマ初期化SQL
-- FOREIGN KEY は使用せず、整合性は CHECK 制約と Business / DAO 層で担保する
CREATE TABLE IF NOT EXISTS manual_sheets (
    manual_id TEXT NOT NULL,
    title TEXT NOT NULL,
    sheet_type TEXT NOT NULL,
    source_manual_id TEXT NOT NULL DEFAULT '',
    search_text TEXT NOT NULL DEFAULT '',
    sheet_json TEXT NOT NULL,
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (manual_id),
    CHECK (sheet_type IN ('TEMPLATE', 'EXECUTION')),
    CHECK (is_deleted IN (0, 1)),
    CHECK (
        (sheet_type = 'TEMPLATE' AND source_manual_id = '')
        OR (sheet_type = 'EXECUTION' AND source_manual_id <> '')
    )
);

-- 未削除レコードの原本・実行シート分類、親紐づけ、タイトル昇順取得を高速化
CREATE INDEX IF NOT EXISTS idx_manual_sheets_active
    ON manual_sheets (is_deleted, sheet_type, source_manual_id, title);

-- fws_manual_sheet 初期共通マスタ（fws_master_common ATTACH 実行用）
-- 既存のユーザー変更値を保持するため INSERT OR IGNORE を使用する
INSERT OR IGNORE INTO fws_master_common.master_tools (
    tool_id,
    start_date,
    end_date,
    tool_code,
    tool_name,
    description
) VALUES
(
    'T0000',
    '2026-01-01',
    '9999-12-31',
    'fws_common',
    '全アプリ共通',
    '全アプリケーション共通マスタ'
),
(
    'T0005',
    '2026-01-01',
    '9999-12-31',
    'fws_manual_sheet',
    'FWS 手順書シート管理',
    '手順書シート管理ツール'
);

INSERT OR IGNORE INTO fws_master_common.master_code_value (
    tool_id,
    code_group_id,
    code_id,
    start_date,
    end_date,
    display_order,
    value_type,
    value_text,
    value_display_text,
    description
) VALUES
(
    'T0005',
    'GC0002',
    'C0002',
    '2026-01-01',
    '9999-12-31',
    1,
    'int',
    '1120',
    'メインウィンドウ初期幅',
    'メインウィンドウの初期幅（px）'
),
(
    'T0005',
    'GC0002',
    'C0003',
    '2026-01-01',
    '9999-12-31',
    2,
    'int',
    '720',
    'メインウィンドウ初期高さ',
    'メインウィンドウの初期高さ（px）'
),
(
    'T0005',
    'GC0002',
    'C0004',
    '2026-01-01',
    '9999-12-31',
    3,
    'int',
    '800',
    'メインウィンドウ最小幅',
    'メインウィンドウの最小幅（px）'
),
(
    'T0005',
    'GC0002',
    'C0005',
    '2026-01-01',
    '9999-12-31',
    4,
    'int',
    '520',
    'メインウィンドウ最小高さ',
    'メインウィンドウの最小高さ（px）'
),
(
    'T0005',
    'GC0002',
    'C0006',
    '2026-01-01',
    '9999-12-31',
    5,
    'float',
    '0.28',
    'メイン左右分割初期比率',
    'メイン画面左右分割ペインの初期サッシュ位置比率（0.0〜1.0）'
),
(
    'T0005',
    'GC0002',
    'C0007',
    '2026-01-01',
    '9999-12-31',
    6,
    'float',
    '0.78',
    '右ペイン上下分割初期比率',
    '右ペインのエディタ領域とメモ欄の初期サッシュ位置比率（0.0〜1.0）'
),
(
    'T0005',
    'GC0002',
    'C0008',
    '2026-01-01',
    '9999-12-31',
    7,
    'float',
    '0.60',
    'シート・ワークフロー分割初期比率',
    '方眼紙シートとワークフロー図の初期サッシュ位置比率（0.0〜1.0）'
),
(
    'T0005',
    'GC0003',
    'C0009',
    '2026-01-01',
    '9999-12-31',
    1,
    'int',
    '20',
    '方眼紙セル標準幅',
    '方眼紙セルの標準幅（px）'
),
(
    'T0005',
    'GC0003',
    'C0010',
    '2026-01-01',
    '9999-12-31',
    2,
    'int',
    '20',
    '方眼紙セル最小幅',
    '方眼紙セルの最小幅（px）'
),
(
    'T0005',
    'GC0003',
    'C0011',
    '2026-01-01',
    '9999-12-31',
    3,
    'int',
    '40',
    '方眼紙シート初期行数',
    '方眼紙シートの初期行数'
),
(
    'T0005',
    'GC0003',
    'C0012',
    '2026-01-01',
    '9999-12-31',
    4,
    'int',
    '20',
    '方眼紙シート初期列数',
    '方眼紙シートの初期列数'
);

INSERT OR IGNORE INTO fws_master_common.master_messages (
    tool_id,
    message_id,
    start_date,
    end_date,
    message_text,
    description
) VALUES
(
    'T0005',
    'W001',
    '2026-01-01',
    '9999-12-31',
    'タイトルを入力してください。',
    '保存時のタイトル未入力警告'
),
(
    'T0005',
    'W002',
    '2026-01-01',
    '9999-12-31',
    '複製元の原本手順書を選択してください。',
    '実行コピー時の複製元未選択警告'
),
(
    'T0005',
    'W003',
    '2026-01-01',
    '9999-12-31',
    '原本手順書を選択してください。',
    '実行コピー時に原本以外が選択された場合の警告'
),
(
    'T0005',
    'W004',
    '2026-01-01',
    '9999-12-31',
    '削除対象の手順書が選択されていません。',
    '削除時の対象未選択警告'
),
(
    'T0005',
    'Q001',
    '2026-01-01',
    '9999-12-31',
    '選択中の手順書を削除しますか？',
    '単体手順書の論理削除確認'
),
(
    'T0005',
    'Q002',
    '2026-01-01',
    '9999-12-31',
    '選択中の原本手順書と配下の実行シート（{0}件）を削除しますか？',
    '配下実行シートありの原本手順書論理削除確認'
);
