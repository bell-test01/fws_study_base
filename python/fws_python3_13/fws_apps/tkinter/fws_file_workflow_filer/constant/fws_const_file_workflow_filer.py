"""
Summary:
    FWS 3ペインファイルワークフロー共通の定数および初期化モジュール。
Description:
    アプリケーションバージョン、ツールID、アプリ英語名称、バッチ対応拡張子・監視間隔、
    session.json 識別定数、共通マスタ識別定数、メッセージID定数、
    共通マスタDB初期化・再読込、ロガー生成、Tkinter グローバル例外ハンドラ登録、
    およびメッセージ解決窓口を一元管理します。
Attachment:
    なし
Version:
    1.6.0.0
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
APP_VERSION: str = "1.6.0.0"
"""str - アプリケーションバージョン"""

APP_TOOL_ID: str = "T0008"
"""str - 共通マスタDB上のアプリケーションツールID"""

APP_NAME_ENGLISH: str = "fws_file_workflow_filer"
"""str - アプリケーション英語名称"""

WINDOW_TITLE: str = "FWS 3ペインファイルワークフロー"
"""str - メインウィンドウおよびダイアログのタイトル文字列"""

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
"""str - セッションJSON上のメイン3分割サッシュ位置キー"""

SESSION_KEY_SOURCE_BLOCKS: str = "source_blocks"
"""str - セッションJSON上の参照元（左ペイン）ブロック一覧キー"""

SESSION_KEY_WORK_ROOT_DIR: str = "work_root_dir"
"""str - セッションJSON上の作業領域（中央ペイン）ルートディレクトリキー"""

SESSION_KEY_WORK_SORT_COLUMN: str = "work_sort_column"
"""str - セッションJSON上の作業領域（中央ペイン）ソート列キー"""

SESSION_KEY_WORK_SORT_DESCENDING: str = "work_sort_descending"
"""str - セッションJSON上の作業領域（中央ペイン）降順ソートフラグキー"""

SESSION_KEY_WORK_SEARCH_QUERY: str = "work_search_query"
"""str - セッションJSON上の作業領域（中央ペイン）検索クエリキー"""

SESSION_KEY_WORK_SEARCH_TARGET: str = "work_search_target"
"""str - セッションJSON上の作業領域（中央ペイン）検索対象区分キー"""

SESSION_KEY_DEST_ROOT_DIR: str = "dest_root_dir"
"""str - セッションJSON上の出力先（右ペイン）ルートディレクトリキー"""

SESSION_KEY_DEST_SORT_COLUMN: str = "dest_sort_column"
"""str - セッションJSON上の出力先（右ペイン）ソート列キー"""

SESSION_KEY_DEST_SORT_DESCENDING: str = "dest_sort_descending"
"""str - セッションJSON上の出力先（右ペイン）降順ソートフラグキー"""

SESSION_KEY_DEST_SEARCH_QUERY: str = "dest_search_query"
"""str - セッションJSON上の出力先（右ペイン）検索クエリキー"""

SESSION_KEY_DEST_SEARCH_TARGET: str = "dest_search_target"
"""str - セッションJSON上の出力先（右ペイン）検索対象区分キー"""

SESSION_KEY_BATCH_FILE_PATH: str = "batch_file_path"
"""str - セッションJSON上の実行バッチファイルパスキー"""

SESSION_KEY_SELECTED_PRESET_NAME: str = "selected_preset_name"
"""str - セッションJSON上の選択中フロー名キー"""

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
"""str - 横3分割第1サッシュ初期比率の固定値ID"""

CODE_ID_DEFAULT_MAIN_SASH_RATIO_2: str = "C0006"
"""str - 横3分割第2サッシュ初期比率の固定値ID"""

CODE_GROUP_CMD_EXTENSIONS: str = "GC0002"
"""str - CMD 非同期実行対象拡張子の固定値グループID"""

CODE_GROUP_WSCRIPT_EXTENSIONS: str = "GC0003"
"""str - WScript 同期実行対象拡張子の固定値グループID"""

CODE_GROUP_APP_SETTINGS: str = "GC0004"
"""str - 動作・UI チューニング設定の固定値グループID"""

CODE_ID_BATCH_POLL_INTERVAL_MS: str = "C0011"
"""str - 非同期バッチ終了監視間隔（ms）の固定値ID"""

CODE_ID_SOURCE_TREE_DEFAULT_HEIGHT_LINES: str = "C0012"
"""str - 参照元ツリー既定表示行数の固定値ID"""

CODE_ID_SOURCE_TREE_MIN_HEIGHT_LINES: str = "C0013"
"""str - 参照元ツリー最小表示行数の固定値ID"""

CODE_ID_SOURCE_TREE_MAX_HEIGHT_LINES: str = "C0014"
"""str - 参照元ツリー最大表示行数の固定値ID"""

CODE_ID_SOURCE_TREE_LINE_HEIGHT_PX: str = "C0015"
"""str - 参照元ツリー1行あたり高さ（px）の固定値ID"""

CODE_ID_CONFIRM_DIALOG_MAX_PREVIEW_ITEMS: str = "C0016"
"""str - 確認ダイアログ最大一覧表示件数の固定値ID"""

MSG_INFO_READY: str = "I001"
"""str - ステータスバー初期待機表示メッセージID"""

MSG_INFO_REFRESHED: str = "I101"
"""str - 全体リフレッシュ完了通知メッセージID"""

MSG_INFO_COPY_COMPLETED: str = "I102"
"""str - コピー完了通知メッセージID"""

MSG_INFO_PREVIEW_OPENED: str = "I103"
"""str - 参照元一時コピー閲覧起動通知メッセージID"""

MSG_INFO_BATCH_STARTED: str = "I104"
"""str - バッチ実行開始通知メッセージID"""

MSG_INFO_BATCH_FINISHED: str = "I105"
"""str - バッチ正常終了通知メッセージID"""

MSG_INFO_PRESET_SAVED: str = "I106"
"""str - フロー保存完了通知メッセージID"""

MSG_INFO_PRESET_LOADED: str = "I107"
"""str - フロー読込完了通知メッセージID"""

MSG_INFO_PRESET_DELETED: str = "I108"
"""str - フロー削除完了通知メッセージID"""

MSG_INFO_COPY_MULTI_COMPLETED: str = "I109"
"""str - 複数件コピー完了通知メッセージID"""

MSG_INFO_MOVE_COMPLETED: str = "I110"
"""str - 移動完了通知メッセージID"""

MSG_INFO_MOVE_MULTI_COMPLETED: str = "I111"
"""str - 複数移動完了通知メッセージID"""

MSG_WARN_ROOT_DIR_INVALID: str = "W101"
"""str - ルートディレクトリ不正警告メッセージID"""

MSG_WARN_SOURCE_NOT_SELECTED: str = "W102"
"""str - コピー元未選択・不存在警告メッセージID"""

MSG_WARN_DEST_DIR_INVALID: str = "W103"
"""str - コピー先ディレクトリ無効警告メッセージID"""

MSG_WARN_COPY_DEST_PROTECTED: str = "W104"
"""str - 参照元ルート同一時のコピー拒否警告メッセージID"""

MSG_WARN_COPY_SELF_OR_DESCENDANT: str = "W105"
"""str - 自己コピー・配下再帰コピー拒否警告メッセージID"""

MSG_WARN_COPY_TYPE_MISMATCH: str = "W106"
"""str - 同名異種別エントリ衝突警告メッセージID"""

MSG_WARN_COPY_CANCELED: str = "W107"
"""str - 上書きコピー確認キャンセル通知メッセージID"""

MSG_WARN_BATCH_WORK_DIR_INVALID: str = "W109"
"""str - バッチ作業ディレクトリ無効警告メッセージID"""

MSG_WARN_BATCH_FAILED_EXIT: str = "W110"
"""str - バッチ異常終了通知メッセージID"""

MSG_WARN_OPEN_FAILED: str = "W111"
"""str - OS起動・エクスプローラ起動失敗警告メッセージID"""

MSG_WARN_BATCH_WORK_DIR_PROTECTED: str = "W112"
"""str - 参照元ルート同一時のバッチ実行拒否警告メッセージID"""

MSG_WARN_FILE_OPS_DISABLED_PROTECTED: str = "W113"
"""str - 参照元ルート同一によるファイル操作自動無効化警告メッセージID"""

MSG_WARN_PRESET_NAME_EMPTY: str = "W114"
"""str - フロー名未入力警告メッセージID"""

MSG_WARN_PRESET_NOT_FOUND: str = "W115"
"""str - フロー未存在警告メッセージID"""

MSG_WARN_PRESET_LOADED_WITH_INVALID_DIRS: str = "W116"
"""str - 不存在ディレクトリ含むフロー読込警告メッセージID"""

MSG_WARN_COPY_DEST_NAME_CONFLICT: str = "W117"
"""str - 複数選択コピー時の同名衝突警告メッセージID"""

MSG_WARN_BATCH_FILE_EXT_INVALID: str = "W118"
"""str - 実行対象ファイル拡張子不正・不存在警告メッセージID"""

MSG_WARN_MOVE_CANCELED: str = "W119"
"""str - 上書き移動確認キャンセル通知メッセージID"""

MSG_WARN_MOVE_SOURCE_PROTECTED: str = "W120"
"""str - 参照元ルート同一時の移動拒否警告メッセージID"""

MSG_WARN_MOVE_SOURCE_ROOT_INVALID: str = "W121"
"""str - 作業領域ルート自体の移動拒否警告メッセージID"""

MSG_ERR_COPY_FAILED: str = "E101"
"""str - コピー処理エラーメッセージID"""

MSG_ERR_PREVIEW_COPY_FAILED: str = "E102"
"""str - 一時コピー作成エラーメッセージID"""

MSG_ERR_BATCH_LAUNCH_FAILED: str = "E103"
"""str - バッチ起動エラーメッセージID"""

MSG_ERR_REFRESH_FAILED: str = "E104"
"""str - リフレッシュエラーメッセージID"""

MSG_ERR_PRESET_OPERATION_FAILED: str = "E105"
"""str - フロー操作エラーメッセージID"""

MSG_ERR_MOVE_FAILED: str = "E106"
"""str - 移動コピー処理エラーメッセージID"""

MSG_ERR_MOVE_DELETE_FAILED: str = "E107"
"""str - 移動後元削除エラーメッセージID"""

MSG_CONFIRM_COPY_OVERWRITE: str = "Q101"
"""str - 上書きコピー実行前確認メッセージID"""

MSG_CONFIRM_PRESET_OVERWRITE: str = "Q102"
"""str - フロー上書き保存確認メッセージID"""

MSG_CONFIRM_PRESET_DELETE: str = "Q103"
"""str - フロー削除確認メッセージID"""

MSG_CONFIRM_COPY_MULTI_OVERWRITE: str = "Q104"
"""str - 複数件上書きコピー実行前確認メッセージID"""

MSG_CONFIRM_MOVE_OVERWRITE: str = "Q105"
"""str - 単一上書き移動確認メッセージID"""

MSG_CONFIRM_MOVE_MULTI_OVERWRITE: str = "Q106"
"""str - 複数上書き移動確認メッセージID"""

MSG_CONFIRM_COPY: str = "Q107"
"""str - 単一コピー実行前確認メッセージID"""

MSG_CONFIRM_COPY_MULTI: str = "Q108"
"""str - 複数コピー実行前確認メッセージID"""

MSG_CONFIRM_MOVE: str = "Q109"
"""str - 単一移動実行前確認メッセージID"""

MSG_CONFIRM_MOVE_MULTI: str = "Q110"
"""str - 複数移動実行前確認メッセージID"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths
"""fws_app_paths.FwsAppPaths - アプリケーションパス集約オブジェクト（実行時設定）"""

