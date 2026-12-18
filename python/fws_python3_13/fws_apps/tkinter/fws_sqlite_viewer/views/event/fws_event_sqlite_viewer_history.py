"""
Summary:
    SQLite Viewer 実行履歴ダイアログ用イベントモジュール。
Description:
    実行履歴ダイアログのUIイベント制御、履歴データの表示流し込み、およびウィンドウサイズ復元/保存を行います。
ScreenName:
    実行履歴ダイアログ
Attachment:
    なし
Version:
    2.1.0.1
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style, fws_gui_util_window

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_apps.tkinter.fws_sqlite_viewer.views.logic import fws_logic_sqlite_viewer_history
from fws_apps.tkinter.fws_sqlite_viewer.views.view import fws_view_sqlite_viewer_history
#endregion

#region classes
class FwsEventSqliteViewerHistory:
    """
    Summary:
        実行履歴ダイアログのイベントクラス。
    Description:
        View・Logicを初期化し、履歴データの挿入およびダイアログ表示・破棄を制御します。
    """

    #region Constructor
    def __init__(self, parent: tk.Widget) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ダイアログViewおよびLogicを生成し、テーマ・最前面継承・中央配置ジオメトリを適用してイベントを接続します。
        Args:
            parent: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_history_obj: (
            fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory
        ) = fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory(parent)
        """fws_view_sqlite_viewer_history.FwsViewSqliteViewerHistory - 実行履歴ビューオブジェクト"""
        self._fws_logic_sqlite_viewer_history_obj: (
            fws_logic_sqlite_viewer_history.FwsLogicSqliteViewerHistory
        ) = fws_logic_sqlite_viewer_history.FwsLogicSqliteViewerHistory()
        """fws_logic_sqlite_viewer_history.FwsLogicSqliteViewerHistory - 実行履歴ロジックオブジェクト"""

        self._init_window(parent)
        self._bind_events()

    def _init_window(self, parent: tk.Widget) -> None:
        """
        Summary:
            ダイアログウィンドウの表示設定・テーマ・ジオメトリを初期化します。
        Description:
            テーマ適用、親ウィンドウからの -topmost 継承、およびセッション保存サイズの中央配置を行います。
        Args:
            parent: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_style.apply_widget_theme(self._fws_view_sqlite_viewer_history_obj)

        geom: str = fws_const_sqlite_viewer.load_window_geometry(
            fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_HISTORY,
            "600x400",
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_history_obj,
            parent,
            geom,
            600,
            400,
        )

    def _bind_events(self) -> None:
        """
        Summary:
            画面イベントをバインドします。
        Description:
            閉じるボタン・WM_DELETE_WINDOWおよびウィンドウ破棄イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_history_obj.btn_close.configure(command=self.btn_close_click)
        self._fws_view_sqlite_viewer_history_obj.protocol("WM_DELETE_WINDOW", self.btn_close_click)
        self._fws_view_sqlite_viewer_history_obj.bind("<Destroy>", self._win_history_close, "+")
    #endregion

    #region Public Methods
    def show_dialog(self, history: list[tuple[str, int]]) -> None:
        """
        Summary:
            実行履歴データを整形してダイアログのTreeviewへ表示します。
        Description:
            Logic層で1行化およびストライプタグ付けされた履歴データをTreeviewへ順次挿入します。
        Args:
            history: list[tuple[str, int]] - (クエリ文字列, 処理件数) のタプルリスト。
        Returns:
            None - 戻り値なし。
        """
        formatted_history: list[tuple[str, int, str]] = (
            self._fws_logic_sqlite_viewer_history_obj.format_history_for_display(history)
        )
        trv_history: ttk.Treeview = self._fws_view_sqlite_viewer_history_obj.trv_history
        for query_single_line, rows, tag in formatted_history:
            trv_history.insert("", tk.END, values=(query_single_line, rows), tags=(tag,))

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_close_click(self) -> None:
        """
        Summary:
            OKボタン押下時の処理を行います。
        Description:
            実行履歴ダイアログを破棄して閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            OKボタンをクリック - 実行履歴ダイアログが閉じる。
        """
        self.destroy()

    def destroy(self) -> None:
        """
        Summary:
            ダイアログウィンドウを破棄します。
        Description:
            ウィンドウが存在する場合に destroy() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._fws_view_sqlite_viewer_history_obj.winfo_exists():
            self._fws_view_sqlite_viewer_history_obj.destroy()

    def winfo_exists(self) -> bool:
        """
        Summary:
            ダイアログウィンドウが存在するかを返却します。
        Description:
            Viewの winfo_exists() の結果を返却します。
        Args:
            なし
        Returns:
            bool - 存在する場合は True、破棄済みの場合は False。
        """
        return bool(self._fws_view_sqlite_viewer_history_obj.winfo_exists())
    #endregion

    #region Private Methods
    def _win_history_close(self, event: Any = None) -> None:
        """
        Summary:
            ウィンドウ破棄時に表示サイズをセッションへ保存します。
        Description:
            event.widget がダイアログ本体である場合のみ現在の幅・高さを取得して session.json へ保存します。
        Args:
            event: Any - Tkinter Destroy イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        if event is not None and event.widget is not self._fws_view_sqlite_viewer_history_obj:
            return
        w: int = self._fws_view_sqlite_viewer_history_obj.winfo_width()
        h: int = self._fws_view_sqlite_viewer_history_obj.winfo_height()
        if w > 1 and h > 1:
            fws_const_sqlite_viewer.save_window_geometry(
                fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_HISTORY,
                w,
                h,
            )
    #endregion
#endregion
