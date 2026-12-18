"""
Summary:
    SQLite Viewer レコード挿入ダイアログ用イベントモジュール。
Description:
    新規レコード挿入ダイアログのUIイベント制御、挿入データ構築、コールバック実行、
    およびウィンドウサイズ復元/保存を行います。
ScreenName:
    レコード挿入ダイアログ
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.gui.utils import (
    fws_gui_util_dialog,
    fws_gui_util_style,
    fws_gui_util_window,
)

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_apps.tkinter.fws_sqlite_viewer.views.logic import fws_logic_sqlite_viewer_insert_row
from fws_apps.tkinter.fws_sqlite_viewer.views.view import fws_view_sqlite_viewer_insert_row
#endregion

#region classes
class FwsEventSqliteViewerInsertRow:
    """
    Summary:
        新規レコード挿入ダイアログのイベントハンドラクラス。
    Description:
        View・Logicを初期化し、入力値の収集とINSERTデータ辞書生成、
        コールバック経由での挿入実行およびウィンドウ終了時のジオメトリ保存を行います。
    """

    #region Constructor
    def __init__(
        self,
        parent_view: tk.Widget,
        table_name: str,
        alias: str,
        schema_list: list[dict[str, Any]],
        on_execute_callback: Callable[[str, str, dict[str, Any]], int],
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ダイアログViewおよびLogicを生成し、テーマ・最前面継承・中央配置ジオメトリを適用してイベントを接続します。
        Args:
            parent_view: tk.Widget - 親ウィンドウ。
            table_name: str - 対象のテーブル名。
            alias: str - データベースエイリアス名。
            schema_list: list[dict[str, Any]] - テーブルカラムのスキーマ辞書リスト。
            on_execute_callback: Callable[[str, str, dict[str, Any]], int] - 挿入実行コールバック関数。
        Returns:
            None - 戻り値なし。
        """
        self._table_name: str = table_name
        """str - 対象テーブル名"""
        self._alias: str = alias
        """str - 対象データベースエイリアス名"""
        self._schema_list: list[dict[str, Any]] = schema_list
        """list[dict[str, Any]] - カラムスキーマ情報リスト"""
        self._on_execute_callback: Callable[[str, str, dict[str, Any]], int] = on_execute_callback
        """Callable[[str, str, dict[str, Any]], int] - レコード挿入実行コールバック"""
        self._fws_logic_sqlite_viewer_insert_row_obj: (
            fws_logic_sqlite_viewer_insert_row.FwsLogicSqliteViewerInsertRow
        ) = fws_logic_sqlite_viewer_insert_row.FwsLogicSqliteViewerInsertRow()
        """fws_logic_sqlite_viewer_insert_row.FwsLogicSqliteViewerInsertRow - レコード挿入ロジックオブジェクト"""
        self._fws_view_sqlite_viewer_insert_row_obj: (
            fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow
        ) = fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow(
            parent_view,
            table_name,
            schema_list,
        )
        """fws_view_sqlite_viewer_insert_row.FwsViewSqliteViewerInsertRow - レコード挿入ビューオブジェクト"""

        self._init_window(parent_view)
        self._bind_events()

    def _init_window(self, parent_view: tk.Widget) -> None:
        """
        Summary:
            ダイアログウィンドウの表示設定・テーマ・ジオメトリを初期化します。
        Description:
            テーマ適用、親ウィンドウからの -topmost 継承、およびセッション保存サイズの中央配置を行います。
        Args:
            parent_view: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_style.apply_widget_theme(self._fws_view_sqlite_viewer_insert_row_obj)

        geom: str = fws_const_sqlite_viewer.load_window_geometry(
            fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_INSERT_ROW,
            "400x300",
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_insert_row_obj,
            parent_view,
            geom,
            400,
            300,
        )

    def _bind_events(self) -> None:
        """
        Summary:
            画面イベントをバインドします。
        Description:
            挿入ボタン・キャンセルボタン・閉じるプロトコルおよび破棄イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_insert_row_obj.btn_insert.configure(command=self.btn_insert_click)
        self._fws_view_sqlite_viewer_insert_row_obj.btn_cancel.configure(command=self.btn_cancel_click)
        self._fws_view_sqlite_viewer_insert_row_obj.protocol("WM_DELETE_WINDOW", self.btn_cancel_click)
        # "+" 指定により既存のDestroyバインドを上書きせず追加登録する
        self._fws_view_sqlite_viewer_insert_row_obj.bind("<Destroy>", self._win_insert_row_close, "+")
    #endregion

    #region Public Methods
    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_insert_click(self) -> None:
        """
        Summary:
            挿入ボタン押下時の処理を行います。
        Description:
            全入力欄から値を収集し、Logic層で構築した挿入用辞書をコールバックへ渡してレコード挿入を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Insertボタンをクリック - 入力値でレコードが挿入され、結果通知後にダイアログが閉じる。
        """
        # 1. 全カラムの入力欄から生文字列を収集
        raw_values_dict: dict[str, str] = {}
        for schema in self._schema_list:
            col_name: str = str(schema.get("name", ""))
            ent_val: ttk.Entry = self._fws_view_sqlite_viewer_insert_row_obj.entries[col_name]
            raw_values_dict[col_name] = ent_val.get()

        # 2. スキーマ定義に基づき型変換・空値NULL化済みの挿入データ辞書を構築
        new_row_dict: dict[str, Any] = self._fws_logic_sqlite_viewer_insert_row_obj.build_insert_row_dict(
            self._schema_list,
            raw_values_dict,
        )

        # 3. コールバック経由で挿入実行し、結果件数や例外に応じて通知する
        try:
            inserted_count: int = self._on_execute_callback(
                self._table_name,
                self._alias,
                new_row_dict,
            )
            if inserted_count > 0:
                fws_gui_util_dialog.show_info(
                    fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_DONE),
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_INFO_RECORDS_INSERTED,
                        [inserted_count],
                    ),
                    parent=self._fws_view_sqlite_viewer_insert_row_obj,
                )
                self._fws_view_sqlite_viewer_insert_row_obj.destroy()
            else:
                fws_gui_util_dialog.show_warning(
                    fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                    fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_WARN_NO_RECORDS_INSERTED),
                    parent=self._fws_view_sqlite_viewer_insert_row_obj,
                )
        except Exception as exc:
            fws_gui_util_dialog.show_error(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_ERROR),
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_INSERT_RECORD, str(exc)],
                ),
                parent=self._fws_view_sqlite_viewer_insert_row_obj,
            )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_cancel_click(self) -> None:
        """
        Summary:
            キャンセルボタン押下時の処理を行います。
        Description:
            レコード挿入ダイアログを破棄して閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Cancelボタンをクリックまたは閉じるボタン押下 - ダイアログが閉じる。
        """
        self._fws_view_sqlite_viewer_insert_row_obj.destroy()
    #endregion

    #region Private Methods
    def _win_insert_row_close(self, event: Any = None) -> None:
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
        if event is not None and event.widget is not self._fws_view_sqlite_viewer_insert_row_obj:
            return
        w: int = self._fws_view_sqlite_viewer_insert_row_obj.winfo_width()
        h: int = self._fws_view_sqlite_viewer_insert_row_obj.winfo_height()
        # 未描画時の初期サイズ (1x1) によるセッション値上書きを防止
        if w > 1 and h > 1:
            fws_const_sqlite_viewer.save_window_geometry(
                fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_INSERT_ROW,
                w,
                h,
            )
    #endregion
#endregion
