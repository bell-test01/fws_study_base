"""
Summary:
    チャットテンプレートアプリのエントリーポイントモジュール。
Description:
    プロジェクトルートを検索パスへ追加した上で共通マスタを初期化してイベントクラスを起動し、
    起動時の未捕捉例外をエラーダイアログで通知します。
Attachment:
    なし
Version:
    0.4.0.0
"""

#region imports
from pathlib import Path
import sys
from tkinter import messagebox
import traceback

# ベースディレクトリをエントリポイントで一元解決し、fws_python3_13 を検索パスへ追加する
_APP_DIR: Path = Path(__file__).resolve().parent
_PROJECT_ROOT_DIR: Path = _APP_DIR.parents[2]
if str(_PROJECT_ROOT_DIR) not in sys.path:
    sys.path.append(str(_PROJECT_ROOT_DIR))

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template_v2.views.event import fws_event_chat_template
#endregion

#region Public Functions
def main() -> None:
    """
    Summary:
        チャットテンプレートアプリを起動します。
    Description:
        アプリ共通定数・パス解決・共通マスタキャッシュを初期化した上で
        メイン画面イベントクラスを生成してイベントループを開始し、
        発生した例外はメッセージボックスで通知します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Example:
        main()
        # -> None（メインウィンドウを表示し、イベントループを開始）
    """
    try:
        # 画面生成時に I001 等のメッセージを参照できるよう先に共通マスタを初期化する
        fws_const_chat_template.initialize_application(_PROJECT_ROOT_DIR, _APP_DIR)
        fws_event_chat_template_obj: fws_event_chat_template.FwsEventChatTemplate = (
            fws_event_chat_template.FwsEventChatTemplate()
        )
        fws_event_chat_template_obj.start()
    except Exception as err:
        messagebox.showerror("起動エラー", f"{type(err).__name__}: {err}\n\n{traceback.format_exc()}")
#endregion

if __name__ == "__main__":
    main()
