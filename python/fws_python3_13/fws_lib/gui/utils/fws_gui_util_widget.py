"""
Summary:
    Tkinterのウィジェット操作に関するユーティリティモジュール。
Description:
    テキストエリアのスクロール、入力補助、縦横スクロールバーの生成・連動配置、
    デバウンス検索 Entry バインド、Combobox 部分一致絞り込みバインド、
    クリップボード安全読み書きヘルパー、
    および連続イベントを遅延集約実行する FwsDebouncer など、
    各ウィジェットに対する共通操作を提供します。
Attachment:
    なし
Version:
    1.0.1.0
"""

from collections.abc import Callable, Sequence
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any


#region constants
_COMBOBOX_FILTER_IGNORE_KEYSYMS: frozenset[str] = frozenset(
    {
        "Up",
        "Down",
        "Left",
        "Right",
        "Return",
        "KP_Enter",
        "Escape",
        "Tab",
        "Shift_L",
        "Shift_R",
        "Control_L",
        "Control_R",
        "Alt_L",
        "Alt_R",
    }
)
"""frozenset[str] - Combobox 部分一致フィルタで再絞り込み対象外とする制御キー名集合"""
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


#region Public Functions
def scroll_to_bottom(text_widget: tk.Text) -> None:
    """
    Summary:
        テキストウィジェットを末尾までスクロールします。
    Description:
        チャットやログ表示など、最新の行を表示させたい場合に使用します。
    Args:
        text_widget: tk.Text - 対象のテキストウィジェット。
    Returns:
        None - 戻り値なし。
    Example:
        scroll_to_bottom(txt_log)
        # -> None（末尾行までスクロール）
    """
    text_widget.see(tk.END)

def insert_text_at_cursor(text_widget: tk.Text, insert_text: str) -> None:
    """
    Summary:
        テキストウィジェットの現在のカーソル位置に文字列を挿入します。
    Description:
        記号や定型文などをカーソル位置に入力する際に使用します。
    Args:
        text_widget: tk.Text - 対象のテキストウィジェット。
        insert_text: str - 挿入する文字列。
    Returns:
        None - 戻り値なし。
    Example:
        insert_text_at_cursor(txt_editor, "サンプル文字列")
        # -> None（カーソル位置に文字列を挿入）
    """
    text_widget.insert(tk.INSERT, insert_text)

def clear_text_widget(text_widget: tk.Text) -> None:
    """
    Summary:
        テキストウィジェットの内容をすべて消去します。
    Description:
        テキストウィジェット内の文字列をクリアします。
    Args:
        text_widget: tk.Text - 対象のテキストウィジェット。
    Returns:
        None - 戻り値なし。
    Example:
        clear_text_widget(txt_editor)
        # -> None（テキスト内容を全消去）
    """
    text_widget.delete("1.0", tk.END)

def get_all_text(text_widget: tk.Text) -> str:
    """
    Summary:
        テキストウィジェット内のすべての文字列を取得します。
    Description:
        テキストウィジェットに入力されている全テキストを取得して返します。末尾の改行は除外されます。
    Args:
        text_widget: tk.Text - 対象のテキストウィジェット。
    Returns:
        str - 取得した文字列。
    Example:
        content = get_all_text(txt_editor)
        print(content)
        # -> 入力済みテキスト
    """
    return text_widget.get("1.0", "end-1c")

def set_state(widget: tk.Widget | ttk.Widget, is_enabled: bool) -> None:
    """
    Summary:
        ウィジェットの活性/非活性状態を切り替えます。
    Description:
        is_enabled が True の場合は 'normal'、False の場合は 'disabled' に設定します。
    Args:
        widget: tk.Widget | ttk.Widget - 対象のウィジェット。
        is_enabled: bool - 活性化する場合は True。
    Returns:
        None - 戻り値なし。
    Example:
        set_state(btn_run, False)
        # -> None（ウィジェットを "disabled" に設定）
    """
    state: str = "normal" if is_enabled else "disabled"
    widget["state"] = state

def clear_treeview(treeview: ttk.Treeview) -> None:
    """
    Summary:
        Treeview の全行データを消去します。
    Description:
        Treeview に登録されているすべての子アイテムを削除します。
    Args:
        treeview: ttk.Treeview - 対象の Treeview ウィジェット。
    Returns:
        None - 戻り値なし。
    Example:
        clear_treeview(tree)
        # -> None（全行アイテムを削除）
    """
    treeview.delete(*treeview.get_children())

