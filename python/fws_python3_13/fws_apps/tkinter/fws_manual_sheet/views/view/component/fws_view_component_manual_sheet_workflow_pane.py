"""
Summary:
    方眼紙シートとワークフロー図の左右分割連動コンポーネントモジュール。
Description:
    方眼紙シートグリッド（FwsSheetGrid）とワークフロー図キャンバス（FwsWorkflowCanvas）を
    水平 FwsPanedWindow で左右配置し、A列ブロックからのノード生成・維持、
    行シフト時のノードID・エッジ追従、およびシート・ワークフロー双方向選択同期をカプセル化します。
    将来の fws_lib 昇格を見据え、fws_apps.* への依存を持たない汎用構成としています。
Attachment:
    なし
Version:
    1.1.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_paned_window
from fws_lib.gui.widgets import fws_gui_wgt_sheet_grid
from fws_lib.gui.widgets import fws_gui_wgt_workflow_canvas
#endregion


#region classes
class FwsViewComponentManualSheetWorkflowPane(ttk.Frame):
    """
    Summary:
        方眼紙シートとワークフロー図を連動管理する複合フレームコンポーネントクラス。
    Description:
        ttk.Frame を継承し、水平分割 FwsPanedWindow 内に FwsSheetGrid（左）と
        FwsWorkflowCanvas（右）を配置します。カスタムイベント自体は受信せず、
        所属ウィンドウ側の @on_event ハンドラから同期公開メソッドを呼び出す構成とします。
    Example:
        fws_view_component_manual_sheet_workflow_pane_obj = (
            FwsViewComponentManualSheetWorkflowPane(parent_pane)
        )
        # -> <FwsViewComponentManualSheetWorkflowPane object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        default_sash_ratio: float = 0.6,
        enable_indent_lock: bool = True,
        default_row_count: int = 40,
        default_col_count: int = 20,
        cell_width: int = 140,
        min_cell_width: int = 30,
        node_width: int = 160,
        node_height: int = 56,
        grid_gap_y: int = 48,
        margin_x: int = 40,
        margin_y: int = 30,
        event_scope: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            シート・ワークフロー連動ペインを生成し、内部ウィジェットと初期分割比率を構築します。
        Description:
            各寸法・配置設定と同期状態変数を初期化し、水平分割ペイン・方眼紙グリッド・
            ワークフローキャンバスを生成して初期サッシュ比率を予約します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            default_sash_ratio: float - 左右分割ペインの初期サッシュ位置比率。既定値は 0.6。
            enable_indent_lock: bool - インデント左側セルロック機能の有効フラグ。既定値は True。
            default_row_count: int - 方眼紙シートの既定行数。既定値は 40。
            default_col_count: int - 方眼紙シートの既定列数。既定値は 20。
            cell_width: int - 方眼紙セルの標準幅（px）。既定値は 140。
            min_cell_width: int - 方眼紙セルの最小幅（px）。既定値は 30。
            node_width: int - ワークフローノード矩形の幅（px）。既定値は 160。
            node_height: int - ワークフローノード矩形の高さ（px）。既定値は 56。
            grid_gap_y: int - 縦一列自動整列時のノード間縦ギャップ（px）。既定値は 48。
            margin_x: int - ワークフロー配置の左右余白（px）。既定値は 40。
            margin_y: int - ワークフロー配置の上下余白（px）。既定値は 30。
            event_scope: str - 内部ウィジェットのイベント送出スコープ名。既定値は空文字。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_workflow_pane_obj = (
                FwsViewComponentManualSheetWorkflowPane(parent_pane)
            )
            # -> <FwsViewComponentManualSheetWorkflowPane object>
        """
        super().__init__(parent, **kwargs)
        self._default_sash_ratio: float = default_sash_ratio
        """float - 左右分割ペインの初期サッシュ位置比率"""
        self._enable_indent_lock: bool = enable_indent_lock
        """bool - インデント左側セルロック機能の有効フラグ"""
        self._default_row_count: int = default_row_count
        """int - 方眼紙シートの既定行数"""
        self._default_col_count: int = default_col_count
        """int - 方眼紙シートの既定列数"""
        self._cell_width: int = cell_width
        """int - 方眼紙セルの標準幅（px）"""
        self._min_cell_width: int = min_cell_width
        """int - 方眼紙セルの最小幅（px）"""
        self._node_width: int = node_width
        """int - ワークフローノード矩形の幅（px）"""
        self._node_height: int = node_height
        """int - ワークフローノード矩形の高さ（px）"""
        self._grid_gap_y: int = grid_gap_y
        """int - 縦一列自動整列時のノード間縦ギャップ（px）"""
        self._margin_x: int = margin_x
        """int - ワークフロー配置の左右余白（px）"""
        self._margin_y: int = margin_y
        """int - ワークフロー配置の上下余白（px）"""
        self._event_scope: str = event_scope
        """str - 内部ウィジェットのイベント送出スコープ名"""
        self._workflow_block_ranges: dict[str, tuple[int, int]] = {}
        """dict[str, tuple[int, int]] - ノードIDとシート論理行範囲（開始行, 終了行）の対応辞書"""
        self._is_syncing_workflow_selection: bool = False
        """bool - シート・ワークフロー双方向選択同期中の再入防止フラグ"""

        self.fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow
        """fws_gui_wgt_paned_window.FwsPanedWindow - シート・ワークフロー左右分割ペイン"""
        self.fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid
        """fws_gui_wgt_sheet_grid.FwsSheetGrid - 方眼紙シートグリッド"""
        self.fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas
        """fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas - ワークフロー図キャンバス"""

        self._create_widgets()

    def _create_widgets(self) -> None:
        """
        Summary:
            水平分割ペイン内に方眼紙シートグリッドとワークフロー図キャンバスを生成・配置します。
        Description:
            シート側 weight=3、ワークフロー側 weight=2 で追加し、
            指定された初期サッシュ比率を予約します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.fws_paned_window_obj = fws_gui_wgt_paned_window.FwsPanedWindow(
            self,
            orient=tk.HORIZONTAL,
        )
        self.fws_paned_window_obj.grid(row=0, column=0, sticky=tk.NSEW)

        self.fws_sheet_grid_obj = fws_gui_wgt_sheet_grid.FwsSheetGrid(
            self.fws_paned_window_obj,
            cell_width=self._cell_width,
            min_cell_width=self._min_cell_width,
            enable_indent_lock=self._enable_indent_lock,
            default_row_count=self._default_row_count,
            default_col_count=self._default_col_count,
            event_scope=self._event_scope,
        )
        self.fws_workflow_canvas_obj = fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas(
            self.fws_paned_window_obj,
            node_width=self._node_width,
            node_height=self._node_height,
            grid_gap_y=self._grid_gap_y,
            margin_x=self._margin_x,
            margin_y=self._margin_y,
            event_scope=self._event_scope,
        )

        self.fws_paned_window_obj.add(self.fws_sheet_grid_obj, weight=3)
        self.fws_paned_window_obj.add(self.fws_workflow_canvas_obj, weight=2)
        self.fws_paned_window_obj.set_sash_positions((self._default_sash_ratio,))
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_sheet_data(
        self,
        cells: dict[str, str],
        col_widths: dict[int, int],
        borders: dict[str, str],
        workflow: dict[str, Any] | None,
        clear_history: bool,
    ) -> None:
        """
        Summary:
            方眼紙シート内容とワークフローレイアウトを一括反映します。
        Description:
            シートグリッドへセル・列幅・罫線を反映した後にワークフロー図を同期します。
            clear_history が True の場合はワークフローの選択状態も解除します。
        Args:
            cells: dict[str, str] - セル座標キーと文字列値の辞書。
            col_widths: dict[int, int] - 列インデックスと列幅（px）の辞書。
            borders: dict[str, str] - セル座標キーと罫線辺コードの辞書。
            workflow: dict[str, Any] | None - 保存済みワークフロー座標・エッジ辞書（未保存時は None）。
            clear_history: bool - 履歴・選択状態・スクロール位置を初期化する場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_workflow_pane_obj.set_sheet_data(
                {"R0C0": "開始"}, {}, {}, None, clear_history=True
            )
            # -> None
        """
        self.fws_sheet_grid_obj.set_cells(
            cells,
            col_widths,
            borders,
            clear_history=clear_history,
        )
        self._sync_workflow_from_cells(
            cells,
            saved_workflow=workflow,
            preserve_selection=not clear_history,
        )
        if clear_history:
            self.fws_workflow_canvas_obj.select_node(None)

    def get_workflow(self) -> dict[str, Any] | None:
        """
        Summary:
            現在のワークフローレイアウト辞書を取得します。
        Description:
            ノードが1件以上存在する場合のみレイアウト辞書を返却し、0件時は None を返します。
        Args:
            なし
        Returns:
            dict[str, Any] | None - ノード座標・エッジ辞書。ノード0件時は None。
        Example:
            workflow = fws_view_component_manual_sheet_workflow_pane_obj.get_workflow()
            # -> {'nodes': {'0': {'x': 40, 'y': 30}}, 'edges': []}
        """
        layout: dict[str, Any] = self.fws_workflow_canvas_obj.get_layout_data()
        return layout if layout["nodes"] else None
    #endregion

    def sync_workflow_from_cells(self) -> None:
        """
        Summary:
            現行セル内容と現行ワークフローレイアウトを再同期します。
        Description:
            既存ノード座標・手動エッジおよび選択状態を保持したまま、
            A列ブロックの追加・ラベル変更・削除をワークフロー図へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_workflow_pane_obj.sync_workflow_from_cells()
            # -> None
        """
        cells: dict[str, str] = self.fws_sheet_grid_obj.get_cells()
        current_layout: dict[str, Any] = self.fws_workflow_canvas_obj.get_layout_data()
        self._sync_workflow_from_cells(
            cells,
            saved_workflow=current_layout,
            preserve_selection=True,
        )

    def sync_workflow_on_row_shift(self, shift: tuple[str, int] | None) -> None:
        """
        Summary:
            行挿入・行削除のシフト情報に応じてワークフローのノードID・エッジ・選択状態を追従更新します。
        Description:
            ノード座標キー、エッジの from / to、選択中ノードIDを行シフト後IDへ一括変換し、
            from_port / to_port / waypoints / label_t を保持したまま再同期します。
            再入防止ガード下で選択ノードとシート行範囲ハイライトを再反映します。
        Args:
            shift: tuple[str, int] | None - ("insert" | "delete", 基準論理行)。None の場合は何もしません。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_workflow_pane_obj.sync_workflow_on_row_shift(("insert", 1))
            # -> None
        """
        if shift is None:
            return
        op, target_row = shift
        layout: dict[str, Any] = self.fws_workflow_canvas_obj.get_layout_data()
        prev_selected: str | None = self.fws_workflow_canvas_obj.get_selected_node_id()

        # ノード座標・エッジ端・選択中IDを行シフト後のID（論理行番号文字列）へ一括変換する
        shifted_nodes: dict[str, Any] = {}
        for node_id, pos in layout["nodes"].items():
            new_id: str | None = self._shift_node_id(node_id, op, target_row)
            if new_id is not None:
                shifted_nodes[new_id] = pos

        shifted_edges: list[dict[str, Any]] = []
        for edge in layout["edges"]:
            new_from: str | None = self._shift_node_id(str(edge["from"]), op, target_row)
            new_to: str | None = self._shift_node_id(str(edge["to"]), op, target_row)
            if new_from is not None and new_to is not None:
                shifted_edge: dict[str, Any] = {
                    "from": new_from,
                    "to": new_to,
                    "label": str(edge.get("label", "")),
                }
                if "from_port" in edge:
                    shifted_edge["from_port"] = str(edge["from_port"])
                if "to_port" in edge:
                    shifted_edge["to_port"] = str(edge["to_port"])
                # 直交コネクタの手動経路と線上ラベル位置比率を落とさないようそのまま引き継ぐ
                if "waypoints" in edge:
                    shifted_edge["waypoints"] = edge["waypoints"]
                if "label_t" in edge:
                    shifted_edge["label_t"] = edge["label_t"]
                shifted_edges.append(shifted_edge)

        shifted_selected: str | None = (
            self._shift_node_id(prev_selected, op, target_row)
            if prev_selected is not None
            else None
        )
        cells: dict[str, str] = self.fws_sheet_grid_obj.get_cells()
        self._sync_workflow_from_cells(
            cells,
            saved_workflow={"nodes": shifted_nodes, "edges": shifted_edges},
            preserve_selection=False,
        )

        # 選択と強調行の再同期中にイベントが連鎖発火するのを抑止する
        prev_syncing: bool = self._is_syncing_workflow_selection
        self._is_syncing_workflow_selection = True
        try:
            if shifted_selected is not None and shifted_selected in self._workflow_block_ranges:
                target_id: str | None = shifted_selected
            else:
                selected_cell: tuple[int, int] | None = self.fws_sheet_grid_obj.get_selected_cell()
                target_id = (
                    self._find_workflow_node_for_row(selected_cell[0])
                    if selected_cell is not None
                    else None
                )
            self._apply_workflow_highlight(target_id, scroll_to_top=False)
        finally:
            self._is_syncing_workflow_selection = prev_syncing

    def sync_workflow_on_sheet_select(self, selected_cell: tuple[int, int] | None) -> None:
        """
        Summary:
            シートの選択セル変更時に対応するワークフローノードおよびシート行範囲ハイライトを同期します。
        Description:
            再入防止ガード下で選択行に対応する最寄りのA列ブロックノードを特定し、
            スクロール移動を伴わずにフロー選択とシート行範囲ハイライトをペアで更新します。
        Args:
            selected_cell: tuple[int, int] | None - 選択中セル座標（row, col）。未選択時は None。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_workflow_pane_obj.sync_workflow_on_sheet_select((0, 0))
            # -> None
        """
        if self._is_syncing_workflow_selection:
            return
        self._is_syncing_workflow_selection = True
        try:
            target_id: str | None = (
                self._find_workflow_node_for_row(selected_cell[0])
                if selected_cell is not None
                else None
            )
            # シート操作時に意図せずスクロール位置が変わらないよう scroll_to_top=False で同期する
            self._apply_workflow_highlight(target_id, scroll_to_top=False)
        finally:
            self._is_syncing_workflow_selection = False

    def sync_sheet_on_workflow_select(self, node_id: str | None) -> None:
        """
        Summary:
            ワークフローノード選択時に対応するシート行範囲を強調表示・スクロールします。
        Description:
            再入防止ガード下で、折り畳み状態を壊さずに該当ブロックの先頭行へスクロールします。
            未選択または未存在ノードの場合はシート行範囲強調を解除します。
        Args:
            node_id: str | None - 選択されたノードID（未選択時は None）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_manual_sheet_workflow_pane_obj.sync_sheet_on_workflow_select("0")
            # -> None
        """
        if self._is_syncing_workflow_selection:
            return
        self._is_syncing_workflow_selection = True
        try:
            if node_id is None or node_id not in self._workflow_block_ranges:
                self.fws_sheet_grid_obj.set_highlighted_row_range(None)
                return
            self.fws_sheet_grid_obj.set_highlighted_row_range(
                self._workflow_block_ranges[node_id],
                scroll_to_top=True,
            )
        finally:
            self._is_syncing_workflow_selection = False
    #endregion

    #region Private Methods
    def _parse_cell_key(self, key: str) -> tuple[int, int] | None:
        """
        Summary:
            セル座標キー文字列（R{row}C{col}）を (row, col) タプルへ解析します。
        Description:
            不正形式のキーは None を返却します。
        Args:
            key: str - セル座標キー文字列。
        Returns:
            tuple[int, int] | None - 解析済みの (row, col)。不正形式時は None。
        """
        if not key.startswith("R") or "C" not in key:
            return None
        row_part, col_part = key[1:].split("C", 1)
        if not row_part.isdigit() or not col_part.isdigit():
            return None
        return (int(row_part), int(col_part))

    def _get_row_index(self, item: tuple[int, str]) -> int:
        """
        Summary:
            A列ブロックソート用に (row, text) タプルから行インデックスを取り出します。
        Description:
            無名 lambda を避けるためのソートキーヘルパーです。
        Args:
            item: tuple[int, str] - (行インデックス, セル文字列) タプル。
        Returns:
            int - 行インデックス。
        """
        return item[0]

    def _extract_workflow_blocks(self, cells: dict[str, str]) -> list[dict[str, Any]]:
        """
        Summary:
            セル辞書から A 列（col==0）を起点とするワークフローブロック一覧を抽出します。
        Description:
            A列の非空行を開始行順に並べ、各ブロックの終了行を次ブロック直前
            （末尾ブロックは最終非空行）として算出します。
        Args:
            cells: dict[str, str] - セル座標キーと値の辞書。
        Returns:
            list[dict[str, Any]] - id, label, start_row, end_row を持つブロック辞書のリスト。
        """
        col_a_entries: list[tuple[int, str]] = []
        max_populated_row: int = 0
        for key, value in cells.items():
            if not value:
                continue
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is None:
                continue
            row, col = parsed
            if row > max_populated_row:
                max_populated_row = row
            if col == 0:
                col_a_entries.append((row, value))

        col_a_entries.sort(key=self._get_row_index)
        blocks: list[dict[str, Any]] = []
        for idx, (start_row, label) in enumerate(col_a_entries):
            if idx + 1 < len(col_a_entries):
                end_row: int = col_a_entries[idx + 1][0] - 1
            else:
                end_row = max(start_row, max_populated_row)
            blocks.append({
                "id": str(start_row),
                "label": label,
                "start_row": start_row,
                "end_row": end_row,
            })
        return blocks

    def _find_workflow_node_for_row(self, row: int) -> str | None:
        """
        Summary:
            指定された論理行に対応するワークフローノードIDを検索します。
        Description:
            _workflow_block_ranges から start_row <= row を満たし、
            かつ開始行が最大のブロックのノードIDを返却します。
        Args:
            row: int - 検索対象の 0 始まり論理行インデックス。
        Returns:
            str | None - 該当するノードID。該当ブロックがない場合は None。
        """
        target_id: str | None = None
        best_start: int = -1
        for node_id, (start_row, _end_row) in self._workflow_block_ranges.items():
            if start_row <= row and start_row > best_start:
                best_start = start_row
                target_id = node_id
        return target_id

    def _apply_workflow_highlight(
        self,
        node_id: str | None,
        scroll_to_top: bool = False,
    ) -> None:
        """
        Summary:
            ワークフローノード選択状態とシートの行範囲ハイライトをペアで同期します。
        Description:
            有効なノードIDであればフロー側ノード選択とシート側ブロック行範囲強調を同時に適用し、
            無効または None の場合は双方の選択・強調表示を解除します。
        Args:
            node_id: str | None - 同期対象のワークフローノードID（解除時は None）。
            scroll_to_top: bool - シート側強調範囲の先頭行へスクロールする場合は True。
        Returns:
            None - 戻り値なし。
        """
        resolved_id: str | None = node_id if node_id in self._workflow_block_ranges else None
        self.fws_workflow_canvas_obj.select_node(resolved_id)
        row_range: tuple[int, int] | None = (
            self._workflow_block_ranges[resolved_id] if resolved_id is not None else None
        )
        self.fws_sheet_grid_obj.set_highlighted_row_range(
            row_range,
            scroll_to_top=scroll_to_top,
        )

    def _sync_workflow_from_cells(
        self,
        cells: dict[str, str],
        saved_workflow: dict[str, Any] | None,
        preserve_selection: bool,
    ) -> None:
        """
        Summary:
            セル辞書から抽出した A 列ブロックとレイアウト情報を統合し、ワークフローキャンバスを更新します。
        Description:
            saved_workflow が None の場合は縦一列のノードのみを生成し（エッジは自動生成しない）、
            指定がある場合は既存ノード座標・手動エッジを維持しつつ新規ノード配置と消滅ノード除去を行います。
        Args:
            cells: dict[str, str] - セル座標キーと値の辞書。
            saved_workflow: dict[str, Any] | None - 既存または保存済みのワークフローレイアウト辞書。
            preserve_selection: bool - 更新前の選択ノードを維持する場合は True。
        Returns:
            None - 戻り値なし。
        """
        prev_selected: str | None = self.fws_workflow_canvas_obj.get_selected_node_id()
        blocks: list[dict[str, Any]] = self._extract_workflow_blocks(cells)
        self._workflow_block_ranges = {
            block["id"]: (block["start_row"], block["end_row"])
            for block in blocks
        }

        step_y: int = self._node_height + self._grid_gap_y
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []

        if saved_workflow is None:
            # 初回は縦一列のノードのみ生成し、接続線はユーザーの手動操作で作成させる
            for idx, block in enumerate(blocks):
                nodes.append({
                    "id": block["id"],
                    "label": block["label"],
                    "x": self._margin_x,
                    "y": self._margin_y + idx * step_y,
                })
        else:
            saved_nodes: dict[str, Any] = saved_workflow.get("nodes", {})
            edges = list(saved_workflow.get("edges", []))
            prev_node: dict[str, Any] | None = None
            for block in blocks:
                block_id: str = block["id"]
                if block_id in saved_nodes:
                    saved_pos: dict[str, Any] = saved_nodes[block_id]
                    node_x: int = int(saved_pos["x"])
                    node_y: int = int(saved_pos["y"])
                else:
                    # 新規追加されたA列ブロックは直前ノードの真下へノードのみ追加する
                    if prev_node is not None:
                        node_x = int(prev_node["x"])
                        node_y = int(prev_node["y"]) + step_y
                    else:
                        node_x = self._margin_x
                        node_y = self._margin_y

                current_node: dict[str, Any] = {
                    "id": block_id,
                    "label": block["label"],
                    "x": node_x,
                    "y": node_y,
                }
                nodes.append(current_node)
                prev_node = current_node

        self.fws_workflow_canvas_obj.set_graph(nodes, edges)

        if preserve_selection:
            selected_cell: tuple[int, int] | None = self.fws_sheet_grid_obj.get_selected_cell()
            # シート上でセル選択中ならその行に対応するブロックを優先し、未選択時のみ直前選択ノードを維持する
            if selected_cell is not None:
                target_id: str | None = self._find_workflow_node_for_row(selected_cell[0])
            else:
                target_id = prev_selected
            # 既に再入防止フラグが立っている呼び出し元からも安全に復元できるよう元状態を退避する
            prev_syncing: bool = self._is_syncing_workflow_selection
            self._is_syncing_workflow_selection = True
            try:
                self._apply_workflow_highlight(target_id, scroll_to_top=False)
            finally:
                self._is_syncing_workflow_selection = prev_syncing

    def _shift_node_id(self, node_id: str, op: str, target_row: int) -> str | None:
        """
        Summary:
            行挿入・行削除のシフト情報に応じてノードID（論理行番号文字列）を変換します。
        Description:
            挿入時は基準行以降を +1 し、削除時は対象行を None（除去）・後続行を -1 します。
        Args:
            node_id: str - 変換対象のノードID（例: "0", "3"）。
            op: str - 操作種別（"insert" または "delete"）。
            target_row: int - 操作基準の論理行インデックス。
        Returns:
            str | None - シフト後ノードID。削除対象行または不正形式時は None。
        """
        if not node_id.isdigit():
            return None
        row: int = int(node_id)
        if op == "insert":
            return str(row + 1) if row >= target_row else node_id
        if row == target_row:
            return None
        return str(row - 1) if row > target_row else node_id
    #endregion
#endregion
