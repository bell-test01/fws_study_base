"""
Summary:
    fws_dev_preview アプリケーション定数定義モジュール。
Description:
    バージョン情報、アプリケーション名、ディレクトリおよびファイルパス定数、
    デフォルトセッション設定辞書、AST除外ディレクトリ定義、および初期化関数を提供します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.1.0.0
"""

from pathlib import Path
from typing import Any

# バージョン情報
APP_VERSION: str = "1.1.0.0"

# アプリケーション識別情報
APP_NAME_JP: str = "fws_lib 部品カタログ・仕様ビューア"

# 基準ディレクトリおよびファイルパス定数
APP_DIR: Path = Path(__file__).resolve().parents[1]
PROJECT_ROOT_DIR: Path = Path(__file__).resolve().parents[4]
DEFAULT_SOURCE_ROOT: Path = PROJECT_ROOT_DIR / "fws_lib"
DATA_DIR: Path = APP_DIR / "data"
SESSION_FILE_PATH: Path = DATA_DIR / "session.json"

# デフォルトウィンドウサイズ
DEFAULT_WINDOW_WIDTH: int = 1280
DEFAULT_WINDOW_HEIGHT: int = 820
MIN_WINDOW_WIDTH: int = 960
MIN_WINDOW_HEIGHT: int = 640

# AST走査・デモローダ設定
DEFAULT_DEMO_ENTRY_NAME: str = "build_demo"
EXCLUDED_DIR_NAMES: frozenset[str] = frozenset(
    {"__pycache__", ".git", ".venv", ".agent_tmp", "demos"}
)
TARGET_SOURCE_SUFFIXES: frozenset[str] = frozenset({".py", ".pyw"})

# セッション既定値辞書
DEFAULT_SESSION: dict[str, Any] = {
    "window_width": DEFAULT_WINDOW_WIDTH,
    "window_height": DEFAULT_WINDOW_HEIGHT,
    "last_source_root": str(DEFAULT_SOURCE_ROOT),
    "topmost": False,
    "alpha": 1.0,
    "dark_mode": False,
    "font_size": 9,
}


def initialize_application(app_dir: Path) -> None:
    """
    Summary:
        アプリケーションのデータ出力先ディレクトリを初期化します。
    Description:
        指定されたアプリルートディレクトリ配下の data ディレクトリを作成します。
    Args:
        app_dir: Path - アプリケーションのルートディレクトリパス。
    Returns:
        None - 戻り値なし。
    """
    resolved_dir: Path = app_dir.resolve()
    (resolved_dir / "data").mkdir(parents=True, exist_ok=True)
