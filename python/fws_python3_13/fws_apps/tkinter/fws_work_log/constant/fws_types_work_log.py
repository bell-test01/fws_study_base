"""
Summary:
    行動記録ツールの TypedDict 型定義モジュール。
Description:
    DAO・Business・View・Event 層間で受け渡す行動記録データおよび検索条件の辞書構造を
    typing.TypedDict として集約定義します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from typing import TypedDict
#endregion


#region classes
class FwsWorkLogRecord(TypedDict):
    """
    Summary:
        行動記録1件分の表示・編集用レコード辞書型定義。
    Description:
        work_logs テーブルから取得した未削除レコードの各項目を保持します。
    Example:
        record: FwsWorkLogRecord = {
            "log_id": "L20261230093000123_ab12",
            "action_tag": "調査",
            "action_date": "2026-12-30",
            "action_time": "09:30",
            "memo": "ログ出力内容を確認",
            "created_at": "2026-12-30T09:30:00.123",
            "updated_at": "2026-12-30T09:30:00.123",
        }
        # -> {'log_id': 'L20261230093000123_ab12', 'action_tag': '調査', ...}
    """

    log_id: str
    """str - 行動記録ID"""
    action_tag: str
    """str - 行動タグ"""
    action_date: str
    """str - 行動日付（YYYY-MM-DD）"""
    action_time: str
    """str - 行動時間（HH:MM）"""
    memo: str
    """str - 行動メモ"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsWorkLogSearchCriteria(TypedDict):
    """
    Summary:
        行動記録一覧の検索条件を保持する辞書型定義。
    Description:
        行動タグおよび日付期間（開始日・終了日）による絞り込み条件を保持します。
        各項目が空文字の場合は該当条件による絞り込みを行いません。
    Example:
        criteria: FwsWorkLogSearchCriteria = {
            "action_tag": "調査",
            "date_from": "2026-12-01",
            "date_to": "2026-12-31",
        }
        # -> {'action_tag': '調査', 'date_from': '2026-12-01', 'date_to': '2026-12-31'}
    """

    action_tag: str
    """str - 絞り込み対象の行動タグ（空文字時は全タグ対象）"""
    date_from: str
    """str - 検索開始日（YYYY-MM-DD、空文字時は下限なし）"""
    date_to: str
    """str - 検索終了日（YYYY-MM-DD、空文字時は上限なし）"""


class FwsWorkLogFormInput(TypedDict):
    """
    Summary:
        登録・編集フォームから取得する行動記録入力値の辞書型定義。
    Description:
        フォームの入力項目（行動タグ・日付・時間・メモ）を Event 層へ受け渡すために使用します。
    Example:
        form_input: FwsWorkLogFormInput = {
            "action_tag": "実装",
            "action_date": "2026-12-30",
            "action_time": "10:15",
            "memo": "検索機能のイベント処理を追加",
        }
        # -> {'action_tag': '実装', 'action_date': '2026-12-30', ...}
    """

    action_tag: str
    """str - 入力された行動タグ"""
    action_date: str
    """str - 入力された行動日付（YYYY-MM-DD）"""
    action_time: str
    """str - 入力された行動時間（HH:MM）"""
    memo: str
    """str - 入力された行動メモ"""