def update_combobox(combobox: ttk.Combobox, values: list[Any]) -> None:
    """
    Summary:
        Combobox の選択肢を更新します。
    Description:
        Combobox の既存の値をクリアし、新しいリストをセットします。
    Args:
        combobox: ttk.Combobox - 対象の Combobox ウィジェット。
        values: list[Any] - セットする新しい選択肢のリスト。
    Returns:
        None - 戻り値なし。
    Example:
        update_combobox(cmb_mode, ["標準", "高速", "詳細"])
        # -> None（選択値をクリアし選択肢リストを更新）
    """
    combobox.set("")
    combobox["values"] = values

def get_treeview_selected_items(treeview: ttk.Treeview) -> list[dict[str, Any]]:
    """
    Summary:
        Treeview で現在選択されている行のデータをすべて取得します。
    Description:
        選択されている各行の item(iid) の戻り値（辞書）をリストにまとめて返します。
    Args:
        treeview: ttk.Treeview - 対象の Treeview ウィジェット。
    Returns:
        list[dict[str, Any]] - 選択行のデータ辞書のリスト。
    Example:
        selected = get_treeview_selected_items(tree)
        print(selected)
        # -> [{'text': '', 'image': '', 'values': ['row1', 'OK'], 'open': 0, 'tags': ''}]
    """
    selected_iids: tuple[str, ...] = treeview.selection()
    return [treeview.item(iid) for iid in selected_iids]

def insert_treeview_items(treeview: ttk.Treeview, items_list: list[list[Any]]) -> None:
    """
    Summary:
        複数のデータを一括で Treeview に挿入します。
    Description:
        提供された値のリストを Treeview の末尾に追加します。
    Args:
        treeview: ttk.Treeview - 対象の Treeview ウィジェット。
        items_list: list[list[Any]] - 挿入する行データのリスト（各行の表示値のリスト）。
    Returns:
        None - 戻り値なし。
    Example:
        insert_treeview_items(tree, [["001", "完了"], ["002", "待機中"]])
        # -> None（2行を Treeview 末尾へ一括挿入）
    """
    for values in items_list:
        treeview.insert("", tk.END, values=values)

def has_focus(widget: tk.Widget | ttk.Widget) -> bool:
    """
    Summary:
        ウィジェットにフォーカスが当たっているかを判定します。
    Description:
        対象のウィジェットが現在フォーカスを持っている場合に True を返します。
    Args:
        widget: tk.Widget | ttk.Widget - 対象のウィジェット。
    Returns:
        bool - フォーカスがある場合は True。
    Example:
        focused = has_focus(entry_name)
        print(focused)
        # -> True
    """
    return widget.focus_displayof() == widget


def enable_mousewheel_scroll_chain(target_window: tk.Misc) -> None:
    """
    Summary:
        指定ウィンドウ全体に、ホバー要素優先および多段祖先スクロールコンテナ自動検出のマウスホイール連動をバインドします。
    Description:
        マウスポインタ直下のウィジェットから親方向（祖先）へツリーを探索し、
        Textウィジェットの端到達時伝播および祖先Canvasの多段バブリングスクロールを実行します。
        Canvasスクロール時は現在のyview範囲を確認し、端到達済みまたはスクロール不要時は
        さらに上位の祖先Canvasへバブリングし、いずれもスクロール不可の場合はオーバースクロールを抑止します。
        また、TCombobox の <MouseWheel> クラスバインドを解除し、コンボボックス上のホイール操作による意図しない選択値変更を抑止して親スクロールコンテナへの伝播を有効化します。
    Args:
        target_window: tk.Misc - イベントをバインドする対象ウィンドウまたはウィジェット。
    Returns:
        None - 戻り値なし。
    Example:
        enable_mousewheel_scroll_chain(root)
        # -> None（ウィンドウ全体へマウスホイールスクロール連動をバインド）
    """
    # TCombobox 上のホイール操作による誤った選択値変更を防ぎつつ、親コンテナへのスクロール伝播を有効化
    target_window.unbind_class("TCombobox", "<MouseWheel>")
    target_window.bind_all("<MouseWheel>", _on_mousewheel)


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


