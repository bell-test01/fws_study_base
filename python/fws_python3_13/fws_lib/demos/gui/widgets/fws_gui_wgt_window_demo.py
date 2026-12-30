"""
Summary:
    fws_gui_wgt_window 単体動作確認デモモジュール。
Description:
    ボタン押下で開く隔離された FwsToplevel に対して、
    set_window_size()（正常値・不正値スキップ）、get_normal_window_size()、
    および @on_event / set_event_handler()（None 解除含む）/ has_event_handler() / emit_event()
    （scope による振り分けを含む）による
    デコレータ自動イベントディスパッチの動作を確認できるデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region constants
EVENT_BTN_PING_CLICK: str = "btn_ping_click"
"""str - 戻り値確認用のデモイベント名"""

EVENT_BTN_NOTIFY_CLICK: str = "btn_notify_click"
"""str - 通知確認用のデモイベント名"""

SCOPE_SOURCE: str = "source"
"""str - Ping イベント振り分け確認用の source スコープ名"""

SCOPE_TARGET: str = "target"
"""str - Ping イベント振り分け確認用の target スコープ名"""
#endregion


#region classes
class FwsDemoWindowEventHandler:
    """
    Summary:
        デモ用 FwsToplevel からのイベントを受信してログへ出力するハンドラクラス。
    Description:
        @on_event デコレータでマークしたメソッド群を FwsToplevel.set_event_handler() へ
        登録し、子フレームから emit_event() されたイベントが到達することを確認します。
    Example:
        fws_demo_window_event_handler_obj = FwsDemoWindowEventHandler(log_callback)
        # -> <FwsDemoWindowEventHandler object>
    """

    #region Constructor
    def __init__(self, log_callback: Callable[[str, str], None]) -> None:
        """
        Summary:
            イベント受信内容を出力するログコールバックを保持します。
        Description:
            受け取った log_callback をインスタンス変数に格納して初期化します。
        Args:
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_demo_window_event_handler_obj = FwsDemoWindowEventHandler(log_callback)
            # -> <FwsDemoWindowEventHandler object>
        """
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(EVENT_BTN_PING_CLICK)
    def btn_ping_click(self, source_label: str, count: int) -> str:
        """
        Summary:
            Ping イベント（スコープなし）受信時の処理を行い、応答文字列を返却します。
        Description:
            受信元ラベルと通番をログへ出力し、emit_event() の戻り値伝播確認用の文字列を返します。
        Args:
            source_label: str - イベント発火元の表示名。
            count: int - 発火回数カウンタ。
        Returns:
            str - 応答確認用文字列。
        UserAction:
            Ping 送出ボタンクリック - イベントログへ受信内容が出力され、応答文字列が返却される。
        """
        reply: str = f"ACK:{source_label}#{count}"
        self._log_callback(
            "fws_gui_wgt_window",
            f"@on_event({EVENT_BTN_PING_CLICK}) 受信: source={source_label}, count={count} -> {reply}",
        )
        return reply

    @fws_gui_wgt_window.on_event(EVENT_BTN_PING_CLICK, scope=SCOPE_SOURCE)
    def btn_source_ping_click(self, source_label: str, count: int) -> str:
        """
        Summary:
            Ping イベント（scope=source）受信時の処理を行い、応答文字列を返却します。
        Description:
            同一イベント名で scope=SCOPE_SOURCE を指定した発火を受信し、
            振り分け先確認用の応答文字列を返します。
        Args:
            source_label: str - イベント発火元の表示名。
            count: int - 発火回数カウンタ。
        Returns:
            str - source スコープ応答確認用文字列。
        UserAction:
            Ping(source) 送出ボタンクリック - source スコープ用ハンドラが呼び出され、応答文字列が返却される。
        """
        reply: str = f"ACK[{SCOPE_SOURCE}]:{source_label}#{count}"
        self._log_callback(
            "fws_gui_wgt_window",
            (
                f"@on_event({EVENT_BTN_PING_CLICK}, scope={SCOPE_SOURCE}) 受信: "
                f"source={source_label}, count={count} -> {reply}"
            ),
        )
        return reply

    @fws_gui_wgt_window.on_event(EVENT_BTN_PING_CLICK, scope=SCOPE_TARGET)
    def btn_target_ping_click(self, source_label: str, count: int) -> str:
        """
        Summary:
            Ping イベント（scope=target）受信時の処理を行い、応答文字列を返却します。
        Description:
            同一イベント名で scope=SCOPE_TARGET を指定した発火を受信し、
            振り分け先確認用の応答文字列を返します。
        Args:
            source_label: str - イベント発火元の表示名。
            count: int - 発火回数カウンタ。
        Returns:
            str - target スコープ応答確認用文字列。
        UserAction:
            Ping(target) 送出ボタンクリック - target スコープ用ハンドラが呼び出され、応答文字列が返却される。
        """
        reply: str = f"ACK[{SCOPE_TARGET}]:{source_label}#{count}"
        self._log_callback(
            "fws_gui_wgt_window",
            (
                f"@on_event({EVENT_BTN_PING_CLICK}, scope={SCOPE_TARGET}) 受信: "
                f"source={source_label}, count={count} -> {reply}"
            ),
        )
        return reply

    @fws_gui_wgt_window.on_event(EVENT_BTN_NOTIFY_CLICK)
    def btn_notify_click(self, message: str) -> None:
        """
        Summary:
            通知イベント受信時の処理を行い、メッセージをログへ出力します。
        Description:
            子フレームから送出された通知メッセージをログ欄へ追記します。
        Args:
            message: str - 送出された通知メッセージ。
        Returns:
            None - 戻り値なし。
        UserAction:
            Notify 送出ボタンクリック - イベントログへ通知メッセージが出力される。
        """
        self._log_callback(
            "fws_gui_wgt_window",
            f"@on_event({EVENT_BTN_NOTIFY_CLICK}) 受信: {message}",
        )
    #endregion
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_wgt_window（FwsTk / FwsToplevel）の単体動作確認ステージを構築します。
    Description:
        本体メインウィンドウを保護するため、ボタン押下で隔離された FwsToplevel を起動し、
        サイズ設定・不正値スキップ・通常サイズ取得およびデコレータイベントディスパッチを
        確認できるデモUIを作成します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(frm_stage, log_callback)
        # -> None（デモUIを指定フレーム内へ構築）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "ボタンで隔離された FwsToplevel を開いて検証します"
            "（サイズ操作・@on_event / emit_event 連携）。"
        ),
    )
    lbl_guide.grid(row=0, column=0, pady=(0, 8), sticky=tk.W)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=1, column=0, pady=(0, 6), sticky=tk.W)

    frm_event_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_event_buttons.grid(row=2, column=0, pady=(0, 6), sticky=tk.W)

    frm_scope_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_scope_buttons.grid(row=3, column=0, pady=(0, 6), sticky=tk.W)

    frm_handler_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_handler_buttons.grid(row=4, column=0, pady=(0, 8), sticky=tk.W)

    lbl_status: ttk.Label = ttk.Label(frm_root, text="テストウィンドウ状態: 未起動")
    lbl_status.grid(row=5, column=0, sticky=tk.W)

    window_state: dict[str, Any] = {
        "fws_toplevel_obj": None,
        "frm_child": None,
        "event_count": 0,
    }

    btn_open: ttk.Button = ttk.Button(
        frm_buttons,
        text="FwsToplevel を開く",
        command=partial(
            _on_open_window_click, frm_root, window_state, lbl_status, log_callback
        ),
    )
    btn_open.pack(side=tk.LEFT, padx=(0, 6))

    btn_set_480: ttk.Button = ttk.Button(
        frm_buttons,
        text="サイズ設定 480x300 (set_window_size)",
        command=partial(
            _on_set_size_click, window_state, 480, 300, lbl_status, log_callback
        ),
    )
    btn_set_480.pack(side=tk.LEFT, padx=(0, 6))

    btn_fallback: ttk.Button = ttk.Button(
        frm_buttons,
        text="不正値スキップ確認 (set_window_size)",
        command=partial(
            _on_set_invalid_size_click, window_state, lbl_status, log_callback
        ),
    )
    btn_fallback.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_size: ttk.Button = ttk.Button(
        frm_buttons,
        text="通常サイズ取得 (get_normal_window_size)",
        command=partial(
            _on_get_size_click, window_state, lbl_status, log_callback
        ),
    )
    btn_get_size.pack(side=tk.LEFT)

    btn_emit_ping: ttk.Button = ttk.Button(
        frm_event_buttons,
        text="子フレームからイベント送出 (emit_event: Ping)",
        command=partial(
            _on_emit_ping_click, window_state, "デモ画面操作", lbl_status, log_callback
        ),
    )
    btn_emit_ping.pack(side=tk.LEFT, padx=(0, 6))

    btn_emit_notify: ttk.Button = ttk.Button(
        frm_event_buttons,
        text="子フレームから通知送出 (emit_event: Notify)",
        command=partial(
            _on_emit_notify_click, window_state, "デモ画面からの通知", log_callback
        ),
    )
    btn_emit_notify.pack(side=tk.LEFT)

    btn_emit_source_ping: ttk.Button = ttk.Button(
        frm_scope_buttons,
        text=f"Ping 送出 (scope={SCOPE_SOURCE})",
        command=partial(
            _on_emit_ping_click,
            window_state,
            "デモ画面操作(source)",
            lbl_status,
            log_callback,
            scope=SCOPE_SOURCE,
        ),
    )
    btn_emit_source_ping.pack(side=tk.LEFT, padx=(0, 6))

    btn_emit_target_ping: ttk.Button = ttk.Button(
        frm_scope_buttons,
        text=f"Ping 送出 (scope={SCOPE_TARGET})",
        command=partial(
            _on_emit_ping_click,
            window_state,
            "デモ画面操作(target)",
            lbl_status,
            log_callback,
            scope=SCOPE_TARGET,
        ),
    )
    btn_emit_target_ping.pack(side=tk.LEFT)

    btn_check_handler: ttk.Button = ttk.Button(
        frm_handler_buttons,
        text="ハンドラ有無確認 (has_event_handler)",
        command=partial(
            _on_check_handler_click, window_state, lbl_status, log_callback
        ),
    )
    btn_check_handler.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear_handler: ttk.Button = ttk.Button(
        frm_handler_buttons,
        text="ハンドラ解除 (set_event_handler(None))",
        command=partial(
            _on_clear_handler_click, window_state, lbl_status, log_callback
        ),
    )
    btn_clear_handler.pack(side=tk.LEFT, padx=(0, 6))

    btn_restore_handler: ttk.Button = ttk.Button(
        frm_handler_buttons,
        text="ハンドラ再登録 (set_event_handler)",
        command=partial(
            _on_restore_handler_click, window_state, lbl_status, log_callback
        ),
    )
    btn_restore_handler.pack(side=tk.LEFT)
#endregion


#region Private Functions
def _get_active_window(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> fws_gui_wgt_window.FwsToplevel | None:
    """
    Summary:
        生存中の検証用 FwsToplevel インスタンスを取得します。
    Description:
        未起動または破棄済みの場合はログで案内して None を返却します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        fws_gui_wgt_window.FwsToplevel | None - 有効なウィンドウ。未起動時は None。
    """
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel | None = window_state.get(
        "fws_toplevel_obj"
    )
    if fws_toplevel_obj is None or not fws_toplevel_obj.winfo_exists():
        window_state["fws_toplevel_obj"] = None
        log_callback(
            "fws_gui_wgt_window",
            "先に「FwsToplevel を開く」ボタンを押して対象ウィンドウを起動してください",
        )
        return None
    return fws_toplevel_obj


def _on_window_destroy(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel,
    event: tk.Event,
) -> None:
    """
    Summary:
        検証用 FwsToplevel 破棄時に参照と状態表示をリセットします。
    Description:
        破棄イベント対象が検証ウィンドウ自身の場合のみクリア処理を行います。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel - 監視対象ウィンドウ。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is fws_toplevel_obj:
        window_state["fws_toplevel_obj"] = None
        window_state["frm_child"] = None
        if lbl_status.winfo_exists():
            lbl_status.configure(text="テストウィンドウ状態: 未起動")


