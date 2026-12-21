"""
Summary:
    FWS マスタ管理ツール（fws_master_manager）の共通定数および起動初期化モジュール。
Description:
    アプリケーション識別情報、ディレクトリ・ファイルパス解決結果、ウィンドウ既定サイズ、
    セッション既定値、共通マスタ参照用メッセージID・コードグループ定数、
    および起動時初期化関数を提供します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    2.0.1.0
"""
#region imports
from pathlib import Path
from typing import Any

from fws_lib.constant import fws_const_lib
from fws_lib.general import fws_app_paths
from fws_lib.general import fws_common_master
from fws_lib.general import fws_file
from fws_lib.general import fws_sqlite
#endregion


#region constants
APP_VERSION: str = "2.0.1.0"
"""str - アプリケーションバージョン"""

APP_NAME_EN: str = "fws_master_manager"
"""str - アプリケーション英語名称"""

APP_NAME_JP: str = "FWS マスタ管理ツール"
"""str - アプリケーション日本語名称"""

APP_TOOL_ID: str = "T0001"
"""str - 共通マスタ上の自アプリツールID"""

COMMON_TOOL_ID: str = fws_common_master.COMMON_TOOL_ID
"""str - 全アプリ共通マスタ用のツールID"""

DEFAULT_END_DATE: str = "9999-12-31"
"""str - 適用終了日の無期限既定値"""

FILTER_ALL_VALUE: str = ""
"""str - 絞り込みコンボボックスの全件選択内部値"""

FILTER_ALL_LABEL: str = "すべて"
"""str - 絞り込みコンボボックスの全件選択表示名"""

APP_DIR: Path = Path(__file__).resolve().parents[1]
"""Path - アプリケーションルートディレクトリ"""

PROJECT_ROOT_DIR: Path = Path(__file__).resolve().parents[4]
"""Path - fws_python3_13 ルートディレクトリ"""

FWS_APP_PATHS: fws_app_paths.FwsAppPaths = fws_app_paths.create_app_paths(
    PROJECT_ROOT_DIR,
    APP_DIR,
    APP_NAME_EN,
)
"""fws_app_paths.FwsAppPaths - アプリケーション共通パス解決オブジェクト"""

PATH_INIT_MASTER_COMMON_SQL: Path = (
    PROJECT_ROOT_DIR / "fws_lib" / "general" / "sql" / "init_master_common.sql"
)
"""Path - 共通マスタDBスキーマ初期化SQLファイルパス"""

PATH_INIT_DB_DATA_SQL: Path = FWS_APP_PATHS.dir_app_data / "init_db_data.sql"
"""Path - 共通マスタ初期データ投入SQLファイルパス"""

DEFAULT_WINDOW_WIDTH: int = 1180
"""int - メインウィンドウ既定幅"""

DEFAULT_WINDOW_HEIGHT: int = 760
"""int - メインウィンドウ既定高さ"""

MIN_WINDOW_WIDTH: int = 920
"""int - メインウィンドウ最小幅"""

MIN_WINDOW_HEIGHT: int = 620
"""int - メインウィンドウ最小高さ"""

DEFAULT_SESSION: dict[str, Any] = {
    "window_width": DEFAULT_WINDOW_WIDTH,
    "window_height": DEFAULT_WINDOW_HEIGHT,
    "is_dark_mode": False,
}
"""dict[str, Any] - セッション設定の既定値辞書"""

MSG_INFO_STANDBY: str = "I001"
"""str - メッセージID: 待機中"""

MSG_INFO_REGISTERED: str = "I002"
"""str - メッセージID: 登録完了"""

MSG_INFO_UPDATED: str = "I003"
"""str - メッセージID: 更新完了"""

MSG_INFO_RETIRED: str = "I004"
"""str - メッセージID: 廃止完了"""

MSG_INFO_DELETED: str = "I005"
"""str - メッセージID: 削除完了"""

MSG_INFO_SWITCHED: str = "I006"
"""str - メッセージID: モード切替通知"""

MSG_INFO_RELOADED: str = "I007"
"""str - メッセージID: マスタ再読込完了"""

