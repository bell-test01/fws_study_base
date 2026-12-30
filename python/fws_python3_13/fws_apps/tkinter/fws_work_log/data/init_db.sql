-- fws_work_log 自アプリDBスキーマ初期化SQL（fws_master_common ATTACH 実行用）
-- FOREIGN KEY は使用せず、整合性は CHECK 制約と Business / DAO 層で担保する
CREATE TABLE IF NOT EXISTS work_logs (
    log_id TEXT NOT NULL,
    action_tag TEXT NOT NULL,
    action_date TEXT NOT NULL,
    action_time TEXT NOT NULL,
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (log_id),
    CHECK (length(trim(action_tag)) > 0),
    CHECK (length(action_date) = 10),
    CHECK (length(action_time) = 5),
    CHECK (is_deleted IN (0, 1))
);

-- 未削除レコードの日付・時間降順一覧表示および行動タグ絞り込みを高速化
CREATE INDEX IF NOT EXISTS idx_work_logs_active_datetime
    ON work_logs (is_deleted, action_date DESC, action_time DESC, log_id DESC);

CREATE INDEX IF NOT EXISTS idx_work_logs_active_tag
    ON work_logs (is_deleted, action_tag);

CREATE TABLE IF NOT EXISTS glossary_entries (
    entry_id TEXT NOT NULL,
    work_category TEXT NOT NULL DEFAULT '',
    timing TEXT NOT NULL DEFAULT '',
    term TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (entry_id),
    CHECK (length(trim(term)) > 0),
    CHECK (is_deleted IN (0, 1))
);

-- 未削除用語レコードの業務・タイミング・用語昇順表示を高速化
CREATE INDEX IF NOT EXISTS idx_glossary_entries_active_sort
    ON glossary_entries (is_deleted, work_category ASC, timing ASC, term ASC, entry_id ASC);

