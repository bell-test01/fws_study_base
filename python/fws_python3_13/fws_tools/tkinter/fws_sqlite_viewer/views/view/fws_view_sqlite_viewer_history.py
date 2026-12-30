"""
Summary:
    SQLite Viewer 実行履歴ダイアログ用ビューモジュール。
Description:
    複数クエリの実行履歴一覧をデータグリッドコンポーネントで表示するダイアログUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_sqlite_viewer.views.view.component import (
    fws_view_component_sqlite_viewer_data_grid,
)
#endregion


#region classes
class FwsViewSqliteViewerHistory(fws_gui_wgt_window.FwsToplevel):
    """
    Summary:
        実行履歴ダイアログのビュークラス。
    Description:
        FwsViewComponentSqliteViewerDataGrid を再利用して Query / Rows の2列を表示し、
        OKボタンおよび閉じる操作を emit_event() で中継します。
    Example:
        fws_view_sqlite_viewer_history_obj = FwsViewSqliteViewerHistory(root)
        # -> <FwsViewSqliteViewerHistory object>
    """

    EVENT_BTN_CLOSE_CLICK: str = "btn_close_click"
    """str - OK（閉じる）ボタン押下イベント名"""

    EVENT_WIN_HISTORY_CLOSE: str = "win_history_close"
    """str - ダイアログ閉じる要求イベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc) -> None:
        """
        Summary:
            実行履歴ダイアログを生成してグリッド構成・イベント接続・テーマ適用を完結させます。
        Description:
            非表示状態でデータグリッドコンポーネント（Query / Rows 列）と OK ボタンを配置し、
            現在テーマを適用します。表示位置・サイズ確定およびモーダル化は Event 層で行います。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_history_obj = FwsViewSqliteViewerHistory(root)
            # -> <FwsViewSqliteViewerHistory object>
        """
        super().__init__(parent)
        self._parent: tk.Misc = parent
        """tk.Misc - 親ウィンドウまたは親ウィジェット"""
        self.fws_view_component_sqlite_viewer_data_grid_obj: (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
        )
        """fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid - 履歴一覧表示用データグリッド"""
        self.btn_close: ttk.Button
        """ttk.Button - ダイアログを閉じるOKボタン"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _init_screen(self) -> None:
        """
        Summary:
            ウィンドウの基本属性と初期非表示状態を設定します。
        Description:
            座標ズレとチラつきを防止するため withdraw() した上で、
            親ウィンドウへの transient 関連付けおよびタイトル設定を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.withdraw()
        self.transient(self._parent.winfo_toplevel())
        self.title("Query Execution History")

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            データグリッドコンポーネントを2列固定構成で配置し、下部に OK ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.fws_view_component_sqlite_viewer_data_grid_obj = (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid(
                self,
                show_title=False,
                enable_cell_copy_on_double_click=True,
            )
        )
        self.fws_view_component_sqlite_viewer_data_grid_obj.configure_columns(
            [
                ("query", "Query", 450, tk.W),
                ("rows", "Rows", 100, tk.E),
            ]
        )
        self.fws_view_component_sqlite_viewer_data_grid_obj.pack(
            fill=tk.BOTH,
            expand=True,
            padx=10,
            pady=10,
        )

        self.btn_close = ttk.Button(self, text="OK")
        self.btn_close.pack(pady=(0, 10))

    def _bind_events(self) -> None:
        """
        Summary:
            OKボタンおよびウィンドウ終了プロトコルを中継専用メソッドへ接続します。
        Description:
            OKボタン押下と WM_DELETE_WINDOW を内部の _on_* メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_close.configure(command=self._on_btn_close_click)
        self.protocol("WM_DELETE_WINDOW", self._on_win_history_close)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_history_rows(self, rows: list[tuple[str, int]]) -> None:
        """
        Summary:
            実行履歴行データをグリッドへ表示します。
        Description:
            整形済み (クエリ文字列, 件数) タプルリストをデータグリッドコンポーネントへ設定します。
        Args:
            rows: list[tuple[str, int]] - (1行化クエリ文字列, 件数) のリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_history_obj.set_history_rows([("SELECT * FROM users", 10)])
            # -> None
        """
        self.fws_view_component_sqlite_viewer_data_grid_obj.set_rows(rows)
    #endregion
    #endregion

    #region Private Methods
    def _on_btn_close_click(self) -> None:
        """
        Summary:
            OKボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_CLOSE_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_CLOSE_CLICK)

    def _on_win_history_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Description:
            EVENT_WIN_HISTORY_CLOSE イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_HISTORY_CLOSE)
    #endregion
#endregion