MSG_INFO_CLONE_MODE: str = "I101"
"""str - メッセージID: 複製モード遷移通知"""

MSG_INFO_NEW_MODE: str = "I102"
"""str - メッセージID: 新規登録モード遷移通知"""

MSG_INFO_TSV_EXPORTED: str = "I103"
"""str - メッセージID: TSV出力完了通知"""

MSG_INFO_TSV_IMPORTED: str = "I104"
"""str - メッセージID: TSV取込完了通知"""

MSG_WARN_REQUIRED: str = "W001"
"""str - メッセージID: 必須入力警告"""

MSG_WARN_INVALID_DATE: str = "W002"
"""str - メッセージID: 日付書式不正警告"""

MSG_WARN_DATE_ORDER: str = "W003"
"""str - メッセージID: 適用期間前後不整合警告"""

MSG_WARN_DUPLICATE_KEY: str = "W004"
"""str - メッセージID: 主キー重複警告"""

MSG_WARN_NOT_FOUND: str = "W005"
"""str - メッセージID: 対象未存在警告"""

MSG_WARN_SELECT_TARGET: str = "W006"
"""str - メッセージID: 対象行未選択警告"""

MSG_WARN_INVALID_VALUE_TYPE: str = "W101"
"""str - メッセージID: 固定値型変換失敗警告"""

MSG_WARN_INVALID_DISPLAY_ORDER: str = "W102"
"""str - メッセージID: 表示順整数不正警告"""

MSG_WARN_TSV_READ_FAILED: str = "W103"
"""str - メッセージID: TSV読込失敗警告"""

MSG_WARN_TSV_EMPTY: str = "W104"
"""str - メッセージID: TSVデータ行未存在警告"""

MSG_WARN_TSV_HEADER_MISMATCH: str = "W105"
"""str - メッセージID: TSVヘッダ不一致警告"""

MSG_WARN_TSV_COLUMN_COUNT: str = "W106"
"""str - メッセージID: TSV列数不整合警告"""

MSG_WARN_TSV_DUPLICATE_PK: str = "W107"
"""str - メッセージID: TSVファイル内主キー重複警告"""

MSG_WARN_TSV_ROW_ERROR: str = "W108"
"""str - メッセージID: TSV行単位検証エラー警告"""

MSG_QUESTION_RETIRE: str = "Q001"
"""str - メッセージID: 廃止確認"""

MSG_QUESTION_DELETE: str = "Q002"
"""str - メッセージID: 物理削除確認"""

MSG_QUESTION_TSV_IMPORT: str = "Q101"
"""str - メッセージID: TSV取込確認"""

MSG_PARAM_TOOL: str = "P001"
"""str - 埋め込み語句ID: ツール"""

MSG_PARAM_MESSAGE: str = "P002"
"""str - 埋め込み語句ID: メッセージ"""

MSG_PARAM_CODE_VALUE: str = "P003"
"""str - 埋め込み語句ID: 固定値"""

MSG_PARAM_CONFIRM: str = "P004"
"""str - 埋め込み語句ID: 確認"""

MSG_PARAM_DARK_MODE: str = "P005"
"""str - 埋め込み語句ID: ダークモード"""

MSG_PARAM_LIGHT_MODE: str = "P006"
"""str - 埋め込み語句ID: ライトモード"""

CODE_GROUP_APP_FONT: str = "APP_FONT"
"""str - コードグループID: アプリ共通フォント設定"""

CODE_ID_FONT_NAME: str = "FONT_NAME"
"""str - コードID: 標準フォント名"""

CODE_ID_FONT_SIZE: str = "FONT_SIZE"
"""str - コードID: 標準フォントサイズ"""

CODE_GROUP_VALUE_TYPES: str = "VALUE_TYPES"
"""str - コードグループID: 固定値型種別一覧"""

CODE_GROUP_MESSAGE_PREFIXES: str = "MESSAGE_PREFIXES"
"""str - コードグループID: メッセージ種別プレフィックス一覧"""

