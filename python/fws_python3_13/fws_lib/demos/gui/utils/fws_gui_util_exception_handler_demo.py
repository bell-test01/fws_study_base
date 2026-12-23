"""
Summary:
    fws_gui_util_exception_handler 単体動作確認デモモジュール。
Description:
    setup_tkinter_exception_handler による tk.Tk.report_callback_exception フック登録、
    元ハンドラへの復元、メイン画面・子画面(Toplevel)からの未捕捉例外発火、
    および一時ログファイルへの記録確認をボタン操作トリガーで行うデモUIを構築します。
Attachment:
    なし
Version:
    5.8.0.0
"""
#region imports
from collections.abc import Callable
from functools import partial
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_log
from fws_lib.gui.utils import fws_gui_util_exception_handler
#endregion

_DEMO_LOG_PATH: Path = (
    Path(tempfile.gettempdir())
    / "fws_lib_demos"
    / "fws_gui_util_exception_handler_demo.log"
)


#region Classes
class FwsDemoHandlerState:
    """
    Summary:
        グローバル例外ハンドラの退避・登録状態を保持するデモ用状態クラス。
    Description:
        初回登録前の tk.Tk.report_callback_exception を退避し、
        ネスト登録防止およびデモ終了時の確実な復元を制御します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            退避ハンドラ参照および登録済みフラグを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.original_handler: Any = None
        """Any - 退避した元の tk.Tk.report_callback_exception"""
        self.is_registered: bool = False
        """bool - デモによるハンドラ登録状態フラグ"""
    #endregion
#endregion


#region Private Functions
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


def _restore_original_handler(
    fws_demo_handler_state_obj: FwsDemoHandlerState,
) -> bool:
    """
    Summary:
        退避していた元の tk.Tk.report_callback_exception を復元します。
    Description:
        デモによって登録中の場合のみ元ハンドラへ差し戻して登録フラグを解除します。
    Args:
        fws_demo_handler_state_obj: FwsDemoHandlerState - ハンドラ状態保持オブジェクト。
    Returns:
        bool - 復元を実行した場合は True、未登録のため何もしなかった場合は False。
    """
    if not fws_demo_handler_state_obj.is_registered:
        return False
    tk.Tk.report_callback_exception = fws_demo_handler_state_obj.original_handler  # type: ignore[method-assign]
    fws_demo_handler_state_obj.is_registered = False
    return True


def _on_register_click(
    fws_demo_handler_state_obj: FwsDemoHandlerState,
    fws_logger_obj: fws_log.FwsLogger,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        グローバル例外ハンドラを登録します。
    Description:
        初回登録時に元の tk.Tk.report_callback_exception を退避します。
        既にデモ登録済みの場合は先に元ハンドラへ復元してから再登録し、フックのネストを防ぎます。
    Args:
        fws_demo_handler_state_obj: FwsDemoHandlerState - ハンドラ状態保持オブジェクト。
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーインスタンス。
        lbl_status: ttk.Label - 現在の登録状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    if fws_demo_handler_state_obj.is_registered:
        # 二重ラップによるネストを防ぐため、再登録前に必ず元のハンドラへ戻す
        tk.Tk.report_callback_exception = fws_demo_handler_state_obj.original_handler  # type: ignore[method-assign]
    else:
        fws_demo_handler_state_obj.original_handler = tk.Tk.report_callback_exception

    fws_gui_util_exception_handler.setup_tkinter_exception_handler(
        fws_logger_obj,
        error_dialog_title="デモ例外エラー（グローバルハンドラ）",
    )
    fws_demo_handler_state_obj.is_registered = True
    lbl_status.configure(text="ハンドラ状態: 登録済み（デモ用フック有効）")
    log_callback("exception_handler", "グローバル例外ハンドラを登録しました")


def _on_restore_click(
    fws_demo_handler_state_obj: FwsDemoHandlerState,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        元の tk.Tk.report_callback_exception へ復元します。
    Description:
        退避済みハンドラが有効な場合に差し戻し、状態ラベルとイベントログを更新します。
    Args:
        fws_demo_handler_state_obj: FwsDemoHandlerState - ハンドラ状態保持オブジェクト。
        lbl_status: ttk.Label - 現在の登録状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    if _restore_original_handler(fws_demo_handler_state_obj):
        lbl_status.configure(text="ハンドラ状態: 未登録（元のハンドラへ復元済み）")
        log_callback("exception_handler", "元の report_callback_exception へ復元しました")
    else:
        log_callback("exception_handler", "現在デモ用ハンドラは登録されていません")


def _on_raise_main_exception_click(
    ent_error_msg: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        メイン画面イベント内から未捕捉の ValueError を送出します。
    Description:
        グローバルハンドラによる自動捕捉・ログ記録・ダイアログ表示を確認するために例外を送出します。
    Args:
        ent_error_msg: ttk.Entry - 例外メッセージ入力欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail_message: str = ent_error_msg.get().strip() or "メイン画面からの未捕捉 ValueError"
    log_callback("exception_handler", f"メイン画面から例外を送出: {detail_message}")
    raise ValueError(detail_message)


def _on_child_raise_exception_click(
    ent_error_msg: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        子画面(Toplevel)イベント内から未捕捉の ValueError を送出します。
    Description:
        子画面操作中の例外時に、ルートではなく子画面中央へエラーダイアログが出ることを確認します。
    Args:
        ent_error_msg: ttk.Entry - 例外メッセージ入力欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    detail_message: str = ent_error_msg.get().strip() or "子画面からの未捕捉 ValueError"
    log_callback("exception_handler", f"子画面から例外を送出: {detail_message}")
    raise ValueError(f"[子画面] {detail_message}")


def _on_open_child_click(
    parent: ttk.Frame,
    ent_error_msg: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        子画面(Toplevel)を親画面中央に開きます。
    Description:
        子画面内に例外送出ボタンを配置し、子画面中央にエラーダイアログが表示される動作を確認できます。
    Args:
        parent: ttk.Frame - デモ配置先の親フレーム。
        ent_error_msg: ttk.Entry - 例外メッセージ入力欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_root: tk.Misc = parent.winfo_toplevel()
    win_child: tk.Toplevel = tk.Toplevel(win_root)
    win_child.title("子画面（Toplevel）例外テスト")
    win_child.resizable(False, False)

    frm_child: ttk.Frame = ttk.Frame(win_child, padding=16)
    frm_child.pack(fill=tk.BOTH, expand=True)

    lbl_child: ttk.Label = ttk.Label(
        frm_child,
        text="ハンドラ登録後にボタンを押すと、この子画面中央にエラーダイアログが表示されます。",
    )
    lbl_child.pack(anchor=tk.W, pady=(0, 10))

    btn_child_raise: ttk.Button = ttk.Button(
        frm_child,
        text="子画面から例外を発生",
        command=partial(_on_child_raise_exception_click, ent_error_msg, log_callback),
    )
    btn_child_raise.pack(pady=(0, 6))

    # 子画面を親画面中央へ配置して操作対象フォーカスを移す
    win_child.update_idletasks()
    cw: int = win_child.winfo_width()
    ch: int = win_child.winfo_height()
    px: int = win_root.winfo_rootx()
    py: int = win_root.winfo_rooty()
    pw: int = win_root.winfo_width()
    ph: int = win_root.winfo_height()
    win_child.geometry(f"+{max(0, px + (pw - cw) // 2)}+{max(0, py + (ph - ch) // 2)}")
    win_child.focus_set()
    log_callback("exception_handler", "テスト用子画面（Toplevel）を開きました")


def _on_refresh_log_click(
    txt_log: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ログファイルプレビューを手動で最新化します。
    Description:
        一時ログファイルの末尾25行を再読み込みしてプレビュー欄へ反映します。
    Args:
        txt_log: tk.Text - ログ表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    _refresh_log_preview(txt_log)
    log_callback("exception_handler", "ログプレビューを手動更新しました")


def _on_parent_destroy(
    parent: ttk.Frame,
    fws_demo_handler_state_obj: FwsDemoHandlerState,
    fws_logger_obj: fws_log.FwsLogger,
    event: tk.Event,
) -> None:
    """
    Summary:
        親フレーム破棄時に元ハンドラの復元とロガーのクローズを行います。
    Description:
        fws_dev_preview 本体の例外フックへ影響を残さないよう、
        event.widget が parent 自身の場合のみ元ハンドラ復元とロガー解放を実行します。
    Args:
        parent: ttk.Frame - デモ配置先の親フレーム。
        fws_demo_handler_state_obj: FwsDemoHandlerState - ハンドラ状態保持オブジェクト。
        fws_logger_obj: fws_log.FwsLogger - クローズ対象のロガーインスタンス。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is parent:
        _restore_original_handler(fws_demo_handler_state_obj)
        fws_logger_obj.close()
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_util_exception_handler の単体動作確認ステージを構築します。
    Description:
        構築時点では setup_tkinter_exception_handler() を呼び出さず、
        ボタン操作によりハンドラ登録・復元・メイン/子画面からの例外送出・
        ログプレビュー更新を確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None (デモUIを構築、グローバルフックは未登録)
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)
    frm_root.rowconfigure(6, weight=1)

    fws_demo_handler_state_obj: FwsDemoHandlerState = FwsDemoHandlerState()
    fws_logger_obj: fws_log.FwsLogger = fws_log.FwsLogger(
        logger_name="fws_gui_util_exception_handler_demo",
        log_file_path=_DEMO_LOG_PATH,
        log_level=fws_log.FwsLogLevelEnum.INFO,
        is_enable_console=False,
    )
    parent.bind(
        "<Destroy>",
        partial(_on_parent_destroy, parent, fws_demo_handler_state_obj, fws_logger_obj),
        add="+",
    )

    lbl_path: ttk.Label = ttk.Label(
        frm_root,
        text=f"ログ出力先: {_DEMO_LOG_PATH}（構築時はフックを登録しません）",
    )
    lbl_path.grid(row=0, column=0, columnspan=2, pady=(0, 4), sticky=tk.W)

    lbl_status: ttk.Label = ttk.Label(
        frm_root,
        text="ハンドラ状態: 未登録",
    )
    lbl_status.grid(row=1, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lbl_err: ttk.Label = ttk.Label(frm_root, text="発生させる例外メッセージ:")
    lbl_err.grid(row=2, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_error_msg: ttk.Entry = ttk.Entry(frm_root)
    ent_error_msg.insert(0, "グローバル例外ハンドラ動作確認用 ValueError")
    ent_error_msg.grid(row=2, column=1, pady=4, sticky=tk.EW)

    frm_buttons_hook: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons_hook.grid(row=3, column=0, columnspan=2, pady=(6, 3), sticky=tk.W)

    frm_buttons_action: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons_action.grid(row=4, column=0, columnspan=2, pady=(3, 6), sticky=tk.W)

    lbl_log: ttk.Label = ttk.Label(frm_root, text="ログファイル末尾プレビュー（最新25行）:")
    lbl_log.grid(row=5, column=0, columnspan=2, sticky=tk.W)

    txt_log: tk.Text = tk.Text(frm_root, height=9, font=("Consolas", 9), undo=True)
    txt_log.grid(row=6, column=0, columnspan=2, pady=(2, 0), sticky=tk.NSEW)

    btn_register: ttk.Button = ttk.Button(
        frm_buttons_hook,
        text="ハンドラを登録",
        command=partial(
            _on_register_click,
            fws_demo_handler_state_obj,
            fws_logger_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_register.pack(side=tk.LEFT, padx=(0, 6))

    btn_restore: ttk.Button = ttk.Button(
        frm_buttons_hook,
        text="元のハンドラへ復元",
        command=partial(
            _on_restore_click,
            fws_demo_handler_state_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_restore.pack(side=tk.LEFT)

    btn_raise_main: ttk.Button = ttk.Button(
        frm_buttons_action,
        text="未捕捉例外を発生（メイン画面）",
        command=partial(_on_raise_main_exception_click, ent_error_msg, log_callback),
    )
    btn_raise_main.pack(side=tk.LEFT, padx=(0, 6))

    btn_open_child: ttk.Button = ttk.Button(
        frm_buttons_action,
        text="子画面（Toplevel）を開く",
        command=partial(_on_open_child_click, parent, ent_error_msg, log_callback),
    )
    btn_open_child.pack(side=tk.LEFT, padx=(0, 6))

    btn_refresh_log: ttk.Button = ttk.Button(
        frm_buttons_action,
        text="ログプレビュー更新",
        command=partial(_on_refresh_log_click, txt_log, log_callback),
    )
    btn_refresh_log.pack(side=tk.LEFT)

    _refresh_log_preview(txt_log)
#endregion
