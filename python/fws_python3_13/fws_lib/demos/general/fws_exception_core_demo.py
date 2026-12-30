"""
Summary:
    fws_exception_core 単体動作確認デモモジュール。
Description:
    format_exception_traceback / build_error_summary / record_exception_log /
    setup_global_exception_handler の動作をボタン操作トリガーで確認するデモUIを構築します
    （初期構築時はグローバルフック登録や例外発生を行いません）。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
from functools import partial
from pathlib import Path
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_exception_core
from fws_lib.general import fws_log
#endregion

_DEMO_LOG_PATH: Path = (
    Path(tempfile.gettempdir())
    / "fws_lib_demos"
    / "fws_exception_core_demo.log"
)


#region Private Functions
def _capture_sample_exception(detail_message: str) -> ValueError:
    """
    Summary:
        トレースバック付きデモ用 ValueError インスタンスを生成します。
    Description:
        実際に例外を送出・捕捉して __traceback__ が付与された例外オブジェクトを返却します。
    Args:
        detail_message: str - 例外メッセージ文字列。
    Returns:
        ValueError - トレースバック付きの例外インスタンス。
    """
    try:
        raise ValueError(detail_message)
    except ValueError as err:
        return err


def _refresh_log_preview(txt_log: tk.Text) -> None:
    """
    Summary:
        ログファイル末尾25行を読み込んでプレビュー欄を更新します。
    Description:
        一時ログファイルが存在する場合に末尾25行を抽出し、テキスト欄を再描画して末尾へスクロールします。
    Args:
        txt_log: tk.Text - ログ表示用テキストウィジェット。
    Returns:
        None - 戻り値なし。
    """
    if not _DEMO_LOG_PATH.is_file():
        return
    lines: list[str] = _DEMO_LOG_PATH.read_text(encoding="utf-8").splitlines()
    tail_text: str = "\n".join(lines[-25:])
    txt_log.delete("1.0", tk.END)
    txt_log.insert("1.0", tail_text)
    txt_log.see(tk.END)


def _on_format_traceback_click(
    ent_message: ttk.Entry,
    txt_result: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        format_exception_traceback の整形結果を結果欄へ表示します。
    Description:
        入力メッセージからトレースバック付き例外を生成し、整形結果を表示・通知します。
    Args:
        ent_message: ttk.Entry - 例外メッセージ入力欄。
        txt_result: tk.Text - 実行結果表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail: str = ent_message.get().strip() or "サンプルの不正値エラー"
    sample_error: ValueError = _capture_sample_exception(detail)
    tb_text: str = fws_exception_core.format_exception_traceback(
        type(sample_error), sample_error, sample_error.__traceback__
    )
    txt_result.delete("1.0", tk.END)
    txt_result.insert("1.0", f"[format_exception_traceback]\n{tb_text}")
    log_callback("fws_exception_core", f"トレースバック整形完了: {detail}")


def _on_build_summary_click(
    ent_message: ttk.Entry,
    txt_result: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        build_error_summary の生成結果を結果欄へ表示します。
    Description:
        入力メッセージからエラー概要文言を生成し、結果欄へ表示・通知します。
    Args:
        ent_message: ttk.Entry - 例外メッセージ入力欄。
        txt_result: tk.Text - 実行結果表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail: str = ent_message.get().strip() or "サンプルの不正値エラー"
    summary: str = fws_exception_core.build_error_summary(ValueError, ValueError(detail))
    txt_result.delete("1.0", tk.END)
    txt_result.insert("1.0", f"[build_error_summary]\n{summary}")
    log_callback("fws_exception_core", f"エラー概要生成完了: {detail}")


def _on_record_log_click(
    fws_logger_obj: fws_log.FwsLogger,
    ent_tag: ttk.Entry,
    ent_message: ttk.Entry,
    txt_log: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        record_exception_log で例外を一時ログファイルへ記録し、プレビューを更新します。
    Description:
        指定タグとメッセージでトレースバック付き例外を FwsLogger へ記録し、
        ログファイル末尾プレビューを再読み込みします。
    Args:
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーインスタンス。
        ent_tag: ttk.Entry - ログ識別タグ入力欄。
        ent_message: ttk.Entry - 例外メッセージ入力欄。
        txt_log: tk.Text - ログプレビュー表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    tag: str = ent_tag.get().strip() or "DEMO_EXCEPTION"
    detail: str = ent_message.get().strip() or "サンプルの不正値エラー"
    sample_error: ValueError = _capture_sample_exception(detail)
    fws_exception_core.record_exception_log(
        fws_logger_obj,
        tag,
        type(sample_error),
        sample_error,
        sample_error.__traceback__,
    )
    _refresh_log_preview(txt_log)
    log_callback("fws_exception_core", f"ログ記録完了 [{tag}]: {detail}")


def _on_global_handler_test_click(
    fws_logger_obj: fws_log.FwsLogger,
    ent_message: ttk.Entry,
    txt_result: tk.Text,
    txt_log: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        setup_global_exception_handler を一時登録して sys / threading フック動作を確認します。
    Description:
        元の sys.excepthook / threading.excepthook を退避し、一時的な記録用ダミーハンドラを挟んだ上で
        setup_global_exception_handler() を登録します。sys / threading 各フックへサンプル例外および
        KeyboardInterrupt を直接渡して CRITICAL ログ出力・中断無視を確認後、finally で元のフックへ復元します。
    Args:
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーインスタンス。
        ent_message: ttk.Entry - 例外メッセージ入力欄。
        txt_result: tk.Text - 実行結果表示テキスト欄。
        txt_log: tk.Text - ログプレビュー表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail: str = ent_message.get().strip() or "グローバル例外ハンドラ確認用エラー"
    saved_sys_hook: Any = sys.excepthook
    saved_threading_hook: Any = threading.excepthook
    delegated_calls: list[str] = []

    def _dummy_sys_hook(exc_type: type[BaseException], _val: BaseException, _tb: Any) -> None:
        delegated_calls.append(f"sys:{exc_type.__name__}")

    def _dummy_threading_hook(args: threading.ExceptHookArgs) -> None:
        exc_name: str = args.exc_type.__name__ if args.exc_type is not None else "None"
        delegated_calls.append(f"threading:{exc_name}")

    try:
        # 標準stderrへトレースバックを溢れさせず委譲確認するため一時ダミーを元ハンドラとして差し込む
        sys.excepthook = _dummy_sys_hook
        threading.excepthook = _dummy_threading_hook
        fws_exception_core.setup_global_exception_handler(fws_logger_obj)

        sample_sys_err: ValueError = _capture_sample_exception(f"[sys] {detail}")
        sys.excepthook(type(sample_sys_err), sample_sys_err, sample_sys_err.__traceback__)
        sys.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)

        sample_thread_err: RuntimeError = RuntimeError(f"[thread] {detail}")
        thread_args: threading.ExceptHookArgs = threading.ExceptHookArgs(
            (type(sample_thread_err), sample_thread_err, None, threading.current_thread())
        )
        threading.excepthook(thread_args)
    finally:
        sys.excepthook = saved_sys_hook
        threading.excepthook = saved_threading_hook

    restored_ok: bool = (
        sys.excepthook is saved_sys_hook
        and threading.excepthook is saved_threading_hook
    )
    summary_text: str = (
        "[setup_global_exception_handler 検証結果]\n"
        f"委譲呼び出し: {delegated_calls}\n"
        f"元ハンドラ復元: {restored_ok}\n"
        "※ 下部ログプレビューで [CRITICAL] [UNCAUGHT_EXCEPTION] / "
        "[UNCAUGHT_THREAD_EXCEPTION] を確認できます。"
    )
    txt_result.delete("1.0", tk.END)
    txt_result.insert("1.0", summary_text)
    _refresh_log_preview(txt_log)
    log_callback(
        "fws_exception_core",
        f"setup_global_exception_handler 一時検証完了 (復元={restored_ok})",
    )


def _on_parent_destroy(
    parent: ttk.Frame,
    fws_logger_obj: fws_log.FwsLogger,
    event: tk.Event,
) -> None:
    """
    Summary:
        親フレーム破棄時にデモ用ロガーを確実にクローズします。
    Description:
        破棄イベント対象が parent 自身である場合のみロガーのハンドラを解放します。
    Args:
        parent: ttk.Frame - デモ配置先の親フレーム。
        fws_logger_obj: fws_log.FwsLogger - クローズ対象のロガーインスタンス。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is parent:
        fws_logger_obj.close()
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_exception_core の単体動作確認ステージを構築します。
    Description:
        初期構築時は例外やダイアログを発生させず、ボタン操作で
        format_exception_traceback / build_error_summary / record_exception_log を
        確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None (デモUIを構築)
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)
    frm_root.rowconfigure(5, weight=1)
    frm_root.rowconfigure(7, weight=1)

    fws_logger_obj: fws_log.FwsLogger = fws_log.FwsLogger(
        logger_name="fws_exception_core_demo",
        log_file_path=_DEMO_LOG_PATH,
        log_level=fws_log.FwsLogLevelEnum.INFO,
        is_enable_console=False,
    )
    parent.bind(
        "<Destroy>", partial(_on_parent_destroy, parent, fws_logger_obj), add="+"
    )

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=f"ログ出力先: {_DEMO_LOG_PATH}（構築時は例外・ダイアログを発生させません）",
    )
    lbl_guide.grid(row=0, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lbl_tag: ttk.Label = ttk.Label(frm_root, text="ログ識別タグ:")
    lbl_tag.grid(row=1, column=0, padx=(0, 8), pady=3, sticky=tk.W)

    ent_tag: ttk.Entry = ttk.Entry(frm_root)
    ent_tag.insert(0, "DEMO_EXCEPTION")
    ent_tag.grid(row=1, column=1, pady=3, sticky=tk.EW)

    lbl_message: ttk.Label = ttk.Label(frm_root, text="例外メッセージ:")
    lbl_message.grid(row=2, column=0, padx=(0, 8), pady=3, sticky=tk.W)

    ent_message: ttk.Entry = ttk.Entry(frm_root)
    ent_message.insert(0, "fws_exception_core 動作確認用 ValueError")
    ent_message.grid(row=2, column=1, pady=3, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=3, column=0, columnspan=2, pady=6, sticky=tk.W)

    lbl_result: ttk.Label = ttk.Label(frm_root, text="関数実行結果:")
    lbl_result.grid(row=4, column=0, columnspan=2, sticky=tk.W)

    txt_result: tk.Text = tk.Text(
        frm_root, height=7, font=("Consolas", 9), undo=True
    )
    txt_result.insert(
        "1.0",
        "上部ボタンを押下すると整形結果・エラー概要が表示されます。",
    )
    txt_result.grid(row=5, column=0, columnspan=2, pady=(2, 6), sticky=tk.NSEW)

    lbl_log: ttk.Label = ttk.Label(frm_root, text="ログファイル末尾プレビュー（最新25行）:")
    lbl_log.grid(row=6, column=0, columnspan=2, sticky=tk.W)

    txt_log: tk.Text = tk.Text(
        frm_root, height=7, font=("Consolas", 9), undo=True
    )
    txt_log.grid(row=7, column=0, columnspan=2, pady=(2, 0), sticky=tk.NSEW)

    btn_format: ttk.Button = ttk.Button(
        frm_buttons,
        text="format_exception_traceback 実行",
        command=partial(_on_format_traceback_click, ent_message, txt_result, log_callback),
    )
    btn_format.pack(side=tk.LEFT, padx=(0, 6))

    btn_summary: ttk.Button = ttk.Button(
        frm_buttons,
        text="build_error_summary 実行",
        command=partial(_on_build_summary_click, ent_message, txt_result, log_callback),
    )
    btn_summary.pack(side=tk.LEFT, padx=(0, 6))

    btn_record: ttk.Button = ttk.Button(
        frm_buttons,
        text="record_exception_log 実行",
        command=partial(
            _on_record_log_click,
            fws_logger_obj,
            ent_tag,
            ent_message,
            txt_log,
            log_callback,
        ),
    )
    btn_record.pack(side=tk.LEFT, padx=(0, 6))

    btn_global_hook: ttk.Button = ttk.Button(
        frm_buttons,
        text="setup_global_exception_handler 検証",
        command=partial(
            _on_global_handler_test_click,
            fws_logger_obj,
            ent_message,
            txt_result,
            txt_log,
            log_callback,
        ),
    )
    btn_global_hook.pack(side=tk.LEFT)

    _refresh_log_preview(txt_log)
#endregion
