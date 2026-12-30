"""
Summary:
    階層データ表示およびルートノード D&D 並び替え対応ツリーコンポーネントモジュール。
Description:
    上段タイトルラベルと縦横スクロールバー付き ttk.Treeview を備え、
    開閉状態を保持した階層再構築、右クリックコンテキストメニュー表示、
    およびルート直下ノードの D&D 並び替え（先頭固定オプション付き）を提供します。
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
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region constants
_DRAG_THRESHOLD_PX: int = 5
"""int - クリック誤判定を防ぐドラッグ開始しきい値（px）"""

_AUTO_SCROLL_MARGIN_PX: int = 25
"""int - D&D 中の自動スクロールを発火させる上下端余白（px）"""

_DROP_INDICATOR_HEIGHT_PX: int = 3
"""int - D&D 挿入位置インジケータの高さ（px）"""
#endregion


#region classes
class FwsViewComponentSqliteViewerDbTree(ttk.Frame):
    """
    Summary:
        DB・フォルダ・オブジェクト階層を表示する汎用ツリーコンポーネント。
    Description:
        ttk.Frame を継承し、選択・ダブルクリック・右クリック・コンテキストメニュー操作、
        および展開中可視行ベースのルート直下ノード D&D 並び替えを emit_event() 経由で通知します。
    Example:
        fws_view_component_sqlite_viewer_db_tree_obj = (
            FwsViewComponentSqliteViewerDbTree(root, title_text="Tables")
        )
        fws_view_component_sqlite_viewer_db_tree_obj.grid(row=0, column=0, sticky=tk.NSEW)
        # -> <FwsViewComponentSqliteViewerDbTree object>
    """

    EVENT_TRV_DB_TREE_SELECT: str = "trv_db_tree_select"
    """str - ツリーノード選択イベント名"""

    EVENT_TRV_DB_TREE_DOUBLE_CLICK: str = "trv_db_tree_double_click"
    """str - ツリーノードダブルクリックイベント名"""

    EVENT_TRV_DB_TREE_RIGHT_CLICK: str = "trv_db_tree_right_click"
    """str - ツリーノード右クリックイベント名"""

    EVENT_TRV_DB_TREE_REORDER: str = "trv_db_tree_reorder"
    """str - ルート直下ノード並び替え確定イベント名"""

    EVENT_MNU_DB_TREE_ACTION: str = "mnu_db_tree_action"
    """str - 右クリックコンテキストメニュー項目選択イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title_text: str = "Tables",
        pin_first_root: bool = True,
        event_scope: str = "",
        style: str = "Border.TFrame",
        padding: Any = 4,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            DB ツリーコンポーネントを生成してウィジェット配置・イベント接続・初期テーマ適用を完結させます。
        Description:
            見出し文字列、先頭ルート固定有無、イベントスコープ、スタイル、余白を設定し、
            内部ウィジェット生成・イベント中継バインド・テーマ適用を順に実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            title_text: str - 上段見出しラベルの表示文字列。既定値は "Tables"。
            pin_first_root: bool - ルート先頭ノードを並び替え対象外かつ追い越し不可で固定する場合は True。既定値は True。
            event_scope: str - 同一部品複数配置時にイベントを振り分けるスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 4。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_tree_obj = (
                FwsViewComponentSqliteViewerDbTree(root, pin_first_root=True)
            )
            # -> <FwsViewComponentSqliteViewerDbTree object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._title_text: str = title_text
        """str - 上段見出しラベルの表示文字列"""
        self._pin_first_root: bool = pin_first_root
        """bool - 先頭ルートノードを固定するかどうかのフラグ"""
        self._event_scope: str = event_scope
        """str - イベント送出時スコープ名"""
        self._drag_item_id: str = ""
        """str - ドラッグ中のルートノード ID（未ドラッグ時は空文字）"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のスクリーン Y 座標"""
        self._is_dragging: bool = False
        """bool - しきい値超過後のドラッグ移動中フラグ"""
        self._drag_target_index: int = -1
        """int - 挿入予定のルートノードインデックス"""
        self.lbl_title: ttk.Label
        """ttk.Label - 上段見出しラベル"""
        self._frm_tree: ttk.Frame
        """ttk.Frame - Treeview とスクロールバーの格納フレーム"""
        self.trv_tree: ttk.Treeview
        """ttk.Treeview - 階層表示ツリービュー"""
        self.scb_v: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_h: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 水平スクロールバー"""
        self._frm_drop_indicator: tk.Frame
        """tk.Frame - D&D ドロップ位置表示インジケータ"""
        self._mnu_context: tk.Menu
        """tk.Menu - 右クリックコンテキストメニュー"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            見出しラベル・Treeview・スクロールバー・補助 UI を生成・配置します。
        Description:
            上段に見出しラベル、下段に縦横スクロールバー付き Treeview を伸縮配置し、
            D&D インジケータおよび右クリックメニューを生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self.lbl_title = ttk.Label(self, text=self._title_text)
        self.lbl_title.grid(row=0, column=0, sticky=tk.W, pady=(0, 2))

        self.rowconfigure(1, weight=1)
        self._frm_tree = ttk.Frame(self)
        self._frm_tree.grid(row=1, column=0, sticky=tk.NSEW)

        self._frm_tree.rowconfigure(0, weight=1)
        self._frm_tree.columnconfigure(0, weight=1)
        self.trv_tree = ttk.Treeview(self._frm_tree, show="tree", selectmode="browse")
        self.trv_tree.grid(row=0, column=0, sticky=tk.NSEW)

        self.scb_v, self.scb_h = fws_gui_util_widget.attach_scrollbars(
            self._frm_tree,
            self.trv_tree,
            enable_vertical=True,
            enable_horizontal=True,
        )

        # D&D 中のみ place() で可視化するため、通常時は未配置のまま保持する
        self._frm_drop_indicator = tk.Frame(
            self.trv_tree,
            height=_DROP_INDICATOR_HEIGHT_PX,
        )
        self._mnu_context = tk.Menu(self.trv_tree, tearoff=0)

    def _bind_events(self) -> None:
        """
        Summary:
            ツリー選択・ダブルクリック・右クリック・D&D 操作を内部中継メソッドへ接続します。
        Description:
            Treeview の各ユーザー操作イベントを Private Methods のハンドラへ登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.trv_tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.trv_tree.bind("<Double-1>", self._on_tree_double_click)
        self.trv_tree.bind("<Button-3>", self._on_tree_right_click)
        self.trv_tree.bind("<ButtonPress-1>", self._on_drag_press)
        self.trv_tree.bind("<B1-Motion>", self._on_drag_motion)
        self.trv_tree.bind("<ButtonRelease-1>", self._on_drag_release)
    #endregion

    #region Public Methods
    def set_tree_data(self, tree_data: dict[str, dict[str, list[str]]]) -> None:
        """
        Summary:
            既存ノードの開閉状態を維持しつつツリー階層全体を再構築します。
        Description:
            反復走査で全ノードの open 状態を退避してから全削除し、
            DB ノード -> Tables/Views フォルダ -> 各オブジェクトの階層を再生成して開閉状態を復元します。
        Args:
            tree_data: dict[str, dict[str, list[str]]] - エイリアス別の {"Tables": [...], "Views": [...]} 辞書。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_tree_obj.set_tree_data(
                {"main": {"Tables": ["users"], "Views": []}}
            )
            # -> None（開閉状態を復元しつつツリーを再描画）
        """
        # 再描画前に全ノードの開閉状態（open）を反復走査で退避
        open_states: dict[str, Any] = {}
        nodes_to_process: list[str] = list(self.trv_tree.get_children())
        while nodes_to_process:
            node_id: str = nodes_to_process.pop()
            open_states[node_id] = self.trv_tree.item(node_id, "open")
            nodes_to_process.extend(self.trv_tree.get_children(node_id))

        for item_id in self.trv_tree.get_children():
            self.trv_tree.delete(item_id)

        # DBノード -> Tables/Viewsフォルダ -> 各オブジェクトの階層を再構築して開閉状態を復元
        for alias, obj_dict in tree_data.items():
            db_id: str = f"db_{alias}"
            is_db_open: Any = open_states.get(db_id, True)
            self.trv_tree.insert("", tk.END, iid=db_id, text=alias, open=is_db_open)

            tables: list[str] = obj_dict.get("Tables", [])
            if tables:
                # アンダースコアを含むエイリアス間のID衝突を防ぐため、エイリアス長付き区切りを使用する
                tbl_folder_id: str = f"folder_tables_{len(alias)}:{alias}"
                is_tbl_open: Any = open_states.get(tbl_folder_id, False)
                self.trv_tree.insert(
                    db_id,
                    tk.END,
                    iid=tbl_folder_id,
                    text="Tables",
                    open=is_tbl_open,
                )
                for table_name in tables:
                    tbl_id: str = f"tbl_{len(alias)}:{alias}:{table_name}"
                    self.trv_tree.insert(
                        tbl_folder_id,
                        tk.END,
                        iid=tbl_id,
                        text=table_name,
                        values=(alias, table_name),
                    )

            views: list[str] = obj_dict.get("Views", [])
            if views:
                vw_folder_id: str = f"folder_views_{len(alias)}:{alias}"
                is_vw_open: Any = open_states.get(vw_folder_id, False)
                self.trv_tree.insert(
                    db_id,
                    tk.END,
                    iid=vw_folder_id,
                    text="Views",
                    open=is_vw_open,
                )
                for view_name in views:
                    vw_id: str = f"vw_{len(alias)}:{alias}:{view_name}"
                    self.trv_tree.insert(
                        vw_folder_id,
                        tk.END,
                        iid=vw_id,
                        text=view_name,
                        values=(alias, view_name),
                    )

    def get_selected_item_id(self) -> str:
        """
        Summary:
            現在選択されているツリーノードの ID を取得します。
        Description:
            単一選択中の先頭アイテム ID を返却します。未選択時は空文字を返します。
        Args:
            なし
        Returns:
            str - 選択中ノード ID。未選択時は空文字。
        Example:
            selected_id = fws_view_component_sqlite_viewer_db_tree_obj.get_selected_item_id()
            print(selected_id)
            # -> tbl_4:main:users
        """
        selection: tuple[str, ...] = self.trv_tree.selection()
        return selection[0] if selection else ""

    def get_item_info(self, item_id: str) -> dict[str, Any]:
        """
        Summary:
            指定ノード ID の基本情報を辞書形式で取得します。
        Description:
            item_id・parent_id・text・values の4項目をまとめた辞書を返却します。
        Args:
            item_id: str - 情報取得対象の Treeview ノード ID。
        Returns:
            dict[str, Any] - {"item_id", "parent_id", "text", "values"} を格納した辞書。
        Example:
            info = fws_view_component_sqlite_viewer_db_tree_obj.get_item_info("tbl_4:main:users")
            print(info)
            # -> {'item_id': 'tbl_4:main:users', 'parent_id': 'folder_tables_4:main', 'text': 'users', 'values': ('main', 'users')}
        """
        raw_values: Any = self.trv_tree.item(item_id, "values")
        return {
            "item_id": item_id,
            "parent_id": self.trv_tree.parent(item_id),
            "text": str(self.trv_tree.item(item_id, "text")),
            "values": tuple(raw_values) if raw_values else (),
        }

    def show_context_menu(
        self,
        x_root: int,
        y_root: int,
        item_id: str,
        actions: list[tuple[str, str, bool] | None],
    ) -> None:
        """
        Summary:
            指定されたアクション定義でコンテキストメニューを再構築して表示します。
        Description:
            既存項目を全削除した上で、None なら区切り線、タプルなら項目として追加し、
            指定スクリーン座標へ表示します。項目選択時は EVENT_MNU_DB_TREE_ACTION を送出します。
        Args:
            x_root: int - メニュー表示先のスクリーン X 座標。
            y_root: int - メニュー表示先のスクリーン Y 座標。
            item_id: str - アクション対象ノード ID。
            actions: list[tuple[str, str, bool] | None] - (action_key, label, is_enabled) または区切り線 None のリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_tree_obj.show_context_menu(
                100,
                200,
                "db_main",
                [("refresh", "Refresh", True), None, ("detach", "Detach", False)],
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
                    command=partial(self._on_menu_action, action_key, item_id),
                )
        self._mnu_context.post(x_root, y_root)

    def refresh_theme(self) -> None:
        """
        Summary:
            D&D ドロップ位置インジケータの配色を現在のカラーモードへ更新します。
        Description:
            現在パレットの accent_bg を取得し、ドロップ位置インジケータの背景色へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_db_tree_obj.refresh_theme()
            # -> None（ドロップ位置インジケータ背景色を更新）
        """
        accent_bg: str = (
            fws_gui_util_style.DARK_PALETTE["accent_bg"]
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE["accent_bg"]
        )
        self._frm_drop_indicator.configure(background=accent_bg)
    #endregion

    #region Private Methods
    def _on_tree_select(self, _event: Any = None) -> None:
        """
        Summary:
            ツリーノード選択変更をイベントハンドラへ中継します。
        Description:
            選択中ノード ID が存在する場合のみ EVENT_TRV_DB_TREE_SELECT を送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        item_id: str = self.get_selected_item_id()
        if not item_id:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_DB_TREE_SELECT,
            item_id,
            scope=self._event_scope,
        )

    def _on_tree_double_click(self, event: Any) -> None:
        """
        Summary:
            ツリーノードのダブルクリックをイベントハンドラへ中継します。
        Description:
            クリック位置に行が存在する場合のみ EVENT_TRV_DB_TREE_DOUBLE_CLICK を送出します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        item_id: str = self.trv_tree.identify_row(event.y)
        if not item_id:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_DB_TREE_DOUBLE_CLICK,
            item_id,
            scope=self._event_scope,
        )

    def _on_tree_right_click(self, event: Any) -> None:
        """
        Summary:
            ツリーノードの右クリックを選択同期の上でイベントハンドラへ中継します。
        Description:
            クリック位置に行が存在する場合、対象行を選択状態にして
            EVENT_TRV_DB_TREE_RIGHT_CLICK を送出します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        item_id: str = self.trv_tree.identify_row(event.y)
        if not item_id:
            return
        self.trv_tree.selection_set(item_id)
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_DB_TREE_RIGHT_CLICK,
            item_id,
            int(event.x_root),
            int(event.y_root),
            scope=self._event_scope,
        )

    def _on_menu_action(self, action_key: str, item_id: str) -> None:
        """
        Summary:
            コンテキストメニュー項目選択をイベントハンドラへ中継します。
        Description:
            アクション識別キーと対象ノード ID を添えて EVENT_MNU_DB_TREE_ACTION を送出します。
        Args:
            action_key: str - 選択されたアクション識別キー。
            item_id: str - 対象ツリーノード ID。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_MNU_DB_TREE_ACTION,
            action_key,
            item_id,
            scope=self._event_scope,
        )

    def _on_drag_press(self, event: Any) -> None:
        """
        Summary:
            左ボタン押下時にルート直下ノードの D&D 開始準備を行います。
        Description:
            対象がルート直下ノードであり、かつ先頭固定対象外である場合のみ
            ドラッグ対象ノード ID と開始 Y 座標を記録します。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._reset_drag_state()
        item_id: str = self.trv_tree.identify_row(event.y)
        if not item_id or self.trv_tree.parent(item_id) != "":
            return

        root_nodes: tuple[str, ...] = self.trv_tree.get_children("")
        # pin_first_root=True 時は先頭ルートノード（index 0）を移動対象外として保護する
        if self._pin_first_root and root_nodes and item_id == root_nodes[0]:
            return

        self._drag_item_id = item_id
        self._drag_start_y = int(event.y_root)

    def _on_drag_motion(self, event: Any) -> str | None:
        """
        Summary:
            D&D 移動中の自動スクロール、ドロップ位置算出、インジケータ更新を行います。
        Description:
            5px 以上の移動でドラッグ状態へ遷移し、上下端 25px 以内での自動スクロール追従と
            展開中可視行ベースの挿入境界計算を行います。
        Args:
            event: Any - Tkinter マウスイベントオブジェクト。
        Returns:
            str | None - ドラッグ中は標準選択追従を抑止するため "break"、待機時は None。
        """
        if not self._drag_item_id:
            return None

        y_root: int = int(event.y_root)
        # クリック／ダブルクリックの誤判定を防ぐため一定距離移動してからドラッグ開始とする
        if not self._is_dragging:
            if abs(y_root - self._drag_start_y) < _DRAG_THRESHOLD_PX:
                return None
            self._is_dragging = True
            self.trv_tree.configure(cursor="fleur")

        # 上下端マージン内での自動スクロール追従と即時レイアウト反映
        trv_top: int = self.trv_tree.winfo_rooty()
        trv_bottom: int = trv_top + self.trv_tree.winfo_height()
        top_frac, bottom_frac = self.trv_tree.yview()
        scrolled: bool = False
        if y_root < trv_top + _AUTO_SCROLL_MARGIN_PX and float(top_frac) > 0.0:
            self.trv_tree.yview("scroll", -1, "units")
            scrolled = True
        elif y_root > trv_bottom - _AUTO_SCROLL_MARGIN_PX and float(bottom_frac) < 1.0:
            self.trv_tree.yview("scroll", 1, "units")
            scrolled = True
        if scrolled:
            self.trv_tree.update_idletasks()

        local_y: int = y_root - trv_top
        target_index, indicator_y = self._calc_drop_position(local_y)
        if target_index != self._drag_target_index or scrolled:
            self._drag_target_index = target_index
            self._show_drop_indicator(indicator_y)
        return "break"

    def _on_drag_release(self, _event: Any = None) -> None:
        """
        Summary:
            D&D 終了時にルートノード順を確定し、並び替え完了イベントを送出します。
        Description:
            先にドラッグ状態を解除した上で、実順序が変化した場合のみ Treeview 上で move() を実行し、
            新しいルートノード text リストを EVENT_TRV_DB_TREE_REORDER へ送出します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if not self._drag_item_id:
            return

        # 早期リターン時もカーソルやインジケータが残らないよう先に状態を初期化する
        drag_item: str = self._drag_item_id
        was_dragging: bool = self._is_dragging
        target_index: int = self._drag_target_index
        self._reset_drag_state()

        root_nodes: list[str] = list(self.trv_tree.get_children(""))
        min_index: int = 1 if self._pin_first_root else 0
        if not was_dragging or target_index < min_index or drag_item not in root_nodes:
            return

        old_index: int = root_nodes.index(drag_item)
        # 後方へ移動する場合は自身を抜き取った分の1つズレを補正し、固定時は先頭 index を守る
        new_index: int = max(
            min_index,
            target_index - 1 if target_index > old_index else target_index,
        )
        if new_index == old_index:
            return

        root_nodes.pop(old_index)
        root_nodes.insert(new_index, drag_item)
        for idx, node_id in enumerate(root_nodes):
            self.trv_tree.move(node_id, "", idx)

        self.trv_tree.selection_set(drag_item)
        self.trv_tree.focus(drag_item)
        self.trv_tree.see(drag_item)

        ordered_texts: list[str] = [
            str(self.trv_tree.item(node_id, "text")) for node_id in root_nodes
        ]
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_DB_TREE_REORDER,
            ordered_texts,
            scope=self._event_scope,
        )

    def _calc_drop_position(self, local_y: int) -> tuple[int, int | None]:
        """
        Summary:
            ドラッグ位置の相対 Y 座標から挿入インデックスとインジケータ Y 座標を算出します。
        Description:
            展開中の可視行リストと各ルートセクションの行範囲を構築し、
            画面内先頭可視行アンカー基準の仮想 Y 座標で挿入境界を求めます。
        Args:
            local_y: int - trv_tree 上端基準の相対 Y 座標。
        Returns:
            tuple[int, int | None] - (挿入インデックス, インジケータ表示 Y 座標) のタプル。
        """
        root_nodes: tuple[str, ...] = self.trv_tree.get_children("")
        visible_rows: list[str] = []
        node_ranges: list[tuple[int, int]] = []
        for node_id in root_nodes:
            start_row: int = len(visible_rows)
            self._collect_visible_rows(node_id, visible_rows)
            end_row: int = len(visible_rows) - 1
            node_ranges.append((start_row, end_row))

        # 画面内に描画済みの先頭可視行から基準座標・1行高さを取得しスクロール中も仮想Y算出可能にする
        anchor_idx: int = -1
        anchor_y: int = 0
        row_h: int = 0
        for idx, row_id in enumerate(visible_rows):
            bbox_val: Any = self.trv_tree.bbox(row_id)
            if bbox_val:
                anchor_idx = idx
                anchor_y = int(bbox_val[1])
                row_h = int(bbox_val[3])
                break

        min_index: int = 1 if self._pin_first_root else 0
        if anchor_idx < 0 or row_h <= 0:
            return (min_index, None)

        # 各ルートセクションの中央仮想 Y 座標と比較して挿入位置を決定
        target_index: int = len(root_nodes)
        for idx in range(min_index, len(root_nodes)):
            start_row, end_row = node_ranges[idx]
            mid_y: float = anchor_y + (((start_row + end_row + 1) / 2.0) - anchor_idx) * row_h
            if float(local_y) < mid_y:
                target_index = idx
                break

        boundary_row_idx: int = (
            node_ranges[target_index][0]
            if target_index < len(root_nodes)
            else len(visible_rows)
        )
        indicator_y: int = anchor_y + (boundary_row_idx - anchor_idx) * row_h
        return (target_index, indicator_y)

    def _collect_visible_rows(self, node_id: str, visible_rows: list[str]) -> None:
        """
        Summary:
            展開中の可視ノード ID を表示順へ再帰収集します。
        Description:
            対象ノードを追加し、展開状態の場合のみ子ノードを再帰収集します。
        Args:
            node_id: str - 走査開始ノード ID。
            visible_rows: list[str] - 収集先リスト。
        Returns:
            None - 戻り値なし。
        """
        visible_rows.append(node_id)
        if self.trv_tree.item(node_id, "open"):
            for child_id in self.trv_tree.get_children(node_id):
                self._collect_visible_rows(child_id, visible_rows)

    def _show_drop_indicator(self, indicator_y: int | None) -> None:
        """
        Summary:
            ドロップ位置インジケータを表示・更新または非表示にします。
        Description:
            表示座標が Treeview 可視高さ内であればクランプして最前面に水平ラインを配置し、
            範囲外または未算出の場合は配置解除します。
        Args:
            indicator_y: int | None - インジケータ表示予定 Y 座標。
        Returns:
            None - 戻り値なし。
        """
        trv_height: int = self.trv_tree.winfo_height()
        if indicator_y is None or indicator_y < 0 or indicator_y > trv_height:
            self._frm_drop_indicator.place_forget()
            return

        # インジケータが Treeview 下端からはみ出さないよう 0 .. (trv_height - 高さ) へクランプ
        clamped_y: int = max(0, min(indicator_y - 1, trv_height - _DROP_INDICATOR_HEIGHT_PX))
        self._frm_drop_indicator.place(
            x=0,
            y=clamped_y,
            relwidth=1.0,
            height=_DROP_INDICATOR_HEIGHT_PX,
        )
        self._frm_drop_indicator.lift()

    def _reset_drag_state(self) -> None:
        """
        Summary:
            D&D に関する内部状態とカーソル・インジケータ表示を初期化します。
        Description:
            ドラッグ管理変数をリセットし、ウィジェット生存中であればインジケータ非表示とカーソル復元を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._drag_item_id = ""
        self._drag_start_y = 0
        self._is_dragging = False
        self._drag_target_index = -1
        # 終了処理中など破棄済みウィジェット参照時にも安全にリセットを完了させる
        try:
            if self._frm_drop_indicator.winfo_exists():
                self._frm_drop_indicator.place_forget()
            if self.trv_tree.winfo_exists():
                self.trv_tree.configure(cursor="")
        except tk.TclError:
            pass
    #endregion
#endregion
