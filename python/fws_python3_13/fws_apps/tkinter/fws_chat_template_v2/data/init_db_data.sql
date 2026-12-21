-- fws_chat_template_v2 初期共通マスタ（fws_master_common.db 直接実行用）
-- 既存のユーザー変更値を保持するため INSERT OR IGNORE を使用する
INSERT OR IGNORE INTO master_tools (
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
    'T0004',
    '2026-01-01',
    '9999-12-31',
    'fws_chat_template_v2',
    'FWS チャットテンプレート作成ツール v2',
    '運用手順・チャット報告テンプレート作成支援ツール（再構築版）'
);

INSERT OR IGNORE INTO master_code_value (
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
    'T0004',
    'GC0001',
    'C0001',
    '2026-01-01',
    '9999-12-31',
    1,
    'str',
    'TKT-',
    'チケット番号プレフィックス',
    'Description取込時のチケット番号開始文字列'
),
(
    'T0004',
    'GC0001',
    'C0002',
    '2026-01-01',
    '9999-12-31',
    2,
    'int',
    '18',
    'チケット番号文字数',
    'Description取込時のチケット番号抽出文字数'
),
(
    'T0004',
    'GC0001',
    'C0003',
    '2026-01-01',
    '9999-12-31',
    3,
    'str',
    '[メンテナンス詳細]',
    '取込開始文字列',
    'Description取込開始判定用の固定文字列'
),
(
    'T0004',
    'GC0001',
    'C0004',
    '2026-01-01',
    '9999-12-31',
    4,
    'str',
    '080-5070-xxxx',
    '取込終了文字列',
    'Description取込終了判定用の固定文字列（EOF）'
);
