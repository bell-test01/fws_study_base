"""
Summary:
    Tkinterのウィジェット操作に関するユーティリティモジュール。
Description:
    テキストエリアのスクロール、入力補助など、
    各ウィジェットに対する共通操作を提供します。
Attachment:
    なし
Version:
    Implemented
"""

import tkinter as tk
from tkinter import ttk
from typing import Any, Union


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
    """
    return text_widget.get("1.0", "end-1c")

def set_state(widget: Union[tk.Widget, ttk.Widget], is_enabled: bool) -> None:
    """
    Summary:
        ウィジェットの活性/非活性状態を切り替えます。
    Description:
        is_enabled が True の場合は 'normal'、False の場合は 'disabled' に設定します。
    Args:
        widget: Union[tk.Widget, ttk.Widget] - 対象のウィジェット。
        is_enabled: bool - 活性化する場合は True。
    Returns:
        None - 戻り値なし。
    """
    state = "normal" if is_enabled else "disabled"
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
    """
    treeview.delete(*treeview.get_children())

def update_combobox(combobox: ttk.Combobox, values: list) -> None:
    """
    Summary:
        Combobox の選択肢を更新します。
    Description:
        Combobox の既存の値をクリアし、新しいリストをセットします。
    Args:
        combobox: ttk.Combobox - 対象の Combobox ウィジェット。
        values: list - セットする新しい選択肢のリスト。
    Returns:
        None - 戻り値なし。
    """
    combobox.set("")
    combobox["values"] = values

def get_treeview_selected_items(treeview: ttk.Treeview) -> list[dict]:
    """
    Summary:
        Treeview で現在選択されている行のデータをすべて取得します。
    Description:
        選択されている各行の item(iid) の戻り値（辞書）をリストにまとめて返します。
    Args:
        treeview: ttk.Treeview - 対象の Treeview ウィジェット。
    Returns:
        list[dict] - 選択行のデータ辞書のリスト。
    """
    selected_iids = treeview.selection()
    return [treeview.item(iid) for iid in selected_iids]

def insert_treeview_items(treeview: ttk.Treeview, items_list: list[list]) -> None:
    """
    Summary:
        複数のデータを一括で Treeview に挿入します。
    Description:
        提供された値のリストを Treeview の末尾に追加します。
    Args:
        treeview: ttk.Treeview - 対象の Treeview ウィジェット。
        items_list: list[list] - 挿入する行データのリスト（各行の表示値のリスト）。
    Returns:
        None - 戻り値なし。
    """
    for values in items_list:
        treeview.insert("", tk.END, values=values)

def has_focus(widget: Union[tk.Widget, ttk.Widget]) -> bool:
    """
    Summary:
        ウィジェットにフォーカスが当たっているかを判定します。
    Description:
        対象のウィジェットが現在フォーカスを持っている場合に True を返します。
    Args:
        widget: Union[tk.Widget, ttk.Widget] - 対象のウィジェット。
    Returns:
        bool - フォーカスがある場合は True。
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
    """
    def _find_ancestor_text(widget: Any) -> tk.Text | None:
        """
        Summary:
            指定ウィジェット自身またはその祖先にある tk.Text を探索します。
        Description:
            対象ウィジェットから master 属性を親方向へ辿り、
            最初に見つかった tk.Text インスタンスを返します。
        Args:
            widget: Any - 探索を開始するウィジェット。
        Returns:
            tk.Text | None - 見つかった tk.Text。存在しない場合は None。
        """
        curr: Any = widget
        while curr is not None:
            if isinstance(curr, tk.Text):
                return curr
            curr = getattr(curr, "master", None)
        return None

    def _find_ancestor_canvas(widget: Any) -> tk.Canvas | None:
        """
        Summary:
            指定ウィジェット自身またはその祖先にある tk.Canvas を探索します。
        Description:
            対象ウィジェットから master 属性を親方向へ辿り、
            最初に見つかった tk.Canvas インスタンスを返します。
        Args:
            widget: Any - 探索を開始するウィジェット。
        Returns:
            tk.Canvas | None - 見つかった tk.Canvas。存在しない場合は None。
        """
        curr: Any = widget
        while curr is not None:
            if isinstance(curr, tk.Canvas):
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
            canvas = _find_ancestor_canvas(curr)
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
        Args:
            event: Any - Tkinter の MouseWheel イベントオブジェクト。
        Returns:
            str | None - イベント伝播を停止する場合は "break"、対象外の場合は None。
        """
        if not hasattr(event, "delta") or event.delta == 0:
            return None
        scroll_units: int = int(-1 * (event.delta / 120))
        if scroll_units == 0:
            scroll_units = -1 if event.delta > 0 else 1
        target_widget: Any = None
        try:
            target_widget = event.widget.winfo_containing(event.x_root, event.y_root)
        except Exception:
            target_widget = getattr(event, "widget", None)
        if target_widget is None:
            return None

        # 優先度1: target_widget またはその祖先が tk.Text の場合
        text_widget = _find_ancestor_text(target_widget)
        if text_widget is not None:
            try:
                top, bottom = text_widget.yview()
                if (scroll_units < 0 and top <= 0.001) or (scroll_units > 0 and bottom >= 0.999):
                    # 端到達: 親方向のCanvasへ多段バブリング伝播
                    _bubble_canvas_scroll(getattr(text_widget, "master", None), scroll_units)
                else:
                    text_widget.yview_scroll(scroll_units, "units")
                return "break"
            except Exception:
                pass

        # 優先度2: target_widget の祖先にある tk.Canvas を自動探索（多段バブリング）
        try:
            if _bubble_canvas_scroll(target_widget, scroll_units):
                return "break"
        except Exception:
            pass

        return None

    target_window.unbind_class("TCombobox", "<MouseWheel>")
    target_window.bind_all("<MouseWheel>", _on_mousewheel)



