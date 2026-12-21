"""
Summary:
    手順書シート管理アプリケーションのエントリーポイントモジュール。
Description:
    プロジェクトルートをモジュール検索パスへ登録した上でアプリケーション定数・ロガー・例外ハンドラを初期化し、
    イベントハンドラクラスを起動してGUIメインループを開始します。
Attachment:
    なし
Version:
    0.7.0.0
"""
#region imports
from pathlib import Path
import sys

APP_DIR: Path = Path(__file__).resolve().parent
"""Path - アプリケーションルートディレクトリ"""
PROJECT_ROOT_DIR: Path = APP_DIR.parents[2]
"""Path - プロジェクトルートディレクトリ（fws_python3_13）"""
if str(PROJECT_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIR))

from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet

# イベントハンドラのデコレータ（@APP_EVENT_EXCEPTION.catch_exception）評価前に共通初期化を完了させる
fws_const_manual_sheet.initialize_application(PROJECT_ROOT_DIR, APP_DIR)

from fws_apps.tkinter.fws_manual_sheet.views.event import fws_event_manual_sheet
#endregion


#region Public Methods
def main() -> None:
    """
    Summary:
        メイン画面イベントハンドラを生成してアプリケーションを起動します。
    Description:
        事前初期化済みのアプリケーション環境上でイベントハンドラインスタンスを生成し、
        画面表示およびイベントループを開始します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Example:
        main()
        # -> メイン画面が起動しイベントループが開始される
    """
    fws_event_manual_sheet_obj: fws_event_manual_sheet.FwsEventManualSheet = (
        fws_event_manual_sheet.FwsEventManualSheet()
    )
    fws_event_manual_sheet_obj.start()
#endregion


if __name__ == "__main__":
    main()
