"""
Summary:
    fws_gui_wgt_sheet_grid 単体動作確認デモモジュール。
Description:
    FwsSheetGrid のインデントロック・階層折り畳み・列幅設定・罫線描画・
    行範囲ハイライト・各種カスタムイベント通知、およびライト／ダークテーマ追従を確認するデモUIを構築します。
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

from fws_lib.gui.widgets import fws_gui_wgt_sheet_grid
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region constants
_SAMPLE_CELLS: dict[str, str] = {
    "R0C0": "1. 事前準備",
    "R1C1": "作業対象ノードの状態を確認",
    "R1C2": "正常稼働中",
    "R2C1": "バックアップを取得",
    "R2C2": "完了",
    "R3C0": "2. 設定変更作業",
    "R4C1": "対象インターフェースを閉塞",
    "R4C2": "管理者権限",
    "R5C2": "リンクダウンを確認",
    "R6C1": "新設定を投入して保存",
    "R6C2": "差分確認済",
    "R7C0": "3. 疎通確認・完了",
    "R8C1": "疎通試験を実施",
    "R8C2": "全件OK",
}
"""dict[str, str] - 階層見出しと子行を含む初期サンプルセル辞書"""

_SAMPLE_COL_WIDTHS: dict[int, int] = {
    0: 150,
    1: 240,
    2: 160,
}
"""dict[int, int] - サンプル表示用の列幅設定辞書"""

_SAMPLE_BORDERS: dict[str, str] = {
    "R0C0": "trbl",
    "R0C1": "tb",
    "R0C2": "trb",
    "R1C1": "trbl",
    "R1C2": "trbl",
    "R2C1": "trbl",
    "R2C2": "trbl",
    "R3C0": "trbl",
    "R3C1": "tb",
    "R3C2": "trb",
    "R7C0": "b",
    "R7C1": "b",
    "R7C2": "b",
}
"""dict[str, str] - サンプル表示用のセル罫線設定辞書"""
#endregion

#region classes
class FwsSheetGridDemoEventHandler:
    """
    Summary:
        FwsSheetGrid デモ用の @on_event 受信ハンドラクラス。
    Description:
        選択セル変化・セル値変化・行挿入／削除のカスタムイベントを受信し、
        log_callback へ通知内容を追記します。
    Example:
        fws_sheet_grid_demo_event_handler_obj = FwsSheetGridDemoEventHandler(log_callback)
        # -> <FwsSheetGridDemoEventHandler object>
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
            fws_sheet_grid_demo_event_handler_obj = FwsSheetGridDemoEventHandler(log_callback)
            # -> <FwsSheetGridDemoEventHandler object>
        """
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_SELECT
    )
    def cvs_sheet_select(self, selected: tuple[int, int] | None) -> None:
        """
        Summary:
            cvs_sheet_select イベント発生時に選択セル座標をログ出力します。
        Args:
            selected: tuple[int, int] | None - 選択中セル座標（row, col）。未選択時は None。
        Returns:
            None - 戻り値なし。
        UserAction:
            セル選択・移動 - 選択セル座標がログへ出力される。
        """
        self._log_callback(
            "FwsSheetGrid",
            f"{fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_SELECT} selected={selected}",
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_CELLS_CHANGE
    )
    def cvs_sheet_cells_change(self) -> None:
        """
        Summary:
            cvs_sheet_cells_change イベント発生時に変更通知をログ出力します。
        Description:
            再入を避けるため get_cells() は呼ばず、変更発生のみを通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            セル編集・消去・貼付・Undo/Redo - 変更イベントがログへ出力される。
        """
        self._log_callback(
            "FwsSheetGrid",
            f"{fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_CELLS_CHANGE}",
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_ROW_CHANGE
    )
    def cvs_sheet_row_change(self, shift: tuple[str, int] | None) -> None:
        """
        Summary:
            cvs_sheet_row_change イベント発生時に行挿入・削除操作情報をログ出力します。
        Args:
            shift: tuple[str, int] | None - ("insert" | "delete", 基準論理行)。未発生時は None。
        Returns:
            None - 戻り値なし。
        UserAction:
            行の挿入・削除 - 行シフト情報がログへ出力される。
        """
        self._log_callback(
            "FwsSheetGrid",
            f"{fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_ROW_CHANGE} shift={shift}",
        )
    #endregion
#endregion

#region Private Functions
def _on_reload_sample_click(
    fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        サンプルデータを初期状態で再読込します。
    Description:
        set_cells(clear_history=True) を実行して履歴・選択状態・折り畳み状態をリセットします。
    Args:
        fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid - 対象の方眼紙グリッドウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_sheet_grid_obj.set_cells(
        _SAMPLE_CELLS,
        _SAMPLE_COL_WIDTHS,
        _SAMPLE_BORDERS,
        clear_history=True,
    )
    log_callback("FwsSheetGrid", "サンプルデータを再読込しました")


def _on_highlight_range_click(
    fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        論理行 0〜2 を強調表示します。
    Description:
        set_highlighted_row_range((0, 2), scroll_to_top=True) を呼び出します。
    Args:
        fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid - 対象の方眼紙グリッドウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_sheet_grid_obj.set_highlighted_row_range((0, 2), scroll_to_top=True)
    log_callback("FwsSheetGrid", "行範囲ハイライト(0-2)を設定しました")


def _on_clear_highlight_click(
    fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        行範囲ハイライト表示を解除します。
    Description:
        set_highlighted_row_range(None) を呼び出して強調表示をクリアします。
    Args:
        fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid - 対象の方眼紙グリッドウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_sheet_grid_obj.set_highlighted_row_range(None)
    log_callback("FwsSheetGrid", "ハイライトを解除しました")


def _on_log_data_click(
    fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在のセル・列幅・罫線データの件数と内容をログ出力します。
    Description:
        get_cells() / get_col_widths() / get_borders() の結果を取得して log_callback へ通知します。
    Args:
        fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid - 対象の方眼紙グリッドウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    cells: dict[str, str] = fws_sheet_grid_obj.get_cells()
    col_widths: dict[int, int] = fws_sheet_grid_obj.get_col_widths()
    borders: dict[str, str] = fws_sheet_grid_obj.get_borders()
    log_callback(
        "FwsSheetGrid",
        f"cells({len(cells)}): {cells}",
    )
    log_callback(
        "FwsSheetGrid",
        f"col_widths({len(col_widths)}): {col_widths}",
    )
    log_callback(
        "FwsSheetGrid",
        f"borders({len(borders)}): {borders}",
    )


#endregion

#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsSheetGrid の単体動作確認ステージを構築します。
    Description:
        サンプル再読込・行範囲ハイライト設定／解除・現在データログ出力のツールバーと
        enable_indent_lock=True の FwsSheetGrid 本体を配置し、カスタムイベント通知を接続します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None（FwsSheetGrid デモUIを配置し、初期サンプルを表示）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    fws_sheet_grid_obj: fws_gui_wgt_sheet_grid.FwsSheetGrid = (
        fws_gui_wgt_sheet_grid.FwsSheetGrid(
            frm_root,
            enable_indent_lock=True,
        )
    )
    fws_sheet_grid_obj.grid(row=1, column=0, sticky=tk.NSEW)

    btn_reload: ttk.Button = ttk.Button(
        frm_toolbar,
        text="サンプル再読込",
        command=partial(_on_reload_sample_click, fws_sheet_grid_obj, log_callback),
    )
    btn_reload.pack(side=tk.LEFT, padx=(0, 6))

    btn_highlight: ttk.Button = ttk.Button(
        frm_toolbar,
        text="行範囲ハイライト(0-2)",
        command=partial(_on_highlight_range_click, fws_sheet_grid_obj, log_callback),
    )
    btn_highlight.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear_highlight: ttk.Button = ttk.Button(
        frm_toolbar,
        text="ハイライト解除",
        command=partial(_on_clear_highlight_click, fws_sheet_grid_obj, log_callback),
    )
    btn_clear_highlight.pack(side=tk.LEFT, padx=(0, 6))

    btn_log_data: ttk.Button = ttk.Button(
        frm_toolbar,
        text="現在データをログ出力",
        command=partial(_on_log_data_click, fws_sheet_grid_obj, log_callback),
    )
    btn_log_data.pack(side=tk.LEFT)

    fws_sheet_grid_demo_event_handler_obj: FwsSheetGridDemoEventHandler = (
        FwsSheetGridDemoEventHandler(log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(top_window, (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel)):
        top_window.set_event_handler(fws_sheet_grid_demo_event_handler_obj)

    fws_sheet_grid_obj.set_cells(
        _SAMPLE_CELLS,
        _SAMPLE_COL_WIDTHS,
        _SAMPLE_BORDERS,
        clear_history=True,
    )
#endregion