-- fws_work_log 初期共通マスタ（fws_master_common ATTACH 実行用）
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
    'T0009',
    '2026-01-01',
    '9999-12-31',
    'fws_work_log',
    'FWS 行動記録ツール',
    '業務中の行動タグ・日付・時間・メモを記録し検索するツール'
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
    'T0000',
    'APP_FONT',
    'FONT_NAME',
    '2026-01-01',
    '9999-12-31',
    1,
    'str',
    'Meiryo UI',
    '標準フォント名',
    '共通UI標準フォント名'
),
(
    'T0000',
    'APP_FONT',
    'FONT_SIZE',
    '2026-01-01',
    '9999-12-31',
    2,
    'int',
    '9',
    '標準フォントサイズ',
    '共通UI標準フォントサイズ'
),
(
    'T0009',
    'GC0001',
    'C0001',
    '2026-01-01',
    '9999-12-31',
    1,
    'int',
    '1400',
    'メインウィンドウ初期幅',
    'メインウィンドウの初期幅（px）'
),
(
    'T0009',
    'GC0001',
    'C0002',
    '2026-01-01',
    '9999-12-31',
    2,
    'int',
    '760',
    'メインウィンドウ初期高さ',
    'メインウィンドウの初期高さ（px）'
),
(
    'T0009',
    'GC0001',
    'C0003',
    '2026-01-01',
    '9999-12-31',
    3,
    'int',
    '980',
    'メインウィンドウ最小幅',
    'メインウィンドウの最小幅（px）'
),
(
    'T0009',
    'GC0001',
    'C0004',
    '2026-01-01',
    '9999-12-31',
    4,
    'int',
    '540',
    'メインウィンドウ最小高さ',
    'メインウィンドウの最小高さ（px）'
),
(
    'T0009',
    'GC0001',
    'C0005',
    '2026-01-01',
    '9999-12-31',
    5,
    'float',
    '0.26',
    '横3分割第1サッシュ初期比率',
    'メイン画面横3分割ペインの第1サッシュ初期位置比率（0.0〜1.0）'
),
(
    'T0009',
    'GC0001',
    'C0006',
    '2026-01-01',
    '9999-12-31',
    6,
    'float',
    '0.63',
    '横3分割第2サッシュ初期比率',
    'メイン画面横3分割ペインの第2サッシュ初期位置比率（0.0〜1.0）'
),
(
    'T0009',
    'GC0001',
    'C0007',
    '2026-01-01',
    '9999-12-31',
    7,
    'float',
    '0.55',
    '用語集ペイン上下分割初期比率',
    '右ペイン用語集の上下分割ペイン初期サッシュ位置比率（0.0〜1.0）'
),
(
    'T0009',
    'GC0002',
    'C0001',
    '2026-01-01',
    '9999-12-31',
    1,
    'str',
    '調査',
    '調査',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0002',
    '2026-01-01',
    '9999-12-31',
    2,
    'str',
    '設計',
    '設計',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0003',
    '2026-01-01',
    '9999-12-31',
    3,
    'str',
    '実装',
    '実装',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0004',
    '2026-01-01',
    '9999-12-31',
    4,
    'str',
    'テスト',
    'テスト',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0005',
    '2026-01-01',
    '9999-12-31',
    5,
    'str',
    'レビュー',
    'レビュー',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0006',
    '2026-01-01',
    '9999-12-31',
    6,
    'str',
    '会議',
    '会議',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0007',
    '2026-01-01',
    '9999-12-31',
    7,
    'str',
    '連絡・調整',
    '連絡・調整',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0008',
    '2026-01-01',
    '9999-12-31',
    8,
    'str',
    '障害対応',
    '障害対応',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0009',
    '2026-01-01',
    '9999-12-31',
    9,
    'str',
    'ドキュメント',
    'ドキュメント',
    '既定の行動タグ候補'
),
(
    'T0009',
    'GC0002',
    'C0010',
    '2026-01-01',
    '9999-12-31',
    10,
    'str',
    'その他',
    'その他',
    '既定の行動タグ候補'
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
    'T0009',
    'I001',
    '2026-01-01',
    '9999-12-31',
    '準備完了',
    'ステータスバー初期待機メッセージ'
),
(
    'T0009',
    'I101',
    '2026-01-01',
    '9999-12-31',
    '行動記録を登録しました。',
    '新規登録完了通知'
),
(
    'T0009',
    'I102',
    '2026-01-01',
    '9999-12-31',
    '行動記録を更新しました。',
    '既存更新完了通知'
),
(
    'T0009',
    'I103',
    '2026-01-01',
    '9999-12-31',
    '行動記録を削除しました。',
    '論理削除完了通知'
),
(
    'T0009',
    'I104',
    '2026-01-01',
    '9999-12-31',
    '共通マスタおよび一覧を再読み込みしました。',
    '全体リフレッシュ完了通知'
),
(
    'T0009',
    'I105',
    '2026-01-01',
    '9999-12-31',
    '検索結果: {0}件',
    '検索結果件数通知'
),
(
    'T0009',
    'W101',
    '2026-01-01',
    '9999-12-31',
    '行動タグを入力してください。',
    '保存時の行動タグ未入力警告'
),
(
    'T0009',
    'W102',
    '2026-01-01',
    '9999-12-31',
    '日付は YYYY-MM-DD 形式で正しい日付を入力してください。',
    '保存時の日付形式不正警告'
),
(
    'T0009',
    'W103',
    '2026-01-01',
    '9999-12-31',
    '時間は HH:MM 形式で正しい時刻を入力してください。',
    '保存時の時間形式不正警告'
),
(
    'T0009',
    'W104',
    '2026-01-01',
    '9999-12-31',
    '検索開始日は YYYY-MM-DD 形式で正しい日付を入力してください。',
    '検索開始日の形式不正警告'
),
(
    'T0009',
    'W105',
    '2026-01-01',
    '9999-12-31',
    '検索終了日は YYYY-MM-DD 形式で正しい日付を入力してください。',
    '検索終了日の形式不正警告'
),
(
    'T0009',
    'W106',
    '2026-01-01',
    '9999-12-31',
    '検索開始日は検索終了日以前の日付を指定してください。',
    '検索日付範囲の逆転警告'
),
(
    'T0009',
    'W107',
    '2026-01-01',
    '9999-12-31',
    '削除対象の行動記録が選択されていません。',
    '削除時の対象未選択警告'
),
(
    'T0009',
    'Q101',
    '2026-01-01',
    '9999-12-31',
    '選択中の行動記録を削除しますか？',
    '行動記録の論理削除確認'
),
(
    'T0009',
    'I201',
    '2026-01-01',
    '9999-12-31',
    '用語を登録しました。',
    '用語新規登録完了通知'
),
(
    'T0009',
    'I202',
    '2026-01-01',
    '9999-12-31',
    '用語を更新しました。',
    '用語更新完了通知'
),
(
    'T0009',
    'I203',
    '2026-01-01',
    '9999-12-31',
    '用語を削除しました。',
    '用語論理削除完了通知'
),
(
    'T0009',
    'I204',
    '2026-01-01',
    '9999-12-31',
    '用語検索結果: {0}件',
    '用語検索結果件数通知'
),
(
    'T0009',
    'W201',
    '2026-01-01',
    '9999-12-31',
    '用語・よく使う言葉を入力してください。',
    '用語保存時の必須未入力警告'
),
(
    'T0009',
    'W202',
    '2026-01-01',
    '9999-12-31',
    '削除対象の用語が選択されていません。',
    '用語削除時の対象未選択警告'
),
(
    'T0009',
    'Q201',
    '2026-01-01',
    '9999-12-31',
    '選択中の用語を削除しますか？',
    '用語の論理削除確認'
);
