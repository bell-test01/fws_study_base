"""
Summary:
    ダイアログスクリプトツールの定数および初期化処理モジュール。
Description:
    アプリケーションバージョン、ツールID、画面タイトル、方向・切替方式・用途区分・
    各種ステータス定義と表示名マップ、セッションJSON識別定数、共通マスタ識別定数、
    メッセージID定数、実行時定数、および共通マスタDB・自アプリDB・ロガー・
    Tkinter例外ハンドラの初期化関数を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_app_paths
from fws_lib.general import fws_common_master
from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_exception_handler
#endregion


#region constants
APP_VERSION: str = "1.0.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0010"
"""str - 共通マスタDB上の自アプリツールID"""

APP_NAME_ENGLISH: str = "fws_dialogue_script"
"""str - アプリケーション英語名称"""

WINDOW_TITLE: str = "FWS ダイアログスクリプト"
"""str - メインウィンドウおよびダイアログのタイトル文字列"""

DATE_FORMAT: str = "%Y-%m-%d"
"""str - 日付入力・保存の標準書式（YYYY-MM-DD）"""

TIME_FORMAT: str = "%H:%M"
"""str - 時間入力・保存の標準書式（HH:MM）"""

MAX_INSERT_DEPTH: int = 5
"""int - 途中差し込み（入れ子展開）の最大階層数"""

WORKSPACE_MODE_TEMPLATE: str = "template"
"""str - 中央・右ペインの台本編集モード識別子"""

WORKSPACE_MODE_SESSION: str = "session"
"""str - 中央・右ペインの実行セッションモード識別子"""

DIRECTION_OUT: str = "out"
"""str - ステップ方向: こちらから実行・発話（→）"""

DIRECTION_IN: str = "in"
"""str - ステップ方向: 相手・システムからの返答・結果（←）"""

DIRECTION_NOTE: str = "note"
"""str - ステップ方向: メモ・補足（◆）"""

DIRECTION_LABELS: dict[str, str] = {
    DIRECTION_OUT: "→ 実行・発話",
    DIRECTION_IN: "← 返答・結果",
    DIRECTION_NOTE: "◆ メモ",
}
"""dict[str, str] - ステップ方向コードと表示ラベルの対応辞書"""

DIRECTION_LABEL_TO_CODE: dict[str, str] = {
    label: code for code, label in DIRECTION_LABELS.items()
}
"""dict[str, str] - ステップ方向表示ラベルとコードの逆引き辞書"""

DIRECTION_ARROWS: dict[str, str] = {
    DIRECTION_OUT: "→",
    DIRECTION_IN: "←",
    DIRECTION_NOTE: "◆",
}
"""dict[str, str] - ステップ方向コードと矢印記号の対応辞書"""

SWITCH_MODE_REPLACE: str = "replace"
"""str - 分岐切替方式: 後続ルート切替（ジャンプ）"""

SWITCH_MODE_INSERT: str = "insert"
"""str - 分岐切替方式: 途中差し込み（戻ってくる）"""

SWITCH_MODE_LABELS: dict[str, str] = {
    SWITCH_MODE_REPLACE: "後続切替（ジャンプ）",
    SWITCH_MODE_INSERT: "途中差込（戻ってくる）",
}
"""dict[str, str] - 分岐切替方式コードと表示ラベルの対応辞書"""

SWITCH_MODE_LABEL_TO_CODE: dict[str, str] = {
    label: code for code, label in SWITCH_MODE_LABELS.items()
}
"""dict[str, str] - 分岐切替方式表示ラベルとコードの逆引き辞書"""

SWITCH_MODE_SHORT_LABELS: dict[str, str] = {
    SWITCH_MODE_REPLACE: "切替",
    SWITCH_MODE_INSERT: "差込",
}
"""dict[str, str] - 分岐切替方式コードと一覧表示用短縮ラベルの対応辞書"""

USAGE_BOTH: str = "both"
"""str - 台本用途区分: 共通（会話・手順の両方）"""

USAGE_TALK: str = "talk"
"""str - 台本用途区分: 会話スクリプト"""

USAGE_RUNBOOK: str = "runbook"
"""str - 台本用途区分: 手順ランブック"""

USAGE_TYPE_LABELS: dict[str, str] = {
    USAGE_BOTH: "共通",
    USAGE_TALK: "会話",
    USAGE_RUNBOOK: "手順",
}
"""dict[str, str] - 台本用途区分コードと表示ラベルの対応辞書"""

USAGE_TYPE_LABEL_TO_CODE: dict[str, str] = {
    label: code for code, label in USAGE_TYPE_LABELS.items()
}
"""dict[str, str] - 台本用途区分表示ラベルとコードの逆引き辞書"""

SESSION_STATUS_IN_PROGRESS: str = "in_progress"
"""str - セッション状態: 進行中"""

SESSION_STATUS_COMPLETED: str = "completed"
"""str - セッション状態: 完了"""

SESSION_STATUS_PAUSED: str = "paused"
"""str - セッション状態: 中断"""

SESSION_STATUS_LABELS: dict[str, str] = {
    SESSION_STATUS_IN_PROGRESS: "進行中",
    SESSION_STATUS_COMPLETED: "完了",
    SESSION_STATUS_PAUSED: "中断",
}
"""dict[str, str] - セッション状態コードと表示ラベルの対応辞書"""

SESSION_STATUS_LABEL_TO_CODE: dict[str, str] = {
    label: code for code, label in SESSION_STATUS_LABELS.items()
}
"""dict[str, str] - セッション状態表示ラベルとコードの逆引き辞書"""

STEP_STATUS_PENDING: str = "pending"
"""str - 実行ステップ状態: 未着手"""

STEP_STATUS_ACTIVE: str = "active"
"""str - 実行ステップ状態: 進行中"""

STEP_STATUS_DONE: str = "done"
"""str - 実行ステップ状態: 完了"""

STEP_STATUS_SKIPPED: str = "skipped"
"""str - 実行ステップ状態: スキップ"""

STEP_STATUS_LABELS: dict[str, str] = {
    STEP_STATUS_PENDING: "未着手",
    STEP_STATUS_ACTIVE: "進行中",
    STEP_STATUS_DONE: "完了",
    STEP_STATUS_SKIPPED: "スキップ",
}
"""dict[str, str] - 実行ステップ状態コードと表示ラベルの対応辞書"""

STEP_STATUS_LABEL_TO_CODE: dict[str, str] = {
    label: code for code, label in STEP_STATUS_LABELS.items()
}
"""dict[str, str] - 実行ステップ状態表示ラベルとコードの逆引き辞書"""

STEP_STATUS_SYMBOLS: dict[str, str] = {
    STEP_STATUS_PENDING: "○",
    STEP_STATUS_ACTIVE: "▶",
    STEP_STATUS_DONE: "✓",
    STEP_STATUS_SKIPPED: "−",
}
"""dict[str, str] - 実行ステップ状態コードと記号の対応辞書"""

ORIGIN_SCRIPT: str = "script"
"""str - 実行ステップ出典種別: 開始台本"""

ORIGIN_MANUAL: str = "manual"
"""str - 実行ステップ出典種別: 手動追加"""

ORIGIN_BRANCH_REPLACE: str = "branch_replace"
"""str - 実行ステップ出典種別: 後続切替（ジャンプ）展開"""

ORIGIN_BRANCH_INSERT: str = "branch_insert"
"""str - 実行ステップ出典種別: 途中差込展開"""

ORIGIN_TYPE_LABELS: dict[str, str] = {
    ORIGIN_SCRIPT: "開始台本",
    ORIGIN_MANUAL: "手動追加",
    ORIGIN_BRANCH_REPLACE: "後続切替",
    ORIGIN_BRANCH_INSERT: "途中差込",
}
"""dict[str, str] - 実行ステップ出典種別コードと表示ラベルの対応辞書"""

SESSION_SECTION_MAIN: str = "main"
"""str - セッションJSON上のメイン画面セクション名"""

SESSION_KEY_WINDOW_WIDTH: str = "window_width"
"""str - セッションJSON上のウィンドウ幅キー"""

SESSION_KEY_WINDOW_HEIGHT: str = "window_height"
"""str - セッションJSON上のウィンドウ高さキー"""

SESSION_KEY_TOPMOST: str = "topmost"
"""str - セッションJSON上の最前面固定フラグキー"""

SESSION_KEY_ALPHA: str = "alpha"
"""str - セッションJSON上の透過度キー"""

SESSION_KEY_DARK_MODE: str = "dark_mode"
"""str - セッションJSON上のダークモードフラグキー"""

SESSION_KEY_FONT_SIZE: str = "font_size"
"""str - セッションJSON上のフォントサイズキー"""

SESSION_KEY_MAIN_SASH_POSITIONS: str = "main_sash_positions"
"""str - セッションJSON上のメイン横3分割サッシュ位置キー"""

SESSION_KEY_LEFT_SASH_POSITIONS: str = "left_vertical_sash_positions"
"""str - セッションJSON上の左ペイン上下分割サッシュ位置キー"""

SESSION_KEY_RIGHT_SASH_POSITIONS: str = "right_vertical_sash_positions"
"""str - セッションJSON上の右ペイン上下分割サッシュ位置キー"""

CODE_GROUP_APP_FONT: str = "APP_FONT"
"""str - アプリ共通フォント設定の固定値グループID"""

CODE_ID_FONT_NAME: str = "FONT_NAME"
"""str - 標準フォント名の固定値ID"""

CODE_ID_FONT_SIZE: str = "FONT_SIZE"
"""str - 標準フォントサイズの固定値ID"""

CODE_GROUP_WINDOW_SETTINGS: str = "GC0001"
"""str - ウィンドウ設定の固定値グループID"""

CODE_ID_DEFAULT_WINDOW_WIDTH: str = "C0001"
"""str - メインウィンドウ初期幅の固定値ID"""

CODE_ID_DEFAULT_WINDOW_HEIGHT: str = "C0002"
"""str - メインウィンドウ初期高さの固定値ID"""

CODE_ID_MIN_WINDOW_WIDTH: str = "C0003"
"""str - メインウィンドウ最小幅の固定値ID"""

CODE_ID_MIN_WINDOW_HEIGHT: str = "C0004"
"""str - メインウィンドウ最小高さの固定値ID"""

CODE_ID_DEFAULT_MAIN_SASH_RATIO_1: str = "C0005"
"""str - 横3分割メインペイン第1サッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_MAIN_SASH_RATIO_2: str = "C0006"
"""str - 横3分割メインペイン第2サッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_LEFT_SASH_RATIO: str = "C0007"
"""str - 左ペイン上下分割初期比率の固定値ID"""

CODE_ID_DEFAULT_RIGHT_SASH_RATIO: str = "C0008"
"""str - 右ペイン上下分割初期比率の固定値ID"""

CODE_GROUP_DEFAULT_CATEGORIES: str = "GC0002"
"""str - 既定カテゴリ候補の固定値グループID"""

# メッセージID定数: 共通待機・リフレッシュ
MSG_INFO_READY: str = "I001"
"""str - ステータスバー初期待機表示メッセージID"""

# メッセージID定数: 台本・ステップ・分岐通知
MSG_INFO_SCRIPT_CREATED: str = "I101"
"""str - 台本新規登録完了通知メッセージID"""

MSG_INFO_SCRIPT_UPDATED: str = "I102"
"""str - 台本更新完了通知メッセージID"""

MSG_INFO_SCRIPT_DUPLICATED: str = "I103"
"""str - 台本複製完了通知メッセージID"""

MSG_INFO_SCRIPT_DELETED: str = "I104"
"""str - 台本削除完了通知メッセージID"""

MSG_INFO_SCRIPT_SEARCH_COUNT: str = "I105"
"""str - 台本検索結果件数通知メッセージID"""

MSG_INFO_SCRIPT_STEP_ADDED: str = "I106"
"""str - 台本ステップ追加完了通知メッセージID"""

MSG_INFO_SCRIPT_STEP_UPDATED: str = "I107"
"""str - 台本ステップ更新完了通知メッセージID"""

MSG_INFO_SCRIPT_STEP_DELETED: str = "I108"
"""str - 台本ステップ削除完了通知メッセージID"""

MSG_INFO_SCRIPT_STEP_REORDERED: str = "I109"
"""str - 台本ステップ順序更新完了通知メッセージID"""

MSG_INFO_BRANCH_CREATED: str = "I110"
"""str - 分岐条件新規登録完了通知メッセージID"""

MSG_INFO_BRANCH_UPDATED: str = "I111"
"""str - 分岐条件更新完了通知メッセージID"""

MSG_INFO_BRANCH_DELETED: str = "I112"
"""str - 分岐条件削除完了通知メッセージID"""

# メッセージID定数: セッション・実行通知
MSG_INFO_SESSION_STARTED: str = "I201"
"""str - 実行セッション開始完了通知メッセージID"""

MSG_INFO_SESSION_BLANK_STARTED: str = "I202"
"""str - 空実行セッション開始完了通知メッセージID"""

MSG_INFO_SESSION_UPDATED: str = "I203"
"""str - 実行セッション更新完了通知メッセージID"""

MSG_INFO_SESSION_DELETED: str = "I204"
"""str - 実行セッション削除完了通知メッセージID"""

MSG_INFO_SESSION_SEARCH_COUNT: str = "I205"
"""str - 実行記録検索結果件数通知メッセージID"""

MSG_INFO_SESSION_STEP_ADDED: str = "I206"
"""str - 実行ステップ追加完了通知メッセージID"""

MSG_INFO_SESSION_STEP_UPDATED: str = "I207"
"""str - 実行ステップ更新完了通知メッセージID"""

MSG_INFO_SESSION_STEP_DELETED: str = "I208"
"""str - 実行ステップ削除完了通知メッセージID"""

MSG_INFO_SESSION_STEP_COMPLETED: str = "I209"
"""str - 実行ステップ完了・前進通知メッセージID"""

MSG_INFO_SESSION_STEP_SKIPPED: str = "I210"
"""str - 実行ステップスキップ・前進通知メッセージID"""

MSG_INFO_BRANCH_REPLACED: str = "I211"
"""str - 後続切替完了通知メッセージID"""

MSG_INFO_BRANCH_INSERTED: str = "I212"
"""str - 途中差込完了通知メッセージID"""

MSG_INFO_TRANSCRIPT_COPIED: str = "I213"
"""str - 実行記録テキストコピー完了通知メッセージID"""

MSG_INFO_REFRESHED: str = "I214"
"""str - 全体リフレッシュ完了通知メッセージID"""

MSG_INFO_SESSION_STEP_REORDERED: str = "I215"
"""str - 実行ステップ順序更新完了通知メッセージID"""

# メッセージID定数: 台本・ステップ・分岐警告
MSG_WARN_SCRIPT_TITLE_REQUIRED: str = "W101"
"""str - 台本名未入力警告メッセージID"""

MSG_WARN_NO_SCRIPT_SELECTED: str = "W102"
"""str - 台本未選択警告メッセージID"""

MSG_WARN_SAVE_SCRIPT_FIRST: str = "W103"
"""str - 未保存台本へのステップ追加警告メッセージID"""

MSG_WARN_NO_STEP_SELECTED: str = "W104"
"""str - ステップ未選択警告メッセージID"""

MSG_WARN_BRANCH_CONDITION_REQUIRED: str = "W105"
"""str - 分岐条件ラベル未入力警告メッセージID"""

MSG_WARN_BRANCH_TARGET_REQUIRED: str = "W106"
"""str - 分岐先台本未選択警告メッセージID"""

MSG_WARN_BRANCH_TARGET_NOT_FOUND: str = "W107"
"""str - 分岐先台本不在警告メッセージID"""

MSG_WARN_NO_BRANCH_SELECTED: str = "W108"
"""str - 分岐条件未選択警告メッセージID"""

MSG_WARN_INVALID_USAGE_TYPE: str = "W109"
"""str - 用途区分不正警告メッセージID"""

MSG_WARN_INVALID_DIRECTION: str = "W110"
"""str - ステップ方向不正警告メッセージID"""

MSG_WARN_INVALID_SWITCH_MODE: str = "W111"
"""str - 切替方式不正警告メッセージID"""

MSG_WARN_SCRIPT_HAS_NO_STEPS: str = "W112"
"""str - ステップ0件台本の実行開始警告メッセージID"""

MSG_WARN_SCRIPT_NOT_FOUND: str = "W113"
"""str - 台本不在警告メッセージID"""

MSG_WARN_STEP_NOT_FOUND: str = "W114"
"""str - 台本ステップ不在警告メッセージID"""

MSG_WARN_BRANCH_NOT_FOUND: str = "W115"
"""str - 台本分岐不在警告メッセージID"""

# メッセージID定数: セッション・実行警告
MSG_WARN_SESSION_TITLE_REQUIRED: str = "W201"
"""str - セッション名未入力警告メッセージID"""

MSG_WARN_NO_SESSION_SELECTED: str = "W202"
"""str - セッション未選択警告メッセージID"""

MSG_WARN_EXECUTED_TIME_INVALID: str = "W203"
"""str - 実施時刻形式不正警告メッセージID"""

MSG_WARN_SESSION_DATE_INVALID: str = "W204"
"""str - セッション日付形式不正警告メッセージID"""

MSG_WARN_SESSION_TIME_INVALID: str = "W205"
"""str - セッション開始時刻形式不正警告メッセージID"""

MSG_WARN_INVALID_SESSION_STATUS: str = "W206"
"""str - セッション状態不正警告メッセージID"""

MSG_WARN_INVALID_STEP_STATUS: str = "W207"
"""str - ステップ状態不正警告メッセージID"""

MSG_WARN_TARGET_SCRIPT_EMPTY: str = "W208"
"""str - 分岐先台本ステップ0件警告メッセージID"""

MSG_WARN_NO_APPLY_BRANCH_SELECTED: str = "W209"
"""str - 分岐適用未選択警告メッセージID"""

MSG_WARN_ADHOC_TARGET_REQUIRED: str = "W210"
"""str - アドホック切替先未選択警告メッセージID"""

MSG_WARN_SESSION_NOT_FOUND: str = "W211"
"""str - セッション不在警告メッセージID"""

MSG_WARN_SESSION_STEP_NOT_FOUND: str = "W212"
"""str - 実行ステップ不在警告メッセージID"""

MSG_WARN_SESSION_BRANCH_NOT_FOUND: str = "W213"
"""str - 実行分岐不在警告メッセージID"""

MSG_WARN_MAX_INSERT_DEPTH: str = "W214"
"""str - 差し込み階層上限警告メッセージID"""

MSG_WARN_EMPTY_TRANSCRIPT: str = "W215"
"""str - 空コピー警告メッセージID"""

# メッセージID定数: 確認
MSG_CONFIRM_DELETE_SCRIPT: str = "Q101"
"""str - 台本削除確認メッセージID"""

MSG_CONFIRM_DELETE_SCRIPT_STEP: str = "Q102"
"""str - 台本ステップ削除確認メッセージID"""

MSG_CONFIRM_DELETE_BRANCH: str = "Q103"
"""str - 分岐条件削除確認メッセージID"""

MSG_CONFIRM_DELETE_SESSION: str = "Q201"
"""str - セッション削除確認メッセージID"""

MSG_CONFIRM_DELETE_SESSION_STEP: str = "Q202"
"""str - 実行ステップ削除確認メッセージID"""

MSG_CONFIRM_REPLACE_RECORDED_STEPS: str = "Q203"
"""str - 後続切替上書き確認メッセージID"""

MSG_CONFIRM_COMPLETE_SESSION: str = "Q204"
"""str - 全ステップ終了後のセッション完了確認メッセージID"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーション各種パス集約オブジェクト（実行時設定）"""

APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーションロガー（実行時設定）"""

APP_FONT_NAME: str
"""str - 標準フォント名（共通マスタから読込）"""

APP_FONT_SIZE: int
"""int - 標準フォントサイズ（共通マスタから読込）"""

DEFAULT_WINDOW_WIDTH: int
"""int - メインウィンドウの初期幅（px）（共通マスタから読込）"""

DEFAULT_WINDOW_HEIGHT: int
"""int - メインウィンドウの初期高さ（px）（共通マスタから読込）"""

MIN_WINDOW_WIDTH: int
"""int - メインウィンドウの最小幅（px）（共通マスタから読込）"""

MIN_WINDOW_HEIGHT: int
"""int - メインウィンドウの最小高さ（px）（共通マスタから読込）"""

DEFAULT_MAIN_SASH_RATIO_1: float
"""float - 横3分割メインペイン第1サッシュ初期比率（共通マスタから読込）"""

DEFAULT_MAIN_SASH_RATIO_2: float
"""float - 横3分割メインペイン第2サッシュ初期比率（共通マスタから読込）"""

DEFAULT_LEFT_SASH_RATIO: float
"""float - 左ペイン上下分割初期比率（共通マスタから読込）"""

DEFAULT_RIGHT_SASH_RATIO: float
"""float - 右ペイン上下分割初期比率（共通マスタから読込）"""

DEFAULT_CATEGORIES: list[str]
"""list[str] - 共通マスタから読み込んだ既定カテゴリ候補一覧"""
#endregion


#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        共通マスタDBおよび自アプリDBを初期化し、実行時定数と各種パス情報を構築します。
    Description:
        FWS_APP_PATHS を生成して fws_common_master.setup_and_initialize() を呼び出し、
        共通マスタDBスキーマ作成、data/init_db.sql 実行（自アプリDBスキーマ＋共通マスタ初期データ投入）、
        およびキャッシュ読込を一括実行します。続けて reload_master_values() で実行時定数を取得し、
        ロガー生成および Tkinter グローバル例外ハンドラ登録を行います。
    Args:
        project_dir: Path - プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリ。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(
            Path("fws_python3_13"),
            Path("fws_python3_13/fws_apps/tkinter/fws_dialogue_script"),
        )
        # -> None（DB初期化・定数読み込み・ロガー生成・例外ハンドラ登録を完了）
    """
    global FWS_APP_PATHS, APP_LOGGER

    FWS_APP_PATHS = fws_app_paths.create_app_paths(project_dir, app_dir, APP_NAME_ENGLISH)
    fws_common_master.setup_and_initialize(
        FWS_APP_PATHS.path_master_common_db,
        FWS_APP_PATHS.dir_app_data / fws_const_lib.FILE_NAME_INIT_DB_SQL,
        APP_TOOL_ID,
        app_db_path=FWS_APP_PATHS.path_app_db_file,
    )
    reload_master_values()
    APP_LOGGER = fws_log.FwsLogger(APP_NAME_ENGLISH, FWS_APP_PATHS.path_app_log_file)
    fws_gui_util_exception_handler.setup_tkinter_exception_handler(
        APP_LOGGER,
        error_dialog_title=WINDOW_TITLE,
    )


