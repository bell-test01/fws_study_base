"""
Summary:
    ダイアログスクリプトツールの TypedDict 型定義モジュール。
Description:
    DAO・Business・View・Event 層間で受け渡す台本、台本ステップ、台本分岐、
    実行セッション、実行ステップ、実行ステップ分岐スナップショットのデータ構造を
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
class FwsScriptRecord(TypedDict):
    """
    Summary:
        台本1件分の表示・編集用レコード辞書型定義。
    Description:
        dialogue_scripts テーブルから取得した未削除レコードおよび配下ステップ件数を保持します。
    Example:
        record: FwsScriptRecord = {
            "script_id": "SC20261230100000123_ab12",
            "category": "障害対応",
            "usage_type": "both",
            "title": "一次切り分け手順",
            "description": "障害受付時の基本確認フロー",
            "step_count": 4,
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'script_id': 'SC...', 'title': '一次切り分け手順', ...}
    """

    script_id: str
    """str - 台本ID"""
    category: str
    """str - カテゴリ"""
    usage_type: str
    """str - 用途区分（both / talk / runbook）"""
    title: str
    """str - 台本名"""
    description: str
    """str - 説明・メモ"""
    step_count: int
    """int - 未削除ステップ件数"""
    created_at: str
    """str - 作成日時（ISO 8601 形式）"""
    updated_at: str
    """str - 更新日時（ISO 8601 形式）"""


class FwsScriptSearchCriteria(TypedDict):
    """
    Summary:
        台本一覧の検索条件辞書型定義。
    Description:
        カテゴリ絞り込みおよび半角・全角スペース区切りAND検索用キーワードを保持します。
    Example:
        criteria: FwsScriptSearchCriteria = {"category": "障害対応", "keyword": "一次 切り分け"}
        # -> {'category': '障害対応', 'keyword': '一次 切り分け'}
    """

    category: str
    """str - 絞り込み対象カテゴリ（空文字時は全カテゴリ）"""
    keyword: str
    """str - スペース区切りAND検索用キーワード"""


class FwsScriptFormInput(TypedDict):
    """
    Summary:
        台本ヘッダ登録・編集フォーム入力値の辞書型定義。
    Example:
        form_input: FwsScriptFormInput = {
            "category": "障害対応",
            "usage_type": "both",
            "title": "一次切り分け手順",
            "description": "確認用",
        }
        # -> {'category': '障害対応', 'usage_type': 'both', ...}
    """

    category: str
    """str - カテゴリ"""
    usage_type: str
    """str - 用途区分（both / talk / runbook）"""
    title: str
    """str - 台本名"""
    description: str
    """str - 説明"""


class FwsScriptInsertRecord(TypedDict):
    """
    Summary:
        dialogue_scripts テーブル新規登録用レコード辞書型定義。
    Example:
        record: FwsScriptInsertRecord = {
            "script_id": "SC20261230100000123_ab12",
            "category": "障害対応",
            "usage_type": "both",
            "title": "一次切り分け手順",
            "description": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'script_id': 'SC...', ...}
    """

    script_id: str
    """str - 台本ID"""
    category: str
    """str - カテゴリ"""
    usage_type: str
    """str - 用途区分"""
    title: str
    """str - 台本名"""
    description: str
    """str - 説明"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptUpdateRecord(TypedDict):
    """
    Summary:
        dialogue_scripts テーブル更新用レコード辞書型定義。
    Example:
        record: FwsScriptUpdateRecord = {
            "script_id": "SC20261230100000123_ab12",
            "category": "障害対応",
            "usage_type": "both",
            "title": "一次切り分け手順（改）",
            "description": "",
            "updated_at": "2026-12-30T10:05:00.000",
        }
        # -> {'script_id': 'SC...', ...}
    """

    script_id: str
    """str - 台本ID"""
    category: str
    """str - カテゴリ"""
    usage_type: str
    """str - 用途区分"""
    title: str
    """str - 台本名"""
    description: str
    """str - 説明"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptStepRecord(TypedDict):
    """
    Summary:
        台本ステップ1件分の表示・編集用レコード辞書型定義。
    Description:
        dialogue_script_steps レコードに加え、一覧表示用の分岐件数・分岐サマリを保持します。
    Example:
        step: FwsScriptStepRecord = {
            "step_id": "ST20261230100000123_ab12",
            "script_id": "SC20261230100000123_ab12",
            "step_order": 1,
            "direction": "out",
            "summary": "受付挨拶",
            "content": "お電話ありがとうございます。",
            "note": "",
            "branch_count": 0,
            "branch_summary": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'step_id': 'ST...', 'direction': 'out', ...}
    """

    step_id: str
    """str - 台本ステップID"""
    script_id: str
    """str - 所属台本ID"""
    step_order: int
    """int - 表示順序（1始まり）"""
    direction: str
    """str - 方向（out / in / note）"""
    summary: str
    """str - 見出し（任意1行）"""
    content: str
    """str - 本文"""
    note: str
    """str - 補足メモ"""
    branch_count: int
    """int - 配下の未削除分岐条件件数"""
    branch_summary: str
    """str - 一覧表示用の分岐条件サマリ文字列"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptStepFormInput(TypedDict):
    """
    Summary:
        台本ステップ詳細編集フォーム入力値の辞書型定義。
    Example:
        form_input: FwsScriptStepFormInput = {
            "direction": "in",
            "summary": "疎通結果確認",
            "content": "ping が通るか回答をもらう",
            "note": "",
        }
        # -> {'direction': 'in', ...}
    """

    direction: str
    """str - 方向（out / in / note）"""
    summary: str
    """str - 見出し"""
    content: str
    """str - 本文"""
    note: str
    """str - 補足メモ"""