APP_LOGGER: fws_log.FwsLogger
"""fws_log.FwsLogger - アプリケーションロガー（実行時設定）"""

APP_FONT_NAME: str
"""str - 標準フォント名（共通マスタから読込）"""

APP_FONT_SIZE: int
"""int - 標準フォントサイズ（共通マスタから読込）"""

DEFAULT_WINDOW_WIDTH: int
"""int - メインウィンドウ初期幅（ピクセル・共通マスタから読込）"""

DEFAULT_WINDOW_HEIGHT: int
"""int - メインウィンドウ初期高さ（ピクセル・共通マスタから読込）"""

MIN_WINDOW_WIDTH: int
"""int - メインウィンドウ最小幅（ピクセル・共通マスタから読込）"""

MIN_WINDOW_HEIGHT: int
"""int - メインウィンドウ最小高さ（ピクセル・共通マスタから読込）"""

DEFAULT_MAIN_SASH_RATIO_1: float
"""float - 横3分割第1サッシュ初期比率（0.0〜1.0・共通マスタから読込）"""

DEFAULT_MAIN_SASH_RATIO_2: float
"""float - 横3分割第2サッシュ初期比率（0.0〜1.0・共通マスタから読込）"""

CMD_BATCH_EXTENSIONS: tuple[str, ...]
"""tuple[str, ...] - CMD 非同期実行対象の拡張子タプル（小文字・ドット付き・共通マスタから読込）"""