def reload_master_values() -> None:
    """
    Summary:
        共通マスタキャッシュからフォント・ウィンドウ設定・既定カテゴリ候補を再読み込みします。
    Description:
        fws_common_master.get_code_value() から実行時設定を取得し、
        モジュールグローバル変数へ反映します。未登録の必須キーがある場合は KeyError を送出します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Raises:
        KeyError - 共通マスタに必須のコードグループまたはコードIDが未登録の場合。
    Example:
        reload_master_values()
        print(DEFAULT_WINDOW_WIDTH)
        # -> 1480
    """
    global APP_FONT_NAME, APP_FONT_SIZE
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
    global MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global DEFAULT_MAIN_SASH_RATIO_1, DEFAULT_MAIN_SASH_RATIO_2
    global DEFAULT_LEFT_SASH_RATIO, DEFAULT_RIGHT_SASH_RATIO
    global DEFAULT_CATEGORIES

    APP_FONT_NAME = fws_common_master.get_code_value(
        CODE_GROUP_APP_FONT,
        CODE_ID_FONT_NAME,
    )
    APP_FONT_SIZE = fws_common_master.get_code_value(
        CODE_GROUP_APP_FONT,
        CODE_ID_FONT_SIZE,
    )
    DEFAULT_WINDOW_WIDTH = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_WINDOW_WIDTH,
    )
    DEFAULT_WINDOW_HEIGHT = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_WINDOW_HEIGHT,
    )
    MIN_WINDOW_WIDTH = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_MIN_WINDOW_WIDTH,
    )
    MIN_WINDOW_HEIGHT = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_MIN_WINDOW_HEIGHT,
    )
    DEFAULT_MAIN_SASH_RATIO_1 = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_MAIN_SASH_RATIO_1,
    )
    DEFAULT_MAIN_SASH_RATIO_2 = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_MAIN_SASH_RATIO_2,
    )
    DEFAULT_LEFT_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_LEFT_SASH_RATIO,
    )
    DEFAULT_RIGHT_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_RIGHT_SASH_RATIO,
    )
    category_map: dict[Any, str] = fws_common_master.get_code_value(CODE_GROUP_DEFAULT_CATEGORIES)
    DEFAULT_CATEGORIES = [str(cat) for cat in category_map.keys() if str(cat).strip()]


def get_message(
    message_id: str,
    params: list[Any] | tuple[Any, ...] | None = None,
) -> str:
    """
    Summary:
        共通マスタDBからメッセージIDに対応する表示文字列を取得します。
    Description:
        fws_common_master.get_message() へ委譲してメッセージ解決およびプレースホルダー置換を行います。
    Args:
        message_id: str - 取得対象のメッセージID。
        params: list[Any] | tuple[Any, ...] | None - プレースホルダー置換パラメータ列。既定値は None。
    Returns:
        str - 解決済みのメッセージ文字列。
    Example:
        msg = get_message(MSG_INFO_SCRIPT_SEARCH_COUNT, [3])
        # -> '台本検索結果: 3件'
    """
    return fws_common_master.get_message(message_id, params)
#endregion