class FwsScriptStepInsertRecord(TypedDict):
    """
    Summary:
        dialogue_script_steps テーブル新規登録用レコード辞書型定義。
    Example:
        record: FwsScriptStepInsertRecord = {
            "step_id": "ST20261230100000123_ab12",
            "script_id": "SC20261230100000123_ab12",
            "step_order": 1,
            "direction": "out",
            "summary": "",
            "content": "",
            "note": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'step_id': 'ST...', ...}
    """

    step_id: str
    """str - 台本ステップID"""
    script_id: str
    """str - 所属台本ID"""
    step_order: int
    """int - 挿入先表示順序"""
    direction: str
    """str - 方向"""
    summary: str
    """str - 見出し"""
    content: str
    """str - 本文"""
    note: str
    """str - 補足メモ"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptStepUpdateRecord(TypedDict):
    """
    Summary:
        dialogue_script_steps テーブル更新用レコード辞書型定義。
    Example:
        record: FwsScriptStepUpdateRecord = {
            "step_id": "ST20261230100000123_ab12",
            "direction": "out",
            "summary": "更新見出し",
            "content": "更新本文",
            "note": "",
            "updated_at": "2026-12-30T10:05:00.000",
        }
        # -> {'step_id': 'ST...', ...}
    """

    step_id: str
    """str - 台本ステップID"""
    direction: str
    """str - 方向"""
    summary: str
    """str - 見出し"""
    content: str
    """str - 本文"""
    note: str
    """str - 補足メモ"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptBranchRecord(TypedDict):
    """
    Summary:
        台本ステップ分岐条件1件分の表示・編集用レコード辞書型定義。
    Example:
        branch: FwsScriptBranchRecord = {
            "branch_id": "BR20261230100000123_ab12",
            "script_id": "SC1",
            "step_id": "ST1",
            "display_order": 1,
            "condition_label": "NG",
            "switch_mode": "insert",
            "target_script_id": "SC2",
            "target_script_title": "例外対応フロー",
            "memo": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'branch_id': 'BR...', 'condition_label': 'NG', ...}
    """

    branch_id: str
    """str - 分岐条件ID"""
    script_id: str
    """str - 所属台本ID"""
    step_id: str
    """str - 所属ステップID"""
    display_order: int
    """int - 表示順序（1始まり）"""
    condition_label: str
    """str - 分岐条件ラベル"""
    switch_mode: str
    """str - 切替方式（replace / insert）"""
    target_script_id: str
    """str - 切替先台本ID"""
    target_script_title: str
    """str - 切替先台本名（LEFT JOIN解決値）"""
    memo: str
    """str - 補足メモ"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptBranchFormInput(TypedDict):
    """
    Summary:
        台本分岐条件フォーム入力値の辞書型定義。
    Example:
        form_input: FwsScriptBranchFormInput = {
            "condition_label": "NG",
            "switch_mode": "replace",
            "target_script_id": "SC2",
            "memo": "不通時は別ルート",
        }
        # -> {'condition_label': 'NG', ...}
    """

    condition_label: str
    """str - 分岐条件ラベル"""
    switch_mode: str
    """str - 切替方式（replace / insert）"""
    target_script_id: str
    """str - 切替先台本ID"""
    memo: str
    """str - 補足メモ"""


class FwsScriptBranchInsertRecord(TypedDict):
    """
    Summary:
        dialogue_script_branches テーブル新規登録用レコード辞書型定義。
    Example:
        record: FwsScriptBranchInsertRecord = {
            "branch_id": "BR1",
            "script_id": "SC1",
            "step_id": "ST1",
            "display_order": 1,
            "condition_label": "NG",
            "switch_mode": "insert",
            "target_script_id": "SC2",
            "memo": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'branch_id': 'BR1', ...}
    """

    branch_id: str
    """str - 分岐条件ID"""
    script_id: str
    """str - 所属台本ID"""
    step_id: str
    """str - 所属ステップID"""
    display_order: int
    """int - 表示順序"""
    condition_label: str
    """str - 分岐条件ラベル"""
    switch_mode: str
    """str - 切替方式"""
    target_script_id: str
    """str - 切替先台本ID"""
    memo: str
    """str - 補足メモ"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsScriptBranchUpdateRecord(TypedDict):
    """
    Summary:
        dialogue_script_branches テーブル更新用レコード辞書型定義。
    Example:
        record: FwsScriptBranchUpdateRecord = {
            "branch_id": "BR1",
            "condition_label": "折り返し",
            "switch_mode": "insert",
            "target_script_id": "SC2",
            "memo": "",
            "updated_at": "2026-12-30T10:05:00.000",
        }
        # -> {'branch_id': 'BR1', ...}
    """

    branch_id: str
    """str - 分岐条件ID"""
    condition_label: str
    """str - 分岐条件ラベル"""
    switch_mode: str
    """str - 切替方式"""
    target_script_id: str
    """str - 切替先台本ID"""
    memo: str
    """str - 補足メモ"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionRecord(TypedDict):
    """
    Summary:
        実行セッション1件分の表示・編集用レコード辞書型定義。
    Example:
        session: FwsSessionRecord = {
            "session_id": "SS20261230100000123_ab12",
            "root_script_id": "SC1",
            "root_script_title": "一次切り分け手順",
            "title": "一次切り分け手順 (10:00)",
            "category": "障害対応",
            "session_date": "2026-12-30",
            "session_time": "10:00",
            "status": "in_progress",
            "memo": "",
            "step_count": 4,
            "done_count": 1,
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'session_id': 'SS...', 'status': 'in_progress', ...}
    """

    session_id: str
    """str - 実行セッションID"""
    root_script_id: str
    """str - 開始元台本ID（空開始時は空文字）"""
    root_script_title: str
    """str - 開始元台本名（スナップショット）"""
    title: str
    """str - セッション名"""
    category: str
    """str - カテゴリ"""
    session_date: str
    """str - 実施日付（YYYY-MM-DD）"""
    session_time: str
    """str - 開始時刻（HH:MM）"""
    status: str
    """str - 状態（in_progress / completed / paused）"""
    memo: str
    """str - セッションメモ"""
    step_count: int
    """int - 未削除ステップ総件数"""
    done_count: int
    """int - 完了またはスキップ済みステップ件数"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionSearchCriteria(TypedDict):
    """
    Summary:
        実行セッション一覧の検索条件辞書型定義。
    Example:
        criteria: FwsSessionSearchCriteria = {"status": "in_progress", "keyword": "障害"}
        # -> {'status': 'in_progress', 'keyword': '障害'}
    """

    status: str
    """str - 絞り込み状態（空文字時は全状態）"""
    keyword: str
    """str - スペース区切りAND検索用キーワード"""