WSCRIPT_BATCH_EXTENSIONS: tuple[str, ...]
"""tuple[str, ...] - WScript 同期実行対象の拡張子タプル（小文字・ドット付き・共通マスタから読込）"""

SUPPORTED_BATCH_EXTENSIONS: tuple[str, ...]
"""tuple[str, ...] - 実行許可する全拡張子タプル（CMD + WScript・重複除去済み）"""

BATCH_POLL_INTERVAL_MS: int
"""int - 非同期バッチプロセス終了監視の間隔（ミリ秒・共通マスタから読込）"""

SOURCE_TREE_DEFAULT_HEIGHT_LINES: int
"""int - 参照元ディレクトリツリーの既定表示行数（共通マスタから読込）"""

SOURCE_TREE_MIN_HEIGHT_LINES: int
"""int - 参照元ディレクトリツリーの最小表示行数（共通マスタから読込）"""

SOURCE_TREE_MAX_HEIGHT_LINES: int
"""int - 参照元ディレクトリツリーの最大表示行数（共通マスタから読込）"""

SOURCE_TREE_LINE_HEIGHT_PX: int
"""int - 参照元ディレクトリツリーのリサイズ計算用1行あたりピクセル高さ（共通マスタから読込）"""

CONFIRM_DIALOG_MAX_PREVIEW_ITEMS: int
"""int - 複数件確認ダイアログの最大一覧表示件数（共通マスタから読込）"""
#endregion


