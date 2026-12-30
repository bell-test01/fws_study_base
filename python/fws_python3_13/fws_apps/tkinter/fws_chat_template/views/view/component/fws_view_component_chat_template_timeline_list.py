"""
Summary:
    時系列タスクの分類選択・追加・一覧表示・選択・削除・D&D並べ替えコンポーネントモジュール。
Description:
    将来 fws_lib 昇格を想定した汎用UI部品として、
    上部追加バー（分類コンボ・タスクコンボ・追加ボタン）、
    中央の追加済みタスク一覧（Treeview + 縦スクロールバー + 5pxしきい値D&D並べ替えインジケータ）、
    および下部削除ボタンを提供します。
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
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region classes
class FwsViewComponentChatTemplateTimelineList(ttk.Frame):
    """
    Summary:
        時系列タスク一覧の追加・選択・削除・ドラッグ並べ替えを提供するコンポーネント。
    Description:
        FwsTk / FwsToplevel のデコレータ駆動イベントディスパッチと連携し、
        分類選択・追加・削除・行選択・D&D並べ替え確定の各イベントを送出します。
    Example:
        fws_timeline_list_obj = FwsViewComponentChatTemplateTimelineList(parent)
        fws_timeline_list_obj.set_categories(["手配", "現地"])
        # -> <FwsViewComponentChatTemplateTimelineList object>
    """

    EVENT_CMB_TIMELINE_CATEGORY_SELECT: str = "cmb_timeline_category_select"
    """str - 分類コンボ選択変更時に送出するイベント名"""
    EVENT_BTN_TIMELINE_ADD_CLICK: str = "btn_timeline_add_click"
    """str - 追加ボタン押下時に送出するイベント名"""
    EVENT_BTN_TIMELINE_DELETE_CLICK: str = "btn_timeline_delete_click"
    """str - 削除ボタン押下時に送出するイベント名"""
    EVENT_TRV_TIMELINE_SELECT: str = "trv_timeline_select"
    """str - 行選択変更時に送出するイベント名"""
    EVENT_TRV_TIMELINE_REORDER: str = "trv_timeline_reorder"
    """str - D&D並べ替え確定時に送出するイベント名"""
    DRAG_THRESHOLD_PX: int = 5
    """int - ドラッグ並べ替え開始と判定する最小Y移動量（ピクセル）"""

    #region Constructor
    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        """
        Summary:
            時系列タスク一覧コンポーネントを生成し、UI構築・イベント接続・テーマ適用を行います。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_timeline_list_obj = FwsViewComponentChatTemplateTimelineList(parent)
            # -> <FwsViewComponentChatTemplateTimelineList object>
        """
        super().__init__(parent, **kwargs)
        self._templates: list[dict[str, str]] = []
        """list[dict[str, str]] - タスクコンボに表示中のテンプレート情報一覧"""
        self._drag_item_id: str | None = None
        """str | None - ドラッグ中の行アイテムID"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のY座標"""
        self._is_dragging: bool = False
        """bool - しきい値を超えてドラッグ状態へ遷移したか"""
        self._drag_target_index: int | None = None
        """int | None - ドロップ時の挿入予定インデックス"""
        self._last_selected_item_number: int | None = None
        """int | None - 前回通知済みまたはプログラム設定済みの選択タスク連番"""
        self._var_category: tk.StringVar = tk.StringVar(value="ALL")
        """tk.StringVar - 分類コンボ選択値"""
        self._var_task: tk.StringVar = tk.StringVar(value="")
        """tk.StringVar - タスクコンボ選択値"""

        self.cmb_category: ttk.Combobox
        """ttk.Combobox - 作業分類絞り込みコンボボックス"""
        self.cmb_task: ttk.Combobox
        """ttk.Combobox - 追加対象タスク選択コンボボックス"""
        self.btn_add: ttk.Button
        """ttk.Button - タスク追加ボタン"""
        self.trv_timeline: ttk.Treeview
        """ttk.Treeview - 追加済み時系列タスク一覧ツリー"""
        self._frm_drag_indicator: tk.Frame
        """tk.Frame - D&D挿入位置を示す水平インジケータ"""
        self.btn_delete: ttk.Button
        """ttk.Button - 選択タスク削除ボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            上部追加バー・中央タスク一覧ツリー・下部削除ボタンを生成配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        # 上部追加バー
        frm_add_bar: ttk.Frame = ttk.Frame(self)
        frm_add_bar.columnconfigure(1, weight=1)
        frm_add_bar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 4))

        self.cmb_category = ttk.Combobox(
            frm_add_bar,
            textvariable=self._var_category,
            state="readonly",
            width=10,
        )
        self.cmb_category.grid(row=0, column=0, sticky=tk.W, padx=(0, 4))

        self.cmb_task = ttk.Combobox(
            frm_add_bar,
            textvariable=self._var_task,
            state="readonly",
            width=1,
        )
        self.cmb_task.grid(row=0, column=1, sticky=tk.EW, padx=(0, 4))

        self.btn_add = ttk.Button(frm_add_bar, text="＋追加")
        self.btn_add.grid(row=0, column=2, sticky=tk.E)

        # 中央タスク一覧（縦スクロールバー付き）
        frm_tree: ttk.Frame = ttk.Frame(self)
        frm_tree.columnconfigure(0, weight=1)
        frm_tree.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        frm_tree.grid(row=1, column=0, sticky=tk.NSEW, pady=(0, 4))

        self.trv_timeline = ttk.Treeview(
            frm_tree,
            columns=("time", "task", "status"),
            show="headings",
            selectmode="browse",
        )
        self.trv_timeline.heading("time", text="時刻", anchor=tk.CENTER)
        self.trv_timeline.column("time", width=58, minwidth=48, anchor=tk.CENTER, stretch=False)
        self.trv_timeline.heading("task", text="タスク名", anchor=tk.W)
        self.trv_timeline.column("task", width=180, minwidth=100, anchor=tk.W, stretch=True)
        self.trv_timeline.heading("status", text="状態", anchor=tk.CENTER)
        self.trv_timeline.column("status", width=48, minwidth=42, anchor=tk.CENTER, stretch=False)
        self.trv_timeline.grid(row=0, column=0, sticky=tk.NSEW)
        fws_gui_util_widget.attach_scrollbars(
            frm_tree,
            self.trv_timeline,
            enable_vertical=True,
            enable_horizontal=False,
        )

        self._frm_drag_indicator = tk.Frame(
            self.trv_timeline,
            height=2,
            borderwidth=0,
            highlightthickness=0,
        )

        # 下部削除ボタン
        frm_footer: ttk.Frame = ttk.Frame(self)
        frm_footer.columnconfigure(0, weight=1)
        frm_footer.grid(row=2, column=0, sticky=tk.EW)

        self.btn_delete = ttk.Button(frm_footer, text="削除")
        self.btn_delete.grid(row=0, column=1, sticky=tk.E)

    def _bind_events(self) -> None:
        """
        Summary:
            コンボ・ボタン・選択・D&D並べ替えイベントを中継・内部ハンドラへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_category.bind("<<ComboboxSelected>>", self._on_category_select)
        self.btn_add.configure(command=self._on_add_click)
        self.btn_delete.configure(command=self._on_delete_click)
        self.trv_timeline.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.trv_timeline.bind("<ButtonPress-1>", self._on_drag_start, add="+")
        self.trv_timeline.bind("<B1-Motion>", self._on_drag_motion, add="+")
        self.trv_timeline.bind("<ButtonRelease-1>", self._on_drag_end, add="+")
    #endregion

    #region Public Methods
    def set_categories(self, categories: list[str], selected: str = "ALL") -> None:
        """
        Summary:
            分類コンボの選択肢と選択値を設定します。
        Args:
            categories: list[str] - 分類名リスト（先頭に "ALL" が無い場合は自動補完）。
            selected: str - 初期選択する分類名。既定値は "ALL"。
        Returns:
            None - 戻り値なし。
        Example:
            fws_timeline_list_obj.set_categories(["手配", "現地"], selected="ALL")
            # -> None
        """
        values: list[str] = list(categories)
        if "ALL" not in values:
            values.insert(0, "ALL")
        self.cmb_category["values"] = values
        self._var_category.set(selected if selected in values else values[0])

    def set_task_templates(self, templates: list[dict[str, str]]) -> None:
        """
        Summary:
            タスク追加コンボのテンプレート一覧を更新します。
        Args:
            templates: list[dict[str, str]] - task_template_id / category_name / task_name を持つ辞書リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_timeline_list_obj.set_task_templates([{"task_template_id": "T0006", "category_name": "手配", "task_name": "手配受領"}])
            # -> None
        """
        self._templates = [dict(tmpl) for tmpl in templates]
        display_values: list[str] = [
            f"{tmpl.get('category_name', '')}：{tmpl.get('task_name', '')}"
            if tmpl.get("category_name")
            else tmpl.get("task_name", "")
            for tmpl in self._templates
        ]
        self.cmb_task["values"] = display_values
        self._var_task.set(display_values[0] if display_values else "")

    def get_selected_category(self) -> str:
        """
        Summary:
            現在選択中の分類名を返却します。
        Args:
            なし
        Returns:
            str - 分類名文字列。
        Example:
            cat = fws_timeline_list_obj.get_selected_category()
            # -> 'ALL'
        """
        return str(self._var_category.get())

    def get_selected_template(self) -> dict[str, str] | None:
        """
        Summary:
            タスクコンボで選択中のテンプレート情報を返却します。
        Args:
            なし
        Returns:
            dict[str, str] | None - 選択テンプレート辞書（コピー）。未選択時は None。
        Example:
            tmpl = fws_timeline_list_obj.get_selected_template()
            # -> {'task_template_id': 'T0006', 'category_name': '手配', 'task_name': '手配受領'}
        """
        idx: int = self.cmb_task.current()
        if idx < 0 or idx >= len(self._templates):
            return None
        return dict(self._templates[idx])

    def set_tasks(
        self,
        tasks: list[dict[str, Any]],
        select_item_number: int | None = None,
    ) -> None:
        """
        Summary:
            追加済み時系列タスク一覧を描画します。
        Args:
            tasks: list[dict[str, Any]] - item_number / task_time / task_name / is_completed を含むタスク辞書リスト。
            select_item_number: int | None - 再描画後に選択復元する item_number。
        Returns:
            None - 戻り値なし。
        Example:
            fws_timeline_list_obj.set_tasks([{"item_number": 0, "task_time": "10:00", "task_name": "手配受領", "is_completed": False}])
            # -> None
        """
        self.trv_timeline.delete(*self.trv_timeline.get_children(""))
        for task in tasks:
            item_number: int = int(task["item_number"])
            is_completed: bool = bool(task.get("is_completed", False))
            status_text: str = "[完]" if is_completed else "[ ]"
            tags: tuple[str, ...] = ("completed",) if is_completed else ()
            self.trv_timeline.insert(
                "",
                tk.END,
                iid=str(item_number),
                values=(str(task.get("task_time", "")), str(task.get("task_name", "")), status_text),
                tags=tags,
            )

        selected_item_number: int | None = None
        if select_item_number is not None:
            target_iid: str = str(select_item_number)
            if self.trv_timeline.exists(target_iid):
                self.trv_timeline.selection_set(target_iid)
                self.trv_timeline.focus(target_iid)
                self.trv_timeline.see(target_iid)
                selected_item_number = int(select_item_number)
        self._last_selected_item_number = selected_item_number

    def get_selected_item_number(self) -> int | None:
        """
        Summary:
            現在選択中のタスクの item_number を返却します。
        Args:
            なし
        Returns:
            int | None - 選択中 item_number。未選択時は None。
        Example:
            item_no = fws_timeline_list_obj.get_selected_item_number()
            # -> 0
        """
        selection: tuple[str, ...] = self.trv_timeline.selection()
        if not selection:
            return None
        return int(selection[0])

    def get_ordered_item_numbers(self) -> list[int]:
        """
        Summary:
            現在の表示順で全タスクの item_number リストを返却します。
        Args:
            なし
        Returns:
            list[int] - 表示順の item_number リスト。
        Example:
            order = fws_timeline_list_obj.get_ordered_item_numbers()
            # -> [0, 1, 2]
        """
        return [int(iid) for iid in self.trv_timeline.get_children("")]

    def update_task_row(self, item_number: int, task_time: str, is_completed: bool) -> None:
        """
        Summary:
            指定 item_number 行の時刻・完了状態・完了タグ表示を更新します。
        Args:
            item_number: int - 更新対象のタスク連番。
            task_time: str - 更新後の時刻文字列。
            is_completed: bool - 更新後の完了フラグ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_timeline_list_obj.update_task_row(0, "10:15", True)
            # -> None
        """
        iid: str = str(item_number)
        if not self.trv_timeline.exists(iid):
            return
        self.trv_timeline.set(iid, "time", task_time)
        self.trv_timeline.set(iid, "status", "[完]" if is_completed else "[ ]")
        self.trv_timeline.item(iid, tags=("completed",) if is_completed else ())

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて D&D インジケータ色と完了行タグ色を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_timeline_list_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self._frm_drag_indicator.configure(background=palette["accent_bg"])
        self.trv_timeline.tag_configure("completed", foreground=palette["muted_fg"])
    #endregion

    #region Private Methods
    def _on_category_select(self, _event: Any = None) -> None:
        """
        Summary:
            分類コンボ選択イベントを Event 層へ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_CMB_TIMELINE_CATEGORY_SELECT,
            self.get_selected_category(),
        )

    def _on_add_click(self) -> None:
        """
        Summary:
            タスク追加ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_TIMELINE_ADD_CLICK)

    def _on_delete_click(self) -> None:
        """
        Summary:
            タスク削除ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_TIMELINE_DELETE_CLICK)

    def _on_tree_select(self, _event: Any = None) -> None:
        """
        Summary:
            一覧行選択イベントを Event 層へ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        current_item_number: int | None = self.get_selected_item_number()
        # プログラム選択直後の <<TreeviewSelect>> エコーバックを抑止し、実選択変化時のみ通知する
        if current_item_number == self._last_selected_item_number:
            return
        self._last_selected_item_number = current_item_number
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_TIMELINE_SELECT,
            current_item_number,
        )

    def _on_drag_start(self, event: tk.Event) -> None:
        """
        Summary:
            D&D 並べ替えの押下開始位置を記録します。
        Args:
            event: tk.Event - マウス押下イベント。
        Returns:
            None - 戻り値なし。
        """
        row_id: str = self.trv_timeline.identify_row(event.y)
        self._drag_item_id = row_id if row_id else None
        self._drag_start_y = event.y
        self._is_dragging = False
        self._drag_target_index = None

    def _on_drag_motion(self, event: tk.Event) -> None:
        """
        Summary:
            しきい値超過時に挿入予定位置インジケータを水平表示します。
        Args:
            event: tk.Event - マウスドラッグイベント。
        Returns:
            None - 戻り値なし。
        """
        if not self._drag_item_id:
            return
        if not self._is_dragging:
            if abs(event.y - self._drag_start_y) < self.DRAG_THRESHOLD_PX:
                return
            self._is_dragging = True

        children: tuple[str, ...] = self.trv_timeline.get_children("")
        if not children:
            return

        target_index: int = len(children)
        indicator_y: int = 0
        for idx, iid in enumerate(children):
            bbox: tuple[int, int, int, int] | str = self.trv_timeline.bbox(iid)
            if not isinstance(bbox, tuple):
                continue
            row_y, row_h = bbox[1], bbox[3]
            mid_y: int = row_y + row_h // 2
            indicator_y = row_y + row_h
            if event.y < mid_y:
                target_index = idx
                indicator_y = row_y
                break

        self._drag_target_index = target_index
        width: int = max(self.trv_timeline.winfo_width(), 1)
        self._frm_drag_indicator.place(x=0, y=indicator_y, width=width, height=2)
        self._frm_drag_indicator.lift()

    def _on_drag_end(self, _event: tk.Event) -> None:
        """
        Summary:
            D&D 終了時に行を移動し、並び順が変化していれば確定イベントを送出します。
        Args:
            _event: tk.Event - マウス解放イベント。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drag_indicator.place_forget()
        drag_item_id: str | None = self._drag_item_id
        is_dragging: bool = self._is_dragging
        target_index: int | None = self._drag_target_index

        self._drag_item_id = None
        self._is_dragging = False
        self._drag_target_index = None

        if not drag_item_id or not is_dragging or target_index is None:
            return
        if not self.trv_timeline.exists(drag_item_id):
            return

        old_index: int = self.trv_timeline.index(drag_item_id)
        # 下方向移動時は移動元行が抜ける分だけ挿入先添字を1つ詰める
        move_index: int = target_index - 1 if target_index > old_index else target_index
        if move_index == old_index:
            return

        self.trv_timeline.move(drag_item_id, "", move_index)
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_TIMELINE_REORDER,
            self.get_ordered_item_numbers(),
        )
    #endregion
#endregion