DEFAULT_MESSAGE_PREFIX: str = "I"
"""str - メッセージID自動採番の既定プレフィックス"""

DEFAULT_CODE_ID_INITIAL: str = "C001"
"""str - 固定値コードID自動採番の既定初期値"""

STATUS_ACTIVE: str = "有効"
"""str - 一覧表示用状態文言: 有効"""

STATUS_BEFORE: str = "適用前"
"""str - 一覧表示用状態文言: 適用前"""

STATUS_EXPIRED: str = "期限切れ"
"""str - 一覧表示用状態文言: 期限切れ"""

TSV_DELIMITER: str = "\t"
"""str - TSVファイルの列区切り文字"""

TSV_DEFAULT_EXTENSION: str = ".tsv"
"""str - TSVファイル保存ダイアログの既定拡張子"""

TSV_FILE_TYPES: tuple[tuple[str, str], ...] = (
    ("TSVファイル", "*.tsv"),
    ("テキストファイル", "*.txt"),
    ("すべてのファイル", "*.*"),
)
"""tuple[tuple[str, str], ...] - TSVファイル選択・保存ダイアログのファイル種別一覧"""

TSV_TOOL_FIELDS: tuple[str, ...] = (
    "tool_id",
    "start_date",
    "end_date",
    "tool_code",
    "tool_name",
    "description",
)
"""tuple[str, ...] - ツールマスタTSV入出力のヘッダ列名"""

TSV_MESSAGE_FIELDS: tuple[str, ...] = (
    "tool_id",
    "message_id",
    "start_date",
    "end_date",
    "message_text",
    "description",
)
"""tuple[str, ...] - メッセージマスタTSV入出力のヘッダ列名"""

TSV_CODE_VALUE_FIELDS: tuple[str, ...] = (
    "tool_id",
    "code_group_id",
    "code_id",
    "start_date",
    "end_date",
    "display_order",
    "value_type",
    "value_text",
    "value_display_text",
    "description",
)
"""tuple[str, ...] - 固定値マスタTSV入出力のヘッダ列名"""
#endregion


#region Public Functions
def initialize_application(db_path: Path | None = None) -> None:
    """
    Summary:
        アプリケーションの必要ディレクトリ・共通マスタDB・マスタキャッシュを初期化します。
    Description:
        data / log / DB の各ディレクトリを作成し、対象DBに対してスキーマ初期化SQLと
        初期データ投入SQLを実行した上で、fws_common_master キャッシュを初期化します。
    Args:
        db_path: Path | None - 初期化対象のDBファイルパス。省略時は FWS_APP_PATHS.path_master_common_db を使用。
    Returns:
        None - 戻り値なし。
    Example:
        initialize_application(Path("temp/fws_master_common.db"))
        # -> None (指定DBのスキーマ・初期データ・共通マスタキャッシュを初期化)
    """
    fws_file.create_dir(FWS_APP_PATHS.dir_app_data)
    fws_file.create_dir(FWS_APP_PATHS.dir_app_log)
    fws_file.create_dir(FWS_APP_PATHS.dir_db)

    target_db_path: Path = (
        db_path if db_path is not None else FWS_APP_PATHS.path_master_common_db
    )
    if db_path is not None:
        fws_file.create_dir(target_db_path.parent)

    init_schema_sql: str = fws_file.read_text_all(
        PATH_INIT_MASTER_COMMON_SQL,
        fws_const_lib.ENCODING_TYPE_UTF_8,
    )
    init_data_sql: str = fws_file.read_text_all(
        PATH_INIT_DB_DATA_SQL,
        fws_const_lib.ENCODING_TYPE_UTF_8,
    )

    # スキーマ定義 -> 初期データ投入の順に実行し、最後に共通マスタキャッシュをロードする
    with fws_sqlite.FwsSqlite(target_db_path) as fws_sqlite_obj:
        fws_sqlite_obj.execute_script(init_schema_sql)
        fws_sqlite_obj.execute_script(init_data_sql)

    fws_common_master.initialize(target_db_path, APP_TOOL_ID)
#endregion
