"""
Summary:
    FWS マスタ管理ツール（fws_master_manager）エントリポイントモジュール。
Description:
    fws_python3_13 ルートを sys.path へ追加した上で共通マスタDB・ディレクトリを初期化し、
    FwsEventMasterManager を起動します。起動時例外発生時はメッセージボックスで通知します。
Attachment:
    g:\\マイドライブ\\AppDev\\inbox\\fws_master_manager_design.md
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
import sys
from tkinter import messagebox
import traceback

_PROJECT_ROOT_DIR: Path = Path(__file__).resolve().parents[3]
if str(_PROJECT_ROOT_DIR) not in sys.path:
    sys.path.append(str(_PROJECT_ROOT_DIR))

from fws_tools.tkinter.fws_master_manager.constant import fws_const_master_manager
from fws_tools.tkinter.fws_master_manager.views.event import fws_event_master_manager
#endregion


#region Public Functions
def main() -> None:
    """
    Summary:
        アプリケーションの初期化およびメインイベントループを開始します。
    Description:
        ディレクトリおよび共通マスタDBの初期化を実行後、FwsEventMasterManager を起動します。
        起動処理で捕捉されない例外が発生した場合はエラーダイアログで詳細を表示します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Example:
        main()
        # -> None (FWS マスタ管理ツールを起動)
    """
    try:
        fws_const_master_manager.initialize_application()
        fws_event_master_manager_obj: fws_event_master_manager.FwsEventMasterManager = (
            fws_event_master_manager.FwsEventMasterManager()
        )
        fws_event_master_manager_obj.start()
    except Exception as err:
        messagebox.showerror(
            "起動エラー",
            f"{type(err).__name__}: {err}\n\n{traceback.format_exc()}",
        )
#endregion


if __name__ == "__main__":
    main()
