"""
Summary:
    fws_apps_template_generator 用の定数定義モジュール。
Description:
    アプリケーションバージョン、git_source バンドル生成・検証・同期・展開用の定数、
    保護対象パス定義、アプリ種別ディレクトリ定義、および Windows 禁則文字定義を管理します。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    1.0.0.0
"""

APP_VERSION: str = "1.0.0.0"
"""str - アプリケーションのバージョン情報"""

GIT_STRUCTURE_FILENAME: str = "git_structure.txt"
"""str - 構造定義ファイルの既定ファイル名"""

GIT_SOURCE_DIRNAME: str = "git_source"
"""str - 分割ソースバンドルの出力ディレクトリ名"""

GIT_SOURCE_INITIAL_FILENAME: str = "git_source_01.txt"
"""str - 初期ディレクトリ作成時に生成する空バンドルファイル名"""

GIT_SOURCE_FILE_PREFIX: str = "git_source_"
"""str - 分割ソースバンドルファイルの接頭辞"""

GIT_SOURCE_FILE_EXT: str = ".txt"
"""str - 分割ソースバンドルファイルの拡張子"""

GIT_SOURCE_DEFAULT_MAX_KB: int = 400
"""int - 分割ソースバンドルの既定上限サイズ（KB）"""

GIT_SOURCE_EXCLUDED_DIR_PREFIXES: tuple[str, ...] = ("docs_",)
"""tuple[str, ...] - ソースバンドルから除外するディレクトリ接頭辞"""

GIT_SOURCE_EXCLUDED_DIRNAMES: frozenset[str] = frozenset(
    {"git_source", "__pycache__", ".git", ".agent_tmp", ".venv", "venv"}
)
"""frozenset[str] - ソースバンドルから除外するディレクトリ名"""

GIT_SOURCE_EXCLUDED_FILENAMES: frozenset[str] = frozenset(
    {".gitkeep", "git_structure.txt"}
)
"""frozenset[str] - ソースバンドルから除外するファイル名"""

GIT_SOURCE_BINARY_EXTS: frozenset[str] = frozenset(
    {
        ".png",
        ".ico",
        ".gif",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".db",
        ".sqlite",
        ".sqlite3",
        ".exe",
        ".dll",
        ".pyd",
        ".zip",
        ".pdf",
        ".xlsx",
        ".xls",
        ".docx",
        ".pptx",
        ".whl",
    }
)
"""frozenset[str] - ソースバンドルから除外するバイナリ拡張子（小文字）"""

BUNDLE_MARKER_PREFIX: str = "<<<FWS_"
"""str - バンドル形式のマーカー行判定用プレフィックス"""

BUNDLE_META_PREFIX: str = "<<<FWS_BUNDLE_META "
"""str - バンドルメタ行のプレフィックス"""

BUNDLE_FILE_BEGIN_PREFIX: str = "<<<FWS_FILE_BEGIN "
"""str - ファイルブロック開始行のプレフィックス"""

BUNDLE_FILE_END_PREFIX: str = "<<<FWS_FILE_END "
"""str - ファイルブロック終了行のプレフィックス"""

BUNDLE_MARKER_SUFFIX: str = " >>>"
"""str - バンドルマーカー行のサフィックス"""

APP_TYPE_CONSOLE_DIR_PARTS: tuple[str, ...] = ("fws_apps", "console")
"""tuple[str, ...] - 業務コンソールアプリの配置先相対ディレクトリ構成"""

APP_TYPE_TKINTER_DIR_PARTS: tuple[str, ...] = ("fws_apps", "tkinter")
"""tuple[str, ...] - 業務Tkinterアプリの配置先相対ディレクトリ構成"""

APP_TYPE_TOOLS_CONSOLE_DIR_PARTS: tuple[str, ...] = ("fws_tools", "console")
"""tuple[str, ...] - 運用・開発支援コンソールツールの配置先相対ディレクトリ構成"""

APP_TYPE_TOOLS_TKINTER_DIR_PARTS: tuple[str, ...] = ("fws_tools", "tkinter")
"""tuple[str, ...] - 運用・開発支援Tkinterツールの配置先相対ディレクトリ構成"""

APP_TYPE_LIB_DIR_PARTS: tuple[str, ...] = ("fws_lib",)
"""tuple[str, ...] - 共通ライブラリの配置先相対ディレクトリ構成"""

SYNC_PROTECTED_DIRNAMES: frozenset[str] = frozenset(
    {"git_source", ".git", ".agent_tmp", ".venv", "venv", "log", "output"}
)
"""frozenset[str] - 同期処理で削除・走査対象から保護するディレクトリ名"""

SYNC_PROTECTED_DIR_PREFIXES: tuple[str, ...] = ("docs_",)
"""tuple[str, ...] - 同期処理で削除・走査対象から保護するディレクトリ接頭辞"""

SYNC_PROTECTED_REL_PATHS: frozenset[str] = frozenset(
    {"git_structure.txt", "data/session.json"}
)
"""frozenset[str] - 同期処理で削除対象から保護する相対ファイルパス"""

SYNC_PROTECTED_FILENAMES: frozenset[str] = frozenset({".gitkeep"})
"""frozenset[str] - 同期処理で削除対象から保護するファイル名"""

SYNC_CLEANUP_DIRNAMES: frozenset[str] = frozenset({"__pycache__"})
"""frozenset[str] - 同期処理時に保護ディレクトリ外で削除対象とするディレクトリ名"""

TMP_BACKUP_REL_DIR: tuple[str, ...] = ("output", "tmp")
"""tuple[str, ...] - 同期失敗時のロールバック用バックアップ出力先相対ディレクトリ"""

WINDOWS_FORBIDDEN_NAME_CHARS: frozenset[str] = frozenset('<>:"/\\|?*')
"""frozenset[str] - Windowsファイル・フォルダ名で使用禁止の文字集合"""

WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        "COM1",
        "COM2",
        "COM3",
        "COM4",
        "COM5",
        "COM6",
        "COM7",
        "COM8",
        "COM9",
        "LPT1",
        "LPT2",
        "LPT3",
        "LPT4",
        "LPT5",
        "LPT6",
        "LPT7",
        "LPT8",
        "LPT9",
    }
)
"""frozenset[str] - Windowsで予約されているデバイス名集合（大文字）"""
