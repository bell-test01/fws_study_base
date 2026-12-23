"""
Summary:
    Tkinter の汎用ユーティリティモジュール。
Description:
    ウィンドウジオメトリの保存・復元、スクロールバー付き Treeview 構築、
    クリップボード安全読み書きヘルパー、
    および連続イベントを遅延集約実行する FwsDebouncer を提供します。
Attachment:
    なし
Version:
    5.5.0.0
"""
#region imports
from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion


#region Public Functions
def save_geometry(window: tk.Tk) -> str:
    """
    Summary:
        ウィンドウの現在のジオメトリからサイズ（幅x高さ）を取得し保存します。位置情報は破棄します。
    Description:
        window.geometry() が返す "WxH+X+Y" 形式の文字列からサイズ部分（WxH）のみを抽出して返却します。
    Args:
        window: tk.Tk - 計測対象の Tkinter ウィンドウ。
    Returns:
        str - サイズを表す "WxH" 形式の文字列。
    Example:
        size_str = save_geometry(root)
        print(size_str)
        # -> 800x600
    """
    geom: str = window.geometry()
    return geom.split('+')[0]


def restore_geometry(window: tk.Tk, geometry_str: str) -> None:
    """
    Summary:
        ウィンドウのサイズ（幅x高さ）を適用して復元します。
    Description:
        渡されたジオメトリ文字列から位置情報を除去してサイズ部分のみをウィンドウへ適用します。
    Args:
        window: tk.Tk - サイズ復元対象の Tkinter ウィンドウ。
        geometry_str: str - 保存済みのジオメトリ文字列。
    Returns:
        None - 戻り値なし。
    Example:
        restore_geometry(root, "800x600+100+100")
        # -> None（サイズ "800x600" のみをウィンドウに適用）
    """
    if geometry_str:
        size_only: str = geometry_str.split('+')[0]
        window.geometry(size_only)


def create_scrollable_treeview(
    parent: tk.Widget,
) -> tuple[ttk.Treeview, ttk.Scrollbar, ttk.Scrollbar]:
    """
    Summary:
        縦横スクロールバー付きの Treeview を構築します。
    Description:
        指定された親ウィジェット配下に ttk.Treeview と縦横の ttk.Scrollbar を生成し、
        相互のスクロールコマンドを紐付けた上でタプルとして返却します。
    Args:
        parent: tk.Widget - 配置先の親ウィジェット。
    Returns:
        tuple[ttk.Treeview, ttk.Scrollbar, ttk.Scrollbar] - Treeview と縦・横スクロールバーのタプル。
    Example:
        tree, vsb, hsb = create_scrollable_treeview(frame)
        # -> (<ttk.Treeview object>, <ttk.Scrollbar object>, <ttk.Scrollbar object>)
    """
    tree: ttk.Treeview = ttk.Treeview(parent)

    vsb: ttk.Scrollbar = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
    hsb: ttk.Scrollbar = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)

    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

    return tree, vsb, hsb


def copy_to_clipboard(widget: tk.Misc, text: str) -> None:
    """
    Summary:
        指定された文字列をクリップボードへ安全にコピーします。
    Description:
        対象ウィジェットのトップレベルウィンドウを経由してクリップボードをクリア・追記し、
        update() で即時反映します。
        top.update() は保留中のイベントを同期処理するため、イベントハンドラ内からの呼び出し時は再入に留意してください。
    Args:
        widget: tk.Misc - クリップボード操作の基準となる Tkinter ウィジェット。
        text: str - クリップボードへコピーする文字列。
    Returns:
        None - 戻り値なし。
    Example:
        copy_to_clipboard(frame, "コピー対象テキスト")
        # -> None（クリップボードへ文字列を格納）
    """
    top: tk.Misc = widget.winfo_toplevel()
    top.clipboard_clear()
    top.clipboard_append(text)
    # クリップボード変更をイベントループ上で即時反映する（全イベント処理による再入に注意）
    top.update()


def get_clipboard_text(widget: tk.Misc, default: str = "") -> str:
    """
    Summary:
        クリップボードから文字列を安全に取得します。
    Description:
        対象ウィジェットのトップレベルウィンドウを経由してクリップボード文字列を取得します。
        クリップボードが空または文字列以外で tk.TclError が発生した場合は default を返却します。
    Args:
        widget: tk.Misc - クリップボード操作の基準となる Tkinter ウィジェット。
        default: str - 取得失敗時に返す既定文字列。既定値は空文字。
    Returns:
        str - 取得したクリップボード文字列。取得不可時は default。
    Example:
        text = get_clipboard_text(frame, default="")
        print(text)
        # -> コピー対象テキスト
    """
    try:
        return str(widget.winfo_toplevel().clipboard_get())
    except tk.TclError:
        return default
