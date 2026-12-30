"""
Summary:
    選択中タスク1件のカード作業領域および常時表示メモ欄を統合したワークスペースコンポーネントモジュール。
Description:
    未選択時は案内ラベルのみ表示し、タスク選択時は上部ヘッダー（タスク名・時刻・作業完了）・
    左ペイン（スクロール可能なタスクカード1枚）・右ペイン（コピー付き常時表示メモ欄）を
    水平 FwsPanedWindow で分割表示します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
    fws_view_timeline_card_chat_template_registry,
)
#endregion

#region classes
class FwsViewComponentChatTemplateTimelineWorkspace(ttk.Frame):
    """
    Summary:
        選択中時系列タスク1件のカード編集・常時表示メモ欄を提供するワークスペース部品。
    Description:
        既存カードを破棄して選択中の1タスクのみ描画するため、複数カード同時展開による負荷を抑えます。
        時刻・完了・メモ変更イベントは _on_* 中継専用メソッド経由で emit_event() へ送出します。
    Example:
        workspace = FwsViewComponentChatTemplateTimelineWorkspace(parent)
        workspace.show_task(task, card_context)
        # -> <FwsViewComponentChatTemplateTimelineWorkspace object>
    """

    EVENT_ENT_TIMELINE_TIME_CHANGE: str = "ent_timeline_time_change"
    """str - 時刻入力確定時に送出するイベント名"""
    EVENT_CHK_TIMELINE_COMPLETE_CLICK: str = "chk_timeline_complete_click"
    """str - 作業完了チェック切替時に送出するイベント名"""
    EVENT_TXT_TIMELINE_MEMO_CHANGE: str = "txt_timeline_memo_change"
    """str - メモ欄フォーカス離脱時に送出するイベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            タイムラインワークスペースを初期化して未選択状態を表示します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            workspace = FwsViewComponentChatTemplateTimelineWorkspace(parent)
            # -> <FwsViewComponentChatTemplateTimelineWorkspace object>
        """
        super().__init__(parent, **kwargs)
        self._current_item_number: int | None = None
        """int | None - 現在表示中のタスク item_number（未選択時は None）"""
        self._var_completed: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 作業完了チェック状態変数"""
        self._current_card_obj: fws_view_timeline_card_chat_template_base.FwsViewTimelineCardChatTemplateBase | None = None
        """FwsViewTimelineCardChatTemplateBase | None - 現在表示中のタスクカードインスタンス"""
        self._lbl_empty: ttk.Label
        """ttk.Label - 未選択時案内ラベル"""
        self._frm_active: ttk.Frame
        """ttk.Frame - タスク選択時のメインコンテナ"""
        self._lbl_task_title: ttk.Label
        """ttk.Label - 選択中タスク分類・タスク名ラベル"""
        self._ent_task_time: ttk.Entry
        """ttk.Entry - タスク時刻入力欄"""
        self._chk_completed: ttk.Checkbutton
        """ttk.Checkbutton - 作業完了チェックボタン"""
        self._fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """FwsPanedWindow - 左カード・右メモの水平分割コンテナ"""
        self._fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """FwsFrameScrolled - タスクカード配置用スクロールフレーム"""
        self._btn_copy_memo: ttk.Button
        """ttk.Button - メモコピーボタン"""
        self._txt_memo: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """FwsTextScrolled - 常時表示メモ欄"""

        self._create_widgets()
        self._bind_events()
        self.clear()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            未選択案内ラベルおよびタスク選択時のヘッダー・左右分割ペインを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self._lbl_empty = ttk.Label(
            self,
            text="左のタイムライン一覧からタスクを選択してください。",
            anchor=tk.CENTER,
        )

        self._frm_active = ttk.Frame(self)
        self._frm_active.rowconfigure(1, weight=1)
        self._frm_active.columnconfigure(0, weight=1)

        # 上部ヘッダー（タスク名・時刻・作業完了）
        frm_header: ttk.Frame = ttk.Frame(self._frm_active, style="Border.TFrame", padding=(8, 4))
        frm_header.columnconfigure(0, weight=1)
        frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 4))

        self._lbl_task_title = ttk.Label(frm_header, text="")
        self._lbl_task_title.grid(row=0, column=0, sticky=tk.W)
        ttk.Label(frm_header, text="時刻:").grid(row=0, column=1, padx=(8, 4))
        self._ent_task_time = ttk.Entry(frm_header, width=10)
        self._ent_task_time.grid(row=0, column=2, padx=(0, 12))
        self._chk_completed = ttk.Checkbutton(
            frm_header,
            text="作業完了",
            variable=self._var_completed,
        )
        self._chk_completed.grid(row=0, column=3, sticky=tk.E)

        # 中央水平分割（左: カード1枚、右: 常時表示メモ欄）
        self._fws_paned_window_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self._frm_active,
            orient=tk.HORIZONTAL,
        )
        self._fws_paned_window_obj.grid(row=1, column=0, sticky=tk.NSEW)

        self._fws_frame_scrolled_obj = fws_gui_wgt_frame_scrolled.FwsFrameScrolled(
            self._fws_paned_window_obj,
        )
        self._fws_frame_scrolled_obj.content_frame.columnconfigure(0, weight=1)
        self._fws_paned_window_obj.add(self._fws_frame_scrolled_obj, weight=2)

        frm_memo: ttk.Frame = ttk.Frame(self._fws_paned_window_obj, style="Border.TFrame", padding=6)
        frm_memo.rowconfigure(1, weight=1)
        frm_memo.columnconfigure(0, weight=1)

        frm_memo_header: ttk.Frame = ttk.Frame(frm_memo)
        frm_memo_header.columnconfigure(0, weight=1)
        frm_memo_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 3))
        ttk.Label(frm_memo_header, text="メモ").grid(row=0, column=0, sticky=tk.W)
        self._btn_copy_memo = ttk.Button(frm_memo_header, text="コピー")
        self._btn_copy_memo.grid(row=0, column=1, sticky=tk.E)

        self._txt_memo = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_memo,
            undo=True,
            wrap=tk.WORD,
        )
        self._txt_memo.grid(row=1, column=0, sticky=tk.NSEW)
        self._fws_paned_window_obj.add(frm_memo, weight=1)

    def _bind_events(self) -> None:
        """
        Summary:
            時刻・作業完了・メモ・コピー操作のイベントを中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_task_time.bind("<FocusOut>", self._on_task_time_change, add="+")
        self._ent_task_time.bind("<Return>", self._on_task_time_change, add="+")
        self._chk_completed.configure(command=self._on_completed_click)
        self._txt_memo.text_widget.bind("<FocusOut>", self._on_memo_focus_out, add="+")
        self._btn_copy_memo.configure(command=self._on_copy_memo_click)
    #endregion

    #region Public Methods
    def show_task(
        self,
        task: fws_types_chat_template.FwsTimelineTaskRecord,
        card_context: fws_view_timeline_card_chat_template_base.FwsTimelineCardContext,
    ) -> None:
        """
        Summary:
            指定タスク1件をワークスペースへ描画します。
        Description:
            既存カードインスタンスを破棄してから選択タスクのカードのみ生成配置し、
            完了済みタスクの場合はカードをロック状態にします。
        Args:
            task: FwsTimelineTaskRecord - 表示対象のタスクレコード。
            card_context: FwsTimelineCardContext - カードへ渡すプロバイダ・コールバック束。
        Returns:
            None - 戻り値なし。
        Example:
            workspace.show_task(task, card_context)
            # -> None
        """
        self._destroy_current_card()
        self._current_item_number = int(task["item_number"])

        self._lbl_empty.grid_forget()
        self._frm_active.grid(row=0, column=0, sticky=tk.NSEW)

        category_name: str = str(task.get("category_name", "")).strip()
        task_name: str = str(task.get("task_name", "")).strip()
        title_text: str = f"[{category_name}] {task_name}" if category_name else task_name
        self._lbl_task_title.configure(text=title_text)

        self._ent_task_time.delete(0, tk.END)
        self._ent_task_time.insert(0, str(task.get("task_time", "")))

        is_completed: bool = bool(task.get("is_completed", False))
        self._var_completed.set(is_completed)

        self._txt_memo.delete("1.0", tk.END)
        memo_text: str = str(task.get("memo", ""))
        if memo_text:
            self._txt_memo.insert("1.0", memo_text)

        self._current_card_obj = fws_view_timeline_card_chat_template_registry.create_timeline_card_body(
            self._fws_frame_scrolled_obj.content_frame,
            task_template_id=str(task.get("task_template_id", "")),
            state_data=dict(task.get("state_data", {})),
            card_context=card_context,
        )
        self._current_card_obj.grid(row=0, column=0, sticky=tk.EW, padx=4, pady=4)
        self._current_card_obj.set_disabled(is_completed)
        fws_gui_util_style.apply_widget_theme(self._current_card_obj)
        self._fws_frame_scrolled_obj.scroll_to_top()

    def clear(self) -> None:
        """
        Summary:
            現在表示中のカードを破棄し、未選択案内ラベル表示へ戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            workspace.clear()
            # -> None
        """
        self._destroy_current_card()
        self._current_item_number = None
        self._lbl_task_title.configure(text="")
        self._ent_task_time.delete(0, tk.END)
        self._var_completed.set(False)
        self._txt_memo.delete("1.0", tk.END)
        self._frm_active.grid_forget()
        self._lbl_empty.grid(row=0, column=0, sticky=tk.NSEW, padx=12, pady=12)

    def get_current_item_number(self) -> int | None:
        """
        Summary:
            現在表示中タスクの item_number を返却します。
        Args:
            なし
        Returns:
            int | None - 選択中タスク連番。未選択時は None。
        Example:
            item_no = workspace.get_current_item_number()
            # -> 0
        """
        return self._current_item_number

    def get_memo_text(self) -> str:
        """
        Summary:
            メモ欄の現在テキストを非トリムで取得します。
        Args:
            なし
        Returns:
            str - メモ本文（end-1c）。
        Example:
            memo = workspace.get_memo_text()
            # -> '確認済み'
        """
        return str(self._txt_memo.get("1.0", "end-1c"))

    def append_memo_text(self, text: str) -> str:
        """
        Summary:
            メモ欄末尾へテキストを追記し、更新後の全文を返却します。
        Description:
            既存メモが非空の場合は改行を挟んで追記します。イベント通知は行いません。
        Args:
            text: str - 末尾追記する文字列。
        Returns:
            str - 更新後のメモ全文。
        Example:
            updated = workspace.append_memo_text("[時刻] 完了")
            # -> '...\\n[時刻] 完了'
        """
        if not text:
            return self.get_memo_text()
        current: str = self.get_memo_text()
        updated: str = f"{current}\n{text}" if current else text
        self._txt_memo.delete("1.0", tk.END)
        self._txt_memo.insert("1.0", updated)
        self._txt_memo.see(tk.END)
        return updated

    def prepend_memo_text(self, text: str) -> str:
        """
        Summary:
            メモ欄先頭へテキストを挿入し、更新後の全文を返却します。
        Description:
            既存メモが非空の場合は改行を挟んで先頭へ挿入します。イベント通知は行いません。
        Args:
            text: str - 先頭挿入する文字列。
        Returns:
            str - 更新後のメモ全文。
        Example:
            updated = workspace.prepend_memo_text("チケット番号:TKT-1")
            # -> 'チケット番号:TKT-1\\n...'
        """
        if not text:
            return self.get_memo_text()
        current: str = self.get_memo_text()
        updated: str = f"{text}\n{current}" if current else text
        self._txt_memo.delete("1.0", tk.END)
        self._txt_memo.insert("1.0", updated)
        self._txt_memo.see("1.0")
        return updated

    def set_card_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            表示中タスクカードのロック状態を切り替えます。
        Args:
            is_disabled: bool - ロックする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            workspace.set_card_disabled(True)
            # -> None
        """
        if self._current_card_obj is not None:
            self._current_card_obj.set_disabled(is_disabled)

    def refresh_dynamic_parts(self) -> None:
        """
        Summary:
            表示中タスクカードの動的表示要素（候補・画像等）を再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            workspace.refresh_dynamic_parts()
            # -> None
        """
        if self._current_card_obj is not None:
            self._current_card_obj.refresh_dynamic_parts()

    def get_sash_positions(self) -> list[int]:
        """
        Summary:
            左右分割ペインの現在サッシュ位置を取得します。
        Args:
            なし
        Returns:
            list[int] - サッシュ位置リスト。
        Example:
            positions = workspace.get_sash_positions()
            # -> [520]
        """
        return self._fws_paned_window_obj.get_sash_positions()

    def set_sash_positions(self, positions: Any) -> None:
        """
        Summary:
            左右分割ペインのサッシュ位置を設定します。
        Args:
            positions: Any - 比率またはピクセル位置列。
        Returns:
            None - 戻り値なし。
        Example:
            workspace.set_sash_positions((0.68,))
            # -> None
        """
        self._fws_paned_window_obj.set_sash_positions(positions)
    #endregion

    #region Private Methods
    def _destroy_current_card(self) -> None:
        """
        Summary:
            現在表示中のタスクカードインスタンスを破棄して参照を解放します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._current_card_obj is not None:
            self._current_card_obj.destroy()
            self._current_card_obj = None

    def _on_task_time_change(self, _event: Any = None) -> None:
        """
        Summary:
            時刻入力確定イベントを上位ウィンドウへ送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._current_item_number is None:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_ENT_TIMELINE_TIME_CHANGE,
            self._current_item_number,
            self._ent_task_time.get().strip(),
        )

    def _on_completed_click(self) -> None:
        """
        Summary:
            作業完了チェック変更イベントを上位ウィンドウへ送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._current_item_number is None:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_CHK_TIMELINE_COMPLETE_CLICK,
            self._current_item_number,
            bool(self._var_completed.get()),
        )

    def _on_memo_focus_out(self, _event: Any = None) -> None:
        """
        Summary:
            メモ欄フォーカス離脱イベントを上位ウィンドウへ送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._current_item_number is None:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TXT_TIMELINE_MEMO_CHANGE,
            self._current_item_number,
            self.get_memo_text(),
        )

    def _on_copy_memo_click(self) -> None:
        """
        Summary:
            現在のメモ本文をクリップボードへコピーします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_widget.copy_to_clipboard(self, self.get_memo_text())
    #endregion
#endregion
