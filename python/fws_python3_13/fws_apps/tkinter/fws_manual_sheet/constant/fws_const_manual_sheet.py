"""
Summary:
    手順書シート管理アプリケーションの共通定数およびパス初期化モジュール。
Description:
    アプリケーション名称、バージョン、ウィンドウサイズ定数、セッション既定値、
    シート種別定数、方眼紙グリッド既定サイズ、履歴上限、および実行時初期化（パス・ロガー・イベント例外ハンドラ）を提供します。
Attachment:
    なし
Version:
    0.5.0.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.general import fws_app_paths
from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_event_exception
#endregion

#region constants
APP_VERSION: str = "0.5.0.0"
"""str - アプリケーションバージョン"""
APP_NAME_ENGLISH: str = "fws_manual_sheet"
"""str - アプリケーション英語名称"""
APP_NAME_JP: str = "手順書シート管理"
"""str - アプリケーション日本語名称"""
FILE_NAME_INIT_DB_SQL: str = "init_db.sql"
"""str - データベース初期化SQLファイル名"""
DEFAULT_WINDOW_WIDTH: int = 1120
"""int - メインウィンドウの既定幅（ピクセル）"""
DEFAULT_WINDOW_HEIGHT: int = 720
"""int - メインウィンドウの既定高さ（ピクセル）"""
MIN_WINDOW_WIDTH: int = 800
"""int - メインウィンドウの最小幅（ピクセル）"""
MIN_WINDOW_HEIGHT: int = 520
"""int - メインウィンドウの最小高さ（ピクセル）"""
DEFAULT_SESSION: dict[str, Any] = {
    "window_width": DEFAULT_WINDOW_WIDTH,
    "window_height": DEFAULT_WINDOW_HEIGHT,
}
"""dict[str, Any] - セッション設定ファイルの既定値"""
SHEET_TYPE_ALL: str = "ALL"
"""str - シート種別フィルタ定数（すべて）"""
SHEET_TYPE_TEMPLATE: str = "TEMPLATE"
"""str - シート種別定数（原本）"""
SHEET_TYPE_EXECUTION: str = "EXECUTION"
"""str - シート種別定数（実行記録）"""
SHEET_TYPE_LABELS: dict[str, str] = {
    SHEET_TYPE_ALL: "すべて",
    SHEET_TYPE_TEMPLATE: "原本",
    SHEET_TYPE_EXECUTION: "実行記録",
}
"""dict[str, str] - シート種別コードと表示名の対応辞書"""
DEFAULT_ROW_COUNT: int = 40
"""int - 方眼紙シートの初期行数"""
DEFAULT_COL_COUNT: int = 20
"""int - 方眼紙シートの初期列数"""
ROW_HEADER_WIDTH: int = 58
"""int - 折り畳みトグル表示領域を含む行番号ヘッダ列の幅（ピクセル）"""
COL_HEADER_HEIGHT: int = 24
"""int - 列ヘッダ行の高さ（ピクセル）"""
DEFAULT_CELL_WIDTH: int = 140
"""int - 方眼紙セルの標準幅（ピクセル）"""
MIN_CELL_WIDTH: int = 30
"""int - 方眼紙セルの最小幅（ピクセル）"""
DEFAULT_CELL_HEIGHT: int = 28
"""int - 方眼紙セルの標準高さ（ピクセル）"""
MAX_UNDO_HISTORY: int = 50
"""int - シート編集操作の Undo / Redo 履歴保持上限件数"""
APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - 解決済みアプリケーションパス集約オブジェクト"""
APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーション共通ロガーインスタンス"""
APP_EVENT_EXCEPTION: fws_gui_util_event_exception.FwsEventException
"""fws_gui_util_event_exception.FwsEventException - イベント例外ハンドリングデコレータインスタンス"""
#endregion


#region Public Methods
def initialize_application(project_dir: Path, app_dir: Path) -> fws_app_paths.FwsAppPaths:
    """
    Summary:
        アプリケーションの実行時パス、共通ロガー、およびイベント例外ハンドラを初期化して保持します。
    Description:
        渡されたプロジェクトルートおよびアプリルートを基に FwsAppPaths を生成し、
        モジュール定数 APP_PATHS・APP_LOGGER・APP_EVENT_EXCEPTION を初期化して APP_PATHS を返却します。
    Args:
        project_dir: Path - プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリ。
    Returns:
        fws_app_paths.FwsAppPaths - 解決済みのアプリケーションパス集約オブジェクト。
    """
    global APP_PATHS, APP_LOGGER, APP_EVENT_EXCEPTION
    APP_PATHS = fws_app_paths.create_app_paths(project_dir, app_dir, APP_NAME_ENGLISH)
    APP_LOGGER = fws_log.FwsLogger(APP_NAME_ENGLISH, APP_PATHS.path_app_log_file)
    APP_EVENT_EXCEPTION = fws_gui_util_event_exception.FwsEventException(APP_LOGGER)
    return APP_PATHS
#endregion
