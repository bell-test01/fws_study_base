"""
Summary:
    ノードと直角折れ線矢印でワークフロー図を描画・編集する汎用キャンバスUIコンポーネントモジュール。
Description:
    ノード矩形・4辺ポートハンドル・直角折れ線エッジ・矢印ラベルの描画、
    ノードおよび矢印線分・ラベルのドラッグ移動（直角折れ線変形・矢印上追従）、
    ポートまたは右クリックメニュー経由の接続作成・接続辺指定・
    ラベル編集・経路・ラベル位置リセット・削除・自動整列、およびスクロール連動を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from enum import StrEnum
from functools import partial
import math
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsWorkflowPortEnum(StrEnum):
    """
    Summary:
        ワークフロー矢印のノード接続辺種別を表す列挙型。
    Description:
        矢印の始点・終点ポートを自動解決（AUTO）またはノードの4辺（TOP / BOTTOM / LEFT / RIGHT）で指定します。
        既存レイアウト JSON との後方互換性を維持するため、メンバ値は小文字文字列としています。
    Example:
        port = FwsWorkflowPortEnum.BOTTOM
        print(port.value)
        # -> bottom
    """

    AUTO = "auto"
    TOP = "top"
    BOTTOM = "bottom"
    LEFT = "left"
    RIGHT = "right"


class FwsWorkflowCanvas(ttk.Frame):
    """
    Summary:
        汎用ワークフロー図編集キャンバス UI コンポーネントクラス。
    Description:
        ノード矩形・4辺ポートハンドル・直角折れ線矢印（差し戻し迂回・接続辺指定対応）・矢印ラベルを描画し、
        ノード選択通知（cvs_workflow_node_select）、ノードおよび矢印線分・ラベルのドラッグ移動
        （直角折れ線変形・矢印上追従）、ポートおよびダブルクリック接続作成、
        矢印右クリックでの始点・終点接続辺指定（自動／上／下／左／右）・
        ラベル編集・経路・ラベル位置リセット・削除、および縦一列自動整列を自律的に提供します。
    Example:
        fws_workflow_canvas_obj = FwsWorkflowCanvas(root)
        # -> <FwsWorkflowCanvas instance>
    """

    EVENT_CVS_WORKFLOW_NODE_SELECT: str = "cvs_workflow_node_select"
    """str - ノード選択・選択解除時に発火するカスタムイベント識別名"""
    _EDGE_HIT_DISTANCE: float = 8.0
    """float - 矢印線分のクリック当たり判定しきい値（ピクセル）"""
    _MIN_NODE_COORD: int = 8
    """int - ノードドラッグ時および迂回座標の最小 X/Y 座標クランプ値（ピクセル）"""
    _LOOPBACK_BASE_OFFSET: int = 32
    """int - 差し戻し・同方向迂回矢印の基準オフセット（ピクセル）"""
    _LOOPBACK_STEP_OFFSET: int = 24
    """int - 差し戻し・同方向迂回矢印同士の重なり回避用ステップ間隔（ピクセル）"""
    _LABEL_PAD_X: int = 4
    """int - 矢印ラベル背景矩形の左右余白（ピクセル）"""
    _LABEL_PAD_Y: int = 2
    """int - 矢印ラベル背景矩形の上下余白（ピクセル）"""
    _MENU_LABEL_RESET_ROUTE: str = "経路・ラベル位置をリセット"
    """str - 矢印右クリックメニューの経路・ラベル位置リセット項目ラベル"""
    _PORT_LABELS: tuple[tuple[FwsWorkflowPortEnum, str], ...] = (
        (FwsWorkflowPortEnum.AUTO, "自動"),
        (FwsWorkflowPortEnum.TOP, "上"),
        (FwsWorkflowPortEnum.BOTTOM, "下"),
        (FwsWorkflowPortEnum.LEFT, "左"),
        (FwsWorkflowPortEnum.RIGHT, "右"),
    )
    """tuple[tuple[FwsWorkflowPortEnum, str], ...] - 接続辺メニュー表示用の列挙値とラベル対応"""
    _DIRECTION_PORTS: tuple[FwsWorkflowPortEnum, ...] = (
        FwsWorkflowPortEnum.TOP,
        FwsWorkflowPortEnum.BOTTOM,
        FwsWorkflowPortEnum.LEFT,
        FwsWorkflowPortEnum.RIGHT,
    )
    """tuple[FwsWorkflowPortEnum, ...] - ノード4辺に表示する物理ポート種別"""
    _PORT_RADIUS: float = 5.0
    """float - 4辺ポートハンドルの描画半径（ピクセル）"""
    _PORT_HIT_RADIUS: float = 9.0
    """float - 4辺ポートハンドルの当たり判定半径（ピクセル）"""
    _PORT_STUB_OFFSET: float = 24.0
    """float - 指定ポートから外向きに引き出す最小スタブ長（ピクセル）"""
    _NODE_AVOID_MARGIN: float = 16.0
    """float - 直交ルーティングでノードを回避する際の外側余白（ピクセル）"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        node_width: int = 160,
        node_height: int = 56,
        grid_gap_y: int = 48,
        margin_x: int = 40,
        margin_y: int = 30,
        canvas_font: tuple[str, int] = ("Meiryo UI", 9),
        event_scope: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ワークフローキャンバスの寸法設定・ウィジェット属性・内部状態属性を初期化します。
        Description:
            フレームの伸縮設定を構成し、ノードサイズ・自動整列余白・フォントおよび
            グラフデータ・ドラッグ・接続モード・当たり判定キャッシュ属性をすべて初期化し、
            レイアウト構築・イベント接続・テーマ適用まで完結させます。
        Args:
            parent: tk.Misc - 親ウィジェット。
            node_width: int - ノード矩形の幅（ピクセル）。
            node_height: int - ノード矩形の高さ（ピクセル）。
            grid_gap_y: int - 縦一列自動整列時のノード間縦ギャップ（ピクセル）。
            margin_x: int - 自動整列およびスクロール領域の左右余白（ピクセル）。
            margin_y: int - 自動整列およびスクロール領域の上下余白（ピクセル）。
            canvas_font: tuple[str, int] - キャンバス描画フォント。
            event_scope: str - 同一ウィンドウ上で複数配置する際のイベント識別スコープ名。既定値は空文字。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_obj = FwsWorkflowCanvas(
                root,
                node_width=160,
                node_height=56,
            )
        """
        super().__init__(parent, **kwargs)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._node_width: int = node_width
        """int - ノード矩形の幅（ピクセル）"""
        self._node_height: int = node_height
        """int - ノード矩形の高さ（ピクセル）"""
        self._grid_gap_y: int = grid_gap_y
        """int - 縦一列自動整列時のノード間縦ギャップ（ピクセル）"""
        self._margin_x: int = margin_x
        """int - 自動整列およびスクロール領域の左右余白（ピクセル）"""
        self._margin_y: int = margin_y
        """int - 自動整列およびスクロール領域の上下余白（ピクセル）"""
        self._canvas_font: tuple[str, int] = canvas_font
        """tuple[str, int] - キャンバス描画フォント"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与する識別スコープ名"""

        self.cvs_workflow: tk.Canvas
        """tk.Canvas - ワークフロー図描画キャンバス"""
        self.scr_workflow_y: ttk.Scrollbar | None
        """ttk.Scrollbar | None - ワークフロー図用縦スクロールバー"""
        self.scr_workflow_x: ttk.Scrollbar | None
        """ttk.Scrollbar | None - ワークフロー図用横スクロールバー"""
        self.mnu_node: tk.Menu
        """tk.Menu - ノード右クリック用コンテキストメニュー"""
        self.mnu_edge: tk.Menu
        """tk.Menu - 矢印・ラベル右クリック用コンテキストメニュー"""
        self.mnu_edge_from_port: tk.Menu
        """tk.Menu - 矢印始点の接続辺選択サブメニュー"""
        self.mnu_edge_to_port: tk.Menu
        """tk.Menu - 矢印終点の接続辺選択サブメニュー"""
        self.mnu_background: tk.Menu
        """tk.Menu - 余白右クリック用コンテキストメニュー"""
        self._var_edge_from_port: tk.StringVar = tk.StringVar(
            self,
            value=FwsWorkflowPortEnum.AUTO.value,
        )
        """tk.StringVar - 右クリック対象矢印の始点接続辺ラジオ選択変数"""
        self._var_edge_to_port: tk.StringVar = tk.StringVar(
            self,
            value=FwsWorkflowPortEnum.AUTO.value,
        )
        """tk.StringVar - 右クリック対象矢印の終点接続辺ラジオ選択変数"""

        self._nodes: dict[str, dict[str, Any]] = {}
        """dict[str, dict[str, Any]] - ノードIDをキーとするノード情報辞書（label, x, y）"""
        self._node_order: list[str] = []
        """list[str] - ノード描画および自動整列用のノードID順序リスト"""
        self._edges: list[dict[str, Any]] = []
        """list[dict[str, Any]] - 矢印エッジ情報リスト（from, to, label, from_port, to_port, waypoints, label_t）"""
        self._selected_node_id: str | None = None
        """str | None - 現在選択中のノードID"""
        self._connecting_from_id: str | None = None
        """str | None - 接続作成モード中の起点ノードID"""
        self._connecting_from_port: FwsWorkflowPortEnum = FwsWorkflowPortEnum.AUTO
        """FwsWorkflowPortEnum - 接続作成モード中の起点ポート辺種別"""
        self._is_port_drag_connecting: bool = False
        """bool - ポートハンドルからのドラッグ接続中フラグ"""
        self._hovered_node_id: str | None = None
        """str | None - 通常時にポインタが重なっているノードID（ポート余白含む）"""
        self._hovered_port: tuple[str, FwsWorkflowPortEnum] | None = None
        """tuple[str, FwsWorkflowPortEnum] | None - ポインタが重なっている (ノードID, ポート辺種別)"""
        self._dragging_node_id: str | None = None
        """str | None - 左ドラッグ移動中のノードID"""
        self._drag_offset_x: float = 0.0
        """float - ドラッグ開始時のノード左上X座標とクリック位置の差分"""
        self._drag_offset_y: float = 0.0
        """float - ドラッグ開始時のノード左上Y座標とクリック位置の差分"""
        self._dragging_edge_index: int | None = None
        """int | None - 左ドラッグ移動中の矢印（線分またはラベル）のエッジインデックス"""
        self._dragging_edge_is_label: bool = False
        """bool - 矢印ドラッグ操作がラベル起点かどうか"""
        self._dragging_edge_seg_index: int = -1
        """int - ドラッグ対象（展開後は移動対象）の折れ線セグメントインデックス"""
        self._dragging_edge_is_horiz: bool = False
        """bool - ドラッグ中の移動対象セグメントが水平線分かどうか"""
        self._dragging_edge_start_x: float = 0.0
        """float - 矢印ドラッグ開始時のキャンバスX座標"""
        self._dragging_edge_start_y: float = 0.0
        """float - 矢印ドラッグ開始時のキャンバスY座標"""
        self._dragging_edge_work_polyline: list[tuple[float, float]] | None = None
        """list[tuple[float, float]] | None - 矢印ドラッグ中に展開・更新する作業用折れ線頂点リスト"""
        self._context_target_node_id: str | None = None
        """str | None - 右クリックメニュー対象ノードID"""
        self._context_target_edge_index: int | None = None
        """int | None - 右クリックメニュー対象エッジインデックス"""
        self._edge_polylines: list[list[tuple[float, float]]] = []
        """list[list[tuple[float, float]]] - 各エッジの描画済み直角折れ線頂点リスト"""
        self._edge_label_bboxes: list[tuple[int, tuple[float, float, float, float]]] = []
        """list[tuple[int, tuple[float, float, float, float]]] - 描画済み矢印ラベルの (エッジ番号, 矩形座標) リスト"""

        self._init_layout()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _init_layout(self) -> None:
        """
        Summary:
            キャンバス・縦横スクロールバー・3種コンテキストメニューを構築します。
        Description:
            キャンバスとスクロールバーをグリッド配置し、ノード・矢印・余白の右クリックメニューを生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow = tk.Canvas(self, highlightthickness=0, bd=0)
        self.cvs_workflow.grid(row=0, column=0, sticky=tk.NSEW)

        self.scr_workflow_y, self.scr_workflow_x = fws_gui_util_widget.attach_scrollbars(
            self,
            self.cvs_workflow,
            enable_vertical=True,
            enable_horizontal=True,
        )

        self.mnu_node = tk.Menu(self, tearoff=0)
        self.mnu_node.add_command(label="ここから接続", command=self._start_connect_from_context)

        self.mnu_edge = tk.Menu(self, tearoff=0)
        self.mnu_edge.add_command(label="ラベルを編集", command=self._edit_context_edge_label)
        self.mnu_edge.add_command(
            label=self._MENU_LABEL_RESET_ROUTE,
            command=self._reset_context_edge_route,
        )
        self.mnu_edge.add_command(label="矢印を削除", command=self._delete_context_edge)
        self.mnu_edge.add_separator()

        self.mnu_edge_from_port = tk.Menu(self.mnu_edge, tearoff=0)
        self.mnu_edge_to_port = tk.Menu(self.mnu_edge, tearoff=0)
        for port, label in self._PORT_LABELS:
            self.mnu_edge_from_port.add_radiobutton(
                label=label,
                variable=self._var_edge_from_port,
                value=port.value,
                command=partial(self._set_context_edge_port, is_from=True, port=port),
            )
            self.mnu_edge_to_port.add_radiobutton(
                label=label,
                variable=self._var_edge_to_port,
                value=port.value,
                command=partial(self._set_context_edge_port, is_from=False, port=port),
            )
        self.mnu_edge.add_cascade(label="始点の辺", menu=self.mnu_edge_from_port)
        self.mnu_edge.add_cascade(label="終点の辺", menu=self.mnu_edge_to_port)

        self.mnu_background = tk.Menu(self, tearoff=0)
        self.mnu_background.add_command(label="自動整列に戻す", command=self.auto_arrange_vertical)

    def _bind_events(self) -> None:
        """
        Summary:
            キャンバスへのマウス・キーボードイベントバインドを行います。
        Description:
            選択・ドラッグ移動・矢印ダブルクリック編集・右クリックメニュー・
            Escape キャンセル・縦横ホイールスクロールを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow.bind("<Button-1>", self._on_left_press)
        self.cvs_workflow.bind("<B1-Motion>", self._on_left_drag)
        self.cvs_workflow.bind("<ButtonRelease-1>", self._on_left_release)
        self.cvs_workflow.bind("<Motion>", self._on_mouse_motion)
        self.cvs_workflow.bind("<Leave>", self._on_canvas_leave)
        self.cvs_workflow.bind("<Double-Button-1>", self._on_double_click)
        self.cvs_workflow.bind("<Button-3>", self._on_right_click)
        self.cvs_workflow.bind("<Escape>", self._on_escape_key)
        self.cvs_workflow.bind("<MouseWheel>", self._on_mouse_wheel)
        self.cvs_workflow.bind("<Shift-MouseWheel>", self._on_shift_mouse_wheel)
    #endregion

    #region Public Methods
    def set_graph(
        self,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> None:
        """
        Summary:
            表示するノード一覧とエッジ一覧を正規化して反映し、再描画します。
        Description:
            存在しないノード参照・自己ループ・重複 (from, to) のエッジを除外して保持します。
            選択中IDや接続起点IDが新しいノード一覧に存在しない場合は状態を解除します。
            エッジの任意キーとして from_port, to_port, waypoints, label_t を受け付け、
            waypoints は長さ 2 の数値座標ペアのリスト、label_t は 0.0〜1.0 の浮動小数点へ正規化します。
            ラベルが空（空白のみ含む）の場合は label_t を None に正規化します。
        Args:
            nodes: list[dict[str, Any]] - id, label, x, y を持つノード辞書のリスト。
            edges: list[dict[str, Any]] - from, to, label（および任意の from_port, to_port, waypoints, label_t）を持つエッジ辞書のリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_obj.set_graph(
                [{"id": "n1", "label": "開始", "x": 40, "y": 30}],
                [],
            )
            # -> ノード1件でキャンバスが再描画される
        """
        new_nodes: dict[str, dict[str, Any]] = {}
        new_order: list[str] = []
        for node in nodes:
            node_id: str = str(node["id"])
            if node_id not in new_nodes:
                new_order.append(node_id)
            new_nodes[node_id] = {
                "label": str(node["label"]),
                "x": int(node["x"]),
                "y": int(node["y"]),
            }

        # 自己ループ・未存在ノード参照・重複 (from, to) を除去して描画整合性を保証する
        new_edges: list[dict[str, Any]] = []
        seen_pairs: set[tuple[str, str]] = set()
        for edge in edges:
            from_id: str = str(edge["from"])
            to_id: str = str(edge["to"])
            pair: tuple[str, str] = (from_id, to_id)
            if from_id == to_id or from_id not in new_nodes or to_id not in new_nodes:
                continue
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            label_text: str = str(edge.get("label", ""))
            raw_wps: Any = edge.get("waypoints")
            waypoints: list[list[int]] = []
            if isinstance(raw_wps, list):
                for pt in raw_wps:
                    if isinstance(pt, (list, tuple)) and len(pt) == 2:
                        try:
                            waypoints.append([int(round(float(pt[0]))), int(round(float(pt[1])))])
                        except (TypeError, ValueError):
                            continue
            raw_t: Any = edge.get("label_t")
            label_t: float | None = None
            if label_text.strip() and raw_t is not None:
                label_t = max(0.0, min(1.0, float(raw_t)))
            new_edges.append({
                "from": from_id,
                "to": to_id,
                "label": label_text,
                "from_port": self._normalize_port(edge.get("from_port")),
                "to_port": self._normalize_port(edge.get("to_port")),
                "waypoints": waypoints,
                "label_t": label_t,
            })

        self._nodes = new_nodes
        self._node_order = new_order
        self._edges = new_edges
        self._dragging_node_id = None
        self._clear_edge_drag_state()

        if self._selected_node_id is not None and self._selected_node_id not in self._nodes:
            self._selected_node_id = None
        if self._hovered_node_id is not None and self._hovered_node_id not in self._nodes:
            self._hovered_node_id = None
        if self._hovered_port is not None and self._hovered_port[0] not in self._nodes:
            self._hovered_port = None
        if self._connecting_from_id is not None and self._connecting_from_id not in self._nodes:
            self._cancel_connect_mode()

        self.redraw()

    def get_layout_data(self) -> dict[str, Any]:
        """
        Summary:
            現在のノード座標マップおよびエッジ一覧のレイアウト辞書を返却します。
        Description:
            外部永続化や同期処理用に、ラベル文字列を含まない座標辞書とエッジ配列のコピーを返します。
            from_port・to_port は auto 以外のとき、waypoints は非空のとき、
            label_t は None 以外のときのみ出力し、後方互換性とJSONサイズを維持します。
        Args:
            なし
        Returns:
            dict[str, Any] - {"nodes": {id: {"x": int, "y": int}}, "edges": [{"from": str, "to": str, "label": str, ...}]}。
        Example:
            layout = fws_workflow_canvas_obj.get_layout_data()
            # -> {"nodes": {"n1": {"x": 40, "y": 30}}, "edges": []}
        """
        edges_out: list[dict[str, Any]] = []
        for edge in self._edges:
            edge_data: dict[str, Any] = {
                "from": edge["from"],
                "to": edge["to"],
                "label": edge["label"],
            }
            from_port: str = edge["from_port"]
            to_port: str = edge["to_port"]
            if from_port != FwsWorkflowPortEnum.AUTO.value:
                edge_data["from_port"] = from_port
            if to_port != FwsWorkflowPortEnum.AUTO.value:
                edge_data["to_port"] = to_port
            if edge["waypoints"]:
                edge_data["waypoints"] = [
                    [int(pt[0]), int(pt[1])] for pt in edge["waypoints"]
                ]
            if edge["label_t"] is not None:
                edge_data["label_t"] = round(float(edge["label_t"]), 4)
            edges_out.append(edge_data)

        return {
            "nodes": {
                node_id: {
                    "x": int(self._nodes[node_id]["x"]),
                    "y": int(self._nodes[node_id]["y"]),
                }
                for node_id in self._node_order
            },
            "edges": edges_out,
        }

    def select_node(self, node_id: str | None) -> None:
        """
        Summary:
            外部からの指示で指定ノードを選択強調表示します。
        Description:
            未存在IDが渡された場合は未選択扱いとします。循環発火を防ぐため
            cvs_workflow_node_select カスタムイベントは発火しません。
        Args:
            node_id: str | None - 選択対象ノードID（解除時は None）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_obj.select_node("n1")
            # -> n1 が選択強調で再描画される
        """
        resolved_id: str | None = node_id if node_id in self._nodes else None
        if resolved_id == self._selected_node_id:
            return
        self._selected_node_id = resolved_id
        self.redraw()

    def get_selected_node_id(self) -> str | None:
        """
        Summary:
            現在選択中のノードIDを取得します。
        Description:
            選択ノードがない場合は None を返却します。
        Args:
            なし
        Returns:
            str | None - 選択中ノードID（未選択時は None）。
        Example:
            selected_id = fws_workflow_canvas_obj.get_selected_node_id()
            # -> "n1"
        """
        return self._selected_node_id

    def auto_arrange_vertical(self) -> None:
        """
        Summary:
            保持中の全ノードを順序通りに縦一列へ再配置して再描画します。
        Description:
            余白とノード高・縦ギャップの既定値に従って各ノード座標を更新し、
            全エッジの手動経路（waypoints）とラベル位置（label_t）をリセットしてキャンバスを再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_obj.auto_arrange_vertical()
            # -> 全ノードが縦一列に整列される
        """
        step_y: int = self._node_height + self._grid_gap_y
        for idx, node_id in enumerate(self._node_order):
            self._nodes[node_id]["x"] = self._margin_x
            self._nodes[node_id]["y"] = self._margin_y + idx * step_y
        for edge in self._edges:
            edge["waypoints"] = []
            edge["label_t"] = None
        self.redraw()

    def redraw(self) -> None:
        """
        Summary:
            現在のカラーパレットとノード・エッジ情報でキャンバス全体を再描画します。
        Description:
            矢印の直角折れ線・ラベル背景付きテキスト・ノード矩形を順に描画し、
            当たり判定キャッシュとスクロール領域を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_obj.redraw()
            # -> ワークフローキャンバスが最新状態・最新配色で再描画される
        """
        palette: dict[str, str] = self._get_palette()
        self.cvs_workflow.delete("all")
        self.cvs_workflow.configure(bg=palette["input_bg"])
        self._edge_polylines = []
        self._edge_label_bboxes = []

        max_x: float = float(self._margin_x + self._node_width)
        max_y: float = float(self._margin_y + self._node_height)

        # 差し戻し（上向き・重なり）矢印のみ外側迂回レーンを順割り当てして線同士の重なりを防ぐ
        loopback_index: int = 0
        for edge_idx, edge in enumerate(self._edges):
            from_node: dict[str, Any] = self._nodes[edge["from"]]
            to_node: dict[str, Any] = self._nodes[edge["to"]]
            from_port: FwsWorkflowPortEnum = FwsWorkflowPortEnum(edge["from_port"])
            to_port: FwsWorkflowPortEnum = FwsWorkflowPortEnum(edge["to_port"])
            if (
                self._dragging_edge_index == edge_idx
                and self._dragging_edge_work_polyline is not None
            ):
                # ドラッグ中はゼロ長スタブが簡約されてセグメント番号が飛ばないよう作業用折れ線を直接描画する
                polyline: list[tuple[float, float]] = list(self._dragging_edge_work_polyline)
                is_loopback: bool = False
                base_label_pos: tuple[float, float] = self._compute_label_position(polyline)
            elif edge["waypoints"]:
                polyline = self._build_manual_polyline(
                    from_node,
                    to_node,
                    from_port,
                    to_port,
                    edge["waypoints"],
                )
                is_loopback = False
                base_label_pos = self._compute_label_position(polyline)
            else:
                polyline, base_label_pos, is_loopback = self._compute_edge_polyline(
                    from_node,
                    to_node,
                    loopback_index,
                    from_port=from_port,
                    to_port=to_port,
                )
            if is_loopback:
                loopback_index += 1
            self._edge_polylines.append(polyline)

            flat_points: list[float] = [coord for pt in polyline for coord in pt]
            self.cvs_workflow.create_line(
                *flat_points,
                fill=palette["muted_fg"],
                width=2,
                arrow=tk.LAST,
            )
            for px, py in polyline:
                if px > max_x:
                    max_x = px
                if py > max_y:
                    max_y = py

            label_text: str = edge["label"].strip()
            if label_text:
                if edge["label_t"] is not None:
                    lx, ly = self._sample_polyline_point(polyline, float(edge["label_t"]))
                else:
                    lx, ly = base_label_pos
                text_id: int = self.cvs_workflow.create_text(
                    lx,
                    ly,
                    text=label_text,
                    fill=palette["fg"],
                    font=self._canvas_font,
                )
                bbox: tuple[int, int, int, int] | None = self.cvs_workflow.bbox(text_id)
                if bbox is not None:
                    rx0: float = float(bbox[0] - self._LABEL_PAD_X)
                    ry0: float = float(bbox[1] - self._LABEL_PAD_Y)
                    rx1: float = float(bbox[2] + self._LABEL_PAD_X)
                    ry1: float = float(bbox[3] + self._LABEL_PAD_Y)
                    rect_id: int = self.cvs_workflow.create_rectangle(
                        rx0,
                        ry0,
                        rx1,
                        ry1,
                        fill=palette["input_bg"],
                        outline=palette["border"],
                        width=1,
                    )
                    self.cvs_workflow.tag_lower(rect_id, text_id)
                    self._edge_label_bboxes.append((edge_idx, (rx0, ry0, rx1, ry1)))
                    if rx1 > max_x:
                        max_x = rx1
                    if ry1 > max_y:
                        max_y = ry1

        # ノード矩形は矢印より前面に描画し、選択中・接続起点ノードをアクセント枠で強調する
        for node_id in self._node_order:
            node: dict[str, Any] = self._nodes[node_id]
            nx0: float = float(node["x"])
            ny0: float = float(node["y"])
            nx1: float = nx0 + self._node_width
            ny1: float = ny0 + self._node_height
            is_active: bool = (
                node_id == self._selected_node_id or node_id == self._connecting_from_id
            )
            fill_color: str = palette["hover_bg"] if is_active else palette["panel_bg"]
            border_color: str = palette["accent_bg"] if is_active else palette["border"]
            border_width: int = 2 if is_active else 1

            self.cvs_workflow.create_rectangle(
                nx0,
                ny0,
                nx1,
                ny1,
                fill=fill_color,
                outline=border_color,
                width=border_width,
            )
            self.cvs_workflow.create_text(
                (nx0 + nx1) / 2,
                (ny0 + ny1) / 2,
                text=node["label"],
                fill=palette["fg"],
                font=self._canvas_font,
                width=self._node_width - 16,
                justify=tk.CENTER,
            )
            if nx1 + self._PORT_RADIUS > max_x:
                max_x = nx1 + self._PORT_RADIUS
            if ny1 + self._PORT_RADIUS > max_y:
                max_y = ny1 + self._PORT_RADIUS

        self._redraw_port_handles()

        scroll_width: float = max_x + self._margin_x
        scroll_height: float = max_y + self._margin_y
        self.cvs_workflow.configure(scrollregion=(0, 0, scroll_width, scroll_height))

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードパレットに合わせてワークフローキャンバスを再描画します。
        Description:
            fws_gui_util_style のテーマ再適用走査から呼び出されるフックメソッドとして、
            redraw() を実行して配色のみを即時反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_obj.refresh_theme()
            # -> 現在のカラーモードでワークフローキャンバスが再描画される
        """
        self.redraw()
    #endregion

    #region Private Methods
    def _get_palette(self) -> dict[str, str]:
        """
        Summary:
            現在のカラーモードに対応するスタイルパレット辞書を返却します。
        Description:
            ダークモード判定に応じて DARK_PALETTE または LIGHT_PALETTE を返します。
        Args:
            なし
        Returns:
            dict[str, str] - 現行テーマのカラーパレット辞書。
        """
        return (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )

    def _normalize_port(self, value: Any) -> str:
        """
        Summary:
            任意の接続辺入力値を FwsWorkflowPortEnum の有効値文字列へ正規化します。
        Description:
            未指定・不正値はすべて auto へフォールバックします。
        Args:
            value: Any - 正規化対象の接続辺値。
        Returns:
            str - 有効な接続辺文字列（auto/top/bottom/left/right）。
        """
        raw: str = str(value).strip().lower() if value is not None else ""
        for port in FwsWorkflowPortEnum:
            if raw == port.value:
                return port.value
        return FwsWorkflowPortEnum.AUTO.value

    def _clear_edge_drag_state(self) -> None:
        """
        Summary:
            矢印（線分・ラベル）のドラッグ状態属性をすべて初期値へリセットします。
        Description:
            ドラッグ対象インデックス、ラベル判定フラグ、セグメント情報、開始座標、作業用折れ線をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._dragging_edge_index = None
        self._dragging_edge_is_label = False
        self._dragging_edge_seg_index = -1
        self._dragging_edge_is_horiz = False
        self._dragging_edge_start_x = 0.0
        self._dragging_edge_start_y = 0.0
        self._dragging_edge_work_polyline = None

    def _begin_edge_drag(
        self,
        edge_idx: int,
        is_label: bool,
        seg_idx: int,
        cx: float,
        cy: float,
    ) -> None:
        """
        Summary:
            矢印（線分またはラベル）のドラッグ開始状態を初期化します。
        Description:
            ノードドラッグを解除し、対象エッジ・セグメント情報・水平判定・開始座標を設定します。
        Args:
            edge_idx: int - ドラッグ対象のエッジインデックス。
            is_label: bool - ラベル起点のドラッグなら True、線分起点なら False。
            seg_idx: int - ドラッグ対象の折れ線セグメントインデックス。
            cx: float - ドラッグ開始時のキャンバスX座標。
            cy: float - ドラッグ開始時のキャンバスY座標。
        Returns:
            None - 戻り値なし。
        """
        polyline: list[tuple[float, float]] = self._edge_polylines[edge_idx]
        self._dragging_node_id = None
        self._dragging_edge_index = edge_idx
        self._dragging_edge_is_label = is_label
        self._dragging_edge_seg_index = seg_idx
        self._dragging_edge_is_horiz = self._is_segment_horizontal(
            polyline[seg_idx],
            polyline[seg_idx + 1],
        )
        self._dragging_edge_start_x = cx
        self._dragging_edge_start_y = cy
        self._dragging_edge_work_polyline = None

    def _add_edge_if_absent(
        self,
        from_id: str,
        to_id: str,
        from_port: FwsWorkflowPortEnum,
        to_port: FwsWorkflowPortEnum,
    ) -> None:
        """
        Summary:
            同一 (from, to) ペアが存在しない場合のみエッジを新規追加します。
        Description:
            自己ループや未存在ノード参照を防ぎつつ、接続辺種別を正規化して格納します。
        Args:
            from_id: str - 起点ノードID。
            to_id: str - 終点ノードID。
            from_port: FwsWorkflowPortEnum - 起点側の接続辺種別。
            to_port: FwsWorkflowPortEnum - 終点側の接続辺種別。
        Returns:
            None - 戻り値なし。
        """
        if from_id == to_id or from_id not in self._nodes or to_id not in self._nodes:
            return
        pair_exists: bool = any(
            edge["from"] == from_id and edge["to"] == to_id
            for edge in self._edges
        )
        if pair_exists:
            return
        self._edges.append({
            "from": from_id,
            "to": to_id,
            "label": "",
            "from_port": from_port.value,
            "to_port": to_port.value,
            "waypoints": [],
            "label_t": None,
        })

    def _get_port_position(
        self,
        node: dict[str, Any],
        port: FwsWorkflowPortEnum,
    ) -> tuple[float, float]:
        """
        Summary:
            ノード情報と接続辺種別からポート座標（辺中央）を算出します。
        Description:
            top/bottom/left/right は各辺中央、auto はノード中心座標を返却します。
        Args:
            node: dict[str, Any] - 対象ノード情報辞書。
            port: FwsWorkflowPortEnum - 接続辺種別。
        Returns:
            tuple[float, float] - ポートのキャンバス論理座標 (x, y)。
        """
        nx: float = float(node["x"])
        ny: float = float(node["y"])
        nw: float = float(self._node_width)
        nh: float = float(self._node_height)
        if port == FwsWorkflowPortEnum.TOP:
            return (nx + nw / 2, ny)
        if port == FwsWorkflowPortEnum.BOTTOM:
            return (nx + nw / 2, ny + nh)
        if port == FwsWorkflowPortEnum.LEFT:
            return (nx, ny + nh / 2)
        if port == FwsWorkflowPortEnum.RIGHT:
            return (nx + nw, ny + nh / 2)
        return (nx + nw / 2, ny + nh / 2)

    def _get_port_direction(self, port: FwsWorkflowPortEnum) -> tuple[float, float]:
        """
        Summary:
            接続辺からノード外側へ向かう単位ベクトルを返却します。
        Description:
            top/bottom/left/right の外向き方向ベクトルを返し、auto はゼロベクトルを返します。
        Args:
            port: FwsWorkflowPortEnum - 接続辺種別。
        Returns:
            tuple[float, float] - 外向き単位ベクトル (dx, dy)。
        """
        if port == FwsWorkflowPortEnum.TOP:
            return (0.0, -1.0)
        if port == FwsWorkflowPortEnum.BOTTOM:
            return (0.0, 1.0)
        if port == FwsWorkflowPortEnum.LEFT:
            return (-1.0, 0.0)
        if port == FwsWorkflowPortEnum.RIGHT:
            return (1.0, 0.0)
        return (0.0, 0.0)

    def _get_visible_port_node_ids(self) -> list[str]:
        """
        Summary:
            現在4辺ポートハンドルを表示・判定対象とするノードID一覧を返却します。
        Description:
            接続作成モード中は全ノード、通常時は選択中ノードとホバー中ノードのみを返します。
        Args:
            なし
        Returns:
            list[str] - 重複を除いた表示対象ノードIDリスト。
        """
        if self._connecting_from_id is not None:
            return list(self._node_order)
        visible: list[str] = []
        for candidate in (self._selected_node_id, self._hovered_node_id):
            if candidate is not None and candidate in self._nodes and candidate not in visible:
                visible.append(candidate)
        return visible

    def _find_port_at(
        self,
        canvas_x: float,
        canvas_y: float,
        target_node_ids: list[str] | None = None,
    ) -> tuple[str, FwsWorkflowPortEnum] | None:
        """
        Summary:
            指定キャンバス座標の近傍にある前面優先のポートハンドルを返却します。
        Description:
            描画順の逆順（前面優先）で対象ノードの4辺ポートを距離判定し、しきい値以内の最近傍を返します。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
            target_node_ids: list[str] | None - 判定対象ノードID一覧（None時は全ノード）。
        Returns:
            tuple[str, FwsWorkflowPortEnum] | None - ヒットした (ノードID, ポート辺種別)。該当なし時は None。
        """
        allowed_ids: set[str] | None = set(target_node_ids) if target_node_ids is not None else None
        for node_id in reversed(self._node_order):
            if allowed_ids is not None and node_id not in allowed_ids:
                continue
            node: dict[str, Any] = self._nodes[node_id]
            best_port: FwsWorkflowPortEnum | None = None
            best_dist: float = self._PORT_HIT_RADIUS + 1.0
            for port in self._DIRECTION_PORTS:
                px, py = self._get_port_position(node, port)
                dist: float = math.hypot(canvas_x - px, canvas_y - py)
                if dist <= self._PORT_HIT_RADIUS and dist < best_dist:
                    best_dist = dist
                    best_port = port
            if best_port is not None:
                return (node_id, best_port)
        return None

    def _find_node_with_port_margin(self, canvas_x: float, canvas_y: float) -> str | None:
        """
        Summary:
            ポート当たり判定余白を加味したノード領域上の最前面ノードIDを返却します。
        Description:
            通常ホバー時にノード辺上のポートハンドルへポインタを運ぶ間も表示を維持するための判定です。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
        Returns:
            str | None - 判定領域内のノードID（該当なし時は None）。
        """
        margin: float = self._PORT_HIT_RADIUS
        for node_id in reversed(self._node_order):
            node: dict[str, Any] = self._nodes[node_id]
            nx0: float = float(node["x"]) - margin
            ny0: float = float(node["y"]) - margin
            nx1: float = float(node["x"]) + self._node_width + margin
            ny1: float = float(node["y"]) + self._node_height + margin
            if nx0 <= canvas_x <= nx1 and ny0 <= canvas_y <= ny1:
                return node_id
        return None

    def _redraw_port_handles(self) -> None:
        """
        Summary:
            表示対象ノードの4辺ポートハンドルのみを差分再描画します。
        Description:
            port_handles タグのみを削除・再生成し、接続起点およびホバー中ポートを強調表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow.delete("port_handles")
        palette: dict[str, str] = self._get_palette()
        radius: float = self._PORT_RADIUS
        for node_id in self._get_visible_port_node_ids():
            node: dict[str, Any] | None = self._nodes.get(node_id)
            if node is None:
                continue
            for port in self._DIRECTION_PORTS:
                px, py = self._get_port_position(node, port)
                is_highlighted: bool = (
                    (
                        self._connecting_from_id == node_id
                        and self._connecting_from_port == port
                    )
                    or self._hovered_port == (node_id, port)
                )
                if is_highlighted:
                    fill_color: str = palette["accent_bg"]
                    outline_color: str = palette["input_bg"]
                    line_width: float = 2.0
                else:
                    fill_color = palette["input_bg"]
                    outline_color = palette["accent_bg"]
                    line_width = 1.5
                self.cvs_workflow.create_oval(
                    px - radius,
                    py - radius,
                    px + radius,
                    py + radius,
                    fill=fill_color,
                    outline=outline_color,
                    width=line_width,
                    tags="port_handles",
                )

    def _compute_edge_polyline(
        self,
        from_node: dict[str, Any],
        to_node: dict[str, Any],
        loopback_index: int,
        from_port: FwsWorkflowPortEnum = FwsWorkflowPortEnum.AUTO,
        to_port: FwsWorkflowPortEnum = FwsWorkflowPortEnum.AUTO,
    ) -> tuple[list[tuple[float, float]], tuple[float, float], bool]:
        """
        Summary:
            ノード間エッジの直角折れ線頂点リスト・ラベル配置中点・差し戻しフラグを算出します。
        Description:
            始点・終点ともに AUTO の場合は既存3段階ルーティング（下向き・横並び・右側迂回）で互換描画し、
            少なくとも一方が指定辺の場合は汎用4ケース直角折れ線ルーティングを適用します。
        Args:
            from_node: dict[str, Any] - 起点ノード情報辞書。
            to_node: dict[str, Any] - 終点ノード情報辞書。
            loopback_index: int - 差し戻し・迂回矢印のレーン番号（0始まり）。
            from_port: FwsWorkflowPortEnum - 起点側の接続辺種別。
            to_port: FwsWorkflowPortEnum - 終点側の接続辺種別。
        Returns:
            tuple[list[tuple[float, float]], tuple[float, float], bool] - (折れ線頂点リスト, ラベル中点座標, 迂回フラグ)。
        """
        if from_port != FwsWorkflowPortEnum.AUTO or to_port != FwsWorkflowPortEnum.AUTO:
            resolved_from: FwsWorkflowPortEnum = from_port
            resolved_to: FwsWorkflowPortEnum = to_port
            if resolved_from == FwsWorkflowPortEnum.AUTO:
                fixed_to_pt: tuple[float, float] = self._get_port_position(to_node, resolved_to)
                resolved_from = self._resolve_auto_port(from_node, fixed_to_pt, is_from=True)
            if resolved_to == FwsWorkflowPortEnum.AUTO:
                fixed_from_pt: tuple[float, float] = self._get_port_position(from_node, resolved_from)
                resolved_to = self._resolve_auto_port(to_node, fixed_from_pt, is_from=False)
            return self._route_between_ports(
                from_node,
                resolved_from,
                to_node,
                resolved_to,
                loopback_index,
            )

        fx: float = float(from_node["x"])
        fy: float = float(from_node["y"])
        tx: float = float(to_node["x"])
        ty: float = float(to_node["y"])
        nw: float = float(self._node_width)
        nh: float = float(self._node_height)

        # 1. 下向き: 始点下辺中央 -> 中間Y -> 終点上辺中央
        if fy + nh <= ty:
            start_x: float = fx + nw / 2
            start_y: float = fy + nh
            end_x: float = tx + nw / 2
            end_y: float = ty
            if abs(start_x - end_x) < 1.0:
                return (
                    [(start_x, start_y), (end_x, end_y)],
                    ((start_x + end_x) / 2, (start_y + end_y) / 2),
                    False,
                )
            mid_y: float = (start_y + end_y) / 2
            return (
                [(start_x, start_y), (start_x, mid_y), (end_x, mid_y), (end_x, end_y)],
                ((start_x + end_x) / 2, mid_y),
                False,
            )

        # 2. 横並び（縦方向が重なり左右に分離）: 右辺・左辺中央同士を中間Xで接続する
        if ty + nh > fy and (fx + nw <= tx or tx + nw <= fx):
            if fx + nw <= tx:
                start_x = fx + nw
                end_x = tx
            else:
                start_x = fx
                end_x = tx + nw
            start_y = fy + nh / 2
            end_y = ty + nh / 2
            if abs(start_y - end_y) < 1.0:
                return (
                    [(start_x, start_y), (end_x, end_y)],
                    ((start_x + end_x) / 2, (start_y + end_y) / 2),
                    False,
                )
            mid_x: float = (start_x + end_x) / 2
            return (
                [(start_x, start_y), (mid_x, start_y), (mid_x, end_y), (end_x, end_y)],
                (mid_x, (start_y + end_y) / 2),
                False,
            )

        # 3. 差し戻し（上向き・重なり）: 右辺同士を右側迂回レーンで接続する
        start_x = fx + nw
        start_y = fy + nh / 2
        end_x = tx + nw
        end_y = ty + nh / 2
        detour_x: float = (
            max(fx, tx)
            + nw
            + self._LOOPBACK_BASE_OFFSET
            + loopback_index * self._LOOPBACK_STEP_OFFSET
        )
        return (
            [(start_x, start_y), (detour_x, start_y), (detour_x, end_y), (end_x, end_y)],
            (detour_x, (start_y + end_y) / 2),
            True,
        )

    def _resolve_auto_port(
        self,
        src_node: dict[str, Any],
        fixed_point: tuple[float, float],
        is_from: bool,
    ) -> FwsWorkflowPortEnum:
        """
        Summary:
            片側が AUTO の接続辺を、相手側の固定座標との相対位置から物理4辺のいずれかへ決定します。
        Description:
            ノードの縦横比による偏りを避けるため、中心からの差分を半幅・半高で正規化して方向を判定します。
        Args:
            src_node: dict[str, Any] - 辺を解決したい側（AUTO側）のノード情報辞書。
            fixed_point: tuple[float, float] - 相手側ポートのキャンバス座標。
            is_from: bool - 始点側を解決する場合は True、終点側は False。
        Returns:
            FwsWorkflowPortEnum - 解決後の物理接続辺（TOP/BOTTOM/LEFT/RIGHT）。
        """
        nw: float = float(self._node_width)
        nh: float = float(self._node_height)
        scx: float = float(src_node["x"]) + nw / 2
        scy: float = float(src_node["y"]) + nh / 2
        dx: float = fixed_point[0] - scx
        dy: float = fixed_point[1] - scy
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return FwsWorkflowPortEnum.BOTTOM if is_from else FwsWorkflowPortEnum.TOP

        # 矩形の縦横比に影響されないよう半幅・半高で正規化して主軸を判定する
        norm_x: float = abs(dx) / max(1.0, nw / 2)
        norm_y: float = abs(dy) / max(1.0, nh / 2)
        if norm_y >= norm_x:
            return FwsWorkflowPortEnum.BOTTOM if dy >= 0 else FwsWorkflowPortEnum.TOP
        return FwsWorkflowPortEnum.RIGHT if dx >= 0 else FwsWorkflowPortEnum.LEFT

    def _segment_intersects_rect(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        rect: tuple[float, float, float, float],
    ) -> bool:
        """
        Summary:
            水平または垂直の線分が指定矩形の内部と交差するかを判定します。
        Description:
            境界上のみを通る線分は許容し、矩形内部へ食い込む場合のみ True を返します。
        Args:
            x1: float - 線分始点X座標。
            y1: float - 線分始点Y座標。
            x2: float - 線分終点X座標。
            y2: float - 線分終点Y座標。
            rect: tuple[float, float, float, float] - 対象矩形 (x0, y0, x1, y1)。
        Returns:
            bool - 矩形内部と交差する場合は True。
        """
        rx0, ry0, rx1, ry1 = rect
        eps: float = 1e-6
        if abs(y1 - y2) < eps:
            min_x: float = min(x1, x2)
            max_x: float = max(x1, x2)
            return ry0 + eps < y1 < ry1 - eps and max_x > rx0 + eps and min_x < rx1 - eps
        if abs(x1 - x2) < eps:
            min_y: float = min(y1, y2)
            max_y: float = max(y1, y2)
            return rx0 + eps < x1 < rx1 - eps and max_y > ry0 + eps and min_y < ry1 - eps
        return False

    def _path_intersects_nodes(
        self,
        points: list[tuple[float, float]],
        from_rect: tuple[float, float, float, float],
        to_rect: tuple[float, float, float, float],
    ) -> bool:
        """
        Summary:
            直角折れ線パスのいずれかの線分が始点・終点ノード内部に食い込むかを判定します。
        Description:
            隣接頂点ペアごとに矩形内部交差を検査します。
        Args:
            points: list[tuple[float, float]] - 折れ線頂点リスト。
            from_rect: tuple[float, float, float, float] - 起点ノード矩形。
            to_rect: tuple[float, float, float, float] - 終点ノード矩形。
        Returns:
            bool - いずれかのノード内部と交差する場合は True。
        """
        for idx in range(len(points) - 1):
            x1, y1 = points[idx]
            x2, y2 = points[idx + 1]
            if self._segment_intersects_rect(x1, y1, x2, y2, from_rect):
                return True
            if self._segment_intersects_rect(x1, y1, x2, y2, to_rect):
                return True
        return False

    def _simplify_polyline(
        self,
        points: list[tuple[float, float]],
    ) -> list[tuple[float, float]]:
        """
        Summary:
            折れ線頂点リストから連続重複点および同一直線上の中間点を除去します。
        Description:
            始点と終点を保持したまま、水平・垂直線分の冗長な中継点を削除します。
        Args:
            points: list[tuple[float, float]] - 元の折れ線頂点リスト。
        Returns:
            list[tuple[float, float]] - 正規化・簡約後の折れ線頂点リスト。
        """
        eps: float = 1e-6
        deduped: list[tuple[float, float]] = []
        for pt in points:
            if not deduped or abs(pt[0] - deduped[-1][0]) >= eps or abs(pt[1] - deduped[-1][1]) >= eps:
                deduped.append(pt)

        if len(deduped) <= 2:
            return deduped

        simplified: list[tuple[float, float]] = [deduped[0]]
        for idx in range(1, len(deduped) - 1):
            prev_pt: tuple[float, float] = simplified[-1]
            curr_pt: tuple[float, float] = deduped[idx]
            next_pt: tuple[float, float] = deduped[idx + 1]
            same_x: bool = abs(prev_pt[0] - curr_pt[0]) < eps and abs(curr_pt[0] - next_pt[0]) < eps
            same_y: bool = abs(prev_pt[1] - curr_pt[1]) < eps and abs(curr_pt[1] - next_pt[1]) < eps
            if same_x or same_y:
                continue
            simplified.append(curr_pt)
        simplified.append(deduped[-1])
        return simplified

    def _compute_label_position(
        self,
        polyline: list[tuple[float, float]],
    ) -> tuple[float, float]:
        """
        Summary:
            簡約済み直角折れ線に対する矢印ラベル配置座標を算出します。
        Description:
            2〜3点時は最長セグメントの中点、4点以上時は中央セグメントの中点を返却します。
        Args:
            polyline: list[tuple[float, float]] - 折れ線頂点リスト。
        Returns:
            tuple[float, float] - ラベル配置座標 (x, y)。
        """
        if len(polyline) < 2:
            return (0.0, 0.0)
        if len(polyline) <= 3:
            best_seg: int = 0
            best_len: float = -1.0
            for idx in range(len(polyline) - 1):
                x1, y1 = polyline[idx]
                x2, y2 = polyline[idx + 1]
                seg_len: float = math.hypot(x2 - x1, y2 - y1)
                if seg_len > best_len:
                    best_len = seg_len
                    best_seg = idx
            p1, p2 = polyline[best_seg], polyline[best_seg + 1]
            return ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)

        mid_seg: int = (len(polyline) - 1) // 2
        p1, p2 = polyline[mid_seg], polyline[mid_seg + 1]
        return ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)

    def _build_manual_polyline(
        self,
        from_node: dict[str, Any],
        to_node: dict[str, Any],
        from_port: FwsWorkflowPortEnum,
        to_port: FwsWorkflowPortEnum,
        waypoints: list[list[int]],
    ) -> list[tuple[float, float]]:
        """
        Summary:
            手動調整された中継座標（waypoints）と現在のノード位置から直交ポリラインを再構築します。
        Description:
            AUTO 指定の接続辺は先頭・末尾の中継座標との相対方向から解決し、
            始点・終点ポートと隣接中継点の直交性が保たれるよう端点を追従させて簡約します。
        Args:
            from_node: dict[str, Any] - 起点ノード情報辞書。
            to_node: dict[str, Any] - 終点ノード情報辞書。
            from_port: FwsWorkflowPortEnum - 起点側の接続辺種別。
            to_port: FwsWorkflowPortEnum - 終点側の接続辺種別。
            waypoints: list[list[int]] - 非空の中継座標リスト。
        Returns:
            list[tuple[float, float]] - 簡約済みの直交ポリライン頂点リスト。
        """
        pts: list[tuple[float, float]] = [(float(pt[0]), float(pt[1])) for pt in waypoints]
        eff_from: FwsWorkflowPortEnum = (
            from_port
            if from_port != FwsWorkflowPortEnum.AUTO
            else self._resolve_auto_port(from_node, pts[0], is_from=True)
        )
        eff_to: FwsWorkflowPortEnum = (
            to_port
            if to_port != FwsWorkflowPortEnum.AUTO
            else self._resolve_auto_port(to_node, pts[-1], is_from=False)
        )
        start_pt: tuple[float, float] = self._get_port_position(from_node, eff_from)
        end_pt: tuple[float, float] = self._get_port_position(to_node, eff_to)
        sx, sy = start_pt
        ex, ey = end_pt

        if len(pts) >= 2:
            # 先頭更新後の値に引っ張られないよう、元の隣接中継座標同士で水平／垂直を判定する
            start_seg_horiz: bool = self._is_segment_horizontal(pts[0], pts[1])
            end_seg_horiz: bool = self._is_segment_horizontal(pts[-2], pts[-1])
            pts[0] = (sx, pts[0][1]) if start_seg_horiz else (pts[0][0], sy)
            pts[-1] = (ex, pts[-1][1]) if end_seg_horiz else (pts[-1][0], ey)
            return self._simplify_polyline([start_pt, *pts, end_pt])

        from_vert: bool = eff_from in (FwsWorkflowPortEnum.TOP, FwsWorkflowPortEnum.BOTTOM)
        to_vert: bool = eff_to in (FwsWorkflowPortEnum.TOP, FwsWorkflowPortEnum.BOTTOM)
        if from_vert and not to_vert:
            return self._simplify_polyline([start_pt, (sx, ey), end_pt])
        if not from_vert and to_vert:
            return self._simplify_polyline([start_pt, (ex, sy), end_pt])
        if from_vert and to_vert:
            y_mid: float = pts[0][1]
            return self._simplify_polyline([start_pt, (sx, y_mid), (ex, y_mid), end_pt])
        x_mid: float = pts[0][0]
        return self._simplify_polyline([start_pt, (x_mid, sy), (x_mid, ey), end_pt])

    def _sample_polyline_point(
        self,
        polyline: list[tuple[float, float]],
        t: float,
    ) -> tuple[float, float]:
        """
        Summary:
            折れ線全長に対する弧長比率 t（0.0〜1.0）の補間座標を算出します。
        Description:
            各線分長の累積値を用いて、指定比率に対応する線分上の線形補間点を返却します。
        Args:
            polyline: list[tuple[float, float]] - 折れ線頂点リスト。
            t: float - 全長に対する弧長比率。
        Returns:
            tuple[float, float] - 補間されたキャンバス座標 (x, y)。
        """
        if not polyline:
            return (0.0, 0.0)
        if len(polyline) == 1:
            return polyline[0]

        seg_lens: list[float] = [
            math.hypot(
                polyline[idx + 1][0] - polyline[idx][0],
                polyline[idx + 1][1] - polyline[idx][1],
            )
            for idx in range(len(polyline) - 1)
        ]
        total_len: float = sum(seg_lens)
        if total_len <= 0.0:
            return polyline[0]

        target_dist: float = max(0.0, min(1.0, t)) * total_len
        acc: float = 0.0
        for idx, seg_len in enumerate(seg_lens):
            if acc + seg_len >= target_dist:
                p1, p2 = polyline[idx], polyline[idx + 1]
                ratio: float = 0.0 if seg_len == 0.0 else (target_dist - acc) / seg_len
                return (
                    p1[0] + (p2[0] - p1[0]) * ratio,
                    p1[1] + (p2[1] - p1[1]) * ratio,
                )
            acc += seg_len
        return polyline[-1]

    def _project_point_on_segment_t(
        self,
        polyline: list[tuple[float, float]],
        seg_idx: int,
        px: float,
        py: float,
    ) -> float:
        """
        Summary:
            指定線分上へ点 (px, py) を正射影した位置の、折れ線全長に対する弧長比率 t を算出します。
        Description:
            折れ線全長が 0 の場合は 0.5 を返し、それ以外は [0.0, 1.0] へクランプした比率を返却します。
        Args:
            polyline: list[tuple[float, float]] - 折れ線頂点リスト。
            seg_idx: int - 正射影対象の線分インデックス。
            px: float - 射影元点のX座標。
            py: float - 射影元点のY座標。
        Returns:
            float - 折れ線全長に対する正射影点の弧長比率（0.0〜1.0）。
        """
        if len(polyline) < 2 or seg_idx < 0 or seg_idx >= len(polyline) - 1:
            return 0.5

        seg_lens: list[float] = [
            math.hypot(
                polyline[idx + 1][0] - polyline[idx][0],
                polyline[idx + 1][1] - polyline[idx][1],
            )
            for idx in range(len(polyline) - 1)
        ]
        total_len: float = sum(seg_lens)
        if total_len <= 0.0:
            return 0.5

        p1, p2 = polyline[seg_idx], polyline[seg_idx + 1]
        dx: float = p2[0] - p1[0]
        dy: float = p2[1] - p1[1]
        seg_len_sq: float = dx * dx + dy * dy
        if seg_len_sq == 0.0:
            local_t: float = 0.0
        else:
            local_t = max(0.0, min(1.0, ((px - p1[0]) * dx + (py - p1[1]) * dy) / seg_len_sq))

        prefix_len: float = sum(seg_lens[:seg_idx])
        proj_dist: float = prefix_len + local_t * math.sqrt(seg_len_sq)
        return max(0.0, min(1.0, proj_dist / total_len))

    def _is_segment_horizontal(
        self,
        p1: tuple[float, float],
        p2: tuple[float, float],
    ) -> bool:
        """
        Summary:
            2点を結ぶ線分が水平優位かどうかを判定します。
        Description:
            X方向変位が Y方向変位以上であれば水平線分（True）とみなします。
        Args:
            p1: tuple[float, float] - 線分始点座標。
            p2: tuple[float, float] - 線分終点座標。
        Returns:
            bool - 水平線分の場合は True、垂直線分の場合は False。
        """
        return abs(p1[0] - p2[0]) >= abs(p1[1] - p2[1])

    def _find_closest_segment_index(
        self,
        polyline: list[tuple[float, float]],
        px: float,
        py: float,
    ) -> int:
        """
        Summary:
            折れ線内で指定点 (px, py) に最も近い線分インデックスを返却します。
        Description:
            各線分との最短距離を比較し、距離が最小となる線分のインデックスを返します。
        Args:
            polyline: list[tuple[float, float]] - 折れ線頂点リスト。
            px: float - 基準点のX座標。
            py: float - 基準点のY座標。
        Returns:
            int - 最近傍線分のインデックス（頂点不足時は -1）。
        """
        if len(polyline) < 2:
            return -1
        best_idx: int = 0
        best_dist: float = math.inf
        for seg_idx in range(len(polyline) - 1):
            p1, p2 = polyline[seg_idx], polyline[seg_idx + 1]
            dist: float = self._distance_to_segment(px, py, p1[0], p1[1], p2[0], p2[1])
            if dist < best_dist:
                best_dist = dist
                best_idx = seg_idx
        return best_idx

    def _prepare_segment_drag(
        self,
        polyline: list[tuple[float, float]],
        seg_idx: int,
    ) -> tuple[list[tuple[float, float]], int, bool]:
        """
        Summary:
            線分ドラッグ開始時に、端点を維持したまま直交変形できる作業用ポリラインへ展開します。
        Description:
            2点直線・始点接続線分・終点接続線分の場合は外向きスタブと重複頂点を挿入して
            垂直／水平レッグが伸び縮みできるようにし、内部線分はそのまま返却します。
        Args:
            polyline: list[tuple[float, float]] - 現在の折れ線頂点リスト。
            seg_idx: int - ドラッグ対象の線分インデックス。
        Returns:
            tuple[list[tuple[float, float]], int, bool] - (作業用折れ線, 移動対象セグメント番号, 水平フラグ)。
        """
        pts: list[tuple[float, float]] = list(polyline)
        p1: tuple[float, float] = pts[seg_idx]
        p2: tuple[float, float] = pts[seg_idx + 1]
        is_horiz: bool = self._is_segment_horizontal(p1, p2)
        seg_len: float = math.hypot(p2[0] - p1[0], p2[1] - p1[1])

        # ケースA: 2点直線（両端にスタブと重複頂点を挿入し、中央セグメントを移動させる）
        if len(pts) == 2:
            stub: float = min(self._PORT_STUB_OFFSET, seg_len / 4.0)
            if is_horiz:
                sign: float = 1.0 if p2[0] >= p1[0] else -1.0
                x_a: float = p1[0] + sign * stub
                x_b: float = p2[0] - sign * stub
                expanded: list[tuple[float, float]] = [
                    p1,
                    (x_a, p1[1]),
                    (x_a, p1[1]),
                    (x_b, p1[1]),
                    (x_b, p1[1]),
                    p2,
                ]
            else:
                sign = 1.0 if p2[1] >= p1[1] else -1.0
                y_a: float = p1[1] + sign * stub
                y_b: float = p2[1] - sign * stub
                expanded = [
                    p1,
                    (p1[0], y_a),
                    (p1[0], y_a),
                    (p1[0], y_b),
                    (p1[0], y_b),
                    p2,
                ]
            return (expanded, 2, is_horiz)

        # ケースB: 始点接続セグメント（始点側にスタブと重複頂点を挿入し、後続の既存折れと直交接続する）
        if seg_idx == 0:
            stub = min(self._PORT_STUB_OFFSET, seg_len / 3.0)
            if is_horiz:
                x_s: float = p1[0] + stub if p2[0] >= p1[0] else p1[0] - stub
                mid: tuple[float, float] = (x_s, p1[1])
            else:
                y_s: float = p1[1] + stub if p2[1] >= p1[1] else p1[1] - stub
                mid = (p1[0], y_s)
            return ([p1, mid, mid, *pts[1:]], 2, is_horiz)

        # ケースC: 終点接続セグメント（終点側にスタブと重複頂点を挿入し、先行の既存折れと直交接続する）
        if seg_idx == len(pts) - 2:
            stub = min(self._PORT_STUB_OFFSET, seg_len / 3.0)
            if is_horiz:
                x_e: float = p2[0] - stub if p2[0] >= p1[0] else p2[0] + stub
                mid = (x_e, p2[1])
            else:
                y_e: float = p2[1] - stub if p2[1] >= p1[1] else p2[1] + stub
                mid = (p2[0], y_e)
            return ([*pts[:-1], mid, mid, p2], seg_idx, is_horiz)

        # ケースD: 内部セグメント
        return (pts, seg_idx, is_horiz)

    def _route_between_ports(
        self,
        from_node: dict[str, Any],
        from_port: FwsWorkflowPortEnum,
        to_node: dict[str, Any],
        to_port: FwsWorkflowPortEnum,
        loopback_index: int,
    ) -> tuple[list[tuple[float, float]], tuple[float, float], bool]:
        """
        Summary:
            指定された始点・終点ポート間を直角折れ線4ケース分類でルーティングします。
        Description:
            1. 同軸・対向かつ順方向（直線または4点Z字）
            2. 同軸・同方向（外側レーン経由4点コの字）
            3. 同軸・対向かつ逆方向（分離時中間線または外側迂回レーン経由6点）
            4. 直交（水平×垂直、L字優先・不可時はスタブ＋ノード回避折れ線）
        Args:
            from_node: dict[str, Any] - 起点ノード情報辞書。
            from_port: FwsWorkflowPortEnum - 解決済み起点ポート種別。
            to_node: dict[str, Any] - 終点ノード情報辞書。
            to_port: FwsWorkflowPortEnum - 解決済み終点ポート種別。
            loopback_index: int - 迂回レーン番号（0始まり）。
        Returns:
            tuple[list[tuple[float, float]], tuple[float, float], bool] - (折れ線頂点リスト, ラベル中点座標, 迂回フラグ)。
        """
        fx: float = float(from_node["x"])
        fy: float = float(from_node["y"])
        tx: float = float(to_node["x"])
        ty: float = float(to_node["y"])
        nw: float = float(self._node_width)
        nh: float = float(self._node_height)
        from_rect: tuple[float, float, float, float] = (fx, fy, fx + nw, fy + nh)
        to_rect: tuple[float, float, float, float] = (tx, ty, tx + nw, ty + nh)

        start_pt: tuple[float, float] = self._get_port_position(from_node, from_port)
        end_pt: tuple[float, float] = self._get_port_position(to_node, to_port)
        sx, sy = start_pt
        ex, ey = end_pt
        dsx, dsy = self._get_port_direction(from_port)
        dex, dey = self._get_port_direction(to_port)

        min_coord: float = float(self._MIN_NODE_COORD)
        stub: float = self._PORT_STUB_OFFSET
        s1x: float = max(min_coord, sx + dsx * stub) if dsx < 0 else sx + dsx * stub
        s1y: float = max(min_coord, sy + dsy * stub) if dsy < 0 else sy + dsy * stub
        e1x: float = max(min_coord, ex + dex * stub) if dex < 0 else ex + dex * stub
        e1y: float = max(min_coord, ey + dey * stub) if dey < 0 else ey + dey * stub
        s1_pt: tuple[float, float] = (s1x, s1y)
        e1_pt: tuple[float, float] = (e1x, e1y)

        lane_offset: float = float(
            self._LOOPBACK_BASE_OFFSET + loopback_index * self._LOOPBACK_STEP_OFFSET
        )
        margin: float = self._NODE_AVOID_MARGIN
        is_detour: bool = False
        raw_points: list[tuple[float, float]]

        # ケース1・3: 同軸・対向
        if dsx == -dex and dsy == -dey:
            is_vertical: bool = abs(dsy) > 0.5
            is_forward: bool = (
                (from_port == FwsWorkflowPortEnum.BOTTOM and sy < ey)
                or (from_port == FwsWorkflowPortEnum.TOP and sy > ey)
                or (from_port == FwsWorkflowPortEnum.RIGHT and sx < ex)
                or (from_port == FwsWorkflowPortEnum.LEFT and sx > ex)
            )
            if is_forward:
                # ケース1: 順方向対向（ほぼ一直線なら2点、ズレていれば中間座標で4点Z字）
                if is_vertical:
                    if abs(sx - ex) < 1.0:
                        raw_points = [start_pt, end_pt]
                    else:
                        mid_y: float = (sy + ey) / 2
                        raw_points = [start_pt, (sx, mid_y), (ex, mid_y), end_pt]
                else:
                    if abs(sy - ey) < 1.0:
                        raw_points = [start_pt, end_pt]
                    else:
                        mid_x: float = (sx + ex) / 2
                        raw_points = [start_pt, (mid_x, sy), (mid_x, ey), end_pt]
            elif is_vertical:
                # ケース3（垂直対向・逆方向）: 左右分離なら中間縦線、重複時は右側迂回レーン
                if fx + nw <= tx:
                    mid_x = (fx + nw + tx) / 2
                elif tx + nw <= fx:
                    mid_x = (tx + nw + fx) / 2
                else:
                    mid_x = max(fx, tx) + nw + lane_offset
                    is_detour = True
                raw_points = [start_pt, (sx, s1y), (mid_x, s1y), (mid_x, e1y), (ex, e1y), end_pt]
            else:
                # ケース3（水平対向・逆方向）: 上下分離なら中間横線、重複時は下側迂回レーン
                if fy + nh <= ty:
                    mid_y = (fy + nh + ty) / 2
                elif ty + nh <= fy:
                    mid_y = (ty + nh + fy) / 2
                else:
                    mid_y = max(fy, ty) + nh + lane_offset
                    is_detour = True
                raw_points = [start_pt, (s1x, sy), (s1x, mid_y), (e1x, mid_y), (e1x, ey), end_pt]

        # ケース2: 同軸・同方向（4点コの字）
        elif dsx == dex and dsy == dey:
            is_detour = True
            if from_port == FwsWorkflowPortEnum.RIGHT:
                detour_x: float = max(sx, ex) + lane_offset
                raw_points = [start_pt, (detour_x, sy), (detour_x, ey), end_pt]
            elif from_port == FwsWorkflowPortEnum.LEFT:
                detour_x = max(min_coord, min(sx, ex) - lane_offset)
                raw_points = [start_pt, (detour_x, sy), (detour_x, ey), end_pt]
            elif from_port == FwsWorkflowPortEnum.BOTTOM:
                detour_y: float = max(sy, ey) + lane_offset
                raw_points = [start_pt, (sx, detour_y), (ex, detour_y), end_pt]
            else:
                detour_y = max(min_coord, min(sy, ey) - lane_offset)
                raw_points = [start_pt, (sx, detour_y), (ex, detour_y), end_pt]

        # ケース4: 直交（水平×垂直）
        else:
            is_s_horiz: bool = abs(dsx) > 0.5
            top_y: float = max(min_coord, min(fy, ty) - margin)
            bot_y: float = max(fy + nh, ty + nh) + margin
            left_x: float = max(min_coord, min(fx, tx) - margin)
            right_x: float = max(fx + nw, tx + nw) + margin

            if is_s_horiz:
                l_path: list[tuple[float, float]] = [start_pt, (ex, sy), end_pt]
                # スタブ先端から見て進行方向・進入方向の符号が反転せず、両ノード内部へ食い込まない場合のみL字を採用する
                l_valid: bool = (
                    (ex - s1x) * dsx >= 0
                    and (sy - e1y) * dey >= 0
                    and not self._path_intersects_nodes(l_path, from_rect, to_rect)
                )
                if l_valid:
                    raw_points = l_path
                else:
                    # フォールバック優先順: スタブ直結折れ -> 終点向きを優先した外側Y迂回 -> 始点向きを優先した外側X迂回
                    y_order: tuple[float, float] = (top_y, bot_y) if dey < 0 else (bot_y, top_y)
                    x_order: tuple[float, float] = (left_x, right_x) if dsx < 0 else (right_x, left_x)
                    candidates: list[list[tuple[float, float]]] = [
                        [start_pt, s1_pt, (s1x, e1y), e1_pt, end_pt],
                        *[
                            [start_pt, s1_pt, (s1x, cy), (ex, cy), e1_pt, end_pt]
                            for cy in y_order
                        ],
                        *[
                            [start_pt, s1_pt, (cx, sy), (cx, e1y), e1_pt, end_pt]
                            for cx in x_order
                        ],
                    ]
                    raw_points = candidates[-1]
                    for cand in candidates:
                        if not self._path_intersects_nodes(cand, from_rect, to_rect):
                            raw_points = cand
                            break
            else:
                l_path = [start_pt, (sx, ey), end_pt]
                # 垂直起点×水平終点の対称判定（スタブ先端からの進行方向・進入方向符号とノード非交差）
                l_valid = (
                    (ey - s1y) * dsy >= 0
                    and (sx - e1x) * dex >= 0
                    and not self._path_intersects_nodes(l_path, from_rect, to_rect)
                )
                if l_valid:
                    raw_points = l_path
                else:
                    # フォールバック優先順: スタブ直結折れ -> 終点向きを優先した外側X迂回 -> 始点向きを優先した外側Y迂回
                    x_order = (left_x, right_x) if dex < 0 else (right_x, left_x)
                    y_order = (top_y, bot_y) if dsy < 0 else (bot_y, top_y)
                    candidates = [
                        [start_pt, s1_pt, (e1x, s1y), e1_pt, end_pt],
                        *[
                            [start_pt, s1_pt, (cx, s1y), (cx, ey), e1_pt, end_pt]
                            for cx in x_order
                        ],
                        *[
                            [start_pt, s1_pt, (sx, cy), (e1x, cy), e1_pt, end_pt]
                            for cy in y_order
                        ],
                    ]
                    raw_points = candidates[-1]
                    for cand in candidates:
                        if not self._path_intersects_nodes(cand, from_rect, to_rect):
                            raw_points = cand
                            break

        polyline: list[tuple[float, float]] = self._simplify_polyline(raw_points)
        label_pos: tuple[float, float] = self._compute_label_position(polyline)
        return (polyline, label_pos, is_detour)

    def _find_node_at(self, canvas_x: float, canvas_y: float) -> str | None:
        """
        Summary:
            指定キャンバス座標に重なる最前面のノードIDを返却します。
        Description:
            描画順の逆順（前面優先）で矩形当たり判定を行います。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
        Returns:
            str | None - 当たり判定内のノードID（該当なし時は None）。
        """
        for node_id in reversed(self._node_order):
            node: dict[str, Any] = self._nodes[node_id]
            nx0: float = float(node["x"])
            ny0: float = float(node["y"])
            if nx0 <= canvas_x <= nx0 + self._node_width and ny0 <= canvas_y <= ny0 + self._node_height:
                return node_id
        return None

    def _find_edge_label_at(self, canvas_x: float, canvas_y: float) -> int | None:
        """
        Summary:
            指定キャンバス座標に重なる最前面の矢印ラベルのエッジインデックスを返却します。
        Description:
            描画順の逆順（前面優先）でラベル背景矩形の当たり判定を行います。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
        Returns:
            int | None - 当たり判定内のエッジインデックス（該当なし時は None）。
        """
        for edge_idx, bbox in reversed(self._edge_label_bboxes):
            rx0, ry0, rx1, ry1 = bbox
            if rx0 <= canvas_x <= rx1 and ry0 <= canvas_y <= ry1:
                return edge_idx
        return None

    def _find_edge_segment_at(
        self,
        canvas_x: float,
        canvas_y: float,
    ) -> tuple[int, int] | None:
        """
        Summary:
            指定キャンバス座標に重なる最前面の矢印線分を判定し、(エッジ番号, 線分番号) を返却します。
        Description:
            描画順の逆順（前面優先）で各エッジ折れ線の線分距離をしきい値以内で判定します。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
        Returns:
            tuple[int, int] | None - 当たり判定内の (エッジインデックス, 線分インデックス)。該当なし時は None。
        """
        for edge_idx in range(len(self._edge_polylines) - 1, -1, -1):
            polyline: list[tuple[float, float]] = self._edge_polylines[edge_idx]
            for seg_idx in range(len(polyline) - 1):
                x1, y1 = polyline[seg_idx]
                x2, y2 = polyline[seg_idx + 1]
                if self._distance_to_segment(canvas_x, canvas_y, x1, y1, x2, y2) <= self._EDGE_HIT_DISTANCE:
                    return (edge_idx, seg_idx)
        return None

    def _find_edge_at(self, canvas_x: float, canvas_y: float) -> int | None:
        """
        Summary:
            指定キャンバス座標に重なる矢印ラベルまたは矢印線分のインデックスを返却します。
        Description:
            ラベル矩形を優先判定した上で、未ヒット時は _find_edge_segment_at() で線分判定を行います。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
        Returns:
            int | None - 当たり判定内のエッジインデックス（該当なし時は None）。
        """
        hit_label_edge_idx: int | None = self._find_edge_label_at(canvas_x, canvas_y)
        if hit_label_edge_idx is not None:
            return hit_label_edge_idx

        hit_segment: tuple[int, int] | None = self._find_edge_segment_at(canvas_x, canvas_y)
        return hit_segment[0] if hit_segment is not None else None

    def _distance_to_segment(
        self,
        px: float,
        py: float,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
    ) -> float:
        """
        Summary:
            点 (px, py) と線分 (x1, y1)-(x2, y2) の最短ユークリッド距離を算出します。
        Description:
            線分方向ベクトルへの正射影パラメータ t を [0, 1] へクランプして最近点との距離を返します。
        Args:
            px: float - 判定点のX座標。
            py: float - 判定点のY座標。
            x1: float - 線分始点のX座標。
            y1: float - 線分始点のY座標。
            x2: float - 線分終点のX座標。
            y2: float - 線分終点のY座標。
        Returns:
            float - 点と線分の最短距離（ピクセル）。
        """
        dx: float = x2 - x1
        dy: float = y2 - y1
        seg_len_sq: float = dx * dx + dy * dy
        if seg_len_sq == 0.0:
            return math.hypot(px - x1, py - y1)
        # 正射影パラメータを線分範囲 [0, 1] にクランプして最近点との距離を求める
        t: float = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / seg_len_sq))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    def _on_left_press(self, event: tk.Event) -> None:
        """
        Summary:
            左クリック時に接続確定・キャンセル、ポート接続開始、ノード選択・ドラッグ、ラベル／線分ドラッグ開始、または選択解除を行います。
        Description:
            接続モード中は全ノードのポート判定を優先し、別ノードのポートまたは本体クリックで矢印を確定します。
            通常時は表示中ポート、ノード本体、矢印ラベル、矢印線分の順に判定し、
            ラベル・線分ヒット時はノード選択状態を変えずにドラッグ準備状態へ遷移します（押下時点では waypoints を変更しません）。
        Args:
            event: tk.Event - 左ボタン押下イベント。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow.focus_set()
        cx: float = self.cvs_workflow.canvasx(event.x)
        cy: float = self.cvs_workflow.canvasy(event.y)

        # 接続作成モード中はドラッグへ入らず、ポート優先のエッジ確定または解除のみを行う
        if self._connecting_from_id is not None:
            self._clear_edge_drag_state()
            from_id: str = self._connecting_from_id
            from_port: FwsWorkflowPortEnum = self._connecting_from_port
            hit_port: tuple[str, FwsWorkflowPortEnum] | None = self._find_port_at(cx, cy)
            hit_node_id: str | None = self._find_node_at(cx, cy)
            self._cancel_connect_mode()
            if hit_port is not None and hit_port[0] != from_id:
                self._add_edge_if_absent(from_id, hit_port[0], from_port, hit_port[1])
            elif hit_node_id is not None and hit_node_id != from_id:
                self._add_edge_if_absent(from_id, hit_node_id, from_port, FwsWorkflowPortEnum.AUTO)
            self.redraw()
            return

        # 通常時は表示中ポートハンドルを最優先で判定し、ノード移動ではなく接続開始へ遷移する
        hit_visible_port: tuple[str, FwsWorkflowPortEnum] | None = self._find_port_at(
            cx,
            cy,
            self._get_visible_port_node_ids(),
        )
        if hit_visible_port is not None:
            self._clear_edge_drag_state()
            port_node_id, port_side = hit_visible_port
            self._start_connect_mode(port_node_id, (cx, cy), from_port=port_side)
            self._is_port_drag_connecting = True
            return

        hit_node_id = self._find_node_at(cx, cy)
        if hit_node_id is not None:
            self._clear_edge_drag_state()
            self._selected_node_id = hit_node_id
            node: dict[str, Any] = self._nodes[hit_node_id]
            self._dragging_node_id = hit_node_id
            self._drag_offset_x = float(node["x"]) - cx
            self._drag_offset_y = float(node["y"]) - cy
            self.redraw()
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_WORKFLOW_NODE_SELECT, self._selected_node_id, scope=self._event_scope)
            return

        # ノードが前面描画のためノード非ヒット時のみ矢印ラベル・線分ドラッグへ入り、選択状態は維持する
        hit_label_edge_idx: int | None = self._find_edge_label_at(cx, cy)
        if hit_label_edge_idx is not None:
            polyline: list[tuple[float, float]] = self._edge_polylines[hit_label_edge_idx]
            label_cx: float = cx
            label_cy: float = cy
            for b_edge_idx, bbox in reversed(self._edge_label_bboxes):
                if b_edge_idx == hit_label_edge_idx:
                    label_cx = (bbox[0] + bbox[2]) / 2
                    label_cy = (bbox[1] + bbox[3]) / 2
                    break
            seg_idx: int = self._find_closest_segment_index(polyline, label_cx, label_cy)
            if seg_idx >= 0:
                self._begin_edge_drag(hit_label_edge_idx, True, seg_idx, cx, cy)
                return

        hit_segment: tuple[int, int] | None = self._find_edge_segment_at(cx, cy)
        if hit_segment is not None:
            edge_idx, seg_idx = hit_segment
            self._begin_edge_drag(edge_idx, False, seg_idx, cx, cy)
            return

        self._dragging_node_id = None
        self._clear_edge_drag_state()
        if self._selected_node_id is None:
            return
        self._selected_node_id = None
        self.redraw()
        fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_WORKFLOW_NODE_SELECT, self._selected_node_id, scope=self._event_scope)

    def _on_left_drag(self, event: tk.Event) -> None:
        """
        Summary:
            左ドラッグ中にポート接続プレビュー更新、矢印線分・ラベルの直交変形、または選択ノードの座標更新を行います。
        Description:
            ポートドラッグ接続中は終点候補ポートの強調とプレビュー線を更新し、
            矢印ドラッグ中はしきい値超過時に作業用折れ線へ展開して対象線分を直交移動（ラベル起点時は label_t も追従）、
            それ以外はノード座標を最小座標クランプして再描画します。
        Args:
            event: tk.Event - 左ドラッグ移動イベント。
        Returns:
            None - 戻り値なし。
        """
        cx: float = self.cvs_workflow.canvasx(event.x)
        cy: float = self.cvs_workflow.canvasy(event.y)
        if self._is_port_drag_connecting:
            hit_port: tuple[str, FwsWorkflowPortEnum] | None = self._find_port_at(cx, cy)
            new_hovered_port: tuple[str, FwsWorkflowPortEnum] | None = (
                hit_port
                if hit_port is not None and hit_port[0] != self._connecting_from_id
                else None
            )
            if new_hovered_port != self._hovered_port:
                self._hovered_port = new_hovered_port
                self._redraw_port_handles()
            self._draw_connect_preview(cx, cy)
            return

        if self._dragging_edge_index is not None:
            if self._dragging_edge_work_polyline is None:
                # ダブルクリック編集や単クリックを阻害しないよう、一定移動量を超えるまで折れ線を展開しない
                if (
                    abs(cx - self._dragging_edge_start_x) < 1.0
                    and abs(cy - self._dragging_edge_start_y) < 1.0
                ):
                    return
                base_polyline: list[tuple[float, float]] = self._edge_polylines[
                    self._dragging_edge_index
                ]
                work_poly, active_seg, is_horiz = self._prepare_segment_drag(
                    base_polyline,
                    self._dragging_edge_seg_index,
                )
                self._dragging_edge_work_polyline = work_poly
                self._dragging_edge_seg_index = active_seg
                self._dragging_edge_is_horiz = is_horiz

            pts: list[tuple[float, float]] = self._dragging_edge_work_polyline
            seg: int = self._dragging_edge_seg_index
            p1: tuple[float, float] = pts[seg]
            p2: tuple[float, float] = pts[seg + 1]
            if self._dragging_edge_is_horiz:
                new_y_f: float = float(max(self._MIN_NODE_COORD, int(round(cy))))
                pts[seg] = (p1[0], new_y_f)
                pts[seg + 1] = (p2[0], new_y_f)
            else:
                new_x_f: float = float(max(self._MIN_NODE_COORD, int(round(cx))))
                pts[seg] = (new_x_f, p1[1])
                pts[seg + 1] = (new_x_f, p2[1])

            edge: dict[str, Any] = self._edges[self._dragging_edge_index]
            new_waypoints: list[list[int]] = [
                [int(round(px)), int(round(py))] for px, py in pts[1:-1]
            ]
            new_label_t: float | None = (
                self._project_point_on_segment_t(pts, seg, cx, cy)
                if self._dragging_edge_is_label
                else edge["label_t"]
            )
            if edge["waypoints"] == new_waypoints and edge["label_t"] == new_label_t:
                return
            edge["waypoints"] = new_waypoints
            edge["label_t"] = new_label_t
            self.redraw()
            return

        if self._dragging_node_id is None:
            return
        new_x: int = max(self._MIN_NODE_COORD, int(round(cx + self._drag_offset_x)))
        new_y: int = max(self._MIN_NODE_COORD, int(round(cy + self._drag_offset_y)))
        node: dict[str, Any] = self._nodes[self._dragging_node_id]
        if node["x"] == new_x and node["y"] == new_y:
            return
        node["x"] = new_x
        node["y"] = new_y
        self.redraw()

    def _on_left_release(self, event: tk.Event) -> None:
        """
        Summary:
            左ボタン解放時にポートドラッグ接続の確定・継続・解除、矢印変形経路の簡約確定、またはノードドラッグ終了を行います。
        Description:
            ポートドラッグ接続中は別ノードのポートまたは本体上で確定、起点ノード／起点ポート近傍での
            クリック離しでは接続モードを継続し、余白上で離した場合はキャンセルします。
            矢印ドラッグ中は作業用折れ線を簡約して waypoints を確定し、現在座標のカーソルを再評価します。
        Args:
            event: tk.Event - 左ボタン解放イベント。
        Returns:
            None - 戻り値なし。
        """
        if self._is_port_drag_connecting:
            self._is_port_drag_connecting = False
            from_id: str | None = self._connecting_from_id
            from_port: FwsWorkflowPortEnum = self._connecting_from_port
            if from_id is None:
                return
            cx: float = self.cvs_workflow.canvasx(event.x)
            cy: float = self.cvs_workflow.canvasy(event.y)
            hit_port: tuple[str, FwsWorkflowPortEnum] | None = self._find_port_at(cx, cy)
            if hit_port is not None and hit_port[0] != from_id:
                self._cancel_connect_mode()
                self._add_edge_if_absent(from_id, hit_port[0], from_port, hit_port[1])
                self.redraw()
                return

            hit_node_id: str | None = self._find_node_at(cx, cy)
            if hit_node_id is not None and hit_node_id != from_id:
                self._cancel_connect_mode()
                self._add_edge_if_absent(from_id, hit_node_id, from_port, FwsWorkflowPortEnum.AUTO)
                self.redraw()
                return

            # 起点ノードまたは起点ポート近傍で離した場合はワンクリック接続操作として継続する
            start_node: dict[str, Any] | None = self._nodes.get(from_id)
            near_start_port: bool = False
            if start_node is not None and from_port != FwsWorkflowPortEnum.AUTO:
                spx, spy = self._get_port_position(start_node, from_port)
                near_start_port = math.hypot(cx - spx, cy - spy) <= self._PORT_HIT_RADIUS
            if hit_node_id == from_id or near_start_port:
                return

            self._cancel_connect_mode()
            self.redraw()
            return

        if self._dragging_edge_index is not None:
            edge_idx: int = self._dragging_edge_index
            work_polyline: list[tuple[float, float]] | None = self._dragging_edge_work_polyline
            if work_polyline is not None and 0 <= edge_idx < len(self._edges):
                simplified: list[tuple[float, float]] = self._simplify_polyline(work_polyline)
                if len(simplified) <= 2:
                    self._edges[edge_idx]["waypoints"] = []
                else:
                    self._edges[edge_idx]["waypoints"] = [
                        [int(round(px)), int(round(py))]
                        for px, py in simplified[1:-1]
                    ]
            cx = self.cvs_workflow.canvasx(event.x)
            cy = self.cvs_workflow.canvasy(event.y)
            self._clear_edge_drag_state()
            self._hovered_node_id = self._find_node_with_port_margin(cx, cy)
            self._hovered_port = self._find_port_at(cx, cy, self._get_visible_port_node_ids())
            self.redraw()
            self._update_hover_cursor(cx, cy)
            return

        self._dragging_node_id = None
        self._clear_edge_drag_state()

    def _update_hover_cursor(self, canvas_x: float, canvas_y: float) -> None:
        """
        Summary:
            通常時のポインタ位置に応じてキャンバスカーソル形状を切り替えます。
        Description:
            ポート（crosshair）・ノード本体（既定）・矢印ラベル（fleur）・
            水平線分（sb_v_double_arrow）・垂直線分（sb_h_double_arrow）の優先順で判定します。
        Args:
            canvas_x: float - キャンバス論理X座標。
            canvas_y: float - キャンバス論理Y座標。
        Returns:
            None - 戻り値なし。
        """
        desired_cursor: str = ""
        if self._hovered_port is not None:
            desired_cursor = "crosshair"
        elif self._find_node_at(canvas_x, canvas_y) is not None:
            desired_cursor = ""
        elif self._find_edge_label_at(canvas_x, canvas_y) is not None:
            desired_cursor = "fleur"
        else:
            hit_seg: tuple[int, int] | None = self._find_edge_segment_at(canvas_x, canvas_y)
            if hit_seg is not None:
                edge_idx, seg_idx = hit_seg
                polyline: list[tuple[float, float]] = self._edge_polylines[edge_idx]
                if self._is_segment_horizontal(polyline[seg_idx], polyline[seg_idx + 1]):
                    desired_cursor = "sb_v_double_arrow"
                else:
                    desired_cursor = "sb_h_double_arrow"
        if self.cvs_workflow.cget("cursor") != desired_cursor:
            self.cvs_workflow.configure(cursor=desired_cursor)

    def _on_mouse_motion(self, event: tk.Event) -> None:
        """
        Summary:
            マウス移動に合わせて接続プレビュー線およびポートハンドルのホバー状態を更新します。
        Description:
            接続作成モード中は他ノードポートの強調とプレビュー線を更新し、
            通常時はホバー中ノード・ポートの変化に応じてハンドル再描画とカーソル切替を行います。
        Args:
            event: tk.Event - マウス移動イベント。
        Returns:
            None - 戻り値なし。
        """
        cx: float = self.cvs_workflow.canvasx(event.x)
        cy: float = self.cvs_workflow.canvasy(event.y)
        if self._connecting_from_id is not None:
            hit_port: tuple[str, FwsWorkflowPortEnum] | None = self._find_port_at(cx, cy)
            new_hovered_port: tuple[str, FwsWorkflowPortEnum] | None = (
                hit_port
                if hit_port is not None and hit_port[0] != self._connecting_from_id
                else None
            )
            if new_hovered_port != self._hovered_port:
                self._hovered_port = new_hovered_port
                self._redraw_port_handles()
            self._draw_connect_preview(cx, cy)
            return

        prev_hovered_node_id: str | None = self._hovered_node_id
        prev_hovered_port: tuple[str, FwsWorkflowPortEnum] | None = self._hovered_port
        self._hovered_node_id = self._find_node_with_port_margin(cx, cy)
        self._hovered_port = self._find_port_at(cx, cy, self._get_visible_port_node_ids())
        if (
            self._hovered_node_id != prev_hovered_node_id
            or self._hovered_port != prev_hovered_port
        ):
            self._redraw_port_handles()

        self._update_hover_cursor(cx, cy)

    def _on_canvas_leave(self, _event: tk.Event) -> None:
        """
        Summary:
            ポインタがキャンバス外へ出た際にホバー状態をクリアしてポート表示を更新します。
        Description:
            接続作成モード中・ノードドラッグ中・矢印ドラッグ中は操作状態を維持しつつ、ホバー状態のみ解除します。
        Args:
            _event: tk.Event - ポインタ退出イベント。
        Returns:
            None - 戻り値なし。
        """
        changed: bool = self._hovered_node_id is not None or self._hovered_port is not None
        self._hovered_node_id = None
        self._hovered_port = None
        if changed:
            self._redraw_port_handles()
        if (
            self._connecting_from_id is None
            and self._dragging_node_id is None
            and self._dragging_edge_index is None
            and self.cvs_workflow.cget("cursor") != ""
        ):
            self.cvs_workflow.configure(cursor="")

    def _draw_connect_preview(self, target_x: float, target_y: float) -> None:
        """
        Summary:
            接続起点から現在ポインタ位置（またはスナップ先ポート）までの破線プレビュー線のみを再描画します。
        Description:
            全体再描画によるちらつきを避けるため connect_preview タグのみを削除・再生成します。
            起点ポートが指定辺なら固定し、他ノードのポートにホバー中なら終点をその座標へスナップします。
        Args:
            target_x: float - プレビュー終点のキャンバスX座標。
            target_y: float - プレビュー終点のキャンバスY座標。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow.delete("connect_preview")
        if self._connecting_from_id is None:
            return
        from_node: dict[str, Any] | None = self._nodes.get(self._connecting_from_id)
        if from_node is None:
            return

        if self._connecting_from_port != FwsWorkflowPortEnum.AUTO:
            start_x, start_y = self._get_port_position(from_node, self._connecting_from_port)
        else:
            fx: float = float(from_node["x"])
            fy: float = float(from_node["y"])
            nw: float = float(self._node_width)
            nh: float = float(self._node_height)
            # ポインタの相対方向に応じて起点ノード矩形の4辺中央（矩形内は中心）を始点とする
            if target_y > fy + nh:
                start_x, start_y = (fx + nw / 2, fy + nh)
            elif target_y < fy:
                start_x, start_y = (fx + nw / 2, fy)
            elif target_x > fx + nw:
                start_x, start_y = (fx + nw, fy + nh / 2)
            elif target_x < fx:
                start_x, start_y = (fx, fy + nh / 2)
            else:
                start_x, start_y = (fx + nw / 2, fy + nh / 2)

        end_x: float = target_x
        end_y: float = target_y
        if self._hovered_port is not None and self._hovered_port[0] != self._connecting_from_id:
            target_node: dict[str, Any] | None = self._nodes.get(self._hovered_port[0])
            if target_node is not None:
                end_x, end_y = self._get_port_position(target_node, self._hovered_port[1])

        palette: dict[str, str] = self._get_palette()
        self.cvs_workflow.create_line(
            start_x,
            start_y,
            end_x,
            end_y,
            fill=palette["accent_bg"],
            width=2,
            dash=(4, 3),
            arrow=tk.LAST,
            tags="connect_preview",
        )

    def _on_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            ポートまたはノードのダブルクリックで接続作成モードを開始し、矢印のダブルクリックでラベルを編集します。
        Description:
            表示中ポートにヒットした場合はその辺を起点辺として接続を開始し、
            ノード本体ヒット時は AUTO で開始、矢印・ラベルヒット時はラベル編集ダイアログを開きます。
        Args:
            event: tk.Event - ダブルクリックイベント。
        Returns:
            None - 戻り値なし。
        """
        cx: float = self.cvs_workflow.canvasx(event.x)
        cy: float = self.cvs_workflow.canvasy(event.y)
        hit_port: tuple[str, FwsWorkflowPortEnum] | None = self._find_port_at(
            cx,
            cy,
            self._get_visible_port_node_ids(),
        )
        if hit_port is not None:
            self._start_connect_mode(hit_port[0], (cx, cy), from_port=hit_port[1])
            return
        hit_node_id: str | None = self._find_node_at(cx, cy)
        if hit_node_id is not None:
            self._start_connect_mode(hit_node_id, (cx, cy), from_port=FwsWorkflowPortEnum.AUTO)
            return
        edge_idx: int | None = self._find_edge_at(cx, cy)
        if edge_idx is not None:
            self._edit_edge_label_by_index(edge_idx)

    def _on_right_click(self, event: tk.Event) -> None:
        """
        Summary:
            右クリック位置に応じてノード・矢印・余白の各コンテキストメニューを表示します。
        Description:
            矢印ヒット時は始点・終点の接続辺ラジオ選択状態とリセット項目の有効状態を同期した上でポップアップします。
        Args:
            event: tk.Event - 右クリックイベント。
        Returns:
            None - 戻り値なし。
        """
        cx: float = self.cvs_workflow.canvasx(event.x)
        cy: float = self.cvs_workflow.canvasy(event.y)
        hit_node_id: str | None = self._find_node_at(cx, cy)
        if hit_node_id is not None:
            self._context_target_node_id = hit_node_id
            self._context_target_edge_index = None
            target_menu: tk.Menu = self.mnu_node
        else:
            hit_edge_idx: int | None = self._find_edge_at(cx, cy)
            self._context_target_node_id = None
            self._context_target_edge_index = hit_edge_idx
            if hit_edge_idx is not None:
                edge: dict[str, Any] = self._edges[hit_edge_idx]
                self._var_edge_from_port.set(edge["from_port"])
                self._var_edge_to_port.set(edge["to_port"])
                can_reset: bool = bool(edge["waypoints"]) or edge["label_t"] is not None
                self.mnu_edge.entryconfigure(
                    self._MENU_LABEL_RESET_ROUTE,
                    state=tk.NORMAL if can_reset else tk.DISABLED,
                )
                target_menu = self.mnu_edge
            else:
                target_menu = self.mnu_background

        try:
            target_menu.tk_popup(event.x_root, event.y_root)
        finally:
            target_menu.grab_release()

    def _on_escape_key(self, _event: tk.Event) -> None:
        """
        Summary:
            Escape キー押下時に接続作成モードをキャンセルして通常状態へ戻します。
        Description:
            接続モード中の場合のみ起点IDとカーソルを解除して再描画します。
        Args:
            _event: tk.Event - Escape キーイベント。
        Returns:
            None - 戻り値なし。
        """
        if self._connecting_from_id is None:
            return
        self._cancel_connect_mode()
        self.redraw()

    def _on_mouse_wheel(self, event: tk.Event) -> None:
        """
        Summary:
            マウスホイール操作でワークフローキャンバスを縦スクロールします。
        Description:
            Windows の標準ホイール刻み幅（120単位）をスクロールユニットへ換算します。
        Args:
            event: tk.Event - マウスホイールイベント。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow.yview_scroll(-1 * (event.delta // 120), "units")

    def _on_shift_mouse_wheel(self, event: tk.Event) -> None:
        """
        Summary:
            Shift+マウスホイール操作でワークフローキャンバスを横スクロールします。
        Description:
            Windows の標準ホイール刻み幅（120単位）を横スクロールユニットへ換算します。
        Args:
            event: tk.Event - Shift+マウスホイールイベント。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_workflow.xview_scroll(-1 * (event.delta // 120), "units")

    def _start_connect_mode(
        self,
        node_id: str,
        pointer_pos: tuple[float, float] | None = None,
        from_port: FwsWorkflowPortEnum = FwsWorkflowPortEnum.AUTO,
    ) -> None:
        """
        Summary:
            指定ノード（および接続辺）を起点として接続作成モードを開始します。
        Description:
            ドラッグ状態を解除した上で起点ID・起点辺・クロスヘアカーソル・フォーカスを設定して再描画し、
            ポインタ座標が渡された場合は初期プレビュー線を描画します。
        Args:
            node_id: str - 接続起点とするノードID。
            pointer_pos: tuple[float, float] | None - 初期プレビュー線終点のキャンバス座標。
            from_port: FwsWorkflowPortEnum - 接続起点の辺種別。既定値は AUTO。
        Returns:
            None - 戻り値なし。
        """
        if node_id not in self._nodes:
            return
        self._dragging_node_id = None
        self._clear_edge_drag_state()
        self._is_port_drag_connecting = False
        self._connecting_from_id = node_id
        self._connecting_from_port = from_port
        self._hovered_port = None
        self.cvs_workflow.configure(cursor="crosshair")
        self.cvs_workflow.focus_set()
        self.redraw()
        if pointer_pos is not None:
            self._draw_connect_preview(pointer_pos[0], pointer_pos[1])

    def _start_connect_from_context(self) -> None:
        """
        Summary:
            右クリック対象ノードを起点として接続作成モードを開始します。
        Description:
            退避した対象ノードIDを用いて共通の接続開始処理を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._context_target_node_id is None:
            return
        self._start_connect_mode(self._context_target_node_id)

    def _cancel_connect_mode(self) -> None:
        """
        Summary:
            接続作成モードを解除し、プレビュー線とカーソル表示を通常状態へ戻します。
        Description:
            接続起点ノードID・起点ポート辺・ドラッグ接続フラグ・ホバーポートをリセットし、
            仮接続プレビュー線を削除してカーソル設定を解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._connecting_from_id = None
        self._connecting_from_port = FwsWorkflowPortEnum.AUTO
        self._is_port_drag_connecting = False
        self._hovered_port = None
        self.cvs_workflow.delete("connect_preview")
        self.cvs_workflow.configure(cursor="")

    def _set_context_edge_port(self, is_from: bool, port: FwsWorkflowPortEnum) -> None:
        """
        Summary:
            右クリック対象矢印の始点または終点接続辺を更新して再描画します。
        Description:
            退避された対象エッジインデックスが有効範囲内であれば from_port または to_port を更新し、
            waypoints と label_t をリセットして再描画します。
        Args:
            is_from: bool - 始点辺を変更する場合は True、終点辺を変更する場合は False。
            port: FwsWorkflowPortEnum - 設定する接続辺種別。
        Returns:
            None - 戻り値なし。
        """
        edge_idx: int | None = self._context_target_edge_index
        if edge_idx is None or edge_idx < 0 or edge_idx >= len(self._edges):
            return
        key: str = "from_port" if is_from else "to_port"
        edge: dict[str, Any] = self._edges[edge_idx]
        edge[key] = port.value
        edge["waypoints"] = []
        edge["label_t"] = None
        self.redraw()

    def _edit_context_edge_label(self) -> None:
        """
        Summary:
            右クリック対象矢印のラベル編集ダイアログを開きます。
        Description:
            退避された対象エッジインデックスが有効な場合にラベル編集処理を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._context_target_edge_index is None:
            return
        self._edit_edge_label_by_index(self._context_target_edge_index)

    def _edit_edge_label_by_index(self, edge_idx: int) -> None:
        """
        Summary:
            指定インデックスの矢印ラベルをダイアログ入力で更新します。
        Description:
            fws_gui_util_dialog.ask_string() を用いてラベル入力を受け付け、
            キャンセル（None）の場合は変更せず、空文字の場合はラベルを解除して再描画します。
        Args:
            edge_idx: int - 編集対象エッジのインデックス。
        Returns:
            None - 戻り値なし。
        """
        if edge_idx < 0 or edge_idx >= len(self._edges):
            return
        current_label: str = self._edges[edge_idx]["label"]
        new_label: str | None = fws_gui_util_dialog.ask_string(
            "矢印ラベル編集",
            "ラベルを入力してください（空欄で解除）:",
            initial_value=current_label,
            allow_empty=True,
            parent=self,
        )
        if new_label is None:
            return
        self._edges[edge_idx]["label"] = new_label
        if not new_label.strip():
            self._edges[edge_idx]["label_t"] = None
        self.redraw()

    def _reset_context_edge_route(self) -> None:
        """
        Summary:
            右クリック対象矢印の手動経路とラベル位置を既定状態へリセットして再描画します。
        Description:
            退避された対象エッジインデックスが有効範囲内であれば waypoints を空、label_t を None に戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        edge_idx: int | None = self._context_target_edge_index
        if edge_idx is None or edge_idx < 0 or edge_idx >= len(self._edges):
            return
        self._edges[edge_idx]["waypoints"] = []
        self._edges[edge_idx]["label_t"] = None
        self.redraw()

    def _delete_context_edge(self) -> None:
        """
        Summary:
            右クリック対象矢印をエッジ一覧から削除して再描画します。
        Description:
            退避された対象エッジインデックスが有効範囲内であれば削除し、参照位置をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._clear_edge_drag_state()
        edge_idx: int | None = self._context_target_edge_index
        self._context_target_edge_index = None
        if edge_idx is None or edge_idx < 0 or edge_idx >= len(self._edges):
            return
        self._edges.pop(edge_idx)
        self.redraw()
    #endregion
#endregion
