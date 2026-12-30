"""
Summary:
    ダイアログスクリプトツール（fws_dialogue_script）のエントリーポイントモジュール。
Description:
    プロジェクトルートディレクトリを sys.path に登録し、アプリケーション定数・共通マスタDB・
    自アプリDBを初期化した上でメイン画面のイベントコントローラを起動します。
    起動中に発生した未捕捉例外はエラーダイアログで通知します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
import sys
from tkinter import messagebox
import traceback

_APP_DIR: Path = Path(__file__).resolve().parent
"""Path - アプリケーションルートディレクトリ"""
_PROJECT_ROOT_DIR: Path = _APP_DIR.parents[2]
"""Path - fws_python3_13 プロジェクトルートディレクトリ"""

if str(_PROJECT_ROOT_DIR) not in sys.path:
    sys.path.append(str(_PROJECT_ROOT_DIR))

from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.views.event import fws_event_dialogue_script
#endregion


#region Public Functions
def main() -> None:
    """
    Summary:
        アプリケーションを初期化し、メイン画面を起動します。
    Description:
        共通マスタDB・自アプリDBおよびパス情報を初期化した後に、
        FwsEventDialogueScript を生成してイベントループを開始します。
        想定外の例外が発生した場合はエラーダイアログを表示します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Example:
        main()
        # -> None（メイン画面を表示し、イベントループを開始）
    """
    try:
        fws_const_dialogue_script.initialize_application(_PROJECT_ROOT_DIR, _APP_DIR)
        controller: fws_event_dialogue_script.FwsEventDialogueScript = (
            fws_event_dialogue_script.FwsEventDialogueScript()
        )
        controller.start()
    except Exception as err:
        messagebox.showerror(
            "起動エラー",
            f"{type(err).__name__}: {err}\n\n{traceback.format_exc()}",
        )
#endregion


if __name__ == "__main__":
    main()