def attach_scrollbars(
    container: tk.Misc,
    target: tk.Misc,
    enable_vertical: bool = True,
    enable_horizontal: bool = True,
) -> tuple[ttk.Scrollbar | None, ttk.Scrollbar | None]:
    """
    Summary:
        対象ウィジェットに縦横スクロールバーを生成・連動させ、containerへgrid配置します。
    Description:
        指定された軸の ttk.Scrollbar を生成して container の grid（縦は row=0, column=1、
        横は row=1, column=0）へ配置し、target の yscrollcommand / xscrollcommand を連動させます。
        本体ウィジェット target は呼び出し側で container の (row=0, column=0) へ配置する前提です。
    Args:
        container: tk.Misc - スクロールバーと対象ウィジェットを格納する親コンテナ。
        target: tk.Misc - yview / xview および yscrollcommand / xscrollcommand を備えたウィジェット。
        enable_vertical: bool - 垂直スクロールバーを有効にする場合は True。
        enable_horizontal: bool - 水平スクロールバーを有効にする場合は True。
    Returns:
        tuple[ttk.Scrollbar | None, ttk.Scrollbar | None] - (垂直スクロールバー, 水平スクロールバー) のタプル。無効な軸は None。
    Example:
        scb_v, scb_h = attach_scrollbars(frm_host, trv_items)
        # -> (<tkinter.ttk.Scrollbar object>, <tkinter.ttk.Scrollbar object>)
    """
    scb_vertical: ttk.Scrollbar | None = None
    scb_horizontal: ttk.Scrollbar | None = None
    config_kwargs: dict[str, Any] = {}

    # 本体ウィジェットが (row=0, column=0) に配置される前提で、右隣(0, 1)へ縦・下段(1, 0)へ横スクロールバーを配置
    if enable_vertical:
        scb_vertical = ttk.Scrollbar(
            container,
            orient=tk.VERTICAL,
            command=target.yview,  # type: ignore[attr-defined]
        )
        config_kwargs["yscrollcommand"] = scb_vertical.set
        scb_vertical.grid(row=0, column=1, sticky=tk.NS)

    if enable_horizontal:
        scb_horizontal = ttk.Scrollbar(
            container,
            orient=tk.HORIZONTAL,
            command=target.xview,  # type: ignore[attr-defined]
        )
        config_kwargs["xscrollcommand"] = scb_horizontal.set
        scb_horizontal.grid(row=1, column=0, sticky=tk.EW)

    if config_kwargs:
        target.configure(**config_kwargs)

    return scb_vertical, scb_horizontal


def bind_debounced_entry(
    entry: tk.Entry | ttk.Entry,
    callback: Callable[[str], None],
    delay_ms: int = 200,
) -> FwsDebouncer:
    """
    Summary:
        Entry への連続キー入力を遅延集約し、現在文字列をコールバックへ通知します。
    Description:
        FwsDebouncer を生成して <KeyRelease> に接続し、最後の入力から delay_ms ミリ秒後に
        entry.get() の文字列を callback へ渡して1回だけ実行します。
    Args:
        entry: tk.Entry | ttk.Entry - 監視対象の Entry ウィジェット。
        callback: Callable[[str], None] - デバウンス後に現在文字列を受け取るコールバック。
        delay_ms: int - 遅延時間（ミリ秒）。既定値は 200。
    Returns:
        FwsDebouncer - 生成・接続済みのデバウンサーインスタンス。
    Example:
        fws_debouncer_obj = bind_debounced_entry(ent_search, on_search, delay_ms=300)
        # -> <FwsDebouncer instance>
    """
    fws_debouncer_obj: FwsDebouncer = FwsDebouncer(
        entry,
        delay_ms,
        functools.partial(_invoke_entry_text_callback, entry, callback),
    )
    entry.bind("<KeyRelease>", fws_debouncer_obj.trigger, add="+")
    return fws_debouncer_obj


