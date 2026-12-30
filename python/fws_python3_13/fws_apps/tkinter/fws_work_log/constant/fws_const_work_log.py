"""
Summary:
    行動記録ツールの定数および初期化処理モジュール。
Description:
    アプリケーションバージョン、ツールID、画面タイトル、セッションJSON識別定数、
    共通マスタ識別定数、メッセージID定数、および共通マスタDBから読み込む実行時定数の定義と、
    共通マスタDB・自アプリDB・パス情報・ロガー・Tkinter例外ハンドラの初期化関数を提供します。
Attachment:
    なし
Version:
    1.2.0.0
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
APP_VERSION: str = "1.2.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0009"
"""str - 共通マスタDB上の自アプリツールID"""

APP_NAME_ENGLISH: str = "fws_work_log"
"""str - アプリケーション英語名称"""

WINDOW_TITLE: str = "FWS 行動記録ツール"
"""str - メインウィンドウおよびダイアログのタイトル文字列"""

DATE_FORMAT: str = "%Y-%m-%d"
"""str - 日付入力・保存の標準書式（YYYY-MM-DD）"""

TIME_FORMAT: str = "%H:%M"
"""str - 時間入力・保存の標準書式（HH:MM）"""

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
"""str - セッションJSON上のメイン横2分割サッシュ位置キー"""

SESSION_KEY_WORK_LOG_SASH_POSITIONS: str = "work_log_vertical_sash_positions"
"""str - セッションJSON上の左ペイン行動記録上下分割サッシュ位置キー"""

SESSION_KEY_GLOSSARY_SASH_POSITIONS: str = "glossary_vertical_sash_positions"
"""str - セッションJSON上の右ペイン用語集上下分割サッシュ位置キー"""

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

CODE_ID_DEFAULT_MAIN_SASH_RATIO: str = "C0008"
"""str - 横2分割メインペインサッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_WORK_LOG_SASH_RATIO: str = "C0009"
"""str - 左ペイン行動記録上下分割初期比率の固定値ID"""

CODE_ID_DEFAULT_GLOSSARY_SASH_RATIO: str = "C0007"
"""str - 右ペイン用語集上下分割初期比率の固定値ID"""

CODE_GROUP_DEFAULT_ACTION_TAGS: str = "GC0002"
"""str - 既定の行動タグ候補の固定値グループID"""

MSG_INFO_READY: str = "I001"
"""str - ステータスバー初期待機表示メッセージID"""

MSG_INFO_CREATED: str = "I101"
"""str - 行動記録新規登録完了通知メッセージID"""

MSG_INFO_UPDATED: str = "I102"
"""str - 行動記録更新完了通知メッセージID"""

MSG_INFO_DELETED: str = "I103"
"""str - 行動記録削除完了通知メッセージID"""

MSG_INFO_REFRESHED: str = "I104"
"""str - 全体リフレッシュ完了通知メッセージID"""

MSG_INFO_SEARCH_COUNT: str = "I105"
"""str - 検索結果件数通知メッセージID"""

MSG_WARN_TAG_REQUIRED: str = "W101"
"""str - 保存時の行動タグ未入力警告メッセージID"""

MSG_WARN_DATE_INVALID: str = "W102"
"""str - 保存時の日付形式不正警告メッセージID"""

MSG_WARN_TIME_INVALID: str = "W103"
"""str - 保存時の時間形式不正警告メッセージID"""

MSG_WARN_SEARCH_DATE_FROM_INVALID: str = "W104"
"""str - 検索開始日の日付形式不正警告メッセージID"""

MSG_WARN_SEARCH_DATE_TO_INVALID: str = "W105"
"""str - 検索終了日の日付形式不正警告メッセージID"""

MSG_WARN_SEARCH_DATE_RANGE_INVALID: str = "W106"
"""str - 検索日付範囲の逆転警告メッセージID"""

MSG_WARN_NO_DELETE_TARGET: str = "W107"
"""str - 削除対象未選択警告メッセージID"""

MSG_CONFIRM_DELETE_WORK_LOG: str = "Q101"
"""str - 行動記録の削除確認メッセージID"""

MSG_INFO_GLOSSARY_CREATED: str = "I201"
"""str - 用語新規登録完了通知メッセージID"""

MSG_INFO_GLOSSARY_UPDATED: str = "I202"
"""str - 用語更新完了通知メッセージID"""

MSG_INFO_GLOSSARY_DELETED: str = "I203"
"""str - 用語削除完了通知メッセージID"""

MSG_INFO_GLOSSARY_SEARCH_COUNT: str = "I204"
"""str - 用語検索結果件数通知メッセージID"""

MSG_WARN_GLOSSARY_TERM_REQUIRED: str = "W201"
"""str - 用語保存時の必須未入力警告メッセージID"""

MSG_WARN_GLOSSARY_NO_DELETE_TARGET: str = "W202"
"""str - 用語削除時の対象未選択警告メッセージID"""

MSG_CONFIRM_DELETE_GLOSSARY: str = "Q201"
"""str - 用語の削除確認メッセージID"""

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

DEFAULT_MAIN_SASH_RATIO: float
"""float - 横2分割メインペインサッシュ初期比率（共通マスタから読込）"""

DEFAULT_WORK_LOG_SASH_RATIO: float
"""float - 左ペイン行動記録上下分割初期比率（共通マスタから読込）"""

DEFAULT_GLOSSARY_SASH_RATIO: float
"""float - 右ペイン用語集上下分割初期比率（共通マスタから読込）"""

DEFAULT_ACTION_TAGS: list[str]
"""list[str] - 共通マスタから読み込んだ既定の行動タグ候補一覧"""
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
            Path("fws_python3_13/fws_apps/tkinter/fws_work_log"),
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
        共通マスタキャッシュからフォント・ウィンドウ設定・既定行動タグ候補を再読み込みします。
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
        # -> 1400
    """
    global APP_FONT_NAME, APP_FONT_SIZE
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
    global MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global DEFAULT_MAIN_SASH_RATIO, DEFAULT_WORK_LOG_SASH_RATIO
    global DEFAULT_GLOSSARY_SASH_RATIO, DEFAULT_ACTION_TAGS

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
    DEFAULT_MAIN_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_MAIN_SASH_RATIO,
    )
    DEFAULT_WORK_LOG_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_WORK_LOG_SASH_RATIO,
    )
    DEFAULT_GLOSSARY_SASH_RATIO = fws_common_master.get_code_value(
        CODE_GROUP_WINDOW_SETTINGS,
        CODE_ID_DEFAULT_GLOSSARY_SASH_RATIO,
    )
    tag_map: dict[Any, str] = fws_common_master.get_code_value(CODE_GROUP_DEFAULT_ACTION_TAGS)
    DEFAULT_ACTION_TAGS = [str(tag) for tag in tag_map.keys() if str(tag).strip()]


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
        msg = get_message(MSG_INFO_SEARCH_COUNT, [5])
        # -> '検索結果: 5件'
    """
    return fws_common_master.get_message(message_id, params)
#endregion