class FwsWorkLogInsertRecord(TypedDict):
    """
    Summary:
        work_logs テーブルへの新規登録用レコード辞書型定義。
    Description:
        INSERT 文に必要な全カラム値を保持します。
    Example:
        record: FwsWorkLogInsertRecord = {
            "log_id": "L20261230093000123_ab12",
            "action_tag": "調査",
            "action_date": "2026-12-30",
            "action_time": "09:30",
            "memo": "ログ出力内容を確認",
            "created_at": "2026-12-30T09:30:00.123",
            "updated_at": "2026-12-30T09:30:00.123",
        }
        # -> {'log_id': 'L20261230093000123_ab12', ...}
    """

    log_id: str
    """str - 行動記録ID"""
    action_tag: str
    """str - 行動タグ"""
    action_date: str
    """str - 行動日付（YYYY-MM-DD）"""
    action_time: str
    """str - 行動時間（HH:MM）"""
    memo: str
    """str - 行動メモ"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsWorkLogUpdateRecord(TypedDict):
    """
    Summary:
        work_logs テーブルの既存レコード更新用辞書型定義。
    Description:
        UPDATE 文で上書き対象となる項目および主キーを保持します。
    Example:
        record: FwsWorkLogUpdateRecord = {
            "log_id": "L20261230093000123_ab12",
            "action_tag": "調査",
            "action_date": "2026-12-30",
            "action_time": "09:45",
            "memo": "原因箇所を特定",
            "updated_at": "2026-12-30T09:50:00.456",
        }
        # -> {'log_id': 'L20261230093000123_ab12', ...}
    """

    log_id: str
    """str - 更新対象の行動記録ID"""
    action_tag: str
    """str - 行動タグ"""
    action_date: str
    """str - 行動日付（YYYY-MM-DD）"""
    action_time: str
    """str - 行動時間（HH:MM）"""
    memo: str
    """str - 行動メモ"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsGlossaryRecord(TypedDict):
    """
    Summary:
        用語集1件分の表示・編集用レコード辞書型定義。
    Description:
        glossary_entries テーブルから取得した未削除レコードの各項目を保持します。
    Example:
        record: FwsGlossaryRecord = {
            "entry_id": "G20261230100000123_ab12",
            "work_category": "障害対応",
            "timing": "一次切り分け",
            "term": "疎通確認",
            "description": "対象機器の ping / traceroute で到達性を確認する作業",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'entry_id': 'G20261230100000123_ab12', 'term': '疎通確認', ...}
    """

    entry_id: str
    """str - 用語レコードID"""
    work_category: str
    """str - 業務カテゴリ"""
    timing: str
    """str - タイミング・利用場面"""
    term: str
    """str - 用語・よく使う言葉"""
    description: str
    """str - 説明・メモ"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsGlossarySearchCriteria(TypedDict):
    """
    Summary:
        用語集一覧の検索条件を保持する辞書型定義。
    Description:
        業務・タイミングの絞り込み条件、およびスペース区切りAND検索用のキーワード文字列を保持します。
    Example:
        criteria: FwsGlossarySearchCriteria = {
            "work_category": "障害対応",
            "timing": "一次切り分け",
            "keyword": "疎通 ping",
        }
        # -> {'work_category': '障害対応', 'timing': '一次切り分け', 'keyword': '疎通 ping'}
    """

    work_category: str
    """str - 絞り込み対象の業務（空文字時は全業務対象）"""
    timing: str
    """str - 絞り込み対象のタイミング（空文字時は全タイミング対象）"""
    keyword: str
    """str - スペース区切りAND検索用のキーワード文字列"""


class FwsGlossaryFormInput(TypedDict):
    """
    Summary:
        用語集登録・編集フォームから取得する入力値の辞書型定義。
    Description:
        業務・タイミング・用語・説明の4項目を Event 層へ受け渡すために使用します。
    Example:
        form_input: FwsGlossaryFormInput = {
            "work_category": "障害対応",
            "timing": "一次切り分け",
            "term": "疎通確認",
            "description": "対象機器への到達性確認",
        }
        # -> {'work_category': '障害対応', 'timing': '一次切り分け', ...}
    """

    work_category: str
    """str - 入力された業務"""
    timing: str
    """str - 入力されたタイミング"""
    term: str
    """str - 入力された用語・よく使う言葉"""
    description: str
    """str - 入力された説明・メモ"""


class FwsGlossaryInsertRecord(TypedDict):
    """
    Summary:
        glossary_entries テーブルへの新規登録用レコード辞書型定義。
    Description:
        INSERT 文に必要な全カラム値を保持します。
    Example:
        record: FwsGlossaryInsertRecord = {
            "entry_id": "G20261230100000123_ab12",
            "work_category": "障害対応",
            "timing": "一次切り分け",
            "term": "疎通確認",
            "description": "対象機器への到達性確認",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'entry_id': 'G20261230100000123_ab12', ...}
    """

    entry_id: str
    """str - 用語レコードID"""
    work_category: str
    """str - 業務"""
    timing: str
    """str - タイミング"""
    term: str
    """str - 用語・よく使う言葉"""
    description: str
    """str - 説明・メモ"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsGlossaryUpdateRecord(TypedDict):
    """
    Summary:
        glossary_entries テーブルの既存レコード更新用辞書型定義。
    Description:
        UPDATE 文で上書き対象となる項目および主キーを保持します。
    Example:
        record: FwsGlossaryUpdateRecord = {
            "entry_id": "G20261230100000123_ab12",
            "work_category": "障害対応",
            "timing": "一次切り分け",
            "term": "疎通確認",
            "description": "更新後の説明",
            "updated_at": "2026-12-30T10:05:00.456",
        }
        # -> {'entry_id': 'G20261230100000123_ab12', ...}
    """

    entry_id: str
    """str - 更新対象の用語レコードID"""
    work_category: str
    """str - 業務"""
    timing: str
    """str - タイミング"""
    term: str
    """str - 用語・よく使う言葉"""
    description: str
    """str - 説明・メモ"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""
#endregion
