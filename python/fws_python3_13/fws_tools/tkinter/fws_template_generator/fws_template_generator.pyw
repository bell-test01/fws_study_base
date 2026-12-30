"""
Summary:
    FWS テンプレートジェネレータ GUI アプリケーションのエントリーポイントモジュール。
Description:
    プロジェクトルートのインポートパス解決、アプリケーション定数および共通マスタDBの初期化、
    および Event クラスの起動・最上位例外通知を行います。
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
"""Path - モノレポの Python プロジェクトルートディレクトリ"""
if str(_PROJECT_ROOT_DIR) not in sys.path:
    sys.path.append(str(_PROJECT_ROOT_DIR))

from fws_tools.tkinter.fws_template_generator.constant import fws_const_template_generator
from fws_tools.tkinter.fws_template_generator.views.event import fws_event_template_generator
#endregion


#region Public Functions
def main() -> None:
    """
    Summary:
        アプリケーションを初期化してメイン画面を起動します。
    Description:
        アプリ定数および共通マスタDBを初期化した上で Event クラスを生成し、メインループを開始します。
        起動中または実行中に未捕捉例外が発生した場合はエラーダイアログで通知します。
    Args:
        なし
    Returns:
        None - 戻り値なし。
    Example:
        main()
        # -> メインウィンドウが表示されイベントループが開始される
    """
    try:
        fws_const_template_generator.initialize_application(_PROJECT_ROOT_DIR, _APP_DIR)
        fws_event_template_generator_obj: fws_event_template_generator.FwsEventTemplateGenerator = (
            fws_event_template_generator.FwsEventTemplateGenerator()
        )
        fws_event_template_generator_obj.start()
    except Exception as err:
        messagebox.showerror(
            "起動エラー",
            f"{type(err).__name__}: {err}\n\n{traceback.format_exc()}",
        )
#endregion


if __name__ == "__main__":
    main()