#region Public Functions
def initialize_application(project_dir: Path, app_dir: Path) -> None:
    """
    Summary:
        アプリケーション実行時定数および共通マスタDBを初期化します。
    Description:
        パス一式を解決して共通マスタDBのスキーマ作成・初期データ投入・キャッシュ読込を実行し、
        共通マスタから実行時設定を読み込みます。続けてアプリケーションロガーを生成し、
        Tkinter グローバル例外ハンドラを登録します。
    Args:
        project_dir: Path - モノレポの Python プロジェクトルートディレクトリ。
        app_dir: Path - アプリケーションルートディレクトリのパス。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(
            Path("fws_python3_13"),
            Path("fws_python3_13/fws_apps/tkinter/fws_file_workflow_filer"),
        )
        print(APP_VERSION)
        # -> 1.6.0.0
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
        共通マスタキャッシュから全実行時設定値（GC0001〜GC0004・APP_FONT）を再読み込みして反映します。
    Description:
        フォント設定、ウィンドウ・横3分割ペイン設定、CMD/WScript 実行対象拡張子、
        および動作・UI チューニング設定を fws_common_master.get_code_value() から取得し、
        モジュール変数へ反映します。未登録キーがある場合は KeyError をそのまま送出します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Raises:
        KeyError - 共通マスタに必須のコードグループまたはコードIDが未登録の場合。
    Example:
        reload_master_values()
        print(APP_FONT_SIZE)
        # -> 9
    """
    global APP_FONT_NAME, APP_FONT_SIZE
    global DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT
    global MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT
    global DEFAULT_MAIN_SASH_RATIO_1, DEFAULT_MAIN_SASH_RATIO_2
    global CMD_BATCH_EXTENSIONS, WSCRIPT_BATCH_EXTENSIONS, SUPPORTED_BATCH_EXTENSIONS
    global BATCH_POLL_INTERVAL_MS
    global SOURCE_TREE_DEFAULT_HEIGHT_LINES, SOURCE_TREE_MIN_HEIGHT_LINES
    global SOURCE_TREE_MAX_HEIGHT_LINES, SOURCE_TREE_LINE_HEIGHT_PX
    global CONFIRM_DIALOG_MAX_PREVIEW_ITEMS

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

    CMD_BATCH_EXTENSIONS = _load_normalized_extensions(CODE_GROUP_CMD_EXTENSIONS)
    WSCRIPT_BATCH_EXTENSIONS = _load_normalized_extensions(
        CODE_GROUP_WSCRIPT_EXTENSIONS
    )
    SUPPORTED_BATCH_EXTENSIONS = tuple(
        dict.fromkeys((*CMD_BATCH_EXTENSIONS, *WSCRIPT_BATCH_EXTENSIONS))
    )

    BATCH_POLL_INTERVAL_MS = fws_common_master.get_code_value(
        CODE_GROUP_APP_SETTINGS,
        CODE_ID_BATCH_POLL_INTERVAL_MS,
    )
    SOURCE_TREE_DEFAULT_HEIGHT_LINES = fws_common_master.get_code_value(
        CODE_GROUP_APP_SETTINGS,
        CODE_ID_SOURCE_TREE_DEFAULT_HEIGHT_LINES,
    )
    SOURCE_TREE_MIN_HEIGHT_LINES = fws_common_master.get_code_value(
        CODE_GROUP_APP_SETTINGS,
        CODE_ID_SOURCE_TREE_MIN_HEIGHT_LINES,
    )
    SOURCE_TREE_MAX_HEIGHT_LINES = fws_common_master.get_code_value(
        CODE_GROUP_APP_SETTINGS,
        CODE_ID_SOURCE_TREE_MAX_HEIGHT_LINES,
    )
    SOURCE_TREE_LINE_HEIGHT_PX = fws_common_master.get_code_value(
        CODE_GROUP_APP_SETTINGS,
        CODE_ID_SOURCE_TREE_LINE_HEIGHT_PX,
    )
    CONFIRM_DIALOG_MAX_PREVIEW_ITEMS = fws_common_master.get_code_value(
        CODE_GROUP_APP_SETTINGS,
        CODE_ID_CONFIRM_DIALOG_MAX_PREVIEW_ITEMS,
    )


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
        msg = get_message(MSG_INFO_BATCH_FINISHED, ["run.bat"])
        # -> 'バッチ実行が完了しました: run.bat（終了コード: 0）'
    """
    return fws_common_master.get_message(message_id, params)
#endregion


#region Private Functions
def _load_normalized_extensions(code_group_id: str) -> tuple[str, ...]:
    """
    Summary:
        共通マスタの指定コードグループから拡張子一覧を正規化して取得します。
    Description:
        辞書キーを前後空白トリム・小文字化し、空文字を除外した上で先頭ドットを補完し、
        登録順を維持して重複除去したタプルを返却します。
    Args:
        code_group_id: str - 読み込む拡張子コードグループID。
    Returns:
        tuple[str, ...] - 正規化済み拡張子タプル（例: (".bat", ".cmd")）。
    """
    raw_values: dict[Any, str] = fws_common_master.get_code_value(code_group_id)
    normalized_items: list[str] = []
    for raw_ext in raw_values:
        ext: str = str(raw_ext).strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = f".{ext}"
        normalized_items.append(ext)
    return tuple(dict.fromkeys(normalized_items))
#endregion
