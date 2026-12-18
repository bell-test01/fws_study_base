"""
Summary:
    fws_apps_template_generator 用の定数定義モジュール。
Description:
    ディレクトリ除外リスト、GUI/CLI 用のデフォルトテンプレート構成、
    および git_source バンドル生成・展開用の定数を管理します。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    2.1.0.0
"""

APP_VERSION: str = "2.1.0.0"
"""str - アプリケーションのバージョン情報"""

GUI_TEMPLATE_STRUCTURE: list[str] = [
    "{app_name}.py",
    "README.md",
    "businesses/business/{app_name}_business.py",
    "businesses/dto/{app_name}_dto.py",
    "businesses/entity/{app_name}_entity.py",
    "constant/{app_name}_const.py",
    "data/",
    "output/",
    "views/event/{app_name}_event.py",
    "views/logic/{app_name}_logic.py",
    "views/view/{app_name}_view.py",
]
"""list[str] - GUI用テンプレート構造 (プレースホルダー {app_name} を含む)"""

CLI_TEMPLATE_STRUCTURE: list[str] = [
    "{app_name}.py",
    "README.md",
    "core/{app_name}_core.py",
    "constant/{app_name}_const.py",
    "data/",
    "output/",
]
"""list[str] - CLI用テンプレート構造 (プレースホルダー {app_name} を含む)"""

GIT_STRUCTURE_FILENAME: str = "git_structure.txt"
"""str - 構造定義ファイルの既定ファイル名"""

GIT_SOURCE_DIRNAME: str = "git_source"
"""str - 分割ソースバンドルの出力ディレクトリ名"""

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