class FwsSessionFormInput(TypedDict):
    """
    Summary:
        実行セッションヘッダ編集フォーム入力値の辞書型定義。
    Example:
        form_input: FwsSessionFormInput = {
            "title": "障害対応 #101",
            "category": "障害対応",
            "status": "in_progress",
            "memo": "",
        }
        # -> {'title': '障害対応 #101', ...}
    """

    title: str
    """str - セッション名"""
    category: str
    """str - カテゴリ"""
    status: str
    """str - 状態（in_progress / completed / paused）"""
    memo: str
    """str - セッションメモ"""


class FwsSessionInsertRecord(TypedDict):
    """
    Summary:
        dialogue_sessions テーブル新規登録用レコード辞書型定義。
    Example:
        record: FwsSessionInsertRecord = {
            "session_id": "SS1",
            "root_script_id": "SC1",
            "root_script_title": "一次切り分け手順",
            "title": "一次切り分け手順 (10:00)",
            "category": "障害対応",
            "session_date": "2026-12-30",
            "session_time": "10:00",
            "status": "in_progress",
            "memo": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'session_id': 'SS1', ...}
    """

    session_id: str
    """str - 実行セッションID"""
    root_script_id: str
    """str - 開始元台本ID"""
    root_script_title: str
    """str - 開始元台本名"""
    title: str
    """str - セッション名"""
    category: str
    """str - カテゴリ"""
    session_date: str
    """str - 実施日付（YYYY-MM-DD）"""
    session_time: str
    """str - 開始時刻（HH:MM）"""
    status: str
    """str - 状態"""
    memo: str
    """str - メモ"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionUpdateRecord(TypedDict):
    """
    Summary:
        dialogue_sessions テーブル更新用レコード辞書型定義。
    Example:
        record: FwsSessionUpdateRecord = {
            "session_id": "SS1",
            "title": "障害対応 #101",
            "category": "障害対応",
            "status": "completed",
            "memo": "",
            "updated_at": "2026-12-30T11:00:00.000",
        }
        # -> {'session_id': 'SS1', ...}
    """

    session_id: str
    """str - 実行セッションID"""
    title: str
    """str - セッション名"""
    category: str
    """str - カテゴリ"""
    status: str
    """str - 状態"""
    memo: str
    """str - メモ"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionStepRecord(TypedDict):
    """
    Summary:
        実行セッションステップ1件分の表示・編集用レコード辞書型定義。
    Example:
        step: FwsSessionStepRecord = {
            "session_step_id": "SR1",
            "session_id": "SS1",
            "step_order": 1,
            "depth": 0,
            "direction": "out",
            "summary": "挨拶",
            "content": "お電話ありがとうございます。",
            "actual_response": "",
            "step_status": "active",
            "executed_time": "",
            "origin_type": "script",
            "source_script_id": "SC1",
            "source_script_title": "一次切り分け手順",
            "source_step_id": "ST1",
            "applied_branch_label": "",
            "applied_switch_mode": "",
            "applied_target_script_id": "",
            "applied_target_script_title": "",
            "branch_count": 0,
            "branch_summary": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'session_step_id': 'SR1', ...}
    """

    session_step_id: str
    """str - 実行ステップID"""
    session_id: str
    """str - 所属セッションID"""
    step_order: int
    """int - 表示順序（1始まり）"""
    depth: int
    """int - 途中差し込み階層（0=本筋）"""
    direction: str
    """str - 方向（out / in / note）"""
    summary: str
    """str - 見出し"""
    content: str
    """str - スクリプト本文"""
    actual_response: str
    """str - 実際の返答・結果メモ"""
    step_status: str
    """str - ステップ状態（pending / active / done / skipped）"""
    executed_time: str
    """str - 実施時刻（HH:MM または空文字）"""
    origin_type: str
    """str - 出典種別（script / manual / branch_replace / branch_insert）"""
    source_script_id: str
    """str - 出典台本ID"""
    source_script_title: str
    """str - 出典台本名"""
    source_step_id: str
    """str - 出典台本ステップID"""
    applied_branch_label: str
    """str - 適用済み分岐条件ラベル"""
    applied_switch_mode: str
    """str - 適用済み切替方式（'' / replace / insert）"""
    applied_target_script_id: str
    """str - 適用済み切替先台本ID"""
    applied_target_script_title: str
    """str - 適用済み切替先台本名"""
    branch_count: int
    """int - 定義済み分岐スナップショット件数"""
    branch_summary: str
    """str - 分岐候補サマリ文字列"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionStepFormInput(TypedDict):
    """
    Summary:
        実行ステップ詳細編集フォーム入力値の辞書型定義。
    Example:
        form_input: FwsSessionStepFormInput = {
            "direction": "in",
            "summary": "疎通結果",
            "content": "ping結果を確認",
            "actual_response": "タイムアウト発生",
            "step_status": "done",
            "executed_time": "10:15",
        }
        # -> {'direction': 'in', 'step_status': 'done', ...}
    """

    direction: str
    """str - 方向（out / in / note）"""
    summary: str
    """str - 見出し"""
    content: str
    """str - スクリプト本文"""
    actual_response: str
    """str - 実際の返答・結果メモ"""
    step_status: str
    """str - ステップ状態（pending / active / done / skipped）"""
    executed_time: str
    """str - 実施時刻（HH:MM または空文字）"""


class FwsSessionStepInsertRecord(TypedDict):
    """
    Summary:
        dialogue_session_steps テーブル新規登録用レコード辞書型定義。
    Example:
        record: FwsSessionStepInsertRecord = {
            "session_step_id": "SR1",
            "session_id": "SS1",
            "step_order": 1,
            "depth": 0,
            "direction": "out",
            "summary": "",
            "content": "",
            "actual_response": "",
            "step_status": "active",
            "executed_time": "",
            "origin_type": "script",
            "source_script_id": "SC1",
            "source_script_title": "一次切り分け手順",
            "source_step_id": "ST1",
            "applied_branch_label": "",
            "applied_switch_mode": "",
            "applied_target_script_id": "",
            "applied_target_script_title": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'session_step_id': 'SR1', ...}
    """

    session_step_id: str
    """str - 実行ステップID"""
    session_id: str
    """str - 所属セッションID"""
    step_order: int
    """int - 表示順序"""
    depth: int
    """int - 階層"""
    direction: str
    """str - 方向"""
    summary: str
    """str - 見出し"""
    content: str
    """str - 本文"""
    actual_response: str
    """str - 実際の返答・結果"""
    step_status: str
    """str - ステップ状態"""
    executed_time: str
    """str - 実施時刻"""
    origin_type: str
    """str - 出典種別"""
    source_script_id: str
    """str - 出典台本ID"""
    source_script_title: str
    """str - 出典台本名"""
    source_step_id: str
    """str - 出典台本ステップID"""
    applied_branch_label: str
    """str - 適用済み分岐条件ラベル"""
    applied_switch_mode: str
    """str - 適用済み切替方式"""
    applied_target_script_id: str
    """str - 適用済み切替先台本ID"""
    applied_target_script_title: str
    """str - 適用済み切替先台本名"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionStepUpdateRecord(TypedDict):
    """
    Summary:
        dialogue_session_steps テーブル更新用レコード辞書型定義。
    Example:
        record: FwsSessionStepUpdateRecord = {
            "session_step_id": "SR1",
            "direction": "in",
            "summary": "疎通結果",
            "content": "ping結果を確認",
            "actual_response": "OK",
            "step_status": "done",
            "executed_time": "10:15",
            "updated_at": "2026-12-30T10:15:00.000",
        }
        # -> {'session_step_id': 'SR1', ...}
    """

    session_step_id: str
    """str - 実行ステップID"""
    direction: str
    """str - 方向"""
    summary: str
    """str - 見出し"""
    content: str
    """str - 本文"""
    actual_response: str
    """str - 実際の返答・結果"""
    step_status: str
    """str - ステップ状態"""
    executed_time: str
    """str - 実施時刻"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionBranchRecord(TypedDict):
    """
    Summary:
        実行ステップ分岐条件スナップショット1件分の辞書型定義。
    Example:
        branch: FwsSessionBranchRecord = {
            "session_branch_id": "SB1",
            "session_id": "SS1",
            "session_step_id": "SR1",
            "display_order": 1,
            "condition_label": "NG",
            "switch_mode": "insert",
            "target_script_id": "SC2",
            "target_script_title": "例外対応フロー",
            "memo": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'session_branch_id': 'SB1', ...}
    """

    session_branch_id: str
    """str - 実行分岐条件ID"""
    session_id: str
    """str - 所属セッションID"""
    session_step_id: str
    """str - 所属実行ステップID"""
    display_order: int
    """int - 表示順序"""
    condition_label: str
    """str - 分岐条件ラベル"""
    switch_mode: str
    """str - 切替方式（replace / insert）"""
    target_script_id: str
    """str - 切替先台本ID"""
    target_script_title: str
    """str - 切替先台本名（スナップショット）"""
    memo: str
    """str - 補足メモ"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""


