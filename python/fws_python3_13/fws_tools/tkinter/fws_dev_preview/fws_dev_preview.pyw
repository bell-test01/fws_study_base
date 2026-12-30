"""
Summary:
    fws_dev_preview 部品カタログ・仕様ビューアのエントリーポイントモジュール。
Description:
    fws_python3_13 ディレクトリをモジュール検索パス先頭へ追加し、
    アプリケーション設定ディレクトリ初期化後にメイン画面を起動します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox

# fws_python3_13 を検索パス先頭へ追加し fws_lib と fws_tools を解決する
APP_DIR: Path = Path(__file__).resolve().parent
PROJECT_ROOT_DIR: Path = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIR))

from fws_tools.tkinter.fws_dev_preview.constant import fws_const_dev_preview
from fws_tools.tkinter.fws_dev_preview.views.event import fws_event_dev_preview


def main() -> None:
    """
    Summary:
        部品カタログ・仕様ビューアを起動します。
    Description:
        ディレクトリ初期化後に FwsEventDevPreview を生成してメインループを実行します。
        起動中の予期しない例外はエラーダイアログで通知します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    """
    try:
        fws_const_dev_preview.initialize_application(APP_DIR)
        fws_event_dev_preview_obj: fws_event_dev_preview.FwsEventDevPreview = (
            fws_event_dev_preview.FwsEventDevPreview()
        )
        fws_event_dev_preview_obj.start()
    except Exception as err:
        root: tk.Tk = tk.Tk()
        root.withdraw()
        messagebox.showerror("起動エラー", f"アプリケーションの起動に失敗しました:\n{err}")
        root.destroy()


if __name__ == "__main__":
    main()