#endregion


#region classes
class FwsDebouncer:
    """
    Summary:
        Tkinter の after / after_cancel を用いて連続イベントを遅延集約実行するヘルパー。
    Description:
        インクリメンタル検索や自動保存、連続リサイズなどの連続イベントを一定時間（delay_ms）後に
        1回だけ実行するよう集約します。対象ウィジェット破棄時は <Destroy> イベントで自動キャンセルします。
    Example:
        fws_debouncer_obj = FwsDebouncer(entry, 300, on_search)
        fws_debouncer_obj.trigger()
        # -> None（300ms 後に on_search を実行予約）
    """

    #region Constructor
    def __init__(
        self,
        widget: tk.Misc,
        delay_ms: int,
        callback: Callable[[], None],
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            対象ウィジェット、遅延時間、実行コールバックを保持し、ウィジェット破棄時の
            自動キャンセル用 <Destroy> バインドを登録します。
        Args:
            widget: tk.Misc - after 予約および破棄監視の対象となる Tkinter ウィジェット。
            delay_ms: int - 最後の trigger() 呼び出しからコールバック実行までの遅延時間（ミリ秒）。
            callback: Callable[[], None] - 遅延後に実行する引数なしコールバック関数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_debouncer_obj = FwsDebouncer(entry, 300, on_search)
            # -> <FwsDebouncer instance>
        """
        self._widget: tk.Misc = widget
        """tk.Misc - after スケジュール管理および生存確認対象の Tkinter ウィジェット"""
        self._delay_ms: int = delay_ms
        """int - 遅延実行までの待機時間（ミリ秒）"""
        self._callback: Callable[[], None] = callback
        """Callable[[], None] - 遅延時間経過後に実行するコールバック"""
        self._after_id: str | None = None
        """str | None - 保留中の after タイマーID（未予約時は None）"""

        self._widget.bind("<Destroy>", self._on_destroy, add="+")
    #endregion

    #region Public Methods
    def trigger(self, _event: Any = None) -> None:
        """
        Summary:
            既存予約を取り消し、delay_ms ミリ秒後の実行を再予約します。
        Description:
            保留中の予約があればキャンセルし、対象ウィジェットが生存している場合のみ
            新たな after タイマーを登録します。イベントハンドラへ直接バインド可能です。
        Args:
            _event: Any - Tkinter イベントオブジェクト（バインド直接渡し用・省略可）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_debouncer_obj.trigger()
            # -> None（既存予約をキャンセルして delay_ms 後の実行を再予約）
        """
        self.cancel()
        if not self._is_widget_alive():
            return
        self._after_id = self._widget.after(self._delay_ms, self._execute)

    def cancel(self) -> None:
        """
        Summary:
            保留中の遅延実行予約を安全にキャンセルします。
        Description:
            予約済みの after_id が存在する場合に after_cancel を呼び出し、
            既にウィジェットが破棄されていた場合の TclError を抑止して参照をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_debouncer_obj.cancel()
            # -> None（保留中の遅延実行予約をキャンセル）
        """
        if self._after_id is None:
            return
        try:
            self._widget.after_cancel(self._after_id)
        except tk.TclError:
            pass
        self._after_id = None
    #endregion

    #region Private Methods
    def _execute(self) -> None:
        """
        Summary:
            遅延時間経過後にコールバックを実行します。
        Description:
            タイマーIDを先行クリアした上で対象ウィジェットの生存を確認し、コールバックを呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # コールバック内からの再 trigger() / cancel() と競合しないよう先に _after_id をクリアする
        self._after_id = None
        if not self._is_widget_alive():
            return
        self._callback()

    def _on_destroy(self, event: Any = None) -> None:
        """
        Summary:
            対象ウィジェット破棄時に保留中の遅延実行を自動キャンセルします。
        Description:
            <Destroy> イベント発生元が監視対象ウィジェット自身である場合のみ cancel() を実行します。
        Args:
            event: Any - Tkinter Destroy イベントオブジェクト（省略可）。
        Returns:
            None - 戻り値なし。
        """
        # 子ウィジェット破棄のイベントバブリングで自身の予約を誤キャンセルしないよう発生元を判定する
        if event is not None and event.widget is not self._widget:
            return
        self.cancel()

    def _is_widget_alive(self) -> bool:
        """
        Summary:
            対象ウィジェットが現在も生存しているかを判定します。
        Description:
            winfo_exists() を安全に評価し、TclError 発生時は破棄済み（False）として扱います。
        Args:
            なし
        Returns:
            bool - ウィジェットが存在する場合は True、破棄済み等の場合は False。
        """
        try:
            return bool(self._widget.winfo_exists())
        except tk.TclError:
            return False
    #endregion
#endregion
