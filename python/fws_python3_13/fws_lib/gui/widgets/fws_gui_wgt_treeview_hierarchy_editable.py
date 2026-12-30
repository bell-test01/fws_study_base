"""
Summary:
    階層データ（Treeview）のノード単位インライン編集および同一親内兄弟ドラッグ並べ替え対応モジュール。
Description:
    ttk.Treeview を単一継承し、外枠コンテナへのスクロールバー配置、
    ノード×列単位のエディタ切替（READONLY / ENTRY / COMBOBOX_READONLY / COMBOBOX_EDITABLE）、
    #0 ツリー列編集、Tab / Shift+Tab による可視編集可能セル連続移動、
    インジケータ以外の行ダブルクリックによる自動開閉抑止、
    および同一親内での兄弟ノード D&D 並べ替え機能を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from dataclasses import dataclass
from enum import StrEnum
import functools
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui._internal import fws_gui_internal_geometry
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region classes
class FwsTreeEditorTypeEnum(StrEnum):
    """
    Summary:
        Treeview セル編集で使用するインラインエディタ種別を表す列挙型。
    Description:
        読み取り専用、1行テキスト入力、選択専用 Combobox、手入力可 Combobox の4種別を定義します。
    Example:
        editor_type = FwsTreeEditorTypeEnum.COMBOBOX_READONLY
        print(editor_type.value)
        # -> COMBOBOX_READONLY
    """

    READONLY = "READONLY"
    ENTRY = "ENTRY"
    COMBOBOX_READONLY = "COMBOBOX_READONLY"
    COMBOBOX_EDITABLE = "COMBOBOX_EDITABLE"


@dataclass(frozen=True)
class FwsTreeCellEditorConfig:
    """
    Summary:
        セルまたはノード単位のエディタ設定を保持する不変データクラス。
    Description:
        使用するエディタ種別と、Combobox 系エディタで提示する候補値タプルを保持します。
    Example:
        config = FwsTreeCellEditorConfig(
            editor_type=FwsTreeEditorTypeEnum.COMBOBOX_READONLY,
            values=("稼働中", "保守中", "停止"),
        )
        print(config.values)
        # -> ('稼働中', '保守中', '停止')
    """

    editor_type: FwsTreeEditorTypeEnum = FwsTreeEditorTypeEnum.ENTRY
    """FwsTreeEditorTypeEnum - 使用するインラインエディタ種別"""
    values: tuple[str, ...] = ()
    """tuple[str, ...] - Combobox 系エディタで提示する候補値タプル"""


class FwsTreeviewHierarchyEditable(ttk.Treeview):
    """
    Summary:
        階層編集・ノード別エディタ切替・同一親内兄弟D&D並べ替えを備えた Treeview クラス。
    Description:
        ttk.Treeview を単一継承し、外枠コンテナ（FwsManagedContainer）内に縦横スクロールバーを配置します。
        ノード×列単位のエディタ解決、#0 ツリー列編集、Tab / Shift+Tab による展開中可視セルの連続移動、
        Combobox のポップダウン操作保護、および同一親内に限定した兄弟ノード D&D 並べ替えを提供します。
    Example:
        fws_treeview_hierarchy_editable_obj = FwsTreeviewHierarchyEditable(
            parent_frame,
            columns=("value", "note"),
            editable_columns=("value", "note"),
        )
        fws_treeview_hierarchy_editable_obj.set_node_editor(
            "leaf1",
            FwsTreeEditorTypeEnum.COMBOBOX_READONLY,
            column="value",
            values=("OK", "NG"),
        )
        # -> <FwsTreeviewHierarchyEditable object>
    """

    EVENT_TRV_HIERARCHY_CELL_CHANGE: str = "trv_hierarchy_cell_change"
    """str - セル編集確定時（値変化あり）に発火するカスタムイベント識別名"""
    EVENT_TRV_HIERARCHY_ROW_CHANGE: str = "trv_hierarchy_row_change"
    """str - 同一親内の兄弟ノード並べ替え確定時に発火するカスタムイベント識別名"""
    DRAG_THRESHOLD_PX: int = 5
    """int - ドラッグ開始と判定する最小Y座標移動量（ピクセル）"""

    #region Constructor
    def __init__(
        self,
        master: tk.Misc,
        editable_columns: list[str] | tuple[str, ...] | None = None,
        allow_tree_column_edit: bool = False,
        readonly_parent_nodes: bool = True,
        enable_sibling_drag: bool = False,
        show: str = "tree headings",
        event_scope: str = "",
        **tree_kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            外枠コンテナ、Treeview 本体、縦横スクロールバー、および D&D 挿入位置インジケータを構築し、
            編集・キーボード移動・ドラッグ並べ替えイベントとジオメトリ転送を設定します。
        Args:
            master: tk.Misc - 親ウィジェット。
            editable_columns: list[str] | tuple[str, ...] | None - 編集を許可するデータ列ID群。Noneの場合は全データ列編集可。
            allow_tree_column_edit: bool - #0 ツリー列の編集を許可する場合は True。
            readonly_parent_nodes: bool - 子ノードを持つ親ノードを既定で編集不可にする場合は True。
            enable_sibling_drag: bool - 全親に対する兄弟ノード D&D 並べ替えの既定有効フラグ。
            show: str - Treeview の表示要素指定。既定値は "tree headings"。
            event_scope: str - 同一ウィンドウ上で複数配置する際のイベント識別スコープ名。既定値は空文字。
            **tree_kwargs: Any - ttk.Treeview に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj = FwsTreeviewHierarchyEditable(
                parent_frame,
                columns=("value", "note"),
                editable_columns=("value", "note"),
                readonly_parent_nodes=True,
                enable_sibling_drag=False,
            )
            # -> <FwsTreeviewHierarchyEditable object>
        """
        self._fws_managed_container_obj: fws_gui_internal_geometry.FwsManagedContainer = (
            fws_gui_internal_geometry.FwsManagedContainer(master)
        )
        """fws_gui_internal_geometry.FwsManagedContainer - 外枠コンテナフレーム"""
        self._fws_managed_container_obj.columnconfigure(0, weight=1)
        self._fws_managed_container_obj.rowconfigure(0, weight=1)

        super().__init__(self._fws_managed_container_obj, show=show, **tree_kwargs)

        self._is_destroying: bool = False
        """bool - 破棄処理中フラグ（再入・無限再帰防止用）"""
        self.editable_columns: set[str] | None = (
            set(editable_columns) if editable_columns is not None else None
        )
        """set[str] | None - 編集許可データ列IDセット（Noneの場合は全データ列編集可能）"""
        self.allow_tree_column_edit: bool = allow_tree_column_edit
        """bool - #0 ツリー列の編集許可フラグ"""
        self.readonly_parent_nodes: bool = readonly_parent_nodes
        """bool - 子を持つ親ノードの既定編集不可フラグ"""
        self.enable_sibling_drag: bool = enable_sibling_drag
        """bool - 同一親内兄弟 D&D 並べ替えの既定有効フラグ"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与する識別スコープ名"""
        self.last_edited_info: dict[str, str] | None = None
        """dict[str, str] | None - 直近のセル編集情報（item_id, column, old_value, new_value）"""
        self.last_reordered_info: dict[str, str | int] | None = None
        """dict[str, str | int] | None - 直近の兄弟並べ替え情報（item_id, parent_id, old_index, new_index）"""
        self.scb_vertical: ttk.Scrollbar | None = None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_horizontal: ttk.Scrollbar | None = None
        """ttk.Scrollbar | None - 水平スクロールバー"""

        self._cell_editor_configs: dict[tuple[str, str], FwsTreeCellEditorConfig] = {}
        """dict[tuple[str, str], FwsTreeCellEditorConfig] - (item_id, column) 単位のエディタ設定"""
        self._parent_drag_rules: dict[str, bool] = {}
        """dict[str, bool] - 親ノードID単位の兄弟 D&D 有効・無効オーバーライド"""
        self._active_editor: ttk.Entry | ttk.Combobox | None = None
        """ttk.Entry | ttk.Combobox | None - 表示中のインライン編集ウィジェット"""
        self._editing_item_id: str | None = None
        """str | None - 現在編集中のノードID"""
        self._editing_column: str | None = None
        """str | None - 現在編集中の列ID（"#0" またはデータ列ID）"""
        self._drag_item_id: str | None = None
        """str | None - ドラッグ対象のノードID"""
        self._drag_parent_id: str = ""
        """str - ドラッグ対象ノードの親ノードID"""
        self._drag_old_index: int = 0
        """int - ドラッグ開始時の兄弟内インデックス"""
        self._drag_start_y: int = 0
        """int - ドラッグ開始時のY座標"""
        self._is_dragging: bool = False
        """bool - 閾値を超えてドラッグ中状態へ遷移したか"""
        self._drag_target_index: int | None = None
        """int | None - 現在の挿入予定インデックス（無効位置の場合は None）"""

        self._frm_drag_indicator: tk.Frame = tk.Frame(
            self,
            height=2,
            borderwidth=0,
            highlightthickness=0,
        )
        """tk.Frame - D&D 挿入位置を示す水平インジケータ"""

        super().grid(row=0, column=0, sticky=tk.NSEW)
        self.scb_vertical, self.scb_horizontal = fws_gui_util_widget.attach_scrollbars(
            self._fws_managed_container_obj,
            self,
        )

        self._bind_events()
        # 呼び出し元の pack/grid/place 操作を外枠コンテナへ転送し、単一 Treeview のように扱わせる
        fws_gui_internal_geometry.bind_container_geometry(self, self._fws_managed_container_obj)
        fws_gui_util_style.apply_widget_theme(self)

    def _bind_events(self) -> None:
        """
        Summary:
            インライン編集・キーボード遷移・ホイール・兄弟D&Dの各イベントをバインドします。
        Description:
            兄弟D&Dイベントは動的な有効・無効切替へ対応するため常時バインドし、
            開始時の _is_parent_draggable 判定で制御します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.bind("<Double-1>", self._on_double_click, add="+")
        self.bind("<F2>", self._on_edit_key_press, add="+")
        self.bind("<Return>", self._on_edit_key_press, add="+")
        self.bind("<MouseWheel>", self._on_mouse_wheel, add="+")
        self.bind("<ButtonPress-1>", self._on_drag_start, add="+")
        self.bind("<B1-Motion>", self._on_drag_motion, add="+")
        self.bind("<ButtonRelease-1>", self._on_drag_end, add="+")
    #endregion

    #region Public Methods
    def set_node_editor(
        self,
        item_id: str,
        editor_type: FwsTreeEditorTypeEnum,
        column: str = "*",
        values: list[str] | tuple[str, ...] = (),
    ) -> None:
        """
        Summary:
            指定ノードおよび列に対するインラインエディタ設定を登録します。
        Description:
            column="*" でノード全体の既定エディタを、個別列ID（"#0" またはデータ列ID）で
            列固有のエディタを設定できます。解決時は列固有設定がノード既定設定に優先します。
        Args:
            item_id: str - 対象ノードのアイテムID。
            editor_type: FwsTreeEditorTypeEnum - 使用するエディタ種別。
            column: str - 対象列ID。既定値は全列対象の "*"。
            values: list[str] | tuple[str, ...] - Combobox 系エディタの候補値群。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.set_node_editor(
                "item1",
                FwsTreeEditorTypeEnum.COMBOBOX_READONLY,
                column="value",
                values=("有効", "無効"),
            )
            # -> None
        """
        self._cell_editor_configs[(item_id, column)] = FwsTreeCellEditorConfig(
            editor_type=editor_type,
            values=tuple(values),
        )

    def clear_node_editor(self, item_id: str, column: str | None = None) -> None:
        """
        Summary:
            指定ノードに登録されたカスタムエディタ設定を削除します。
        Description:
            column を指定した場合は (item_id, column) の設定のみ削除し、
            None の場合は当該ノードに紐づく全列のエディタ設定を削除します。
        Args:
            item_id: str - 対象ノードのアイテムID。
            column: str | None - 削除対象の列ID。None の場合は全設定を削除。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.clear_node_editor("item1", column="value")
            # -> None
        """
        if column is not None:
            self._cell_editor_configs.pop((item_id, column), None)
            return
        target_keys: list[tuple[str, str]] = [
            key for key in self._cell_editor_configs if key[0] == item_id
        ]
        for key in target_keys:
            del self._cell_editor_configs[key]

    def set_sibling_drag_enabled(self, parent_id: str, enabled: bool) -> None:
        """
        Summary:
            指定した親ノード直下に限定して兄弟 D&D 並べ替えの有効・無効を設定します。
        Description:
            enable_sibling_drag の全体既定値よりも優先して、指定親配下の子ノード並べ替えを制御します。
        Args:
            parent_id: str - 対象親ノードのアイテムID（トップレベルは ""）。
            enabled: bool - 有効化する場合は True、無効化する場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.set_sibling_drag_enabled("parts_node", True)
            # -> None
        """
        self._parent_drag_rules[parent_id] = enabled

    def start_edit(self, item_id: str, column: str | None = None) -> bool:
        """
        Summary:
            指定ノード・列のインライン編集を開始します。
        Description:
            column が None の場合は編集可能な最初の列（左から順に編集可能データ列、なければ "#0"）を解決します。
            解決結果が READONLY または bbox が非表示（空文字）の場合は False を返します。
        Args:
            item_id: str - 編集対象のノードID。
            column: str | None - 編集対象の列ID（"#0" またはデータ列ID）。None の場合は自動選択。
        Returns:
            bool - インラインエディタを表示できた場合は True、開始できなかった場合は False。
        Example:
            started = fws_treeview_hierarchy_editable_obj.start_edit("leaf1", "value")
            print(started)
            # -> True
        """
        if self._is_destroying or not self.exists(item_id):
            return False

        target_col: str | None = column
        if target_col is None:
            for col_key in self._get_candidate_columns():
                resolved: FwsTreeCellEditorConfig = self._resolve_cell_editor_config(
                    item_id,
                    col_key,
                )
                if resolved.editor_type != FwsTreeEditorTypeEnum.READONLY:
                    target_col = col_key
                    break
            if target_col is None:
                return False

        editor_config: FwsTreeCellEditorConfig = self._resolve_cell_editor_config(
            item_id,
            target_col,
        )
        if editor_config.editor_type == FwsTreeEditorTypeEnum.READONLY:
            return False

        self.see(item_id)
        bbox: tuple[int, int, int, int] | str = self.bbox(item_id, target_col)
        if not isinstance(bbox, tuple):
            return False

        self._close_editor()

        pos_x, pos_y, width, height = bbox
        current_value: str = self._get_cell_value(item_id, target_col)

        editor: ttk.Entry | ttk.Combobox
        if editor_config.editor_type == FwsTreeEditorTypeEnum.ENTRY:
            editor = ttk.Entry(self)
            editor.insert(0, current_value)
            editor.select_range(0, tk.END)
            editor.bind("<FocusOut>", self._handle_entry_focus_out)
        else:
            combo_state: str = (
                "readonly"
                if editor_config.editor_type == FwsTreeEditorTypeEnum.COMBOBOX_READONLY
                else "normal"
            )
            editor = ttk.Combobox(self, values=list(editor_config.values), state=combo_state)
            editor.set(current_value)
            if combo_state == "normal":
                editor.select_range(0, tk.END)
            # ポップダウンリスト操作中の FocusOut 誤確定を防ぐため after_idle で遅延確認する
            editor.bind("<FocusOut>", functools.partial(self._on_combobox_focus_out, editor))
            # 編集中 Combobox 上でのホイール操作による値誤変更を防止する
            editor.bind("<MouseWheel>", self._on_combobox_mouse_wheel)
            if editor_config.editor_type == FwsTreeEditorTypeEnum.COMBOBOX_READONLY:
                editor.bind("<<ComboboxSelected>>", self._on_combobox_selected)

        editor.place(x=pos_x, y=pos_y, width=width, height=height)
        editor.focus_set()

        self._active_editor = editor
        self._editing_item_id = item_id
        self._editing_column = target_col

        editor.bind("<Return>", self._handle_editor_return)
        editor.bind("<Escape>", self._handle_editor_escape)
        editor.bind("<Tab>", functools.partial(self._handle_editor_tab, 1))
        editor.bind("<Shift-Tab>", functools.partial(self._handle_editor_tab, -1))
        return True

    def commit_edit(self) -> None:
        """
        Summary:
            現在のインライン編集内容を確定してエディタを閉じます。
        Description:
            編集中セルが存在する場合に現在のエディタ値をセルへ反映し、
            値変化時のみ trv_hierarchy_cell_change イベントを発火してエディタを閉じます。
            保存・転記ボタン押下時など、Return 未押下のまま確定させたい場面で使用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.commit_edit()
            # -> None
        """
        self._commit_edit()

    def cancel_edit(self) -> None:
        """
        Summary:
            現在のインライン編集を破棄してエディタを閉じます。
        Description:
            セルの値は変更せず、trv_hierarchy_cell_change イベントも発火させずにエディタを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.cancel_edit()
            # -> None
        """
        self._close_editor()

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて D&D 挿入位置インジケータの配色を同期します。
        Description:
            fws_gui_util_style.is_dark_mode() に従い DARK_PALETTE または LIGHT_PALETTE の
            accent_bg をインジケータフレームの背景色へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self._frm_drag_indicator.configure(background=palette["accent_bg"])

    def delete(self, *items: str) -> None:
        """
        Summary:
            指定ノードおよび子孫ノードを削除し、付随する内部設定をクリーンアップします。
        Description:
            削除対象ツリー全体に含まれるIDを収集し、編集中・ドラッグ中対象が含まれれば中断した上で、
            _cell_editor_configs と _parent_drag_rules から該当IDを削除してから super().delete() を呼びます。
        Args:
            *items: str - 削除対象のアイテムID群。
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.delete("device_a")
            # -> None
        """
        # super().delete() 後は子孫IDを辿れないため、削除前にサブツリー全体のIDを収集する
        target_ids: set[str] = set()
        for item_id in items:
            if self.exists(item_id):
                self._collect_subtree_ids(item_id, target_ids)

        if self._editing_item_id in target_ids:
            self.cancel_edit()
        if self._drag_item_id in target_ids or self._drag_parent_id in target_ids:
            self._frm_drag_indicator.place_forget()
            self._reset_drag_state()

        config_keys_to_remove: list[tuple[str, str]] = [
            key for key in self._cell_editor_configs if key[0] in target_ids
        ]
        for key in config_keys_to_remove:
            del self._cell_editor_configs[key]

        for node_id in target_ids:
            self._parent_drag_rules.pop(node_id, None)

        super().delete(*items)

    def destroy(self) -> None:
        """
        Summary:
            編集用オーバーレイ・Treeview 本体・外枠コンテナを安全に破棄します。
        Description:
            再入防止フラグで無限再帰を回避しつつ、編集中エディタを閉じてから
            Treeview 本体と外枠コンテナフレームを順次破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_treeview_hierarchy_editable_obj.destroy()
            # -> None
        """
        # 本体と外枠コンテナの相互 destroy 呼び出しによる無限再帰を防ぐ再入防止ガード
        if self._is_destroying:
            return
        self._is_destroying = True
        self._close_editor()
        super().destroy()
        # 外枠側から既に破棄進行中の場合は二重破棄しない
        if (
            not self._fws_managed_container_obj.is_destroying
            and self._fws_managed_container_obj.winfo_exists()
        ):
            self._fws_managed_container_obj.destroy()
    #endregion

    #region Private Methods
    def _resolve_cell_editor_config(
        self,
        item_id: str,
        col_key: str,
    ) -> FwsTreeCellEditorConfig:
        """
        Summary:
            優先順ルールに基づき対象セルのエディタ設定を解決します。
        Description:
            1) #0 編集禁止 2) editable_columns 制限 3) (item_id, col_key) 指定
            4) (item_id, "*") 指定 5) readonly_parent_nodes 判定 6) 既定 ENTRY の順で決定します。
        Args:
            item_id: str - 対象ノードID。
            col_key: str - 対象列ID（"#0" またはデータ列ID）。
        Returns:
            FwsTreeCellEditorConfig - 解決済みエディタ設定。
        """
        if col_key == "#0" and not self.allow_tree_column_edit:
            return FwsTreeCellEditorConfig(editor_type=FwsTreeEditorTypeEnum.READONLY)
        if (
            col_key != "#0"
            and self.editable_columns is not None
            and col_key not in self.editable_columns
        ):
            return FwsTreeCellEditorConfig(editor_type=FwsTreeEditorTypeEnum.READONLY)

        exact_config: FwsTreeCellEditorConfig | None = self._cell_editor_configs.get(
            (item_id, col_key)
        )
        if exact_config is not None:
            return exact_config

        wildcard_config: FwsTreeCellEditorConfig | None = self._cell_editor_configs.get(
            (item_id, "*")
        )
        if wildcard_config is not None:
            return wildcard_config

        if self.readonly_parent_nodes and self.get_children(item_id):
            return FwsTreeCellEditorConfig(editor_type=FwsTreeEditorTypeEnum.READONLY)

        return FwsTreeCellEditorConfig(editor_type=FwsTreeEditorTypeEnum.ENTRY)

    def _get_cell_value(self, item_id: str, col_key: str) -> str:
        """
        Summary:
            対象セルの現在値を文字列として取得します。
        Args:
            item_id: str - 対象ノードID。
            col_key: str - 対象列ID（"#0" またはデータ列ID）。
        Returns:
            str - セルの現在表示値。
        """
        if col_key == "#0":
            return str(self.item(item_id, "text"))
        return str(self.set(item_id, col_key))

    def _set_cell_value(self, item_id: str, col_key: str, new_value: str) -> None:
        """
        Summary:
            対象セルへ新しい文字列値を反映します。
        Args:
            item_id: str - 対象ノードID。
            col_key: str - 対象列ID（"#0" またはデータ列ID）。
            new_value: str - 反映する値。
        Returns:
            None - 戻り値なし。
        """
        if col_key == "#0":
            self.item(item_id, text=new_value)
        else:
            self.set(item_id, col_key, new_value)

    def _get_candidate_columns(self) -> list[str]:
        """
        Summary:
            編集候補となる列IDを優先順（左から編集可能データ列、末尾に #0）で返します。
        Args:
            なし
        Returns:
            list[str] - 編集候補の列IDリスト。
        """
        columns: list[str] = []
        for col in self["columns"]:
            col_name: str = str(col)
            if self.editable_columns is None or col_name in self.editable_columns:
                columns.append(col_name)
        if self.allow_tree_column_edit:
            columns.append("#0")
        return columns

    def _collect_visible_items(self) -> list[str]:
        """
        Summary:
            展開中ノードを辿り、画面上で可視階層順のノードIDリストを返します。
        Args:
            なし
        Returns:
            list[str] - 可視階層順のノードIDリスト。
        """
        visible: list[str] = []
        stack: list[str] = list(reversed(self.get_children("")))
        while stack:
            item_id: str = stack.pop()
            visible.append(item_id)
            # 折りたたまれた親ノード配下は Tab / Shift+Tab の連続移動対象から除外する
            if self.item(item_id, "open"):
                stack.extend(reversed(self.get_children(item_id)))
        return visible

    def _collect_subtree_ids(self, root_id: str, collector: set[str]) -> None:
        """
        Summary:
            指定ノードおよび全子孫ノードのIDを集合へ格納します。
        Args:
            root_id: str - 起点ノードID。
            collector: set[str] - 収集先セット。
        Returns:
            None - 戻り値なし。
        """
        stack: list[str] = [root_id]
        while stack:
            current_id: str = stack.pop()
            if current_id not in collector:
                collector.add(current_id)
                stack.extend(self.get_children(current_id))

    def _find_adjacent_editable_cell(
        self,
        item_id: str,
        col_key: str,
        direction: int,
    ) -> tuple[str, str] | None:
        """
        Summary:
            現在セルから指定方向（+1: 次、-1: 前）にある直近の編集可能セルを探索します。
        Args:
            item_id: str - 基準ノードID。
            col_key: str - 基準列ID。
            direction: int - 探索方向（+1 または -1）。
        Returns:
            tuple[str, str] | None - 見つかった場合は (item_id, col_key)、なければ None。
        """
        visible_items: list[str] = self._collect_visible_items()
        candidate_cols: list[str] = self._get_candidate_columns()
        if not visible_items or not candidate_cols:
            return None

        cell_pairs: list[tuple[str, str]] = [
            (row_id, col)
            for row_id in visible_items
            for col in candidate_cols
        ]
        if (item_id, col_key) not in cell_pairs:
            return None

        idx: int = cell_pairs.index((item_id, col_key)) + direction
        while 0 <= idx < len(cell_pairs):
            next_item_id, next_col_key = cell_pairs[idx]
            resolved: FwsTreeCellEditorConfig = self._resolve_cell_editor_config(
                next_item_id,
                next_col_key,
            )
            if resolved.editor_type != FwsTreeEditorTypeEnum.READONLY:
                return (next_item_id, next_col_key)
            idx += direction
        return None

    def _is_parent_draggable(self, parent_id: str) -> bool:
        """
        Summary:
            指定親ノード直下の兄弟 D&D 並べ替えが許可されているか判定します。
        Args:
            parent_id: str - 親ノードID（トップレベルは ""）。
        Returns:
            bool - 並べ替え許可の場合は True。
        """
        return self._parent_drag_rules.get(parent_id, self.enable_sibling_drag)

    def _normalize_to_sibling(self, item_id: str, target_parent_id: str) -> str | None:
        """
        Summary:
            任意ノードから親を辿り、指定親直下の兄弟ノードへ正規化します。
        Args:
            item_id: str - カーソル下のノードID。
            target_parent_id: str - ドラッグ対象の親ノードID。
        Returns:
            str | None - 同一親直下の兄弟ノードID。異親ノードや空文字の場合は None。
        """
        node_id: str = item_id
        while node_id:
            parent_id: str = self.parent(node_id)
            if parent_id == target_parent_id:
                return node_id
            node_id = parent_id
        return None

    def _compute_subtree_bottom_y(self, root_id: str, fallback_y: int) -> int:
        """
        Summary:
            展開中サブツリー全体の可視最下端Y座標を算出します。
        Args:
            root_id: str - 対象兄弟ノードID。
            fallback_y: int - 子孫が不可視の場合の基準Y座標。
        Returns:
            int - サブツリー最下端のY座標。
        """
        bottom_y: int = fallback_y
        if not self.item(root_id, "open"):
            return bottom_y
        stack: list[str] = list(reversed(self.get_children(root_id)))
        while stack:
            node_id: str = stack.pop()
            node_bbox: tuple[int, int, int, int] | str = self.bbox(node_id)
            if isinstance(node_bbox, tuple):
                bottom_y = max(bottom_y, node_bbox[1] + node_bbox[3])
            if self.item(node_id, "open"):
                stack.extend(reversed(self.get_children(node_id)))
        return bottom_y

    def _reset_drag_state(self) -> None:
        """
        Summary:
            ドラッグ並べ替え関連の内部状態を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._drag_item_id = None
        self._drag_parent_id = ""
        self._drag_old_index = 0
        self._drag_start_y = 0
        self._is_dragging = False
        self._drag_target_index = None

    def _commit_edit(self) -> None:
        """
        Summary:
            編集中エディタの値をセルへ反映し、値変化時のみカスタムイベントを発火します。
        Description:
            再入防止のため編集対象と新旧値を取得した直後にエディタを閉じ、
            値が変わっている場合のみセル更新・last_edited_info 更新・trv_hierarchy_cell_change 発火を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # Return確定後のdestroy等でFocusOutが連続発火した際の二重確定を防ぐ再入防止ガード
        if (
            self._active_editor is None
            or self._editing_item_id is None
            or self._editing_column is None
        ):
            return

        item_id: str = self._editing_item_id
        col_key: str = self._editing_column
        old_value: str = self._get_cell_value(item_id, col_key)
        new_value: str = self._active_editor.get()
        # セル更新や emit_event() 通知時のフォーカス移動で再入しないよう先にエディタを閉じる
        self._close_editor()

        if new_value == old_value:
            return

        self._set_cell_value(item_id, col_key, new_value)
        self.last_edited_info = {
            "item_id": item_id,
            "column": col_key,
            "old_value": old_value,
            "new_value": new_value,
        }
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_HIERARCHY_CELL_CHANGE,
            dict(self.last_edited_info),
            scope=self._event_scope,
        )

    def _close_editor(self) -> None:
        """
        Summary:
            表示中のインライン編集ウィジェットを破棄して編集状態を解放します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._active_editor is not None:
            editor: ttk.Entry | ttk.Combobox = self._active_editor
            # editor.destroy() 中の <FocusOut> で _commit_edit が再入しないよう先に参照を外す
            self._active_editor = None
            self._editing_item_id = None
            self._editing_column = None
            editor.destroy()

    def _on_double_click(self, event: tk.Event) -> str | None:
        """
        Summary:
            セルまたは #0 ツリー項目のダブルクリックでインライン編集を開始し、自動開閉を抑止します。
        Args:
            event: tk.Event - マウスダブルクリックイベント。
        Returns:
            str | None - インジケータ以外の行領域では自動開閉抑止のため "break"、それ以外は None。
        """
        region: str = self.identify_region(event.x, event.y)
        if region not in ("tree", "cell"):
            return None
        if region == "tree" and "indicator" in self.identify_element(event.x, event.y):
            return None

        item_id: str = self.identify_row(event.y)
        col_id: str = self.identify_column(event.x)
        if not item_id or not col_id:
            return None

        if col_id == "#0":
            col_key: str = "#0"
        else:
            try:
                col_key = str(self.column(col_id, "id"))
            except tk.TclError:
                return "break"
            if not col_key:
                return "break"

        self.start_edit(item_id, col_key)
        # インジケータ以外の行ダブルクリックでは編集可否にかかわらず標準の開閉トグルを抑止する
        return "break"

    def _on_edit_key_press(self, _event: tk.Event) -> str | None:
        """
        Summary:
            Treeview フォーカス時の F2 / Return キーで現在行の編集を開始します。
        Args:
            _event: tk.Event - キー押下イベント。
        Returns:
            str | None - 編集開始に成功した場合は "break"。
        """
        focused_item_id: str = self.focus()
        if not focused_item_id:
            return None
        if self.start_edit(focused_item_id):
            return "break"
        return None

    def _on_mouse_wheel(self, _event: tk.Event) -> None:
        """
        Summary:
            Treeview 上でのマウスホイール操作時に編集中セルがあれば確定して閉じます。
        Args:
            _event: tk.Event - マウスホイールイベント。
        Returns:
            None - 戻り値なし。
        """
        if self._active_editor is not None:
            self._commit_edit()

    def _handle_entry_focus_out(self, _event: tk.Event) -> None:
        """
        Summary:
            Entry エディタのフォーカス喪失時に編集内容を確定します。
        Args:
            _event: tk.Event - フォーカス喪失イベント。
        Returns:
            None - 戻り値なし。
        """
        self._commit_edit()

    def _on_combobox_focus_out(self, editor: ttk.Combobox, _event: tk.Event) -> None:
        """
        Summary:
            Combobox の FocusOut を遅延評価してポップダウン操作中の誤確定を防止します。
        Args:
            editor: ttk.Combobox - 対象の Combobox エディタ。
            _event: tk.Event - フォーカス喪失イベント。
        Returns:
            None - 戻り値なし。
        """
        self.after_idle(functools.partial(self._on_editor_focus_out_deferred, editor))

    def _on_editor_focus_out_deferred(self, editor: ttk.Combobox) -> None:
        """
        Summary:
            遅延実行時点でフォーカスが Combobox 外へ移っていた場合のみ確定します。
        Args:
            editor: ttk.Combobox - 対象の Combobox エディタ。
        Returns:
            None - 戻り値なし。
        """
        if self._is_destroying or self._active_editor is not editor:
            return
        if not editor.winfo_exists():
            return
        # ポップダウンリスト選択時は focus_get() が KeyError を返すことがあるため Tcl 側で直接取得する
        focus_name: str = str(self.tk.call("focus"))
        editor_name: str = str(editor)
        if focus_name == editor_name or focus_name.startswith(f"{editor_name}."):
            return
        self._commit_edit()

    def _on_combobox_mouse_wheel(self, _event: tk.Event) -> str:
        """
        Summary:
            編集中 Combobox 上でのマウスホイールによる値の誤変更を防止します。
        Args:
            _event: tk.Event - マウスホイールイベント。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        return "break"

    def _on_combobox_selected(self, _event: tk.Event) -> None:
        """
        Summary:
            選択専用 Combobox で候補が選択された際に即確定して Treeview へフォーカスを戻します。
        Args:
            _event: tk.Event - 仮想イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._commit_edit()
        self.focus_set()

    def _handle_editor_return(self, _event: tk.Event) -> str:
        """
        Summary:
            エディタ上の Return キー押下で編集を確定し Treeview へフォーカスを戻します。
        Args:
            _event: tk.Event - キー押下イベント。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        self._commit_edit()
        self.focus_set()
        return "break"

    def _handle_editor_escape(self, _event: tk.Event) -> str:
        """
        Summary:
            エディタ上の Escape キー押下で編集をキャンセルし Treeview へフォーカスを戻します。
        Args:
            _event: tk.Event - キー押下イベント。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        self.cancel_edit()
        self.focus_set()
        return "break"

    def _handle_editor_tab(self, direction: int, _event: tk.Event) -> str:
        """
        Summary:
            Tab / Shift+Tab キー押下で現在セルを確定し、隣接する可視編集可能セルへ移動します。
        Args:
            direction: int - 移動方向（Tab: +1、Shift+Tab: -1）。
            _event: tk.Event - キー押下イベント。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        current_item_id: str | None = self._editing_item_id
        current_col_key: str | None = self._editing_column
        self._commit_edit()

        next_target: tuple[str, str] | None = None
        if current_item_id is not None and current_col_key is not None:
            next_target = self._find_adjacent_editable_cell(
                current_item_id,
                current_col_key,
                direction,
            )

        if next_target is not None:
            next_item_id, next_col_key = next_target
            self.see(next_item_id)
            self.selection_set(next_item_id)
            self.focus(next_item_id)
            self.after_idle(functools.partial(self.start_edit, next_item_id, next_col_key))
        else:
            self.focus_set()
        return "break"

    def _on_drag_start(self, event: tk.Event) -> None:
        """
        Summary:
            ボタン押下時に同一親内兄弟 D&D の開始条件を検証し、開始情報を記録します。
        Args:
            event: tk.Event - マウスボタン押下イベント。
        Returns:
            None - 戻り値なし。
        """
        self._reset_drag_state()
        region: str = self.identify_region(event.x, event.y)
        if region not in ("tree", "cell"):
            return
        if region == "tree" and "indicator" in self.identify_element(event.x, event.y):
            return

        item_id: str = self.identify_row(event.y)
        if not item_id:
            return
        parent_id: str = self.parent(item_id)
        if not self._is_parent_draggable(parent_id):
            return

        self._drag_item_id = item_id
        self._drag_parent_id = parent_id
        self._drag_old_index = self.index(item_id)
        self._drag_start_y = event.y

    def _on_drag_motion(self, event: tk.Event) -> None:
        """
        Summary:
            ドラッグ中のマウス位置から同一親内の挿入位置とインジケータ表示を更新します。
        Args:
            event: tk.Event - マウスドラッグイベント。
        Returns:
            None - 戻り値なし。
        """
        if self._drag_item_id is None:
            return

        if not self._is_dragging:
            if abs(event.y - self._drag_start_y) < self.DRAG_THRESHOLD_PX:
                return
            self._is_dragging = True
            if self._active_editor is not None:
                self._commit_edit()

        hover_row: str = self.identify_row(event.y)
        target_sibling: str | None = self._normalize_to_sibling(hover_row, self._drag_parent_id)
        if target_sibling is None:
            self._drag_target_index = None
            self._frm_drag_indicator.place_forget()
            return

        bbox: tuple[int, int, int, int] | str = self.bbox(target_sibling)
        if not isinstance(bbox, tuple):
            self._drag_target_index = None
            self._frm_drag_indicator.place_forget()
            return

        _, pos_y, _, height = bbox
        sibling_index: int = self.index(target_sibling)
        # 子孫行上ホバー時は対象兄弟の直後挿入として扱い、展開中サブツリー末尾に線を表示する
        if hover_row != target_sibling:
            target_index: int = sibling_index + 1
            indicator_y: int = self._compute_subtree_bottom_y(target_sibling, pos_y + height)
        elif event.y < pos_y + height / 2:
            target_index = sibling_index
            indicator_y = pos_y
        else:
            target_index = sibling_index + 1
            indicator_y = self._compute_subtree_bottom_y(target_sibling, pos_y + height)

        self._drag_target_index = target_index
        self._frm_drag_indicator.place(x=0, y=max(indicator_y - 1, 0), relwidth=1.0, height=2)

    def _on_drag_end(self, _event: tk.Event) -> None:
        """
        Summary:
            ボタン解放時に同一親内へノードを移動し、順序変化時のみカスタムイベント（EVENT_TRV_HIERARCHY_ROW_CHANGE）を発火します。
        Args:
            _event: tk.Event - マウスボタン解放イベント。
        Returns:
            None - 戻り値なし。
        """
        self._frm_drag_indicator.place_forget()
        item_id: str | None = self._drag_item_id
        parent_id: str = self._drag_parent_id
        old_index: int = self._drag_old_index
        is_dragging: bool = self._is_dragging
        target_index: int | None = self._drag_target_index
        self._reset_drag_state()

        if not is_dragging or item_id is None or target_index is None:
            return

        # 移動元より後ろへ挿入する場合、抜けた1件分を差し引いて move() の添字へ補正する
        move_index: int = target_index - 1 if target_index > old_index else target_index
        siblings: tuple[str, ...] = self.get_children(parent_id)
        move_index = max(0, min(move_index, len(siblings) - 1))

        self.move(item_id, parent_id, move_index)
        new_index: int = self.index(item_id)
        if new_index != old_index:
            self.last_reordered_info = {
                "item_id": item_id,
                "parent_id": parent_id,
                "old_index": old_index,
                "new_index": new_index,
            }
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_TRV_HIERARCHY_ROW_CHANGE,
                dict(self.last_reordered_info),
                scope=self._event_scope,
            )
    #endregion
#endregion
