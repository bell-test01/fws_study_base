"""
Summary:
    Tkinter専用の未捕捉例外グローバルハンドリングモジュール。
Description:
    tk.Tk.report_callback_exception をフックし、Tkinterイベントループ内で発生した
    未捕捉例外を自動捕捉してログ記録および親ウィンドウ中央へのエラーダイアログ表示を行います。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import tkinter as tk
from types import TracebackType
from typing import Any

from fws_lib.general import fws_exception_core
from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_dialog
#endregion


#region Public Functions
def setup_tkinter_exception_handler(
    fws_logger_obj: fws_log.FwsLogger,
    error_dialog_title: str = "例外エラー",
) -> None:
    """
    Summary:
        Tkinterイベントループの未捕捉例外グローバルハンドラを登録します。
    Description:
        tk.Tk.report_callback_exception を差し替え、Tkinterイベント内で発生した
        未捕捉例外を fws_exception_core 経由でログ出力した上で、
        現在操作中のウィンドウを親としてエラーダイアログを表示します。
        KeyboardInterrupt はユーザー中断とみなし元のハンドラへ委譲します。
    Args:
        fws_logger_obj: fws_log.FwsLogger - エラー出力用ロガーインスタンス。
        error_dialog_title: str - エラーダイアログのタイトル文字列（デフォルト: "例外エラー"）。
    Returns:
        None - 戻り値なし。
    Example:
        setup_tkinter_exception_handler(fws_logger_obj, error_dialog_title="例外エラー")
        # -> None (Tkinter未捕捉例外フックを登録)
    """
    original_tk_report: Any = tk.Tk.report_callback_exception

    def _handle_tk_exception(
        self_tk: tk.Tk,
        exc_type: type[BaseException],
        exc_value: BaseException,
        exc_traceback: TracebackType | None,
    ) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            original_tk_report(self_tk, exc_type, exc_value, exc_traceback)
            return

        fws_exception_core.record_exception_log(
            fws_logger_obj,
            "TKINTER_EXCEPTION",
            exc_type,
            exc_value,
            exc_traceback,
        )
        error_summary: str = fws_exception_core.build_error_summary(exc_type, exc_value)
        parent_window: tk.Misc = _resolve_active_parent_window(self_tk)
        fws_gui_util_dialog.show_error(
            error_dialog_title,
            error_summary,
            parent=parent_window,
        )

    tk.Tk.report_callback_exception = _handle_tk_exception  # type: ignore[method-assign]
#endregion


#region Private Functions
def _resolve_active_parent_window(root_window: tk.Tk) -> tk.Misc:
    """
    Summary:
        エラーダイアログの親となるアクティブなトップレベルウィンドウを解決します。
    Description:
        現在フォーカスを持つウィジェットのトップレベル（子画面 Toplevel 等）を優先し、
        取得できない場合はルートウィンドウ（Tk）を返却します。
    Args:
        root_window: tk.Tk - Tkinterルートウィンドウインスタンス。
    Returns:
        tk.Misc - ダイアログ表示用の親ウィンドウ。
    """
    # 子画面(Toplevel)操作中の例外では、ルートではなく操作中の子画面にダイアログをかぶせる
    focused_widget: tk.Misc | None = root_window.focus_get()
    if focused_widget is not None:
        return focused_widget.winfo_toplevel()
    return root_window
#endregion
