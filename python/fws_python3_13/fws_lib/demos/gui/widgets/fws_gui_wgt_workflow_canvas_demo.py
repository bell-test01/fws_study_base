"""
Summary:
    fws_gui_wgt_workflow_canvas 単体動作確認デモモジュール。
Description:
    FwsWorkflowCanvas の通常フロー・条件分岐・差し戻し矢印の描画、
    ノード移動・ポート接続・矢印線分ドラッグ変形・ラベルドラッグによる矢印追従移動・
    矢印ラベル編集・経路リセット・接続辺指定・自動整列・カスタムイベント通知、
    およびライト／ダークテーマ追従を確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_workflow_canvas
#endregion

#region constants
_SAMPLE_NODES: list[dict[str, Any]] = [
    {"id": "n1", "label": "1. 作業受付", "x": 160, "y": 30},
    {"id": "n2", "label": "2. 内容確認・判定", "x": 160, "y": 134},
    {"id": "n3", "label": "3. 実施作業", "x": 160, "y": 238},
    {"id": "n4", "label": "4. 差し戻し修正", "x": 400, "y": 238},
    {"id": "n5", "label": "5. 完了報告", "x": 160, "y": 342},
]
"""list[dict[str, Any]] - 初期表示用のサンプルノード一覧"""

_SAMPLE_EDGES: list[dict[str, Any]] = [
    {"from": "n1", "to": "n2", "label": ""},
    {"from": "n2", "to": "n3", "label": "承認"},
    {
        "from": "n2",
        "to": "n4",
        "label": "不備あり",
        "from_port": "right",
        "to_port": "top",
    },
    {
        "from": "n4",
        "to": "n2",
        "label": "再確認",
        "from_port": "right",
        "to_port": "right",
        "waypoints": [[610, 266], [610, 162]],
        "label_t": 0.5,
    },
    {"from": "n3", "to": "n5", "label": "OK"},
]
"""list[dict[str, Any]] - 通常フロー・条件分岐・差し戻し（ポート指定・手動変形経路・ラベル位置）を含むサンプルエッジ一覧"""
#endregion

#region classes
class FwsWorkflowCanvasDemoEventHandler:
    """
    Summary:
        FwsWorkflowCanvas デモ用の @on_event 受信ハンドラクラス。
    Description:
        ノード選択カスタムイベントを受信し、選択ノードIDを log_callback へ出力します。
    Example:
        fws_workflow_canvas_demo_event_handler_obj = FwsWorkflowCanvasDemoEventHandler(log_callback)
        # -> <FwsWorkflowCanvasDemoEventHandler object>
    """

    #region Constructor
    def __init__(self, log_callback: Callable[[str, str], None]) -> None:
        """
        Summary:
            ログ出力コールバックを保持して初期化します。
        Args:
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_workflow_canvas_demo_event_handler_obj = FwsWorkflowCanvasDemoEventHandler(log_callback)
            # -> <FwsWorkflowCanvasDemoEventHandler object>
        """
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas.EVENT_CVS_WORKFLOW_NODE_SELECT
    )
    def cvs_workflow_node_select(self, node_id: str | None) -> None:
        """
        Summary:
            cvs_workflow_node_select イベント発生時に選択ノードIDをログ出力します。
        Args:
            node_id: str | None - 選択ノードID。未選択時は None。
        Returns:
            None - 戻り値なし。
        UserAction:
            ノードクリックまたは余白クリック - 選択ノードIDがログへ出力される。
        """
        self._log_callback(
            "FwsWorkflowCanvas",
            f"{fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas.EVENT_CVS_WORKFLOW_NODE_SELECT} node_id={node_id}",
        )
    #endregion
#endregion

#region Private Functions
def _on_reload_sample_click(
    fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        サンプルのノード・エッジ構成を再読込します。
    Description:
        set_graph() を実行して初期座標・接続辺・ラベル状態へ復元します。
    Args:
        fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas - 対象のワークフローキャンバス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_workflow_canvas_obj.set_graph(_SAMPLE_NODES, _SAMPLE_EDGES)
    log_callback("FwsWorkflowCanvas", "サンプルグラフを再読込しました")


def _on_auto_arrange_click(
    fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        全ノードを縦一列に自動整列します。
    Description:
        auto_arrange_vertical() を呼び出してノード座標を再配置します。
    Args:
        fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas - 対象のワークフローキャンバス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_workflow_canvas_obj.auto_arrange_vertical()
    log_callback("FwsWorkflowCanvas", "縦一列自動整列を実行しました")


def _on_clear_selection_click(
    fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在のノード選択状態を解除します。
    Description:
        select_node(None) を呼び出して選択強調表示を解除します。
    Args:
        fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas - 対象のワークフローキャンバス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_workflow_canvas_obj.select_node(None)
    log_callback("FwsWorkflowCanvas", "選択を解除しました")


def _on_get_layout_click(
    fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在のレイアウトデータを取得してログ出力します。
    Description:
        get_layout_data() の戻り値を log_callback へ追記します。
    Args:
        fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas - 対象のワークフローキャンバス。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    layout_data: dict[str, Any] = fws_workflow_canvas_obj.get_layout_data()
    log_callback("FwsWorkflowCanvas", f"get_layout_data(): {layout_data}")


#endregion

#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsWorkflowCanvas の単体動作確認ステージを構築します。
    Description:
        操作ツールバー・操作案内ラベル・FwsWorkflowCanvas 本体を配置し、
        通常フロー・条件分岐・差し戻しを含むサンプルグラフとノード選択イベントを接続します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None（FwsWorkflowCanvas デモUIを配置し、初期サンプルを表示）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(2, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 4), sticky=tk.EW)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text="操作案内: ノードをドラッグで移動 / 矢印の線をドラッグで直角変形 / ラベルをドラッグで矢印追従移動 / ポートドラッグ・ダブルクリックで接続 / 矢印右クリックで編集・経路リセット・接続辺指定",
    )
    lbl_guide.grid(row=1, column=0, pady=(0, 6), sticky=tk.W)

    fws_workflow_canvas_obj: fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas = (
        fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas(frm_root)
    )
    fws_workflow_canvas_obj.grid(row=2, column=0, sticky=tk.NSEW)

    btn_reload: ttk.Button = ttk.Button(
        frm_toolbar,
        text="サンプル再読込",
        command=partial(_on_reload_sample_click, fws_workflow_canvas_obj, log_callback),
    )
    btn_reload.pack(side=tk.LEFT, padx=(0, 6))

    btn_auto_arrange: ttk.Button = ttk.Button(
        frm_toolbar,
        text="縦一列自動整列",
        command=partial(_on_auto_arrange_click, fws_workflow_canvas_obj, log_callback),
    )
    btn_auto_arrange.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear_selection: ttk.Button = ttk.Button(
        frm_toolbar,
        text="選択解除",
        command=partial(_on_clear_selection_click, fws_workflow_canvas_obj, log_callback),
    )
    btn_clear_selection.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_layout: ttk.Button = ttk.Button(
        frm_toolbar,
        text="レイアウト取得",
        command=partial(_on_get_layout_click, fws_workflow_canvas_obj, log_callback),
    )
    btn_get_layout.pack(side=tk.LEFT)

    fws_workflow_canvas_demo_event_handler_obj: FwsWorkflowCanvasDemoEventHandler = (
        FwsWorkflowCanvasDemoEventHandler(log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(top_window, (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel)):
        top_window.set_event_handler(fws_workflow_canvas_demo_event_handler_obj)

    fws_workflow_canvas_obj.set_graph(_SAMPLE_NODES, _SAMPLE_EDGES)
#endregion