def bind_combobox_filter(
    combobox: ttk.Combobox,
    all_values: Sequence[str] | Callable[[], Sequence[str]],
    on_confirm: Callable[[str], None] | None = None,
    case_sensitive: bool = False,
) -> None:
    """
    Summary:
        Combobox 入力文字による部分一致候補絞り込みと確定時通知をバインドします。
    Description:
        <KeyRelease> 時に制御キーを除外した上で候補リストを部分一致で再設定します。
        all_values には固定シーケンスまたは動的取得コールバックを指定できます。
        on_confirm 指定時は <<ComboboxSelected>>・<Return>・<FocusOut> で現在値を通知します。
        なお、ドロップダウン選択後のフォーカス移動では <<ComboboxSelected>> と <FocusOut> により
        同一値で2回通知され得るため、受信側で必要に応じて重複抑止してください。
    Args:
        combobox: ttk.Combobox - 対象の Combobox ウィジェット。
        all_values: Sequence[str] | Callable[[], Sequence[str]] - 全候補リストまたは動的取得関数。
        on_confirm: Callable[[str], None] | None - 選択・確定時に現在値を受け取るコールバック（省略可）。
        case_sensitive: bool - 大文字・小文字を区別する場合は True。既定値は False。
    Returns:
        None - 戻り値なし。
    Example:
        bind_combobox_filter(cmb_item, ["Alpha", "Beta", "Gamma"], on_confirm=on_select)
        # -> None（部分一致絞り込みと確定コールバックをバインド）
    """
    combobox.bind(
        "<KeyRelease>",
        functools.partial(
            _on_combobox_filter_key_release,
            combobox,
            all_values,
            case_sensitive,
        ),
        add="+",
    )
    if on_confirm is not None:
        confirm_handler: Callable[..., None] = functools.partial(
            _invoke_combobox_confirm_callback,
            combobox,
            on_confirm,
        )
        combobox.bind("<<ComboboxSelected>>", confirm_handler, add="+")
        combobox.bind("<Return>", confirm_handler, add="+")
        combobox.bind("<FocusOut>", confirm_handler, add="+")
#endregion


#region Private Functions
def _find_ancestor_widget[T: tk.Misc](widget: Any, widget_type: type[T]) -> T | None:
    """
    Summary:
        指定ウィジェット自身またはその祖先にある指定型のウィジェットを探索します。
    Description:
        対象ウィジェットから master 属性を親方向へ辿り、
        最初に見つかった widget_type のインスタンスを返します。
    Args:
        widget: Any - 探索を開始するウィジェット。
        widget_type: type[T] - 探索対象のウィジェットクラス。
    Returns:
        T | None - 見つかったウィジェット。存在しない場合は None。
    """
    curr: Any = widget
    while curr is not None:
        if isinstance(curr, widget_type):
            return curr
        curr = getattr(curr, "master", None)
    return None


def _scroll_canvas(canvas: tk.Canvas, scroll_units: int) -> bool:
    """
    Summary:
        Canvasの現在位置を確認した上で垂直スクロールを実行します。
    Description:
        yview() の表示範囲を確認し、上端または下端に到達済み（スクロール不要時を含む）の場合は
        yview_scroll を実行せず False を返し、マイナス座標等への不要なスクロールを抑止します。
    Args:
        canvas: tk.Canvas - スクロール対象のCanvasウィジェット。
        scroll_units: int - スクロール量（負で上方向、正で下方向）。
    Returns:
        bool - スクロールを実行した場合は True、端到達済み等で実行しなかった場合は False。
    """
    c_top, c_bottom = canvas.yview()
    # 浮動小数誤差を考慮して端到達を判定し、不要時は False を返して上位Canvasへのバブリング・過スクロールを抑止
    if (scroll_units < 0 and c_top <= 0.001) or (scroll_units > 0 and c_bottom >= 0.999):
        return False
    canvas.yview_scroll(scroll_units, "units")
    return True


def _bubble_canvas_scroll(start_widget: Any, scroll_units: int) -> bool:
    """
    Summary:
        指定ウィジェットから祖先方向のCanvasを辿り、スクロール可能な最初のCanvasをスクロールします。
    Description:
        直近の祖先Canvasが端到達済みまたはスクロール不要である場合は、
        さらに上位の祖先Canvasへとバブリングしてスクロールを試みます。
    Args:
        start_widget: Any - 探索を開始するウィジェット。
        scroll_units: int - スクロール量（負で上方向、正で下方向）。
    Returns:
        bool - いずれかのCanvasでスクロールを実行した場合は True、見つからないかすべて端到達済みの場合は False。
    """
    curr: Any = start_widget
    while curr is not None:
        canvas: tk.Canvas | None = _find_ancestor_widget(curr, tk.Canvas)
        if canvas is None:
            return False
        if _scroll_canvas(canvas, scroll_units):
            return True
        curr = getattr(canvas, "master", None)
    return False


