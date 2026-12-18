"""
Summary:
    fws_exception 単体動作確認デモモジュール。
Description:
    FwsAppError / FwsValidationError の例外階層と @with_error_handling デコレータによる
    例外捕捉・スタックトレース整形・ログ記録をボタン操作時のみ発火させて確認するデモUIを構築します。
Attachment:
    なし
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
import io
import logging
import tkinter as tk
from tkinter import ttk

from fws_lib.general import fws_exception


def _create_memory_logger(buffer: io.StringIO) -> logging.Logger:
    """
    Summary:
        スタックトレースをメモリバッファへ記録するデモ用ロガーを生成します。
    Description:
        StringIO バッファへ出力する StreamHandler を設定した一時ロガーを構成して返却します。
    Args:
        buffer: io.StringIO - ログ出力先のインメモリ文字列バッファ。
    Returns:
        logging.Logger - 設定済みのデモ用ロガーオブジェクト。
    """
    logger_obj: logging.Logger = logging.getLogger("fws_exception_demo_logger")
    logger_obj.setLevel(logging.ERROR)
    logger_obj.propagate = False
    logger_obj.handlers.clear()
    handler: logging.StreamHandler[io.StringIO] = logging.StreamHandler(buffer)
    logger_obj.addHandler(handler)
    return logger_obj


def _raise_validation_error(message: str) -> None:
    """
    Summary:
        デモ用の FwsValidationError を送出します。
    Description:
        指定されたエラーメッセージで FwsValidationError 例外を発生させます。
    Args:
        message: str - 例外へ渡すエラーメッセージ文字列。
    Returns:
        None - 戻り値なし。
    """
    raise fws_exception.FwsValidationError(message)


def _run_normal_operation(value: str) -> str:
    """
    Summary:
        例外を送出しない正常処理を実行します。
    Description:
        渡された入力文字列を含む正常完了メッセージを整形して返却します。
    Args:
        value: str - 入力文字列。
    Returns:
        str - 正常終了メッセージ文字列。
    """
    return f"正常終了: '{value}'"


def _on_normal_click(
    ent_input: ttk.Entry,
    txt_result: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        with_error_handling 付きの正常処理を実行します。
    Description:
        正常処理を @with_error_handling でラップして実行し、戻り値を結果欄とログへ出力します。
    Args:
        ent_input: ttk.Entry - テストメッセージ入力欄。
        txt_result: tk.Text - 実行結果表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    buffer: io.StringIO = io.StringIO()
    logger_obj: logging.Logger = _create_memory_logger(buffer)
    wrapped_func: Callable[[str], str] = fws_exception.with_error_handling(
        title="正常テスト", ui_mode="console", logger_obj=logger_obj
    )(_run_normal_operation)

    result: str = wrapped_func(ent_input.get())
    txt_result.delete("1.0", tk.END)
    txt_result.insert("1.0", f"[正常実行]\n{result}")
    log_callback("fws_exception", result)


def _on_validation_error_click(
    ent_input: ttk.Entry,
    txt_result: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsValidationError を捕捉・整形してプレビューおよびログへ出力します。
    Description:
        ui_mode="console" の @with_error_handling を介して例外を捕捉し、
        メモリロガーへ出力されたスタックトレースを結果欄へ表示します。
    Args:
        ent_input: ttk.Entry - テストメッセージ入力欄。
        txt_result: tk.Text - 実行結果表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    buffer: io.StringIO = io.StringIO()
    logger_obj: logging.Logger = _create_memory_logger(buffer)
    wrapped_func: Callable[[str], None] = fws_exception.with_error_handling(
        title="入力検証エラー", ui_mode="console", logger_obj=logger_obj
    )(_raise_validation_error)

    detail: str = ent_input.get().strip() or "入力値が空または不正です"
    wrapped_func(detail)

    captured: str = buffer.getvalue().strip()
    txt_result.delete("1.0", tk.END)
    txt_result.insert("1.0", captured)
    log_callback("FwsValidationError", f"捕捉・整形完了: {detail}")


def _on_catch_hierarchy_click(
    ent_input: ttk.Entry,
    txt_result: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsValidationError が FwsAppError を継承していることを捕捉確認します。
    Description:
        FwsValidationError を送出して FwsAppError として捕捉し、継承関係とメッセージを結果欄へ表示します。
    Args:
        ent_input: ttk.Entry - テストメッセージ入力欄。
        txt_result: tk.Text - 実行結果表示テキスト欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail: str = ent_input.get().strip() or "サンプル検証エラー"
    try:
        raise fws_exception.FwsValidationError(detail)
    except fws_exception.FwsAppError as err:
        formatted: str = (
            f"捕捉クラス: {type(err).__name__}\n"
            f"isinstance(err, FwsAppError): {isinstance(err, fws_exception.FwsAppError)}\n"
            f"メッセージ: {err}"
        )
        txt_result.delete("1.0", tk.END)
        txt_result.insert("1.0", formatted)
        log_callback("FwsAppError", f"基底例外として捕捉: {type(err).__name__} - {err}")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_exception の単体動作確認ステージを構築します。
    Description:
        初期構築時は例外を送出せず、ボタン操作により正常処理・例外捕捉整形・
        例外継承階層確認を実行できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)
    frm_root.rowconfigure(3, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text="ボタン押下時のみ例外を送出・捕捉して整形結果を出力します（構築時は例外を発生させません）。",
    )
    lbl_guide.grid(row=0, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lbl_input: ttk.Label = ttk.Label(frm_root, text="テスト入力/メッセージ:")
    lbl_input.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_input: ttk.Entry = ttk.Entry(frm_root)
    ent_input.insert(0, "必須項目が未入力です")
    ent_input.grid(row=1, column=1, pady=4, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=2, column=0, columnspan=2, pady=6, sticky=tk.W)

    txt_result: tk.Text = tk.Text(
        frm_root, height=9, font=("Consolas", 9), undo=True
    )
    txt_result.insert(
        "1.0",
        "上部ボタンを押下すると with_error_handling および FwsAppError 捕捉結果が表示されます。",
    )
    txt_result.grid(row=3, column=0, columnspan=2, sticky=tk.NSEW)

    btn_normal: ttk.Button = ttk.Button(
        frm_buttons,
        text="正常処理 (@with_error_handling)",
        command=partial(_on_normal_click, ent_input, txt_result, log_callback),
    )
    btn_normal.pack(side=tk.LEFT, padx=(0, 6))

    btn_validation: ttk.Button = ttk.Button(
        frm_buttons,
        text="FwsValidationError 捕捉 (console+logger)",
        command=partial(
            _on_validation_error_click, ent_input, txt_result, log_callback
        ),
    )
    btn_validation.pack(side=tk.LEFT, padx=(0, 6))

    btn_hierarchy: ttk.Button = ttk.Button(
        frm_buttons,
        text="例外継承階層を確認 (FwsAppError)",
        command=partial(_on_catch_hierarchy_click, ent_input, txt_result, log_callback),
    )
    btn_hierarchy.pack(side=tk.LEFT)
