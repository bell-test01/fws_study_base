"""
Summary:
    SQLite Viewer テーブル作成ダイアログ用イベントモジュール。
Description:
    新規テーブル作成ダイアログのイベントバインド、ウィンドウサイズ復元/保存、
    およびSQL構築・コールバック実行制御を行います。
ScreenName:
    テーブル作成ダイアログ
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import tkinter as tk
from typing import Any, Callable

from fws_lib.gui.utils import (
    fws_gui_util_dialog,
    fws_gui_util_style,
    fws_gui_util_window,
)

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_apps.tkinter.fws_sqlite_viewer.views.logic import fws_logic_sqlite_viewer_create_table
from fws_apps.tkinter.fws_sqlite_viewer.views.view import fws_view_sqlite_viewer_create_table
#endregion

#region classes
class FwsEventSqliteViewerCreateTable:
    """
    Summary:
        テーブル作成ダイアログのイベントハンドラクラス。
    Description:
        View・Logicを初期化し、入力検証・SQL生成・実行コールバック通知およびウィンドウ終了時ジオメトリ保存を行います。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Widget,
        alias: str,
        on_success_callback: Callable[[str], None],
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ダイアログViewおよびLogicを生成し、テーマ・最前面継承・中央配置ジオメトリを適用してイベントを接続します。
        Args:
            parent: tk.Widget - 親ウィンドウ。
            alias: str - テーブルを作成する対象のDBエイリアス名。
            on_success_callback: Callable[[str], None] - SQL実行時に呼び出すコールバック関数。
        Returns:
            None - 戻り値なし。
        """
        self._alias: str = alias
        """str - 対象データベースエイリアス名"""
        self._on_success_callback: Callable[[str], None] = on_success_callback
        """Callable[[str], None] - SQL実行コールバック関数"""
        self._fws_logic_sqlite_viewer_create_table_obj: (
            fws_logic_sqlite_viewer_create_table.FwsLogicSqliteViewerCreateTable
        ) = fws_logic_sqlite_viewer_create_table.FwsLogicSqliteViewerCreateTable()
        """fws_logic_sqlite_viewer_create_table.FwsLogicSqliteViewerCreateTable - テーブル作成ロジックオブジェクト"""
        self._fws_view_sqlite_viewer_create_table_obj: (
            fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable
        ) = fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable(parent)
        """fws_view_sqlite_viewer_create_table.FwsViewSqliteViewerCreateTable - テーブル作成ビューオブジェクト"""

        self._init_window(parent)
        self._bind_events()
        # 初期表示として空のカラム定義行を1行用意
        self._fws_view_sqlite_viewer_create_table_obj.add_column_row()

    def _init_window(self, parent: tk.Widget) -> None:
        """
        Summary:
            ダイアログウィンドウの表示設定・テーマ・ジオメトリを初期化します。
        Description:
            タイトル設定、テーマ適用、最前面継承、およびセッション保存サイズの中央配置を行います。
        Args:
            parent: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_create_table_obj.title(f"Create New Table [{self._alias}]")
        fws_gui_util_style.apply_widget_theme(self._fws_view_sqlite_viewer_create_table_obj)

        geom: str = fws_const_sqlite_viewer.load_window_geometry(
            fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_CREATE_TABLE,
            "600x500",
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_create_table_obj,
            parent,
            geom,
            600,
            500,
        )

    def _bind_events(self) -> None:
        """
        Summary:
            画面イベントをバインドします。
        Description:
            カラム追加・キャンセル・SQL生成・実行ボタンおよび終了・ウィンドウ破棄イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_create_table_obj.btn_add_column.configure(command=self.btn_add_column_click)
        self._fws_view_sqlite_viewer_create_table_obj.btn_cancel.configure(command=self.btn_cancel_click)
        self._fws_view_sqlite_viewer_create_table_obj.btn_generate_sql.configure(command=self.btn_generate_sql_click)
        self._fws_view_sqlite_viewer_create_table_obj.btn_execute.configure(command=self.btn_execute_click)
        self._fws_view_sqlite_viewer_create_table_obj.protocol("WM_DELETE_WINDOW", self.btn_cancel_click)
        # "+" 指定により既存のDestroyバインドを上書きせず追加登録する
        self._fws_view_sqlite_viewer_create_table_obj.bind("<Destroy>", self._win_create_table_close, "+")
    #endregion

    #region Public Methods
    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_add_column_click(self) -> None:
        """
        Summary:
            カラム追加ボタン押下時の処理を行います。
        Description:
            Viewの add_column_row を呼び出し、新しいカラム入力行を1行追加します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Add Columnボタンをクリック - 新しいカラム定義行が一覧に追加される。
        """
        self._fws_view_sqlite_viewer_create_table_obj.add_column_row()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_generate_sql_click(self) -> None:
        """
        Summary:
            SQL生成ボタン押下時の処理を行います。
        Description:
            入力値をLogic層で検証し、問題があれば警告ダイアログを表示します。
            有効であれば生成された CREATE TABLE 文をプレビュー欄へ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Generate SQLボタンをクリック - 入力検証後にCREATE TABLE文がプレビュー欄へ生成される。
        """
        table_name: str = self._fws_view_sqlite_viewer_create_table_obj.get_table_name()
        columns_data: list[dict[str, Any]] = self._fws_view_sqlite_viewer_create_table_obj.get_columns_data()

        is_valid, sql_text, warn_msg = self._fws_logic_sqlite_viewer_create_table_obj.validate_and_build_sql(
            table_name=table_name,
            alias=self._alias,
            columns_data=columns_data,
        )
        if not is_valid:
            fws_gui_util_dialog.show_warning(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                warn_msg,
                parent=self._fws_view_sqlite_viewer_create_table_obj,
            )
            return

        self._fws_view_sqlite_viewer_create_table_obj.set_preview_sql(sql_text)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_execute_click(self) -> None:
        """
        Summary:
            実行ボタン押下時の処理を行います。
        Description:
            プレビュー欄のSQLが空の場合は警告ダイアログを表示し、
            SQLが生成済みであれば親コールバックへSQLを渡してダイアログを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Executeボタンをクリック - プレビューのSQLが実行されダイアログが閉じる。
        """
        # ユーザーがプレビュー欄で手動微調整したSQLもそのまま実行できるよう、プレビュー欄から直接取得する
        sql_text: str = self._fws_view_sqlite_viewer_create_table_obj.get_preview_sql()
        if not sql_text:
            fws_gui_util_dialog.show_warning(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_WARN_EMPTY_SQL_PREVIEW),
                parent=self._fws_view_sqlite_viewer_create_table_obj,
            )
            return

        self._on_success_callback(sql_text)
        self._fws_view_sqlite_viewer_create_table_obj.destroy()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_cancel_click(self) -> None:
        """
        Summary:
            キャンセルボタン押下時の処理を行います。
        Description:
            テーブル作成ダイアログを破棄して閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Cancelボタンをクリック - テーブル作成ダイアログが閉じる。
        """
        self._fws_view_sqlite_viewer_create_table_obj.destroy()
    #endregion

    #region Private Methods
    def _win_create_table_close(self, event: Any = None) -> None:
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
        # <Destroy> は子孫ウィジェット破棄時にもバブリング発火するため、ダイアログ本体のみを対象とする
        if event is not None and event.widget is not self._fws_view_sqlite_viewer_create_table_obj:
            return
        w: int = self._fws_view_sqlite_viewer_create_table_obj.winfo_width()
        h: int = self._fws_view_sqlite_viewer_create_table_obj.winfo_height()
        # 未描画時の初期サイズ (1x1) によるセッション値上書きを防止
        if w > 1 and h > 1:
            fws_const_sqlite_viewer.save_window_geometry(
                fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_CREATE_TABLE,
                w,
                h,
            )
    #endregion
#endregion
