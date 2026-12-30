"""
Summary:
    未捕捉例外ハンドリング向けのGUI非依存Coreロジックモジュール。
Description:
    Tkinter・コンソール等の各専用例外ハンドラから共通利用される、
    トレースバック整形、エラーログ出力、ユーザー向けエラー概要文言の生成処理、
    および CLI・ワーカースレッド向け未捕捉例外グローバルハンドラ登録
    （setup_global_exception_handler）を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import sys
import threading
import traceback
from types import TracebackType
from typing import Any

from fws_lib.general import fws_log
#endregion


#region Public Functions
def format_exception_traceback(
    exc_type: type[BaseException] | None,
    exc_value: BaseException | None,
    exc_traceback: TracebackType | None,
) -> str:
    """
    Summary:
        例外情報からスタックトレース文字列を整形して返却します。
    Description:
        traceback.format_exception の結果を結合し、末尾の不要な改行を除去して返却します。
        threading.ExceptHookArgs の各属性（None 許容）もそのまま渡せます。
    Args:
        exc_type: type[BaseException] | None - 発生した例外の型。
        exc_value: BaseException | None - 発生した例外インスタンス。
        exc_traceback: TracebackType | None - 例外のトレースバックオブジェクト。
    Returns:
        str - 整形済みのスタックトレース文字列。
    Example:
        tb_text = format_exception_traceback(ValueError, ValueError("不正な値"), None)
        # -> 'ValueError: 不正な値'
    """
    formatted_tb: list[str] = traceback.format_exception(
        exc_type, exc_value, exc_traceback
    )
    return "".join(formatted_tb).rstrip()


def setup_global_exception_handler(fws_logger_obj: fws_log.FwsLogger) -> None:
    """
    Summary:
        未捕捉例外を自動捕捉してログ出力するグローバルハンドラ（GUI非依存）を登録します。
    Description:
        sys.excepthook および threading.excepthook にカスタムハンドラを登録し、
        メインスレッドおよびワーカースレッドでキャッチされずに漏れた例外を
        fws_logger_obj へ完全なスタックトレース付きで [CRITICAL] ログとして記録します。
        KeyboardInterrupt は通常中断とみなしログ出力を行わずに元のハンドラへ委譲します。
        ログ記録後は元のハンドラを呼び出して Python 標準の例外表示・終了処理を維持します。
        Tkinter のコールバック例外（report_callback_exception）は GUI 依存のため本関数では扱いません。
    Args:
        fws_logger_obj: fws_log.FwsLogger - 記録先のロガーインスタンス。
    Returns:
        None - 戻り値なし。
    Example:
        setup_global_exception_handler(fws_logger_obj)
        # -> None (sys.excepthook / threading.excepthook にフックを登録)
    """
    # 元ハンドラを退避し、CRITICALログ記録後に標準の例外表示・終了処理を継続できるようにする
    original_sys_excepthook: Any = sys.excepthook
    original_threading_excepthook: Any = threading.excepthook

    def _handle_uncaught_exception(
        exc_type: type[BaseException],
        exc_value: BaseException,
        exc_traceback: TracebackType | None,
    ) -> None:
        # Ctrl+C等のユーザー中断は異常終了とみなさず、ログ記録なしで元ハンドラへ委譲
        if issubclass(exc_type, KeyboardInterrupt):
            original_sys_excepthook(exc_type, exc_value, exc_traceback)
            return

        tb_text: str = format_exception_traceback(exc_type, exc_value, exc_traceback)
        fws_logger_obj.output_critical(
            f"[UNCAUGHT_EXCEPTION] {exc_type.__name__}: {exc_value}\n{tb_text}"
        )
        original_sys_excepthook(exc_type, exc_value, exc_traceback)

    def _handle_threading_exception(args: threading.ExceptHookArgs) -> None:
        if args.exc_type is not None and issubclass(args.exc_type, KeyboardInterrupt):
            original_threading_excepthook(args)
            return

        tb_text: str = format_exception_traceback(
            args.exc_type, args.exc_value, args.exc_traceback
        )
        thread_name: str = args.thread.name if args.thread else "UnknownThread"
        exc_name: str = (
            args.exc_type.__name__ if args.exc_type is not None else "Exception"
        )
        fws_logger_obj.output_critical(
            f"[UNCAUGHT_THREAD_EXCEPTION] [{thread_name}] {exc_name}: {args.exc_value}\n{tb_text}"
        )
        original_threading_excepthook(args)

    # GUI非依存のため sys / threading のみフックし、Tkinter は関知しない
    sys.excepthook = _handle_uncaught_exception
    threading.excepthook = _handle_threading_exception


def record_exception_log(
    fws_logger_obj: fws_log.FwsLogger,
    tag: str,
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_traceback: TracebackType | None,
) -> None:
    """
    Summary:
        捕捉した例外の詳細とスタックトレースをロガーへ出力します。
    Description:
        指定タグ・例外クラス名・例外メッセージ・スタックトレースを整形し、
        FwsLogger.output_error へ記録します。
    Args:
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーインスタンス。
        tag: str - ログ識別タグ（例: "TKINTER_EXCEPTION"）。
        exc_type: type[BaseException] - 発生した例外の型。
        exc_value: BaseException - 発生した例外インスタンス。
        exc_traceback: TracebackType | None - 例外のトレースバックオブジェクト。
    Returns:
        None - 戻り値なし。
    Example:
        record_exception_log(fws_logger_obj, "TKINTER_EXCEPTION", ValueError, ValueError("不正"), None)
        # -> None (ERRORログへスタックトレースを記録)
    """
    tb_text: str = format_exception_traceback(exc_type, exc_value, exc_traceback)
    fws_logger_obj.output_error(
        f"[{tag}] {exc_type.__name__}: {exc_value}\n{tb_text}"
    )


def build_error_summary(
    exc_type: type[BaseException],
    exc_value: BaseException,
) -> str:
    """
    Summary:
        ユーザー通知用のエラー概要メッセージを生成します。
    Description:
        例外クラス名とメッセージを含む定型のエラー案内文言を組み立てて返却します。
    Args:
        exc_type: type[BaseException] - 発生した例外の型。
        exc_value: BaseException - 発生した例外インスタンス。
    Returns:
        str - ユーザー表示用のエラー概要文字列。
    Example:
        summary = build_error_summary(ValueError, ValueError("不正な値"))
        # -> '例外エラーが発生しました。\nエンジニアに報告してください。\n・ValueError: 不正な値'
    """
    return (
        "例外エラーが発生しました。\n"
        "エンジニアに報告してください。\n"
        f"・{exc_type.__name__}: {exc_value}"
    )
#endregion