def _on_open_window_click(
    parent_frame: ttk.Frame,
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用の FwsToplevel を生成して親ウィンドウ中央へ配置します。
    Description:
        既に開いている場合は前面表示し、未起動時は新規作成して初期サイズ 420x320 を設定します。
        同時にデモ用イベントハンドラを登録し、子フレーム上に emit_event 検証ボタンを配置します。
    Args:
        parent_frame: ttk.Frame - デモルートフレーム。
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    existing: fws_gui_wgt_window.FwsToplevel | None = window_state.get(
        "fws_toplevel_obj"
    )
    if existing is not None and existing.winfo_exists():
        fws_gui_util_window.bring_to_front(existing)
        log_callback("fws_gui_wgt_window", "既存の FwsToplevel を前面表示しました")
        return

    parent_top: tk.Misc = parent_frame.winfo_toplevel()
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel = fws_gui_wgt_window.FwsToplevel(
        parent_top
    )
    fws_toplevel_obj.title("FwsToplevel 検証ウィンドウ")
    fws_toplevel_obj.set_event_handler(FwsDemoWindowEventHandler(log_callback))
    fws_gui_util_window.setup_child_window(
        fws_toplevel_obj, parent_frame, "420x320", default_width=420, default_height=320
    )
    fws_gui_util_window.bind_escape_to_close(fws_toplevel_obj)

    window_state["fws_toplevel_obj"] = fws_toplevel_obj
    lbl_status.configure(text="テストウィンドウ状態: 起動中（Escキーでも閉じられます）")
    fws_toplevel_obj.bind(
        "<Destroy>",
        partial(_on_window_destroy, window_state, lbl_status, fws_toplevel_obj),
        add="+",
    )

    frm_body: ttk.Frame = ttk.Frame(fws_toplevel_obj, padding=14)
    frm_body.pack(fill=tk.BOTH, expand=True)
    ttk.Label(
        frm_body,
        text=(
            "FwsToplevel のサイズ設定・取得および\n"
            "イベントディスパッチの検証ウィンドウです。"
        ),
        justify=tk.LEFT,
    ).pack(anchor=tk.W, pady=(0, 10))

    frm_child: ttk.LabelFrame = ttk.LabelFrame(
        frm_body,
        text="子フレーム（emit_event 送出元）",
        padding=10,
    )
    frm_child.pack(fill=tk.X, expand=False)
    window_state["frm_child"] = frm_child

    ttk.Button(
        frm_child,
        text="子フレームから Ping 送出（戻り値あり）",
        command=partial(
            _on_emit_ping_click, window_state, "子フレーム", lbl_status, log_callback
        ),
    ).pack(fill=tk.X, pady=(0, 6))

    ttk.Button(
        frm_child,
        text=f"子フレームから Ping 送出（scope={SCOPE_SOURCE}）",
        command=partial(
            _on_emit_ping_click,
            window_state,
            "子フレーム(source)",
            lbl_status,
            log_callback,
            scope=SCOPE_SOURCE,
        ),
    ).pack(fill=tk.X, pady=(0, 6))

    ttk.Button(
        frm_child,
        text=f"子フレームから Ping 送出（scope={SCOPE_TARGET}）",
        command=partial(
            _on_emit_ping_click,
            window_state,
            "子フレーム(target)",
            lbl_status,
            log_callback,
            scope=SCOPE_TARGET,
        ),
    ).pack(fill=tk.X, pady=(0, 6))

    ttk.Button(
        frm_child,
        text="子フレームから Notify 送出",
        command=partial(
            _on_emit_notify_click, window_state, "子フレームからの通知", log_callback
        ),
    ).pack(fill=tk.X)

    log_callback(
        "fws_gui_wgt_window",
        "FwsToplevel を起動し、FwsDemoWindowEventHandler を登録しました (420x320)",
    )


def _on_set_size_click(
    window_state: dict[str, Any],
    width: int,
    height: int,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用 FwsToplevel へ指定サイズを set_window_size() で適用します。
    Description:
        サイズ適用後に get_normal_window_size() の結果を表示・ログ出力します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        width: int - 設定幅（ピクセル）。
        height: int - 設定高さ（ピクセル）。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel | None = _get_active_window(
        window_state, log_callback
    )
    if fws_toplevel_obj is None:
        return
    fws_toplevel_obj.set_window_size(width, height)
    fws_toplevel_obj.update_idletasks()
    size: tuple[int, int] | None = fws_toplevel_obj.get_normal_window_size()
    lbl_status.configure(text=f"テストウィンドウ状態: 通常サイズ={size}")
    log_callback(
        "fws_gui_wgt_window",
        f"set_window_size({width}, {height}) -> {size}",
    )


def _on_set_invalid_size_click(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        不正値指定時に現在サイズを維持してスキップすることを確認します。
    Description:
        bool と負数を渡して set_window_size() を呼び出し、結果サイズを表示・ログ出力します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel | None = _get_active_window(
        window_state, log_callback
    )
    if fws_toplevel_obj is None:
        return
    fws_toplevel_obj.set_window_size(True, -100)
    fws_toplevel_obj.update_idletasks()
    size: tuple[int, int] | None = fws_toplevel_obj.get_normal_window_size()
    lbl_status.configure(text=f"テストウィンドウ状態: 不正値スキップ後サイズ={size}")
    log_callback(
        "fws_gui_wgt_window",
        f"set_window_size(True, -100) -> {size}（現在サイズ維持）",
    )


def _on_get_size_click(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用 FwsToplevel の通常サイズを取得して表示・ログ出力します。
    Description:
        get_normal_window_size() の戻り値をラベルとイベントログへ出力します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel | None = _get_active_window(
        window_state, log_callback
    )
    if fws_toplevel_obj is None:
        return
    size: tuple[int, int] | None = fws_toplevel_obj.get_normal_window_size()
    lbl_status.configure(text=f"テストウィンドウ状態: 通常サイズ={size}")
    log_callback("fws_gui_wgt_window", f"get_normal_window_size() -> {size}")


def _on_emit_ping_click(
    window_state: dict[str, Any],
    source_label: str,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
    scope: str = "",
) -> None:
    """
    Summary:
        検証用 FwsToplevel 配下の子フレームから Ping イベントを送出します。
    Description:
        emit_event() の戻り値を取得し、状態ラベルとイベントログへ出力します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        source_label: str - 発火元の表示名。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        scope: str - 同一イベントの振り分け先スコープ名。既定値は空文字。
    Returns:
        None - 戻り値なし。
    """
    if _get_active_window(window_state, log_callback) is None:
        return
    frm_child: ttk.LabelFrame = window_state["frm_child"]
    next_count: int = window_state["event_count"] + 1
    window_state["event_count"] = next_count
    reply: Any = fws_gui_wgt_window.emit_event(
        frm_child,
        EVENT_BTN_PING_CLICK,
        source_label,
        next_count,
        scope=scope,
    )
    event_label: str = (
        f"{EVENT_BTN_PING_CLICK}, scope={scope}" if scope else EVENT_BTN_PING_CLICK
    )
    lbl_status.configure(text=f"テストウィンドウ状態: emit_event 応答={reply}")
    log_callback("fws_gui_wgt_window", f"emit_event({event_label}) 戻り値 -> {reply}")


def _on_emit_notify_click(
    window_state: dict[str, Any],
    message: str,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用 FwsToplevel 配下の子フレームから通知イベントを送出します。
    Description:
        emit_event() を用いて Notify イベントを発火し、登録済みハンドラへ委譲します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        message: str - 送出する通知メッセージ。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    if _get_active_window(window_state, log_callback) is None:
        return
    frm_child: ttk.LabelFrame = window_state["frm_child"]
    fws_gui_wgt_window.emit_event(frm_child, EVENT_BTN_NOTIFY_CLICK, message)


def _on_check_handler_click(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        has_event_handler() による登録有無の確認結果を表示・ログ出力します。
    Description:
        Ping（スコープなし・source）・未登録イベントの登録有無を
        fws_gui_wgt_window.has_event_handler() で確認し、ラベルおよびログへ出力します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    if _get_active_window(window_state, log_callback) is None:
        return
    frm_child: ttk.LabelFrame = window_state["frm_child"]
    has_ping: bool = fws_gui_wgt_window.has_event_handler(
        frm_child, EVENT_BTN_PING_CLICK
    )
    has_source: bool = fws_gui_wgt_window.has_event_handler(
        frm_child, EVENT_BTN_PING_CLICK, scope=SCOPE_SOURCE
    )
    has_unknown: bool = fws_gui_wgt_window.has_event_handler(
        frm_child, "btn_unregistered_click"
    )
    summary: str = f"ping={has_ping}, ping[source]={has_source}, unknown={has_unknown}"
    lbl_status.configure(text=f"テストウィンドウ状態: has_event_handler -> {summary}")
    log_callback("fws_gui_wgt_window", f"has_event_handler(): {summary}")


def _on_clear_handler_click(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        set_event_handler(None) を呼び出してイベントハンドラ登録を解除します。
    Description:
        検証用 FwsToplevel の登録済みハンドラを全クリアし、解除後の has_event_handler() 結果を出力します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel | None = _get_active_window(
        window_state, log_callback
    )
    if fws_toplevel_obj is None:
        return
    fws_toplevel_obj.set_event_handler(None)
    has_ping: bool = fws_toplevel_obj.has_event_handler(EVENT_BTN_PING_CLICK)
    lbl_status.configure(
        text=f"テストウィンドウ状態: ハンドラ解除済み (ping={has_ping})"
    )
    log_callback(
        "fws_gui_wgt_window",
        f"set_event_handler(None) 実行: has_event_handler(ping) -> {has_ping}",
    )


def _on_restore_handler_click(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        デモ用イベントハンドラを再度 FwsToplevel へ登録します。
    Description:
        解除確認後に再度 @on_event ハンドラ受信を検証できるよう、
        FwsDemoWindowEventHandler を set_event_handler() で再登録します。
    Args:
        window_state: dict[str, Any] - 検証ウィンドウ参照保持辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_toplevel_obj: fws_gui_wgt_window.FwsToplevel | None = _get_active_window(
        window_state, log_callback
    )
    if fws_toplevel_obj is None:
        return
    fws_toplevel_obj.set_event_handler(FwsDemoWindowEventHandler(log_callback))
    has_ping: bool = fws_toplevel_obj.has_event_handler(EVENT_BTN_PING_CLICK)
    lbl_status.configure(
        text=f"テストウィンドウ状態: ハンドラ再登録済み (ping={has_ping})"
    )
    log_callback(
        "fws_gui_wgt_window",
        f"set_event_handler(FwsDemoWindowEventHandler) 再登録: has_event_handler(ping) -> {has_ping}",
    )
#endregion
