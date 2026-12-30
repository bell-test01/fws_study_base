"""
Summary:
    サイズ設定・通常サイズ取得およびデコレータ駆動イベントディスパッチを備えたウィンドウ基底クラスモジュール。
Description:
    tk.Tk および tk.Toplevel を継承し、fws_gui_util_window の
    set_window_size / get_normal_window_size を自身メソッドとして統一公開するとともに、
    @on_event デコレータでマークされたハンドラへのイベントルーティング機能
    （set_event_handler / has_event_handler / emit_event、scope による同一イベントの振り分け対応）を
    FwsTk および FwsToplevel に提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
import tkinter as tk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_window
#endregion


#region constants
_EVENT_KEYS_ATTR: str = "_fws_handled_event_keys"
"""str - @on_event でハンドラ関数へ付与する (イベント名, スコープ) タプル属性名"""
#endregion


#region classes
class FwsTk(tk.Tk):
    """
    Summary:
        サイズ設定・通常サイズ取得およびイベントディスパッチを備えたメインウィンドウ基底クラス。
    Description:
        tk.Tk を継承し、set_window_size() と get_normal_window_size() を
        fws_gui_util_window への委譲メソッドとして提供します。
        また、set_event_handler() で登録したハンドラオブジェクトの @on_event メソッドへ
        emit_event() 経由でイベントをディスパッチします。
        独自配色を持たないため、テーマ再適用フックは不要です。
    Example:
        fws_tk_obj = FwsTk()
        fws_tk_obj.set_window_size(1024, 720)
        # -> <FwsTk object>
    """

    #region Constructor
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """
        Summary:
            FwsTk インスタンスとイベントハンドラ辞書を初期化します。
        Description:
            tk.Tk の初期化をそのまま実行し、(イベント名, スコープ) とハンドラ関数の対応辞書を空で準備します。
        Args:
            *args: Any - tk.Tk へ透過的に渡す位置引数。
            **kwargs: Any - tk.Tk へ透過的に渡すキーワード引数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_tk_obj = FwsTk()
            # -> <FwsTk object>
        """
        super().__init__(*args, **kwargs)
        self._event_handlers: dict[tuple[str, str], Callable[..., Any]] = {}
        """dict[tuple[str, str], Callable[..., Any]] - (イベント名, スコープ) とバウンドハンドラ関数の対応辞書"""
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_window_size(
        self,
        width: Any,
        height: Any,
    ) -> None:
        """
        Summary:
            検証済みのウィンドウサイズ（幅x高さ）を自身へ適用します。
        Description:
            fws_gui_util_window.set_window_size() へ委譲し、有効な正数ペアの場合のみ適用します。
            無効値・None・bool・0 以下の場合は何もしません（現在サイズ・初期サイズを維持）。
        Args:
            width: Any - 適用候補のウィンドウ幅。
            height: Any - 適用候補のウィンドウ高さ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_tk_obj.set_window_size(1024, 720)
            # -> None（サイズ "1024x720" を適用）
        """
        fws_gui_util_window.set_window_size(self, width, height)

    def get_normal_window_size(self) -> tuple[int, int] | None:
        """
        Summary:
            通常状態（normal）時の自身のサイズ（幅, 高さ）を取得します。
        Description:
            fws_gui_util_window.get_normal_window_size() へ委譲し、
            最大化・最小化・未描画・破棄済み時は None を返却します。
        Args:
            なし
        Returns:
            tuple[int, int] | None - 通常状態の (幅, 高さ) タプル。取得不可時は None。
        Example:
            size = fws_tk_obj.get_normal_window_size()
            # -> (1024, 720)
        """
        return fws_gui_util_window.get_normal_window_size(self)

    def set_event_handler(self, handler: Any | None) -> None:
        """
        Summary:
            イベントハンドラオブジェクトを解析して受信マップを登録、または登録を解除します。
        Description:
            handler のクラス定義を走査し、@on_event でマークされたメソッドを
            (イベント名, スコープ) 辞書として保持します。既存登録がある場合は新しい辞書で置き換えます。
            handler に None を指定した場合は登録済みハンドラを全クリアします。
        Args:
            handler: Any | None - @on_event 付きメソッドを持つハンドラオブジェクト。None 指定時は登録解除。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError - 同一の (イベント名, スコープ) に対して複数のハンドラが重複定義されている場合。
        Example:
            fws_tk_obj.set_event_handler(fws_event_main_obj)
            fws_tk_obj.set_event_handler(None)
            # -> None
        """
        if handler is None:
            self._event_handlers = {}
            return
        self._event_handlers = _collect_event_handlers(handler)
    #endregion

    def has_event_handler(self, event_name: str, scope: str = "") -> bool:
        """
        Summary:
            指定したイベント名およびスコープに対応するハンドラが登録済みか判定します。
        Description:
            内部のイベントハンドラ辞書に (event_name, scope) キーが存在するかを返却します。
        Args:
            event_name: str - 確認対象のイベント名。
            scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
        Returns:
            bool - ハンドラが登録済みの場合は True、未登録の場合は False。
        Example:
            exists = fws_tk_obj.has_event_handler("btn_ping_click", scope="source")
            # -> True
        """
        return (event_name, scope) in self._event_handlers

    def emit_event(self, event_name: str, *args: Any, scope: str = "", **kwargs: Any) -> Any:
        """
        Summary:
            登録済みハンドラからイベント名およびスコープに一致するメソッドを呼び出します。
        Description:
            (イベント名, スコープ) に対応するハンドラが登録されていれば引数を透過的に渡して実行し、
            戻り値をそのまま返却します。未登録の場合は None を返します。
        Args:
            event_name: str - 発火するイベント名。
            *args: Any - ハンドラへ渡す位置引数。
            scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
            **kwargs: Any - ハンドラへ渡すキーワード引数。
        Returns:
            Any - ハンドラの戻り値。未登録時は None。
        Example:
            result = fws_tk_obj.emit_event("btn_ping_click", "payload", scope="source")
            # -> ハンドラの戻り値（未登録時は None）
        """
        handler: Callable[..., Any] | None = self._event_handlers.get((event_name, scope))
        if handler is None:
            return None
        return handler(*args, **kwargs)
    #endregion


class FwsToplevel(tk.Toplevel):
    """
    Summary:
        サイズ設定・通常サイズ取得およびイベントディスパッチを備えた子ウィンドウ基底クラス。
    Description:
        tk.Toplevel を継承し、set_window_size() と get_normal_window_size() を
        fws_gui_util_window への委譲メソッドとして提供します。
        また、set_event_handler() で登録したハンドラオブジェクトの @on_event メソッドへ
        emit_event() 経由でイベントをディスパッチします。
        独自配色を持たないため、テーマ再適用フックは不要です。
    Example:
        fws_toplevel_obj = FwsToplevel(root)
        fws_toplevel_obj.set_window_size(480, 300)
        # -> <FwsToplevel object>
    """

    #region Constructor
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """
        Summary:
            FwsToplevel インスタンスとイベントハンドラ辞書を初期化します。
        Description:
            tk.Toplevel の初期化をそのまま実行し、(イベント名, スコープ) とハンドラ関数の対応辞書を空で準備します。
        Args:
            *args: Any - tk.Toplevel へ透過的に渡す位置引数。
            **kwargs: Any - tk.Toplevel へ透過的に渡すキーワード引数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_toplevel_obj = FwsToplevel(root)
            # -> <FwsToplevel object>
        """
        super().__init__(*args, **kwargs)
        self._event_handlers: dict[tuple[str, str], Callable[..., Any]] = {}
        """dict[tuple[str, str], Callable[..., Any]] - (イベント名, スコープ) とバウンドハンドラ関数の対応辞書"""
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_window_size(
        self,
        width: Any,
        height: Any,
    ) -> None:
        """
        Summary:
            検証済みのウィンドウサイズ（幅x高さ）を自身へ適用します。
        Description:
            fws_gui_util_window.set_window_size() へ委譲し、有効な正数ペアの場合のみ適用します。
            無効値・None・bool・0 以下の場合は何もしません（現在サイズ・初期サイズを維持）。
        Args:
            width: Any - 適用候補のウィンドウ幅。
            height: Any - 適用候補のウィンドウ高さ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_toplevel_obj.set_window_size(480, 300)
            # -> None（サイズ "480x300" を適用）
        """
        fws_gui_util_window.set_window_size(self, width, height)

    def get_normal_window_size(self) -> tuple[int, int] | None:
        """
        Summary:
            通常状態（normal）時の自身のサイズ（幅, 高さ）を取得します。
        Description:
            fws_gui_util_window.get_normal_window_size() へ委譲し、
            最大化・最小化・未描画・破棄済み時は None を返却します。
        Args:
            なし
        Returns:
            tuple[int, int] | None - 通常状態の (幅, 高さ) タプル。取得不可時は None。
        Example:
            size = fws_toplevel_obj.get_normal_window_size()
            # -> (480, 300)
        """
        return fws_gui_util_window.get_normal_window_size(self)

    def set_event_handler(self, handler: Any | None) -> None:
        """
        Summary:
            イベントハンドラオブジェクトを解析して受信マップを登録、または登録を解除します。
        Description:
            handler のクラス定義を走査し、@on_event でマークされたメソッドを
            (イベント名, スコープ) 辞書として保持します。既存登録がある場合は新しい辞書で置き換えます。
            handler に None を指定した場合は登録済みハンドラを全クリアします。
        Args:
            handler: Any | None - @on_event 付きメソッドを持つハンドラオブジェクト。None 指定時は登録解除。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError - 同一の (イベント名, スコープ) に対して複数のハンドラが重複定義されている場合。
        Example:
            fws_toplevel_obj.set_event_handler(fws_event_dialog_obj)
            fws_toplevel_obj.set_event_handler(None)
            # -> None
        """
        if handler is None:
            self._event_handlers = {}
            return
        self._event_handlers = _collect_event_handlers(handler)
    #endregion

    def has_event_handler(self, event_name: str, scope: str = "") -> bool:
        """
        Summary:
            指定したイベント名およびスコープに対応するハンドラが登録済みか判定します。
        Description:
            内部のイベントハンドラ辞書に (event_name, scope) キーが存在するかを返却します。
        Args:
            event_name: str - 確認対象のイベント名。
            scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
        Returns:
            bool - ハンドラが登録済みの場合は True、未登録の場合は False。
        Example:
            exists = fws_toplevel_obj.has_event_handler("btn_ping_click", scope="source")
            # -> True
        """
        return (event_name, scope) in self._event_handlers

    def emit_event(self, event_name: str, *args: Any, scope: str = "", **kwargs: Any) -> Any:
        """
        Summary:
            登録済みハンドラからイベント名およびスコープに一致するメソッドを呼び出します。
        Description:
            (イベント名, スコープ) に対応するハンドラが登録されていれば引数を透過的に渡して実行し、
            戻り値をそのまま返却します。未登録の場合は None を返します。
        Args:
            event_name: str - 発火するイベント名。
            *args: Any - ハンドラへ渡す位置引数。
            scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
            **kwargs: Any - ハンドラへ渡すキーワード引数。
        Returns:
            Any - ハンドラの戻り値。未登録時は None。
        Example:
            result = fws_toplevel_obj.emit_event("btn_ping_click", "payload", scope="source")
            # -> ハンドラの戻り値（未登録時は None）
        """
        handler: Callable[..., Any] | None = self._event_handlers.get((event_name, scope))
        if handler is None:
            return None
        return handler(*args, **kwargs)
    #endregion
#endregion


#region Public Functions
def on_event[F: Callable[..., Any]](event_name: str, scope: str = "") -> Callable[[F], F]:
    """
    Summary:
        メソッドへ受信イベント名・スコープのメタデータを付与するデコレータを返却します。
    Description:
        関数をラップせずに属性へ (イベント名, スコープ) タプルを追記し、元の関数オブジェクトをそのまま返します。
        同一コンポーネントを複数配置する場合などは scope を指定してイベント受信先を振り分けられます。
        複数イベントを受信する場合は同一メソッドへ複数の @on_event を重ね付けできます。
    Args:
        event_name: str - 紐付けるイベント識別名（空文字不可）。
        scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
    Returns:
        Callable[[F], F] - 対象関数へイベントキー属性を付与して返すデコレータ。
    Raises:
        ValueError - event_name が空文字の場合。
    Example:
        @on_event("ent_search_change")
        def ent_search_change(self, keyword: str) -> None:
            ...

        @on_event("btn_ping_click", scope="source")
        def btn_source_ping_click(self) -> None:
            ...
        # -> 元の関数オブジェクトに (イベント名, スコープ) メタデータが付与される
    """
    if not event_name:
        raise ValueError("イベント名を指定してください。")

    def decorator(func: F) -> F:
        # 関数をラップせずメタデータ属性のみを追記し、例外時のスタックトレースを汚さない
        existing_keys: tuple[tuple[str, str], ...] = getattr(func, _EVENT_KEYS_ATTR, ())
        setattr(func, _EVENT_KEYS_ATTR, (*existing_keys, (event_name, scope)))
        return func

    return decorator


def has_event_handler(widget: tk.Misc, event_name: str, scope: str = "") -> bool:
    """
    Summary:
        指定ウィジェットが属する最上位ウィンドウに該当イベントハンドラが登録済みか判定します。
    Description:
        widget.winfo_toplevel() が FwsTk または FwsToplevel の場合のみ、
        そのウィンドウの has_event_handler() を呼び出して判定結果を返却します。
        素の tk.Tk 等、ディスパッチ非対応ウィンドウ配下では False を返します。
    Args:
        widget: tk.Misc - 判定起点ウィジェット。
        event_name: str - 確認対象のイベント名。
        scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
    Returns:
        bool - ハンドラが登録済みの場合は True、未登録または非対応ウィンドウ時は False。
    Example:
        exists = has_event_handler(self, "txt_hyperlink_click", scope="main")
        # -> False
    """
    top_window: tk.Misc = widget.winfo_toplevel()
    if isinstance(top_window, (FwsTk, FwsToplevel)):
        return top_window.has_event_handler(event_name, scope=scope)
    return False


def emit_event(
    widget: tk.Misc,
    event_name: str,
    *args: Any,
    scope: str = "",
    **kwargs: Any,
) -> Any:
    """
    Summary:
        指定ウィジェットが属する最上位ウィンドウへイベントを送出します。
    Description:
        widget.winfo_toplevel() が FwsTk または FwsToplevel の場合のみ、
        そのウィンドウの emit_event() を呼び出して戻り値を返却します。
        素の tk.Tk 等、ディスパッチ非対応ウィンドウ配下では None を返します。
    Args:
        widget: tk.Misc - イベント送出元ウィジェット。
        event_name: str - 発火するイベント名。
        *args: Any - ハンドラへ渡す位置引数。
        scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
        **kwargs: Any - ハンドラへ渡すキーワード引数。
    Returns:
        Any - ハンドラの戻り値。対象外ウィンドウまたは未登録時は None。
    Example:
        result = emit_event(self, "ent_search_change", "手順")
        scoped_result = emit_event(self, "btn_ping_click", "payload", scope="source")
        # -> ハンドラの戻り値（未登録・非対応ウィンドウ時は None）
    """
    top_window: tk.Misc = widget.winfo_toplevel()
    if isinstance(top_window, (FwsTk, FwsToplevel)):
        return top_window.emit_event(event_name, *args, scope=scope, **kwargs)
    return None
#endregion


#region Private Functions
def _collect_event_handlers(handler: Any) -> dict[tuple[str, str], Callable[..., Any]]:
    """
    Summary:
        ハンドラオブジェクトから @on_event 付きメソッドを収集して辞書化します。
    Description:
        クラス定義側から属性を参照してメタデータを検査し、対象メソッドのみを
        インスタンスにバインドした状態で (イベント名, スコープ) 辞書へ登録します。
    Args:
        handler: Any - 走査対象のハンドラオブジェクト。
    Returns:
        dict[tuple[str, str], Callable[..., Any]] - (イベント名, スコープ) とバウンドハンドラ関数の対応辞書。
    Raises:
        ValueError - 同一の (イベント名, スコープ) に対して複数のハンドラが重複登録されている場合。
    """
    handlers: dict[tuple[str, str], Callable[..., Any]] = {}
    handler_type: type[Any] = type(handler)
    for attr_name in dir(handler_type):
        # インスタンス経由ではなくクラス定義側から参照し、@property の誤評価を防ぐ
        raw_attr: Any = getattr(handler_type, attr_name, None)
        event_keys: tuple[tuple[str, str], ...] = getattr(raw_attr, _EVENT_KEYS_ATTR, ())
        if not event_keys:
            continue
        bound_method: Callable[..., Any] = getattr(handler, attr_name)
        for event_name, scope in event_keys:
            event_key: tuple[str, str] = (event_name, scope)
            if event_key in handlers:
                event_label: str = f"{event_name} (scope={scope})" if scope else event_name
                raise ValueError(f"イベントハンドラが重複登録されています: {event_label}")
            handlers[event_key] = bound_method
    return handlers
#endregion
