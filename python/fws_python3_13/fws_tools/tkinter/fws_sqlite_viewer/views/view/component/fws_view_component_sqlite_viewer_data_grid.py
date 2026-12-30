"""
Summary:
    表形式データ表示・コピー・インライン編集対応グリッドコンポーネントモジュール。
Description:
    任意の見出しラベル、縦横スクロールバー付き ttk.Treeview、TSV クリップボードコピー、
    右クリックコンテキストメニュー、および複数行対応インライン編集ポップアップを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import (
    fws_gui_util_style,
    fws_gui_util_widget,
)
from fws_lib.gui.widgets import (
    fws_gui_wgt_text_scrolled,
    fws_gui_wgt_window,
)
#endregion


#region constants
_DYNAMIC_COL_WIDTH: int = 100
"""int - 動的結果表示時の既定列幅（px）"""

_INLINE_EDIT_MIN_WIDTH: int = 250
"""int - インライン編集ポップアップの最小幅（px）"""

_INLINE_EDIT_MIN_HEIGHT: int = 80
"""int - インライン編集ポップアップの最小高さ（px）"""

_INLINE_EDIT_HEIGHT_MULTIPLIER: int = 4
"""int - セル高さに対するインライン編集ポップアップ高さ倍率"""
#endregion


#region classes
class FwsViewComponentSqliteViewerDataGrid(ttk.Frame):
    """
    Summary:
        表形式データの表示・選択コピー・セル編集要求を提供する汎用データグリッドコンポーネント。
    Description:
        ttk.Frame を継承し、スキーマ詳細表示のような固定列モードと、
        クエリ結果表示のような動的列モードの両方に対応します。
        各ユーザー操作は emit_event() を通じて Event 層へ中継します。
    Example:
        fws_view_component_sqlite_viewer_data_grid_obj = (
            FwsViewComponentSqliteViewerDataGrid(root, title_text="Schema Details")
        )
        fws_view_component_sqlite_viewer_data_grid_obj.grid(row=0, column=0, sticky=tk.NSEW)
        # -> <FwsViewComponentSqliteViewerDataGrid object>
    """

    EVENT_LBL_GRID_TITLE_DOUBLE_CLICK: str = "lbl_grid_title_double_click"
    """str - 見出しラベルダブルクリックイベント名"""

    EVENT_TRV_GRID_COPY: str = "trv_grid_copy"
    """str - 選択行 TSV コピー完了イベント名"""

    EVENT_TRV_GRID_CELL_COPY: str = "trv_grid_cell_copy"
    """str - ダブルクリックセル値コピー完了イベント名"""

    EVENT_TRV_GRID_CELL_EDIT_REQUEST: str = "trv_grid_cell_edit_request"
    """str - ダブルクリックによるセル編集要求イベント名"""

    EVENT_TRV_GRID_CELL_COMMIT: str = "trv_grid_cell_commit"
    """str - インライン編集確定イベント名"""

    EVENT_TRV_GRID_RIGHT_CLICK: str = "trv_grid_right_click"
    """str - グリッド右クリックイベント名"""

    EVENT_MNU_GRID_ACTION: str = "mnu_grid_action"
    """str - 右クリックコンテキストメニュー項目選択イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title_text: str = "",
        show_title: bool = True,
        enable_cell_copy_on_double_click: bool = False,
        enable_inline_edit_request: bool = False,
        event_scope: str = "",
        style: str = "Border.TFrame",
        padding: Any = 4,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            データグリッドコンポーネントを生成してウィジェット配置・イベント接続・初期テーマ適用を完結させます。
        Description:
            見出し表示有無、セルダブルクリック時のコピー／編集要求フラグ、
            イベントスコープ、スタイル、余白を設定して構築を完結します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            title_text: str - 上段見出しラベルの初期文字列。既定値は空文字。
            show_title: bool - 上段見出しラベルを表示する場合は True。既定値は True。
            enable_cell_copy_on_double_click: bool - セルダブルクリックで値をコピーする場合は True。既定値は False。
            enable_inline_edit_request: bool - セルダブルクリックで編集要求イベントを送出する場合は True。既定値は False。
            event_scope: str - 同一部品複数配置時にイベントを振り分けるスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 4。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj = (
                FwsViewComponentSqliteViewerDataGrid(
                    root,
                    title_text="Query Results",
                    show_title=False,
                    enable_inline_edit_request=True,
                )
            )
            # -> <FwsViewComponentSqliteViewerDataGrid object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._title_text: str = title_text
        """str - 見出しラベル表示文字列"""
        self._show_title: bool = show_title
        """bool - 見出しラベル表示有効フラグ"""
        self._enable_cell_copy_on_double_click: bool = enable_cell_copy_on_double_click
        """bool - セルダブルクリックコピー有効フラグ"""
        self._enable_inline_edit_request: bool = enable_inline_edit_request
        """bool - セルダブルクリック編集要求有効フラグ"""
        self._event_scope: str = event_scope
        """str - イベント送出時スコープ名"""
        self.lbl_title: ttk.Label | None = None
        """ttk.Label | None - 上段見出しラベル（show_title=False 時は None）"""
        self._frm_tree: ttk.Frame
        """ttk.Frame - Treeview とスクロールバーの格納フレーム"""
        self.trv_data: ttk.Treeview
        """ttk.Treeview - データグリッド本体"""
        self.scb_v: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_h: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 水平スクロールバー"""
        self._mnu_context: tk.Menu
        """tk.Menu - 右クリックコンテキストメニュー"""
        self._frm_inline_edit: ttk.Frame | None = None
        """ttk.Frame | None - 表示中インライン編集ポップアップフレーム"""
        self._fws_text_scrolled_obj: (
            fws_gui_wgt_text_scrolled.FwsTextScrolled | None
        ) = None
        """fws_gui_wgt_text_scrolled.FwsTextScrolled | None - インライン編集用スクロールテキスト"""
        self._inline_edit_item_id: str = ""
        """str - インライン編集中の対象行 ID"""
        self._inline_edit_initial_value: str = ""
        """str - インライン編集開始時の初期セル値"""
        self._inline_edit_context_data: Any = None
        """Any - インライン編集確定時に返す任意の付帯コンテキスト"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            見出しラベル（有効時のみ）・Treeview・スクロールバー・右クリックメニューを生成配置します。
        Description:
            本体 Treeview を格納フレームへ縦横スクロールバー付きで伸縮配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        tree_row: int = 0
        if self._show_title:
            self.lbl_title = ttk.Label(self, text=self._title_text)
            self.lbl_title.grid(row=0, column=0, sticky=tk.W, pady=(0, 2))
            tree_row = 1

        self.rowconfigure(tree_row, weight=1)
        self._frm_tree = ttk.Frame(self)
        self._frm_tree.grid(row=tree_row, column=0, sticky=tk.NSEW)

        self._frm_tree.rowconfigure(0, weight=1)
        self._frm_tree.columnconfigure(0, weight=1)
        self.trv_data = ttk.Treeview(
            self._frm_tree,
            show="headings",
            selectmode="extended",
        )
        self.trv_data.grid(row=0, column=0, sticky=tk.NSEW)

        self.scb_v, self.scb_h = fws_gui_util_widget.attach_scrollbars(
            self._frm_tree,
            self.trv_data,
            enable_vertical=True,
            enable_horizontal=True,
        )
        self._mnu_context = tk.Menu(self.trv_data, tearoff=0)

    def _bind_events(self) -> None:
        """
        Summary:
            見出しおよびグリッドの操作イベントを内部中継メソッドへ接続します。
        Description:
            見出しダブルクリック、セルダブルクリック、右クリック、および
            Ctrl+C / Ctrl+Shift+C のコピーショートカットを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self.lbl_title is not None:
            self.lbl_title.bind("<Double-1>", self._on_title_double_click)
        self.trv_data.bind("<Double-1>", self._on_tree_double_click)
        self.trv_data.bind("<Button-3>", self._on_tree_right_click)
        for key_bind in ("<Control-c>", "<Control-C>"):
            self.trv_data.bind(key_bind, self._on_copy_key_press)
        for key_bind in ("<Control-Shift-c>", "<Control-Shift-C>"):
            self.trv_data.bind(key_bind, self._on_copy_header_key_press)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_title(self) -> str:
        """
        Summary:
            見出しラベルの現在文字列を取得します。
        Description:
            show_title=True 時はラベル表示文字列、False 時は保持している見出し文字列を返却します。
        Args:
            なし
        Returns:
            str - 見出し文字列。
        Example:
            title = fws_view_component_sqlite_viewer_data_grid_obj.get_title()
            print(title)
            # -> Schema Details
        """
        if self.lbl_title is not None:
            return str(self.lbl_title.cget("text"))
        return self._title_text

    def set_title(self, title: str) -> None:
        """
        Summary:
            見出しラベルの表示文字列を更新します。
        Description:
            内部保持値と、表示中であれば見出しラベルの text オプションを更新します。
        Args:
            title: str - 設定する見出し文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.set_title("Schema Details - main.users")
            # -> None（見出し表示文字列を更新）
        """
        self._title_text = title
        if self.lbl_title is not None:
            self.lbl_title.configure(text=title)

    def get_selection_state(self) -> tuple[list[int], int | None]:
        """
        Summary:
            現在の選択行インデックス一覧およびフォーカス行インデックスを取得します。
        Description:
            再描画後に選択状態を復元できるよう、アイテム ID ではなく 0 始まりの数値インデックスで返却します。
        Args:
            なし
        Returns:
            tuple[list[int], int | None] - (選択行インデックスリスト, フォーカス行インデックスまたは None)。
        Example:
            selected, focus_idx = fws_view_component_sqlite_viewer_data_grid_obj.get_selection_state()
            print((selected, focus_idx))
            # -> ([0, 2], 0)
        """
        selected_indices: list[int] = [
            self.trv_data.index(item_id) for item_id in self.trv_data.selection()
        ]
        focus_item: str = self.trv_data.focus()
        focus_index: int | None = self.trv_data.index(focus_item) if focus_item else None
        return (selected_indices, focus_index)
    #endregion

    def configure_columns(self, columns: list[tuple[str, str, int, str]]) -> None:
        """
        Summary:
            グリッドの列定義（列 ID・見出し・幅・配置）を設定します。
        Description:
            渡されたタプルリストの順で columns / heading / column を一括設定します。
        Args:
            columns: list[tuple[str, str, int, str]] - (col_id, heading, width, anchor) のリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.configure_columns(
                [("name", "Column Name", 120, tk.W), ("pk", "PK", 40, tk.CENTER)]
            )
            # -> None（列定義を設定）
        """
        col_ids: list[str] = [col_id for col_id, _heading, _width, _anchor in columns]
        self.trv_data["columns"] = col_ids
        for col_id, heading, width, anchor in columns:
            self.trv_data.heading(col_id, text=heading)
            self.trv_data.column(col_id, width=width, anchor=anchor)

    def set_rows(self, rows: list[tuple[Any, ...]]) -> None:
        """
        Summary:
            既存行をクリアした上で、ストライプタグ付きで行データを一括挿入します。
        Description:
            表示中インライン編集があれば閉じ、既存行を削除した後に even / odd タグ付きで全行を挿入します。
        Args:
            rows: list[tuple[Any, ...]] - 挿入する各行の値タプルリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.set_rows([("id", "INTEGER"), ("name", "TEXT")])
            # -> None（行データを再描画）
        """
        self.clear(clear_columns=False)
        self._insert_rows(rows)

    def set_dynamic_result(self, columns: list[str], rows: list[tuple[Any, ...]]) -> None:
        """
        Summary:
            列定義と行データを動的に再構成して表示します。
        Description:
            全クリア（列定義含む）の後、columns が非空であれば既定幅 100・左寄せで列を作成し、
            ストライプタグ付きで行データを挿入します。
        Args:
            columns: list[str] - 表示する列名リスト。
            rows: list[tuple[Any, ...]] - 表示する行データリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.set_dynamic_result(
                ["id", "name"],
                [(1, "Alice"), (2, "Bob")],
            )
            # -> None（動的列および行データを再描画）
        """
        self.clear(clear_columns=True)
        if not columns:
            return
        self.configure_columns(
            [(col_name, col_name, _DYNAMIC_COL_WIDTH, tk.W) for col_name in columns]
        )
        self._insert_rows(rows)

    def clear(self, clear_columns: bool = False) -> None:
        """
        Summary:
            グリッド内の全行データと表示中インライン編集をクリアします。
        Description:
            インライン編集ポップアップが開いていれば閉じ、全行を削除します。
            clear_columns=True 指定時は列定義も空にします。
        Args:
            clear_columns: bool - 列定義もクリアする場合は True。既定値は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.clear(clear_columns=True)
            # -> None（全行と列定義を消去）
        """
        self._close_inline_editor()
        children: tuple[str, ...] = self.trv_data.get_children()
        if children:
            self.trv_data.delete(*children)
        if clear_columns:
            self.trv_data["columns"] = ()

    def restore_selection_state(
        self,
        selected_indices: list[int],
        focus_index: int | None,
    ) -> None:
        """
        Summary:
            数値インデックスで退避した選択状態・フォーカス・表示位置を復元します。
        Description:
            範囲内の有効インデックスのみを選択対象とし、フォーカス行が有効であればフォーカスとスクロール位置を復元します。
        Args:
            selected_indices: list[int] - 復元対象の選択行インデックスリスト。
            focus_index: int | None - 復元対象のフォーカス行インデックス（不要時は None）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.restore_selection_state([0], 0)
            # -> None（先頭行の選択・フォーカスを復元）
        """
        children: tuple[str, ...] = self.trv_data.get_children()
        if not children:
            return
        valid_items: list[str] = [
            children[idx] for idx in selected_indices if 0 <= idx < len(children)
        ]
        if valid_items:
            self.trv_data.selection_set(valid_items)
        if focus_index is not None and 0 <= focus_index < len(children):
            focus_item: str = children[focus_index]
            self.trv_data.focus(focus_item)
            self.trv_data.see(focus_item)

    def show_context_menu(
        self,
        x_root: int,
        y_root: int,
        actions: list[tuple[str, str, bool] | None],
    ) -> None:
        """
        Summary:
            指定されたアクション定義でコンテキストメニューを再構築して表示します。
        Description:
            既存項目を全削除した上で、None なら区切り線、タプルなら項目を追加して表示します。
            項目選択時は EVENT_MNU_GRID_ACTION へ action_key を送出します。
        Args:
            x_root: int - メニュー表示先のスクリーン X 座標。
            y_root: int - メニュー表示先のスクリーン Y 座標。
            actions: list[tuple[str, str, bool] | None] - (action_key, label, is_enabled) または区切り線 None のリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.show_context_menu(
                100,
                200,
                [("insert_row", "Insert New Row", True)],
            )
            # -> None（コンテキストメニューを表示）
        """
        self._mnu_context.delete(0, tk.END)
        for action in actions:
            if action is None:
                self._mnu_context.add_separator()
            else:
                action_key, label, is_enabled = action
                self._mnu_context.add_command(
                    label=label,
                    state="normal" if is_enabled else "disabled",
                    command=partial(self._on_menu_action, action_key),
                )
        self._mnu_context.post(x_root, y_root)

    def open_inline_editor(
        self,
        item_id: str,
        column_id: str,
        initial_text: str,
        font_size: int,
        context_data: Any = None,
    ) -> None:
        """
        Summary:
            指定セル上に複数行対応のインライン編集ポップアップを表示します。
        Description:
            既存の編集ポップアップがあれば閉じ、セル境界座標に等幅テキスト編集枠を配置します。
            Enter（非 Shift）で確定・変更時のみ EVENT_TRV_GRID_CELL_COMMIT を送出し、
            Shift+Enter で改行、Escape またはポップアップ外への FocusOut でキャンセル破棄します。
        Args:
            item_id: str - 編集対象の行 ID。
            column_id: str - 編集対象の列 ID（例: "#1"）。
            initial_text: str - 編集開始時の初期文字列。
            font_size: int - 編集テキストエリアのフォントサイズ。
            context_data: Any - 確定イベントへそのまま返送する付帯コンテキスト情報。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_data_grid_obj.open_inline_editor(
                "I001",
                "#2",
                "Alice",
                10,
                context_data={"col": "name"},
            )
            # -> None（セル位置へインライン編集ポップアップを表示）
        """
        self._close_inline_editor()
        bbox_val: Any = self.trv_data.bbox(item_id, column_id)
        if not bbox_val:
            return
        x, y, w, h = bbox_val

        # 狭いセルでも複数行編集しやすいよう最小サイズ (250x80) を確保して配置する
        frm_edit: ttk.Frame = ttk.Frame(self.trv_data, style="Border.TFrame", padding=1)
        frm_edit.place(
            x=int(x),
            y=int(y),
            width=max(int(w), _INLINE_EDIT_MIN_WIDTH),
            height=max(int(h) * _INLINE_EDIT_HEIGHT_MULTIPLIER, _INLINE_EDIT_MIN_HEIGHT),
        )
        frm_edit.rowconfigure(0, weight=1)
        frm_edit.columnconfigure(0, weight=1)

        fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = (
            fws_gui_wgt_text_scrolled.FwsTextScrolled(
                frm_edit,
                wrap=tk.NONE,
                font=("Consolas", font_size),
                undo=True,
            )
        )
        fws_text_scrolled_obj.grid(row=0, column=0, sticky=tk.NSEW)

        fws_gui_util_style.apply_widget_theme(frm_edit)
        fws_text_scrolled_obj.insert("1.0", initial_text)
        fws_text_scrolled_obj.focus_set()

        self._frm_inline_edit = frm_edit
        self._fws_text_scrolled_obj = fws_text_scrolled_obj
        self._inline_edit_item_id = item_id
        self._inline_edit_initial_value = initial_text
        self._inline_edit_context_data = context_data

        text_widget: tk.Text = fws_text_scrolled_obj.text_widget
        text_widget.bind("<Return>", self._on_inline_edit_return)
        text_widget.bind("<Escape>", self._on_inline_edit_escape)
        text_widget.bind("<FocusOut>", self._on_inline_edit_focus_out)
    #endregion

    #region Private Methods
    def _insert_rows(self, rows: list[tuple[Any, ...]]) -> None:
        """
        Summary:
            行データリストをストライプタグ付きで Treeview 末尾へ挿入します。
        Description:
            偶数行に "even"、奇数行に "odd" タグを付与して全行を追加します。
        Args:
            rows: list[tuple[Any, ...]] - 挿入する各行の値タプルリスト。
        Returns:
            None - 戻り値なし。
        """
        for index, row in enumerate(rows):
            tag: str = "even" if index % 2 == 0 else "odd"
            self.trv_data.insert("", tk.END, values=row, tags=(tag,))

    def _copy_selection_to_clipboard(self, include_header: bool) -> None:
        """
        Summary:
            選択行を TSV 形式でクリップボードへ格納し、コピー通知イベントを送出します。
        Description:
            top.update() による再入を避けるため winfo_toplevel() 経由で直接 clipboard_clear /
            clipboard_append を呼び出し、EVENT_TRV_GRID_COPY を送出します。
        Args:
            include_header: bool - 先頭行に列見出しを付与する場合は True。
        Returns:
            None - 戻り値なし。
        """
        selected_items: tuple[str, ...] = self.trv_data.selection()
        if not selected_items:
            return

        copied_lines: list[str] = []
        if include_header:
            columns: Any = self.trv_data["columns"]
            header_texts: list[str] = [
                str(self.trv_data.heading(col_id, "text")) for col_id in columns
            ]
            copied_lines.append("\t".join(header_texts))

        for item_id in selected_items:
            values: Any = self.trv_data.item(item_id, "values")
            copied_lines.append("\t".join(str(val) for val in values))

        top_window: tk.Misc = self.winfo_toplevel()
        top_window.clipboard_clear()
        top_window.clipboard_append("\n".join(copied_lines))

        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_GRID_COPY,
            len(selected_items),
            include_header,
            scope=self._event_scope,
        )

    def _close_inline_editor(self) -> None:
        """
        Summary:
            表示中のインライン編集ポップアップを破棄して内部状態を初期化します。
        Description:
            ポップアップ参照を先に退避・クリアした上で、生存していればフレームを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_edit: ttk.Frame | None = self._frm_inline_edit
        self._frm_inline_edit = None
        self._fws_text_scrolled_obj = None
        self._inline_edit_item_id = ""
        self._inline_edit_initial_value = ""
        self._inline_edit_context_data = None
        if frm_edit is None:
            return
        try:
            if frm_edit.winfo_exists():
                frm_edit.destroy()
        except tk.TclError:
            pass

    def _on_title_double_click(self, _event: Any = None) -> None:
        """
        Summary:
            見出しラベルのダブルクリックをイベントハンドラへ中継します。
        Description:
            現在の見出し文字列を添えて EVENT_LBL_GRID_TITLE_DOUBLE_CLICK を送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_LBL_GRID_TITLE_DOUBLE_CLICK,
            self.get_title(),
            scope=self._event_scope,
        )

    def _on_tree_double_click(self, event: Any) -> None:
        """
        Summary:
            セル領域ダブルクリック時のセルコピーおよび編集要求を処理します。
        Description:
            region が "cell" の場合のみ対象行・列インデックスを特定し、
            各有効フラグに応じてコピーおよび編集要求イベントを送出します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self.trv_data.identify("region", event.x, event.y) != "cell":
            return
        item_id: str = self.trv_data.identify_row(event.y)
        column_id: str = self.trv_data.identify_column(event.x)
        if not item_id or not column_id:
            return

        col_index: int = int(column_id.replace("#", "")) - 1
        if self._enable_cell_copy_on_double_click:
            values: Any = self.trv_data.item(item_id, "values")
            if 0 <= col_index < len(values):
                cell_value: str = str(values[col_index])
                top_window: tk.Misc = self.winfo_toplevel()
                top_window.clipboard_clear()
                top_window.clipboard_append(cell_value)
                fws_gui_wgt_window.emit_event(
                    self,
                    self.EVENT_TRV_GRID_CELL_COPY,
                    cell_value,
                    scope=self._event_scope,
                )

        if self._enable_inline_edit_request:
            row_index: int = self.trv_data.index(item_id)
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_TRV_GRID_CELL_EDIT_REQUEST,
                item_id,
                row_index,
                column_id,
                col_index,
                scope=self._event_scope,
            )

    def _on_tree_right_click(self, event: Any) -> None:
        """
        Summary:
            グリッド上の右クリック座標をイベントハンドラへ中継します。
        Description:
            スクリーン座標 (x_root, y_root) を添えて EVENT_TRV_GRID_RIGHT_CLICK を送出します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_GRID_RIGHT_CLICK,
            int(event.x_root),
            int(event.y_root),
            scope=self._event_scope,
        )

    def _on_menu_action(self, action_key: str) -> None:
        """
        Summary:
            コンテキストメニュー項目選択をイベントハンドラへ中継します。
        Description:
            アクション識別キーを添えて EVENT_MNU_GRID_ACTION を送出します。
        Args:
            action_key: str - 選択されたアクション識別キー。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_MNU_GRID_ACTION,
            action_key,
            scope=self._event_scope,
        )

    def _on_copy_key_press(self, _event: Any = None) -> None:
        """
        Summary:
            Ctrl+C 押下時にヘッダー無し TSV コピーを実行します。
        Description:
            選択行をヘッダー無しタブ区切り形式でクリップボードへコピーします。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._copy_selection_to_clipboard(include_header=False)

    def _on_copy_header_key_press(self, _event: Any = None) -> None:
        """
        Summary:
            Ctrl+Shift+C 押下時にヘッダー付き TSV コピーを実行します。
        Description:
            選択行を列見出し付きタブ区切り形式でクリップボードへコピーします。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._copy_selection_to_clipboard(include_header=True)

    def _on_inline_edit_return(self, event: Any) -> str:
        """
        Summary:
            インライン編集ポップアップでの Return キー押下を処理します。
        Description:
            Shift+Enter 時は標準改行を許可し、通常 Enter 時はポップアップを閉じて
            初期値から変化がある場合のみ EVENT_TRV_GRID_CELL_COMMIT を送出します。
        Args:
            event: Any - Tkinter キーイベントオブジェクト。
        Returns:
            str - Shift+Enter 時は空文字、確定時は "break"。
        """
        # Shift キー押下中（bit 0）は標準の改行挿入を許可する
        if event.state & 0x0001:
            return ""
        if self._fws_text_scrolled_obj is None:
            return "break"

        item_id: str = self._inline_edit_item_id
        initial_value: str = self._inline_edit_initial_value
        context_data: Any = self._inline_edit_context_data
        new_value: str = str(self._fws_text_scrolled_obj.get("1.0", "end-1c"))
        self._close_inline_editor()

        if new_value != initial_value:
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_TRV_GRID_CELL_COMMIT,
                item_id,
                new_value,
                context_data,
                scope=self._event_scope,
            )
        return "break"

    def _on_inline_edit_escape(self, _event: Any = None) -> str:
        """
        Summary:
            インライン編集ポップアップでの Escape キー押下時に編集を破棄します。
        Description:
            値を確定せずポップアップを閉じます。
        Args:
            _event: Any - Tkinter キーイベントオブジェクト（未使用）。
        Returns:
            str - 標準動作を抑止する "break"。
        """
        self._close_inline_editor()
        return "break"

    def _on_inline_edit_focus_out(self, _event: Any = None) -> None:
        """
        Summary:
            フォーカス喪失後にポップアップ外へ移動したかを遅延判定する予約を行います。
        Description:
            内部スクロールバー操作等での一瞬のフォーカス遷移による誤クローズを防ぐため、
            after_idle 経由で現在のフォーカス先を確認します。
        Args:
            _event: Any - Tkinter フォーカスイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        target_frame: ttk.Frame | None = self._frm_inline_edit
        if target_frame is None:
            return
        target_frame.after_idle(
            partial(self._check_inline_edit_focus_out, target_frame)
        )

    def _check_inline_edit_focus_out(self, target_frame: ttk.Frame) -> None:
        """
        Summary:
            現在のフォーカス先がポップアップ配下にないことを確認できた場合のみ編集枠を閉じます。
        Description:
            focus_get() から親方向へ祖先走査し、対象ポップアップフレームが含まれていれば維持します。
        Args:
            target_frame: ttk.Frame - フォーカス確認対象の編集ポップアップフレーム。
        Returns:
            None - 戻り値なし。
        """
        if self._frm_inline_edit is not target_frame:
            return
        try:
            if not target_frame.winfo_exists():
                return
            current_focus: Any = self.focus_get()
        except tk.TclError:
            return

        # スクロールバー等ポップアップ配下へのフォーカス移動であれば編集状態を維持する
        ancestor: Any = current_focus
        while ancestor is not None:
            if ancestor is target_frame:
                return
            ancestor = getattr(ancestor, "master", None)
        self._close_inline_editor()
    #endregion
#endregion
