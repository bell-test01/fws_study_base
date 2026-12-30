-- fws_dialogue_script 自アプリDBスキーマ初期化SQL（fws_master_common ATTACH 実行用）
-- FOREIGN KEY は使用せず、整合性は CHECK 制約と Business / DAO 層で担保する
CREATE TABLE IF NOT EXISTS dialogue_scripts (
    script_id TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    usage_type TEXT NOT NULL DEFAULT 'both',
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (script_id),
    CHECK (usage_type IN ('both', 'talk', 'runbook')),
    CHECK (length(trim(title)) > 0),
    CHECK (is_deleted IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_dialogue_scripts_active_sort
    ON dialogue_scripts (is_deleted, category ASC, title ASC, script_id ASC);

CREATE TABLE IF NOT EXISTS dialogue_script_steps (
    step_id TEXT NOT NULL,
    script_id TEXT NOT NULL,
    step_order INTEGER NOT NULL,
    direction TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (step_id),
    CHECK (length(trim(script_id)) > 0),
    CHECK (step_order >= 1),
    CHECK (direction IN ('out', 'in', 'note')),
    CHECK (is_deleted IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_dialogue_script_steps_active_order
    ON dialogue_script_steps (is_deleted, script_id, step_order ASC, step_id ASC);

CREATE TABLE IF NOT EXISTS dialogue_script_branches (
    branch_id TEXT NOT NULL,
    script_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    display_order INTEGER NOT NULL,
    condition_label TEXT NOT NULL,
    switch_mode TEXT NOT NULL,
    target_script_id TEXT NOT NULL,
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (branch_id),
    CHECK (length(trim(script_id)) > 0),
    CHECK (length(trim(step_id)) > 0),
    CHECK (display_order >= 1),
    CHECK (length(trim(condition_label)) > 0),
    CHECK (switch_mode IN ('replace', 'insert')),
    CHECK (length(trim(target_script_id)) > 0),
    CHECK (is_deleted IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_dialogue_script_branches_active_step
    ON dialogue_script_branches (is_deleted, script_id, step_id, display_order ASC, branch_id ASC);

CREATE TABLE IF NOT EXISTS dialogue_sessions (
    session_id TEXT NOT NULL,
    root_script_id TEXT NOT NULL DEFAULT '',
    root_script_title TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    session_date TEXT NOT NULL,
    session_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'in_progress',
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (session_id),
    CHECK (length(trim(title)) > 0),
    CHECK (length(session_date) = 10),
    CHECK (length(session_time) = 5),
    CHECK (status IN ('in_progress', 'completed', 'paused')),
    CHECK (is_deleted IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_dialogue_sessions_active_datetime
    ON dialogue_sessions (is_deleted, session_date DESC, session_time DESC, session_id DESC);

CREATE TABLE IF NOT EXISTS dialogue_session_steps (
    session_step_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    step_order INTEGER NOT NULL,
    depth INTEGER NOT NULL DEFAULT 0,
    direction TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    actual_response TEXT NOT NULL DEFAULT '',
    step_status TEXT NOT NULL DEFAULT 'pending',
    executed_time TEXT NOT NULL DEFAULT '',
    origin_type TEXT NOT NULL DEFAULT 'script',
    source_script_id TEXT NOT NULL DEFAULT '',
    source_script_title TEXT NOT NULL DEFAULT '',
    source_step_id TEXT NOT NULL DEFAULT '',
    applied_branch_label TEXT NOT NULL DEFAULT '',
    applied_switch_mode TEXT NOT NULL DEFAULT '',
    applied_target_script_id TEXT NOT NULL DEFAULT '',
    applied_target_script_title TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (session_step_id),
    CHECK (length(trim(session_id)) > 0),
    CHECK (step_order >= 1),
    CHECK (depth >= 0),
    CHECK (direction IN ('out', 'in', 'note')),
    CHECK (step_status IN ('pending', 'active', 'done', 'skipped')),
    CHECK (executed_time = '' OR length(executed_time) = 5),
    CHECK (origin_type IN ('script', 'manual', 'branch_replace', 'branch_insert')),
    CHECK (applied_switch_mode IN ('', 'replace', 'insert')),
    CHECK (is_deleted IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_dialogue_session_steps_active_order
    ON dialogue_session_steps (is_deleted, session_id, step_order ASC, session_step_id ASC);

CREATE TABLE IF NOT EXISTS dialogue_session_step_branches (
    session_branch_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    session_step_id TEXT NOT NULL,
    display_order INTEGER NOT NULL,
    condition_label TEXT NOT NULL,
    switch_mode TEXT NOT NULL,
    target_script_id TEXT NOT NULL,
    target_script_title TEXT NOT NULL DEFAULT '',
    memo TEXT NOT NULL DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (session_branch_id),
    CHECK (length(trim(session_id)) > 0),
    CHECK (length(trim(session_step_id)) > 0),
    CHECK (display_order >= 1),
    CHECK (length(trim(condition_label)) > 0),
    CHECK (switch_mode IN ('replace', 'insert')),
    CHECK (length(trim(target_script_id)) > 0),
    CHECK (is_deleted IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_dialogue_session_branches_active_step
    ON dialogue_session_step_branches (is_deleted, session_id, session_step_id, display_order ASC, session_branch_id ASC);

-- fws_dialogue_script 初期共通マスタ（fws_master_common ATTACH 実行用）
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
    'T0010',
    '2026-01-01',
    '9999-12-31',
    'fws_dialogue_script',
    'FWS ダイアログスクリプト',
    '対人会話スクリプトと手順実行ランブックを管理し、動的行挿入と返答条件分岐を実行記録できるツール'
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
('T0000', 'APP_FONT', 'FONT_NAME', '2026-01-01', '9999-12-31', 1, 'str', 'Meiryo UI', '標準フォント名', '共通UI標準フォント名'),
('T0000', 'APP_FONT', 'FONT_SIZE', '2026-01-01', '9999-12-31', 2, 'int', '9', '標準フォントサイズ', '共通UI標準フォントサイズ'),
('T0010', 'GC0001', 'C0001', '2026-01-01', '9999-12-31', 1, 'int', '1480', 'メインウィンドウ初期幅', 'メインウィンドウの初期幅（px）'),
('T0010', 'GC0001', 'C0002', '2026-01-01', '9999-12-31', 2, 'int', '820', 'メインウィンドウ初期高さ', 'メインウィンドウの初期高さ（px）'),
('T0010', 'GC0001', 'C0003', '2026-01-01', '9999-12-31', 3, 'int', '1040', 'メインウィンドウ最小幅', 'メインウィンドウの最小幅（px）'),
('T0010', 'GC0001', 'C0004', '2026-01-01', '9999-12-31', 4, 'int', '580', 'メインウィンドウ最小高さ', 'メインウィンドウの最小高さ（px）'),
('T0010', 'GC0001', 'C0005', '2026-01-01', '9999-12-31', 5, 'float', '0.24', '横3分割第1サッシュ初期比率', 'メイン画面横3分割ペインの第1サッシュ初期位置比率（0.0〜1.0）'),
('T0010', 'GC0001', 'C0006', '2026-01-01', '9999-12-31', 6, 'float', '0.68', '横3分割第2サッシュ初期比率', 'メイン画面横3分割ペインの第2サッシュ初期位置比率（0.0〜1.0）'),
('T0010', 'GC0001', 'C0007', '2026-01-01', '9999-12-31', 7, 'float', '0.52', '左ペイン上下分割初期比率', '左ペイン（台本一覧／実行記録一覧）の上下分割初期比率（0.0〜1.0）'),
('T0010', 'GC0001', 'C0008', '2026-01-01', '9999-12-31', 8, 'float', '0.56', '右ペイン上下分割初期比率', '右ペイン（ステップ詳細／分岐・切替）の上下分割初期比率（0.0〜1.0）'),
('T0010', 'GC0002', 'C0001', '2026-01-01', '9999-12-31', 1, 'str', '障害対応', '障害対応', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0002', '2026-01-01', '9999-12-31', 2, 'str', '問い合わせ対応', '問い合わせ対応', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0003', '2026-01-01', '9999-12-31', 3, 'str', '保守作業', '保守作業', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0004', '2026-01-01', '9999-12-31', 4, 'str', '連絡・調整', '連絡・調整', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0005', '2026-01-01', '9999-12-31', 5, 'str', '切り分け手順', '切り分け手順', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0006', '2026-01-01', '9999-12-31', 6, 'str', '確認・申請', '確認・申請', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0007', '2026-01-01', '9999-12-31', 7, 'str', '例外対応', '例外対応', '既定のカテゴリ候補'),
('T0010', 'GC0002', 'C0008', '2026-01-01', '9999-12-31', 8, 'str', 'その他', 'その他', '既定のカテゴリ候補');

INSERT OR IGNORE INTO fws_master_common.master_messages (
    tool_id,
    message_id,
    start_date,
    end_date,
    message_text,
    description
) VALUES
-- 共通待機・リフレッシュ
('T0010', 'I001', '2026-01-01', '9999-12-31', '準備完了', 'ステータスバー初期待機メッセージ'),
-- 台本・ステップ・分岐（I101〜I115）
('T0010', 'I101', '2026-01-01', '9999-12-31', '台本を登録しました。', '台本新規登録完了通知'),
('T0010', 'I102', '2026-01-01', '9999-12-31', '台本を更新しました。', '台本更新完了通知'),
('T0010', 'I103', '2026-01-01', '9999-12-31', '台本を複製しました。', '台本複製完了通知'),
('T0010', 'I104', '2026-01-01', '9999-12-31', '台本を削除しました。', '台本論理削除完了通知'),
('T0010', 'I105', '2026-01-01', '9999-12-31', '台本検索結果: {0}件', '台本検索結果件数通知'),
('T0010', 'I106', '2026-01-01', '9999-12-31', 'ステップを追加しました。', '台本ステップ挿入完了通知'),
('T0010', 'I107', '2026-01-01', '9999-12-31', 'ステップを更新しました。', '台本ステップ更新完了通知'),
('T0010', 'I108', '2026-01-01', '9999-12-31', 'ステップを削除しました。', '台本ステップ削除完了通知'),
('T0010', 'I109', '2026-01-01', '9999-12-31', 'ステップの並び順を更新しました。', '台本ステップ順序更新完了通知'),
('T0010', 'I110', '2026-01-01', '9999-12-31', '分岐条件を登録しました。', '台本分岐新規登録完了通知'),
('T0010', 'I111', '2026-01-01', '9999-12-31', '分岐条件を更新しました。', '台本分岐更新完了通知'),
('T0010', 'I112', '2026-01-01', '9999-12-31', '分岐条件を削除しました。', '台本分岐削除完了通知'),
-- セッション・実行（I201〜I215）
('T0010', 'I201', '2026-01-01', '9999-12-31', '実行セッションを開始しました。', 'セッション開始通知'),
('T0010', 'I202', '2026-01-01', '9999-12-31', '空の実行セッションを開始しました。', '空セッション開始通知'),
('T0010', 'I203', '2026-01-01', '9999-12-31', '実行セッションを更新しました。', 'セッション更新完了通知'),
('T0010', 'I204', '2026-01-01', '9999-12-31', '実行セッションを削除しました。', 'セッション削除完了通知'),
('T0010', 'I205', '2026-01-01', '9999-12-31', '実行記録検索結果: {0}件', 'セッション検索結果件数通知'),
('T0010', 'I206', '2026-01-01', '9999-12-31', '実行ステップを追加しました。', '実行ステップ挿入完了通知'),
('T0010', 'I207', '2026-01-01', '9999-12-31', '実行ステップを更新しました。', '実行ステップ更新完了通知'),
('T0010', 'I208', '2026-01-01', '9999-12-31', '実行ステップを削除しました。', '実行ステップ削除完了通知'),
('T0010', 'I209', '2026-01-01', '9999-12-31', 'ステップを完了して次へ進みました。', 'ステップ完了・前進通知'),
('T0010', 'I210', '2026-01-01', '9999-12-31', 'ステップをスキップして次へ進みました。', 'ステップスキップ・前進通知'),
('T0010', 'I211', '2026-01-01', '9999-12-31', '後続ルートを「{0}」へ切り替えました（{1}件）。', '後続切替完了通知'),
('T0010', 'I212', '2026-01-01', '9999-12-31', '「{0}」を途中差し込みしました（{1}件）。', '途中差込完了通知'),
('T0010', 'I213', '2026-01-01', '9999-12-31', '実行記録テキストをクリップボードへコピーしました。', 'トランスクリプトコピー完了通知'),
('T0010', 'I214', '2026-01-01', '9999-12-31', '共通マスタおよび一覧を再読み込みしました。', '全体リフレッシュ完了通知'),
('T0010', 'I215', '2026-01-01', '9999-12-31', '実行ステップの並び順を更新しました。', '実行ステップ順序更新完了通知'),
-- 警告: 台本・ステップ・分岐（W101〜W115）
('T0010', 'W101', '2026-01-01', '9999-12-31', '台本名を入力してください。', '台本名未入力警告'),
('T0010', 'W102', '2026-01-01', '9999-12-31', '対象の台本が選択されていません。', '台本未選択警告'),
('T0010', 'W103', '2026-01-01', '9999-12-31', '台本を先に保存するか、台本名を入力してください。', '未保存台本へのステップ追加警告'),
('T0010', 'W104', '2026-01-01', '9999-12-31', '対象のステップが選択されていません。', 'ステップ未選択警告'),
('T0010', 'W105', '2026-01-01', '9999-12-31', '分岐条件ラベルを入力してください。', '分岐条件ラベル未入力警告'),
('T0010', 'W106', '2026-01-01', '9999-12-31', '切替先の台本を選択してください。', '分岐先台本未選択警告'),
('T0010', 'W107', '2026-01-01', '9999-12-31', '選択した切替先の台本が見つかりません。', '分岐先台本不在警告'),
('T0010', 'W108', '2026-01-01', '9999-12-31', '対象の分岐条件が選択されていません。', '分岐条件未選択警告'),
('T0010', 'W109', '2026-01-01', '9999-12-31', '指定された用途区分が不正です。', '用途区分不正警告'),
('T0010', 'W110', '2026-01-01', '9999-12-31', '指定されたステップ方向が不正です。', 'ステップ方向不正警告'),
('T0010', 'W111', '2026-01-01', '9999-12-31', '指定された切替方式が不正です。', '切替方式不正警告'),
('T0010', 'W112', '2026-01-01', '9999-12-31', 'この台本にはステップが登録されていないため実行を開始できません。', 'ステップ0件台本の実行開始警告'),
('T0010', 'W113', '2026-01-01', '9999-12-31', '台本が見つかりません: {0}', '台本不在警告'),
('T0010', 'W114', '2026-01-01', '9999-12-31', 'ステップが見つかりません: {0}', 'ステップ不在警告'),
('T0010', 'W115', '2026-01-01', '9999-12-31', '分岐条件が見つかりません: {0}', '分岐不在警告'),
-- 警告: セッション・実行（W201〜W215）
('T0010', 'W201', '2026-01-01', '9999-12-31', 'セッション名を入力してください。', 'セッション名未入力警告'),
('T0010', 'W202', '2026-01-01', '9999-12-31', '対象の実行セッションが選択されていません。', 'セッション未選択警告'),
('T0010', 'W203', '2026-01-01', '9999-12-31', '実施時刻は HH:MM 形式（または空欄）で入力してください。', '実施時刻形式不正警告'),
('T0010', 'W204', '2026-01-01', '9999-12-31', '日付は YYYY-MM-DD 形式で正しい日付を入力してください。', 'セッション日付形式不正警告'),
('T0010', 'W205', '2026-01-01', '9999-12-31', '開始時刻は HH:MM 形式で正しい時刻を入力してください。', 'セッション開始時刻形式不正警告'),
('T0010', 'W206', '2026-01-01', '9999-12-31', '指定されたセッション状態が不正です。', 'セッション状態不正警告'),
('T0010', 'W207', '2026-01-01', '9999-12-31', '指定されたステップ状態が不正です。', 'ステップ状態不正警告'),
('T0010', 'W208', '2026-01-01', '9999-12-31', '切替先の台本にステップが登録されていません。', '分岐先台本ステップ0件警告'),
('T0010', 'W209', '2026-01-01', '9999-12-31', '適用する分岐条件を選択してください。', '分岐適用未選択警告'),
('T0010', 'W210', '2026-01-01', '9999-12-31', '切替・差し込み先の台本を選択してください。', 'アドホック切替先未選択警告'),
('T0010', 'W211', '2026-01-01', '9999-12-31', '実行セッションが見つかりません: {0}', 'セッション不在警告'),
('T0010', 'W212', '2026-01-01', '9999-12-31', '実行ステップが見つかりません: {0}', '実行ステップ不在警告'),
('T0010', 'W213', '2026-01-01', '9999-12-31', '実行分岐条件が見つかりません: {0}', '実行分岐不在警告'),
('T0010', 'W214', '2026-01-01', '9999-12-31', '差し込み階層の上限（{0}階層）を超えるためこれ以上入れ子差し込みできません。', '差込階層上限警告'),
('T0010', 'W215', '2026-01-01', '9999-12-31', '実行記録がないためコピーできません。', '空コピー警告'),
-- 確認（Q101〜Q205）
('T0010', 'Q101', '2026-01-01', '9999-12-31', '選択中の台本「{0}」を削除しますか？\n配下のステップと分岐条件も削除されます。', '台本削除確認'),
('T0010', 'Q102', '2026-01-01', '9999-12-31', '選択中のステップを削除しますか？\n配下の分岐条件も削除されます。', '台本ステップ削除確認'),
('T0010', 'Q103', '2026-01-01', '9999-12-31', '選択中の分岐条件を削除しますか？', '分岐条件削除確認'),
('T0010', 'Q201', '2026-01-01', '9999-12-31', '選択中の実行セッション「{0}」を削除しますか？', 'セッション削除確認'),
('T0010', 'Q202', '2026-01-01', '9999-12-31', '選択中の実行ステップを削除しますか？', '実行ステップ削除確認'),
('T0010', 'Q203', '2026-01-01', '9999-12-31', 'この行より後に記録済みのステップが {0} 件あります。\n後続切替（ジャンプ）を実行すると、以降のステップが「{1}」に置き換わります。\n続行しますか？', '後続切替上書き確認'),
('T0010', 'Q204', '2026-01-01', '9999-12-31', '全ステップのステータスが終了しました。セッション状態を「完了」にしますか？', '全ステップ完了確認');