def _on_mousewheel(event: Any) -> str | None:
    """
    Summary:
        マウスホイールイベントを受け取り、ホバー中ウィジェットまたは祖先Canvasをスクロールします。
    Description:
        ポインタ直下のウィジェットから祖先方向を探索し、tk.Text を優先してスクロールします。
        tk.Text が端に到達している場合や配下に無い場合は、祖先Canvasへ多段バブリングしてスクロールを実行します。
        Combobox ポップダウン等の Python 未登録な Tcl 内部ウィジェット（event.widget が tk.Misc でない場合や winfo_containing が KeyError となる場合）は対象外として何もしません。
    Args:
        event: Any - Tkinter の MouseWheel イベントオブジェクト。
    Returns:
        str | None - イベント伝播を停止する場合は "break"、対象外の場合は None。
    """
    if not hasattr(event, "delta") or event.delta == 0:
        return None
    # Combobox ポップダウン等の Tcl 内部ウィジェットは Python 未登録のため event.widget が str で渡される
    if not isinstance(event.widget, tk.Misc):
        return None
    # 1ノッチ=120基準の単位変換と、高精度トラックパッド等の微小delta(0丸め)に対する ±1 補正
    scroll_units: int = int(-1 * (event.delta / 120))
    if scroll_units == 0:
        scroll_units = -1 if event.delta > 0 else 1
    try:
        # フォーカス先ではなくマウスカーソル直下のホバー中ウィジェットを探索起点とする
        target_widget: tk.Misc | None = event.widget.winfo_containing(event.x_root, event.y_root)
    except KeyError:
        # カーソル直下が Tcl 内部ウィジェット（Combobox ポップダウン等）の場合は背面スクロールを抑止する
        return None
    except tk.TclError:
        target_widget = event.widget
    if target_widget is None:
        return None

    # 優先度1: target_widget またはその祖先が tk.Text の場合
    text_widget: tk.Text | None = _find_ancestor_widget(target_widget, tk.Text)
    if text_widget is not None:
        top, bottom = text_widget.yview()
        if (scroll_units < 0 and top <= 0.001) or (scroll_units > 0 and bottom >= 0.999):
            # 端到達: 親方向のCanvasへ多段バブリング伝播
            _bubble_canvas_scroll(getattr(text_widget, "master", None), scroll_units)
        else:
            text_widget.yview_scroll(scroll_units, "units")
        return "break"

    # 優先度2: target_widget の祖先にある tk.Canvas を自動探索（多段バブリング）
    if _bubble_canvas_scroll(target_widget, scroll_units):
        return "break"

    return None


def _invoke_entry_text_callback(
    entry: tk.Entry | ttk.Entry,
    callback: Callable[[str], None],
) -> None:
    """
    Summary:
        対象 Entry の現在文字列を取得してデバウンスコールバックを呼び出します。
    Description:
        bind_debounced_entry の FwsDebouncer 実行ターゲットとして使用します。
    Args:
        entry: tk.Entry | ttk.Entry - 文字列取得対象の Entry ウィジェット。
        callback: Callable[[str], None] - 現在文字列を受け取るコールバック。
    Returns:
        None - 戻り値なし。
    """
    callback(entry.get())


def _on_combobox_filter_key_release(
    combobox: ttk.Combobox,
    all_values: Sequence[str] | Callable[[], Sequence[str]],
    case_sensitive: bool,
    event: Any = None,
) -> None:
    """
    Summary:
        Combobox のキー離上時に入力文字列で候補リストを部分一致絞り込みします。
    Description:
        方向キーや確定キー等の制御キーを除外し、空入力時は全候補、非空時は部分一致候補を values へ反映します。
    Args:
        combobox: ttk.Combobox - 対象の Combobox ウィジェット。
        all_values: Sequence[str] | Callable[[], Sequence[str]] - 全候補リストまたは動的取得関数。
        case_sensitive: bool - 大文字・小文字を区別する場合は True。
        event: Any - Tkinter KeyRelease イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    if event is not None and getattr(event, "keysym", "") in _COMBOBOX_FILTER_IGNORE_KEYSYMS:
        return
    source_values: Sequence[str] = all_values() if callable(all_values) else all_values
    keyword: str = combobox.get()
    if case_sensitive:
        filtered: list[str] = [val for val in source_values if keyword in val]
    else:
        keyword_lower: str = keyword.lower()
        filtered = [val for val in source_values if keyword_lower in val.lower()]
    combobox["values"] = filtered


def _invoke_combobox_confirm_callback(
    combobox: ttk.Combobox,
    on_confirm: Callable[[str], None],
    _event: Any = None,
) -> None:
    """
    Summary:
        Combobox の選択・確定・フォーカス喪失時に現在文字列をコールバックへ通知します。
    Description:
        bind_combobox_filter で登録される確定イベント共通ハンドラです。
    Args:
        combobox: ttk.Combobox - 対象の Combobox ウィジェット。
        on_confirm: Callable[[str], None] - 現在文字列を受け取る確定コールバック。
        _event: Any - Tkinter イベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    on_confirm(combobox.get())
#endregion