class FwsSessionBranchInsertRecord(TypedDict):
    """
    Summary:
        dialogue_session_step_branches テーブル新規登録用レコード辞書型定義。
    Example:
        record: FwsSessionBranchInsertRecord = {
            "session_branch_id": "SB1",
            "session_id": "SS1",
            "session_step_id": "SR1",
            "display_order": 1,
            "condition_label": "NG",
            "switch_mode": "insert",
            "target_script_id": "SC2",
            "target_script_title": "例外対応フロー",
            "memo": "",
            "created_at": "2026-12-30T10:00:00.123",
            "updated_at": "2026-12-30T10:00:00.123",
        }
        # -> {'session_branch_id': 'SB1', ...}
    """

    session_branch_id: str
    """str - 実行分岐条件ID"""
    session_id: str
    """str - 所属セッションID"""
    session_step_id: str
    """str - 所属実行ステップID"""
    display_order: int
    """int - 表示順序"""
    condition_label: str
    """str - 分岐条件ラベル"""
    switch_mode: str
    """str - 切替方式"""
    target_script_id: str
    """str - 切替先台本ID"""
    target_script_title: str
    """str - 切替先台本名"""
    memo: str
    """str - 補足メモ"""
    created_at: str
    """str - 作成日時"""
    updated_at: str
    """str - 更新日時"""
#endregion
