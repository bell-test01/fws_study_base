"""
Summary:
    fws_gui_util_event_exception 単体動作確認デモモジュール。
Description:
    FwsEventException の @catch_exception デコレータによる正常実行・例外捕捉・
    一時ロガーへのスタックトレース記録・エラーダイアログ表示を
    ボタン操作トリガーで確認するデモUIを構築します。
Attachment:
    なし
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk

from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_event_exception

_DEMO_LOG_PATH: Path = (
    Path(tempfile.gettempdir())
    / "fws_lib_demos"
    / "fws_gui_util_event_exception_demo.log"
)


class FwsDemoEventTarget:
    """
    Summary:
        FwsEventException の親ウィンドウ解決確認用デモハンドラ保持クラス。
    Description:
        親ウィンドウ参照を属性として保持し、@catch_exception による
        エラーダイアログの親ウィンドウ自動解決動作を確認します。
    """

    #region Constructor
    def __init__(self, win_parent: tk.Misc) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ダイアログ表示時に親として解決されるトップレベルウィンドウ参照を保持します。
        Args:
            win_parent: tk.Misc - 親ウィンドウオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.win_parent: tk.Misc = win_parent
        """tk.Misc - 親ウィンドウ参照"""
    #endregion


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


def _execute_normal_action(
    _fws_demo_event_target_obj: FwsDemoEventTarget,
    fws_logger_obj: fws_log.FwsLogger,
    txt_log: tk.Text,
    log_callback: Callable[[str, str], None],
) -> str:
    """
    Summary:
        例外を発生させない正常イベント処理を実行します。
    Description:
        情報ログを出力してプレビュー欄を更新し、正常終了文字列を返却します。
    Args:
        _fws_demo_event_target_obj: FwsDemoEventTarget - 親ウィンドウ参照保持オブジェクト。
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーオブジェクト。
        txt_log: tk.Text - ログ表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        str - 正常完了を示す文字列 "OK"。
    """
    fws_logger_obj.output_info("正常イベント処理を実行しました")
    _refresh_log_preview(txt_log)
    log_callback("FwsEventException", "正常イベント処理がエラーなく完了しました")
    return "OK"


def _execute_failing_action(
    _fws_demo_event_target_obj: FwsDemoEventTarget,
    detail_message: str,
) -> None:
    """
    Summary:
        意図的に ValueError を発生させて catch_exception による捕捉を検証します。
    Description:
        指定メッセージで ValueError を送出し、デコレータによるログ記録とダイアログ表示を発火させます。
    Args:
        _fws_demo_event_target_obj: FwsDemoEventTarget - 親ウィンドウ参照保持オブジェクト。
        detail_message: str - 送出する例外メッセージ。
    Returns:
        None - 戻り値なし。
    """
    raise ValueError(detail_message)


def _on_run_normal_click(
    wrapped_normal_func: Callable[..., str],
    fws_demo_event_target_obj: FwsDemoEventTarget,
    fws_logger_obj: fws_log.FwsLogger,
    txt_log: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        デコレート済み正常イベントを呼び出します。
    Description:
        @catch_exception でラップされた正常処理を実行します。
    Args:
        wrapped_normal_func: Callable[..., str] - デコレート済み正常イベント関数。
        fws_demo_event_target_obj: FwsDemoEventTarget - 親ウィンドウ参照保持オブジェクト。
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーオブジェクト。
        txt_log: tk.Text - ログ表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    wrapped_normal_func(
        fws_demo_event_target_obj, fws_logger_obj, txt_log, log_callback
    )


def _on_run_exception_click(
    wrapped_failing_func: Callable[..., None],
    fws_demo_event_target_obj: FwsDemoEventTarget,
    ent_error_msg: ttk.Entry,
    txt_log: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        デコレート済み例外イベントを呼び出し、捕捉後のログを画面反映します。
    Description:
        入力された例外メッセージで @catch_exception 付与関数を実行し、
        捕捉された例外ログをテキスト欄へ再読込してイベントログを記録します。
    Args:
        wrapped_failing_func: Callable[..., None] - デコレート済み例外イベント関数。
        fws_demo_event_target_obj: FwsDemoEventTarget - 親ウィンドウ参照保持オブジェクト。
        ent_error_msg: ttk.Entry - 例外メッセージ入力欄。
        txt_log: tk.Text - ログ表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail_message: str = ent_error_msg.get().strip() or "デモ用のテスト例外です"
    wrapped_failing_func(fws_demo_event_target_obj, detail_message)
    _refresh_log_preview(txt_log)
    log_callback(
        "FwsEventException",
        f"例外を安全に捕捉しました（ログ記録・ダイアログ表示完了）: {detail_message}",
    )


def _on_container_destroy(
    container: ttk.Frame,
    fws_logger_obj: fws_log.FwsLogger,
    event: tk.Event,
) -> None:
    """
    Summary:
        ステージ破棄時にデモ用ロガーを確実にクローズします。
    Description:
        破棄イベント対象がルートコンテナ自身である場合のみロガーのハンドラを解放します。
    Args:
        container: ttk.Frame - デモルートコンテナフレーム。
        fws_logger_obj: fws_log.FwsLogger - クローズ対象のロガーオブジェクト。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is container:
        fws_logger_obj.close()


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsEventException の単体動作確認ステージを構築します。
    Description:
        一時ロガーおよび FwsEventException デコレータを準備し、
        ボタン操作で正常イベントと例外捕捉イベントを発火できるデモUIを構築します。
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

    fws_logger_obj: fws_log.FwsLogger = fws_log.FwsLogger(
        logger_name="fws_gui_util_event_exception_demo",
        log_file_path=_DEMO_LOG_PATH,
        log_level=fws_log.FwsLogLevelEnum.INFO,
        is_enable_console=False,
    )
    frm_root.bind(
        "<Destroy>", partial(_on_container_destroy, frm_root, fws_logger_obj), add="+"
    )

    fws_event_exception_obj: fws_gui_util_event_exception.FwsEventException = (
        fws_gui_util_event_exception.FwsEventException(
            fws_logger_obj=fws_logger_obj,
            error_dialog_title="デモ例外捕捉確認",
        )
    )
    wrapped_normal_func: Callable[..., str] = fws_event_exception_obj.catch_exception(
        _execute_normal_action
    )
    wrapped_failing_func: Callable[..., None] = fws_event_exception_obj.catch_exception(
        _execute_failing_action
    )
    fws_demo_event_target_obj: FwsDemoEventTarget = FwsDemoEventTarget(
        parent.winfo_toplevel()
    )

    lbl_path: ttk.Label = ttk.Label(
        frm_root,
        text=f"ログ出力先: {_DEMO_LOG_PATH}（ボタン押下時のみ例外発火・捕捉を実行します）",
    )
    lbl_path.grid(row=0, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lbl_err: ttk.Label = ttk.Label(frm_root, text="発生させる例外メッセージ:")
    lbl_err.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_error_msg: ttk.Entry = ttk.Entry(frm_root)
    ent_error_msg.insert(0, "catch_exception 動作確認用 ValueError")
    ent_error_msg.grid(row=1, column=1, pady=4, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=2, column=0, columnspan=2, pady=6, sticky=tk.W)

    txt_log: tk.Text = tk.Text(frm_root, height=9, font=("Consolas", 9), undo=True)
    txt_log.grid(row=3, column=0, columnspan=2, sticky=tk.NSEW)

    btn_normal: ttk.Button = ttk.Button(
        frm_buttons,
        text="正常イベントを実行",
        command=partial(
            _on_run_normal_click,
            wrapped_normal_func,
            fws_demo_event_target_obj,
            fws_logger_obj,
            txt_log,
            log_callback,
        ),
    )
    btn_normal.pack(side=tk.LEFT, padx=(0, 6))

    btn_exception: ttk.Button = ttk.Button(
        frm_buttons,
        text="例外発生イベントを実行 (catch_exception)",
        command=partial(
            _on_run_exception_click,
            wrapped_failing_func,
            fws_demo_event_target_obj,
            ent_error_msg,
            txt_log,
            log_callback,
        ),
    )
    btn_exception.pack(side=tk.LEFT)

    _refresh_log_preview(txt_log)
