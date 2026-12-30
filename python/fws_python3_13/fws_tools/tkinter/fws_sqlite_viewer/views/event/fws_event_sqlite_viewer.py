"""
Summary:
    SQLite Viewer メイン画面のイベント制御モジュール。
Description:
    メイン画面ビューおよびビジネスロジックの統合、セッション復元・保存、
    DB接続・アタッチ・デタッチ・新規作成・並び替え、
    スキーマ表示、SQLクエリ実行、インライン編集、コピー通知、Ctrl+Alt+F5 リフレッシュ、
    および各子画面ダイアログの起動・コールバック連携を行います。
ScreenName:
    SQLite Viewer メイン画面
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
import sqlite3
import tkinter as tk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_file
from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_sqlite_viewer.businesses.business import (
    fws_business_sqlite_viewer,
)
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_types_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.event import (
    fws_event_sqlite_viewer_bulk_insert,
    fws_event_sqlite_viewer_create_table,
    fws_event_sqlite_viewer_history,
    fws_event_sqlite_viewer_insert_row,
)
from fws_tools.tkinter.fws_sqlite_viewer.views.view import fws_view_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.views.view.component import (
    fws_view_component_sqlite_viewer_code_editor,
    fws_view_component_sqlite_viewer_data_grid,
    fws_view_component_sqlite_viewer_db_bar,
    fws_view_component_sqlite_viewer_db_tree,
)
#endregion


#region constants
_DB_FILETYPES: tuple[tuple[str, str], ...] = (
    ("SQLite Database", "*.db *.sqlite *.sqlite3"),
    ("All Files", "*.*"),
)
"""tuple[tuple[str, str], ...] - DBファイル選択ダイアログ用拡張子フィルタ"""

_MAX_COPIED_TEXT_DISPLAY_LEN: int = 30
"""int - セルコピー完了通知に表示する最大文字数"""
#endregion


#region classes
class FwsEventSqliteViewer:
    """
    Summary:
        SQLite Viewer メイン画面のイベントハンドラクラス。
    Description:
        FwsViewSqliteViewer と FwsBusinessSqliteViewer を統合し、
        全ユーザー操作イベントを @on_event デコレータで受信して UI 更新・業務処理委譲を行います。
    Example:
        fws_event_sqlite_viewer_obj = FwsEventSqliteViewer()
        # -> <FwsEventSqliteViewer object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メイン画面ビュー・ビジネスロジックを初期化し、イベントハンドラを登録します。
        Description:
            内部保持状態（セッション辞書、DB履歴、タイマーID、直近クエリ情報）を初期化し、
            デコレータ駆動イベントディスパッチの受信先として自身を登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_obj = FwsEventSqliteViewer()
            # -> <FwsEventSqliteViewer object>
        """
        self._fws_view_sqlite_viewer_obj: fws_view_sqlite_viewer.FwsViewSqliteViewer = (
            fws_view_sqlite_viewer.FwsViewSqliteViewer()
        )
        """fws_view_sqlite_viewer.FwsViewSqliteViewer - メイン画面ビューインスタンス"""
        self._fws_business_sqlite_viewer_obj: (
            fws_business_sqlite_viewer.FwsBusinessSqliteViewer
        ) = fws_business_sqlite_viewer.FwsBusinessSqliteViewer()
        """fws_business_sqlite_viewer.FwsBusinessSqliteViewer - 業務ロジックインスタンス"""
        self._fws_event_sqlite_viewer_history_obj: (
            fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory | None
        ) = None
        """fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory | None - 実行履歴ダイアログ保持参照"""
        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - メイン画面セクションのセッション保持辞書"""
        self._db_history: list[str] = []
        """list[str] - 参照DBパス履歴リスト"""
        self._status_timer_id: str | None = None
        """str | None - 一時ステータスメッセージ解除タイマーID"""
        self._last_query_sql: str = ""
        """str - 再クエリ用の最終SELECT文"""
        self._last_query_result: fws_types_sqlite_viewer.QueryExecutionResult | None = None
        """fws_types_sqlite_viewer.QueryExecutionResult | None - 直近のクエリ実行結果辞書"""

        self._fws_view_sqlite_viewer_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッションを復元し、メインウィンドウのイベントループを開始します。
        Description:
            ウィンドウサイズ・制御バー状態・サッシュ位置・DB履歴・
            前回接続DBを復元した後、mainloop() を開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_sqlite_viewer_obj.start()
            # -> セッション復元後にメインウィンドウが表示されイベントループが開始される
        """
        self._load_session()
        self._fws_view_sqlite_viewer_obj.mainloop()

    @fws_gui_wgt_window.on_event(fws_view_sqlite_viewer.FwsViewSqliteViewer.EVENT_WIN_MAIN_CLOSE)
    def win_main_close(self) -> None:
        """
        Summary:
            終了処理（タイマー解除・セッション保存・子画面破棄・DBクローズ・ロガー解放）を行います。
        Description:
            保存処理で例外が発生しても、履歴ダイアログ破棄・DBクローズ・ロガー解放・
            メインウィンドウ破棄を確実に実行して終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メインウィンドウの閉じるボタン押下 - 状態が保存され、リソース解放後にアプリが終了する。
        """
        self._cancel_status_timer()
        try:
            self._save_session()
        finally:
            try:
                self._close_history_dialog()
            finally:
                try:
                    self._fws_business_sqlite_viewer_obj.close()
                finally:
                    try:
                        fws_const_sqlite_viewer.APP_LOGGER.close()
                    finally:
                        try:
                            self._fws_view_sqlite_viewer_obj.destroy()
                        except tk.TclError:
                            pass

    @fws_gui_wgt_window.on_event(
        fws_view_sqlite_viewer.FwsViewSqliteViewer.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に共通マスタ・テーマ・フォント・DBツリー・現在クエリを再読み込みします。
        Description:
            共通マスタキャッシュと定数を再読込して画面テーマ・フォントを更新し、
            DB接続中であればDBツリーと最終SELECTクエリを再実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 キー押下 - 共通マスタ・テーマ・フォントおよび接続中DB情報が再読み込みされる。
        """
        try:
            fws_common_master.initialize(
                fws_const_sqlite_viewer.FWS_APP_PATHS.path_master_common_db,
                fws_const_sqlite_viewer.APP_TOOL_ID,
            )
            fws_const_sqlite_viewer.reload_master_values()
            self._fws_view_sqlite_viewer_obj.refresh_font_and_theme()
            if self._fws_business_sqlite_viewer_obj.is_connected():
                self._refresh_db_tree()
                self._refresh_current_query()
            self._set_status(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_INFO_REFRESHED),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
        except Exception as err:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_REFRESH, str(err)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar.EVENT_CMB_DB_PATH_KEY_PRESS
    )
    def cmb_db_path_key_press(self, db_path: str) -> None:
        """
        Summary:
            DBパス入力欄での Enter キー確定時にメインDB接続を行います。
        Description:
            指定パスのファイル存在を確認し、有効なら接続、無効なら ERROR ステータスを表示します。
        Args:
            db_path: str - 入力されたDBファイルパス文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            DBパスコンボボックスでEnterキー押下 - 指定DBへ接続される。
        """
        self._connect_db_if_valid(db_path)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar.EVENT_CMB_DB_PATH_SELECT
    )
    def cmb_db_path_select(self, db_path: str) -> None:
        """
        Summary:
            DBパス履歴コンボボックス選択時にメインDB接続を行います。
        Description:
            選択パスのファイル存在を確認し、有効なら接続、無効なら ERROR ステータスを表示します。
        Args:
            db_path: str - 選択されたDBファイルパス文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            DBパス履歴ドロップダウンから項目を選択 - 選択DBへ接続される。
        """
        self._connect_db_if_valid(db_path)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar.EVENT_BTN_OPEN_DB_CLICK
    )
    def btn_open_db_click(self) -> None:
        """
        Summary:
            開くボタン押下時にファイル選択ダイアログを表示し、選択されたDBへ接続します。
        Description:
            キャンセルされた場合は何もしません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            開くボタンをクリック - 選択したSQLite DBファイルがメインDBとして開かれる。
        """
        file_path: str = fws_gui_util_dialog.ask_open_file(
            title="Select SQLite Database",
            filetypes=_DB_FILETYPES,
            parent=self._fws_view_sqlite_viewer_obj,
        )
        if file_path:
            self._connect_main_db(file_path)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar.EVENT_BTN_ATTACH_DB_CLICK
    )
    def btn_attach_db_click(self) -> None:
        """
        Summary:
            追加ボタン押下時にファイル選択ダイアログを表示し、DB接続またはアタッチを行います。
        Description:
            未接続状態であればメインDBとして接続し、接続済みであればアタッチを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            追加ボタンをクリック - 未接続時はメインDB接続、接続済み時はアタッチDBとして追加される。
        """
        file_path: str = fws_gui_util_dialog.ask_open_file(
            title="Select SQLite Database to Attach",
            filetypes=_DB_FILETYPES,
            parent=self._fws_view_sqlite_viewer_obj,
        )
        if not file_path:
            return
        if self._fws_business_sqlite_viewer_obj.is_connected():
            self._attach_db(file_path)
        else:
            self._connect_main_db(file_path)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_bar.FwsViewComponentSqliteViewerDbBar.EVENT_BTN_NEW_DB_CLICK
    )
    def btn_new_db_click(self) -> None:
        """
        Summary:
            新規ボタン押下時に保存先を指定させ、空のDBファイルを作成して接続します。
        Description:
            ファイル作成時の OSError を捕捉した場合は ERROR ステータスを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            新規ボタンをクリック - 新規SQLite DBファイルが作成され、メインDBとして開かれる。
        """
        file_path: str = fws_gui_util_dialog.ask_save_as_file(
            title="Create New SQLite Database",
            filetypes=_DB_FILETYPES,
            defaultextension=".db",
            parent=self._fws_view_sqlite_viewer_obj,
        )
        if not file_path:
            return
        try:
            fws_file.create_empty_file(file_path)
        except OSError as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_CREATE, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return
        self._connect_main_db(file_path)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree.EVENT_TRV_DB_TREE_SELECT
    )
    def trv_db_tree_select(self, item_id: str) -> None:
        """
        Summary:
            DBツリー選択変更時に該当テーブル・ビューのスキーマ詳細を表示します。
        Description:
            DBノードやフォルダノード選択時はスキーマ一覧をクリアして既定見出しへ戻します。
        Args:
            item_id: str - 選択された Treeview ノード ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            DBツリーのノードを選択 - テーブル／ビュー選択時はスキーマ詳細が表示される。
        """
        fws_view_component_sqlite_viewer_db_tree_obj: (
            fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree
        ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_tree_obj
        fws_view_component_sqlite_viewer_schema_grid_obj: (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
        ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_schema_grid_obj
        info: dict[str, Any] = fws_view_component_sqlite_viewer_db_tree_obj.get_item_info(item_id)
        values: tuple[Any, ...] = info["values"]
        if not values:
            fws_view_component_sqlite_viewer_schema_grid_obj.clear(clear_columns=False)
            fws_view_component_sqlite_viewer_schema_grid_obj.set_title("Schema Details")
            return

        alias: str = str(values[0])
        table_name: str = str(values[1])
        try:
            schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] = (
                self._fws_business_sqlite_viewer_obj.get_table_schema(table_name, alias)
            )
        except (sqlite3.Error, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_READ_TABLE, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        rows: list[tuple[Any, ...]] = [
            (
                col["name"],
                col["type_name"],
                "PK" if col["pk"] > 0 else "",
                "YES" if col["notnull"] > 0 else "NO",
            )
            for col in schema_list
        ]
        fws_view_component_sqlite_viewer_schema_grid_obj.set_title(
            f"Schema Details - {alias}.{table_name}"
        )
        fws_view_component_sqlite_viewer_schema_grid_obj.set_rows(rows)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree.EVENT_TRV_DB_TREE_DOUBLE_CLICK
    )
    def trv_db_tree_double_click(self, item_id: str) -> None:
        """
        Summary:
            DBツリーノードのダブルクリック時に修飾名またはノード名をクリップボードへコピーします。
        Description:
            テーブル・ビューノードは "alias.table_name"、それ以外はノード表示テキストをコピーします。
        Args:
            item_id: str - ダブルクリックされた Treeview ノード ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            DBツリーノードをダブルクリック - 対象名称がクリップボードへコピーされ通知される。
        """
        info: dict[str, Any] = (
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_tree_obj.get_item_info(
                item_id
            )
        )
        values: tuple[Any, ...] = info["values"]
        copy_text: str = f"{values[0]}.{values[1]}" if values else str(info["text"])
        self._copy_text_to_clipboard(copy_text)
        self._notify_copied_text(copy_text)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree.EVENT_TRV_DB_TREE_RIGHT_CLICK
    )
    def trv_db_tree_right_click(self, item_id: str, x_root: int, y_root: int) -> None:
        """
        Summary:
            DBツリー右クリック時にノード種別に応じたコンテキストメニューを表示します。
        Description:
            DBルートノードでは Refresh / Detach / Create New Table を有効化し、
            テーブルノードでは Select Top 500 / Generate Recreate Script / Bulk Insert を有効化します。
        Args:
            item_id: str - 右クリックされた Treeview ノード ID。
            x_root: int - メニュー表示先のスクリーン X 座標。
            y_root: int - メニュー表示先のスクリーン Y 座標。
        Returns:
            None - 戻り値なし。
        UserAction:
            DBルートまたはテーブルノードを右クリック - 操作に応じたコンテキストメニューが表示される。
        """
        fws_view_component_sqlite_viewer_db_tree_obj: (
            fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree
        ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_tree_obj
        info: dict[str, Any] = fws_view_component_sqlite_viewer_db_tree_obj.get_item_info(item_id)
        is_db_root: bool = info["parent_id"] == ""
        is_table_node: bool = item_id.startswith("tbl_")
        if not is_db_root and not is_table_node:
            return

        actions: list[tuple[str, str, bool] | None] = [
            ("refresh", "Refresh", is_db_root),
            ("detach", "Detach Database", is_db_root),
            ("create_table", "Create New Table", is_db_root),
            None,
            ("select_top_500", "Select Top 500 Rows", is_table_node),
            ("recreate_script", "Generate Recreate Script", is_table_node),
            ("bulk_insert", "Bulk Insert (Import)", is_table_node),
        ]
        fws_view_component_sqlite_viewer_db_tree_obj.show_context_menu(
            x_root,
            y_root,
            item_id,
            actions,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree.EVENT_TRV_DB_TREE_REORDER
    )
    def trv_db_tree_reorder(self, ordered_aliases: list[str]) -> None:
        """
        Summary:
            DBツリー上のアタッチDB並び替え確定時に順序を反映・永続化します。
        Description:
            Business 層の表示順リストを更新し、接続DB一覧をセッション JSON へ即保存します。
        Args:
            ordered_aliases: list[str] - 並び替え後のルートノードエイリアスリスト。
        Returns:
            None - 戻り値なし。
        UserAction:
            アタッチ済みDBノードをドラッグ&ドロップ - 表示順が更新されセッションへ保存される。
        """
        self._fws_business_sqlite_viewer_obj.reorder_attached_dbs(ordered_aliases)
        self._save_connected_dbs_to_session()

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_db_tree.FwsViewComponentSqliteViewerDbTree.EVENT_MNU_DB_TREE_ACTION
    )
    def mnu_db_tree_action(self, action_key: str, item_id: str) -> None:
        """
        Summary:
            DBツリーのコンテキストメニュー操作を実行します。
        Description:
            Refresh・Detach・Create Table・Select Top 500・再作成スクリプト生成・
            バルクインサート起動の各アクションへ振り分けます。
        Args:
            action_key: str - 選択されたアクション識別キー。
            item_id: str - 対象ツリーノード ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            DBツリーコンテキストメニュー項目をクリック - 該当するDB・テーブル操作が実行される。
        """
        info: dict[str, Any] = (
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_tree_obj.get_item_info(
                item_id
            )
        )
        if action_key == "refresh":
            self._refresh_db_tree()
            return
        if action_key == "detach":
            self._detach_db(str(info["text"]))
            return
        if action_key == "create_table":
            fws_event_sqlite_viewer_create_table.FwsEventSqliteViewerCreateTable(
                self._fws_view_sqlite_viewer_obj,
                str(info["text"]),
                self._on_create_table_execute_sql,
            )
            return

        values: tuple[Any, ...] = info["values"]
        if len(values) < 2:
            return
        alias: str = str(values[0])
        table_name: str = str(values[1])

        if action_key == "select_top_500":
            sql: str = self._fws_business_sqlite_viewer_obj.generate_select_top_500_sql(
                table_name,
                alias,
            )
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_code_editor_obj.append_text(
                sql
            )
            self._execute_sql(sql)
        elif action_key == "recreate_script":
            self._generate_recreate_script(table_name, alias)
        elif action_key == "bulk_insert":
            fws_event_sqlite_viewer_bulk_insert.FwsEventSqliteViewerBulkInsert(
                self._fws_view_sqlite_viewer_obj,
                table_name,
                alias,
                self._on_bulk_insert_execute,
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_LBL_GRID_TITLE_DOUBLE_CLICK,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_SCHEMA,
    )
    def lbl_schema_grid_title_double_click(self, title_text: str) -> None:
        """
        Summary:
            スキーマ詳細見出しのダブルクリック時に表示中テーブル修飾名をコピーします。
        Description:
            見出し文字列に " - " が含まれている場合のみ、その後ろの修飾名をコピーして通知します。
        Args:
            title_text: str - 見出しラベルの現在文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            Schema Details見出しをダブルクリック - 修飾テーブル名がクリップボードへコピーされる。
        """
        if " - " not in title_text:
            return
        target_text: str = title_text.split(" - ", 1)[1]
        self._copy_text_to_clipboard(target_text)
        self._notify_copied_text(target_text)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_TRV_GRID_COPY,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_SCHEMA,
    )
    def trv_schema_grid_copy(self, row_count: int, include_header: bool) -> None:
        """
        Summary:
            スキーマ詳細グリッドでの行コピー完了通知をステータスバーへ一時表示します。
        Description:
            コピーされた行数およびヘッダー有無に応じた完了メッセージを表示します。
        Args:
            row_count: int - コピーされた行数。
            include_header: bool - ヘッダー行を含むコピーかどうか。
        Returns:
            None - 戻り値なし。
        UserAction:
            スキーマ詳細でCtrl+C / Ctrl+Shift+C - コピー件数がステータスバーへ一時表示される。
        """
        self._notify_copied_rows(row_count, include_header)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_TRV_GRID_CELL_COPY,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_SCHEMA,
    )
    def trv_schema_grid_cell_copy(self, cell_value: str) -> None:
        """
        Summary:
            スキーマ詳細セルダブルクリックコピー完了通知をステータスバーへ一時表示します。
        Description:
            30文字を超える場合は先頭27文字 + "..." へ省略して通知します。
        Args:
            cell_value: str - コピーされたセル値文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            スキーマ詳細セルをダブルクリック - セル値がコピーされステータスバーへ通知される。
        """
        display_text: str = (
            f"{cell_value[:_MAX_COPIED_TEXT_DISPLAY_LEN - 3]}..."
            if len(cell_value) > _MAX_COPIED_TEXT_DISPLAY_LEN
            else cell_value
        )
        self._notify_copied_text(display_text)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_code_editor.FwsViewComponentSqliteViewerCodeEditor.EVENT_BTN_EDITOR_RUN_CLICK
    )
    def btn_editor_run_click(self) -> None:
        """
        Summary:
            SQL実行ボタン押下または Ctrl+Alt+X 押下時にエディタ対象SQLを実行します。
        Description:
            選択範囲優先（未選択時は全文）のSQL文字列を取得して実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Run QueryボタンクリックまたはCtrl+Alt+X - エディタのSQLが実行され結果が表示される。
        """
        sql: str = (
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_code_editor_obj.get_target_text()
        )
        self._execute_sql(sql)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_TRV_GRID_COPY,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_RESULT,
    )
    def trv_result_grid_copy(self, row_count: int, include_header: bool) -> None:
        """
        Summary:
            クエリ結果グリッドでの行コピー完了通知をステータスバーへ一時表示します。
        Description:
            コピーされた行数およびヘッダー有無に応じた完了メッセージを表示します。
        Args:
            row_count: int - コピーされた行数。
            include_header: bool - ヘッダー行を含むコピーかどうか。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果でCtrl+C / Ctrl+Shift+C - コピー件数がステータスバーへ一時表示される。
        """
        self._notify_copied_rows(row_count, include_header)

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_TRV_GRID_CELL_EDIT_REQUEST,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_RESULT,
    )
    def trv_result_grid_cell_edit_request(
        self,
        item_id: str,
        row_index: int,
        column_id: str,
        col_index: int,
    ) -> None:
        """
        Summary:
            クエリ結果セルのダブルクリック時に編集可否を判定し、インラインエディタを開きます。
        Description:
            単一テーブルのSELECT結果であり、かつ行・列インデックスが範囲内の場合のみ
            インライン編集ポップアップを表示します。
        Args:
            item_id: str - 編集対象の行 ID。
            row_index: int - 結果セット内の0始まり行インデックス。
            column_id: str - Treeview の列 ID（例: "#1"）。
            col_index: int - 結果セット内の0始まり列インデックス。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果セルをダブルクリック - 編集可能ならセル上にインライン編集枠が表示される。
        """
        target_info: tuple[str, str] | None = self._extract_editable_table_target()
        if target_info is None or self._last_query_result is None:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_CANNOT_EDIT_NO_TABLE
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
            return

        columns: list[str] = self._last_query_result["columns"]
        rows: list[tuple[Any, ...]] = self._last_query_result["rows"]
        if not (0 <= row_index < len(rows) and 0 <= col_index < len(columns)):
            return

        alias, table_name = target_info
        full_table_name: str = f"{alias}.{table_name}" if alias != "main" else table_name
        original_tuple: tuple[Any, ...] = rows[row_index]
        raw_value: Any = original_tuple[col_index]
        initial_text: str = "" if raw_value is None else str(raw_value)
        context_data: dict[str, Any] = {
            "table_name": full_table_name,
            "original_tuple": original_tuple,
            "columns": columns,
            "target_col_name": columns[col_index],
        }
        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_result_grid_obj.open_inline_editor(
            item_id=item_id,
            column_id=column_id,
            initial_text=initial_text,
            font_size=self._fws_view_sqlite_viewer_obj.fws_window_control_bar_obj.get_font_size(),
            context_data=context_data,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_TRV_GRID_CELL_COMMIT,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_RESULT,
    )
    def trv_result_grid_cell_commit(
        self,
        _item_id: str,
        new_value: str,
        context_data: dict[str, Any],
    ) -> None:
        """
        Summary:
            インライン編集確定時にレコードを更新し、選択状態を維持して再クエリします。
        Description:
            更新成功時は選択状態とフォーカスを退避した上で再クエリ・復元を行い、
            0件更新時は WARNING、例外発生時は ERROR ステータスを表示します。
        Args:
            _item_id: str - 編集対象の行 ID（未使用）。
            new_value: str - 確定された新しいセル文字列。
            context_data: dict[str, Any] - 編集開始時に渡したテーブル・元行情報辞書。
        Returns:
            None - 戻り値なし。
        UserAction:
            インライン編集枠でEnter押下 - レコードが更新され、一覧が選択維持で再表示される。
        """
        old_row_dict: dict[str, Any] = dict(
            zip(context_data["columns"], context_data["original_tuple"])
        )
        try:
            updated_count: int = self._fws_business_sqlite_viewer_obj.update_record(
                table_name=str(context_data["table_name"]),
                target_col=str(context_data["target_col_name"]),
                new_value=new_value,
                old_row_dict=old_row_dict,
            )
        except (sqlite3.Error, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_UPDATE_RECORD, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        if updated_count > 0:
            fws_view_component_sqlite_viewer_result_grid_obj: (
                fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
            ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_result_grid_obj
            selected_indices, focus_index = (
                fws_view_component_sqlite_viewer_result_grid_obj.get_selection_state()
            )
            self._refresh_current_query()
            fws_view_component_sqlite_viewer_result_grid_obj.restore_selection_state(
                selected_indices,
                focus_index,
            )
            # 再クエリ完了メッセージを上書きし、レコード更新成功を明確に通知する
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_RECORDS_UPDATED,
                    [updated_count],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
        else:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_NO_RECORDS_UPDATED
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_TRV_GRID_RIGHT_CLICK,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_RESULT,
    )
    def trv_result_grid_right_click(self, x_root: int, y_root: int) -> None:
        """
        Summary:
            クエリ結果グリッド右クリック時に新規レコード挿入メニューを表示します。
        Description:
            直近クエリが成功している場合のみ表示し、単一テーブル特定不可時は非活性とします。
        Args:
            x_root: int - メニュー表示先のスクリーン X 座標。
            y_root: int - メニュー表示先のスクリーン Y 座標。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果グリッドを右クリック - Insert New Row を含むメニューが表示される。
        """
        if self._last_query_result is None or not self._last_query_result["is_success"]:
            return
        is_enabled: bool = self._extract_editable_table_target() is not None
        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_result_grid_obj.show_context_menu(
            x_root,
            y_root,
            [("insert_row", "Insert New Row", is_enabled)],
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid.EVENT_MNU_GRID_ACTION,
        scope=fws_view_sqlite_viewer.FwsViewSqliteViewer.SCOPE_RESULT,
    )
    def mnu_result_grid_action(self, action_key: str) -> None:
        """
        Summary:
            クエリ結果グリッドのコンテキストメニュー操作を実行します。
        Description:
            "insert_row" 選択時に対象テーブルのスキーマを取得し、レコード挿入ダイアログを起動します。
        Args:
            action_key: str - 選択されたアクション識別キー。
        Returns:
            None - 戻り値なし。
        UserAction:
            Insert New Row をクリック - 対象テーブルの新規レコード挿入ダイアログが開く。
        """
        if action_key != "insert_row":
            return
        target_info: tuple[str, str] | None = self._extract_editable_table_target()
        if target_info is None:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_CANNOT_INSERT_NO_TABLE
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
            return

        alias, table_name = target_info
        try:
            schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] = (
                self._fws_business_sqlite_viewer_obj.get_table_schema(table_name, alias)
            )
        except (sqlite3.Error, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_READ_TABLE, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        if not schema_list:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_WARN_NO_TABLE_SCHEMA
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
            return

        fws_event_sqlite_viewer_insert_row.FwsEventSqliteViewerInsertRow(
            self._fws_view_sqlite_viewer_obj,
            table_name,
            alias,
            schema_list,
            self._on_insert_row_execute,
        )
    #endregion

    #region Private Methods
    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON からメイン画面のレイアウト・設定・接続DB状態を復元します。
        Description:
            ウィンドウサイズ、制御バー状態、3分割サッシュ位置、
            DB履歴、および前回接続していたメインDB・アタッチDBを順に復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = fws_json.load_json_section(
            fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
            fws_const_sqlite_viewer.SESSION_SECTION_MAIN,
        )
        self._fws_view_sqlite_viewer_obj.set_window_size(
            self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH),
            self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT),
        )
        self._fws_view_sqlite_viewer_obj.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_DARK_MODE),
            topmost=self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_TOPMOST),
            alpha=self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_ALPHA),
            font_size=self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_FONT_SIZE),
        )

        # 分割ペイン3箇所のサッシュ位置復元（未保存時は共通マスタの初期比率を使用）
        sash_main: Any = self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_SASH_MAIN)
        self._fws_view_sqlite_viewer_obj.pw_main.set_sash_positions(
            sash_main if sash_main else (fws_const_sqlite_viewer.DEFAULT_SASH_MAIN_RATIO,)
        )
        sash_left: Any = self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_SASH_LEFT)
        self._fws_view_sqlite_viewer_obj.pw_left.set_sash_positions(
            sash_left if sash_left else (fws_const_sqlite_viewer.DEFAULT_SASH_LEFT_RATIO,)
        )
        sash_right: Any = self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_SASH_RIGHT)
        self._fws_view_sqlite_viewer_obj.pw_right.set_sash_positions(
            sash_right if sash_right else (fws_const_sqlite_viewer.DEFAULT_SASH_RIGHT_RATIO,)
        )

        # DBパス履歴の復元
        raw_history: Any = self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_DB_HISTORY)
        if isinstance(raw_history, list):
            self._db_history = list(
                dict.fromkeys(
                    path for path in raw_history if isinstance(path, str) and path
                )
            )[: fws_const_sqlite_viewer.MAX_DB_HISTORY_COUNT]
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_bar_obj.set_db_history(
                self._db_history
            )

        # 前回接続メインDBとアタッチ済みDBの復元
        main_db: Any = self._session_data.get(fws_const_sqlite_viewer.SESSION_KEY_MAIN_DB)
        if isinstance(main_db, str) and main_db and fws_file.is_file(main_db):
            self._connect_main_db(main_db)
            attached_dbs: Any = self._session_data.get(
                fws_const_sqlite_viewer.SESSION_KEY_ATTACHED_DBS
            )
            if isinstance(attached_dbs, list):
                for entry in attached_dbs:
                    if not isinstance(entry, dict):
                        continue
                    attached_path: Any = entry.get("path")
                    attached_alias: Any = entry.get("alias")
                    if (
                        isinstance(attached_path, str)
                        and attached_path
                        and fws_file.is_file(attached_path)
                    ):
                        alias_arg: str | None = (
                            attached_alias
                            if isinstance(attached_alias, str) and attached_alias
                            else None
                        )
                        self._attach_db(attached_path, alias=alias_arg)

    def _save_session(self) -> None:
        """
        Summary:
            現在のメイン画面状態一式をセッション JSON へアトミック保存します。
        Description:
            通常ウィンドウサイズ、制御バー状態、3つのサッシュ位置、
            DB履歴、および現在接続中のメインDB・アタッチDBを保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = (
            self._fws_view_sqlite_viewer_obj.get_normal_window_size()
        )
        if normal_size is not None:
            (
                self._session_data[fws_const_sqlite_viewer.SESSION_KEY_WINDOW_WIDTH],
                self._session_data[fws_const_sqlite_viewer.SESSION_KEY_WINDOW_HEIGHT],
            ) = normal_size

        control_state: dict[str, Any] = (
            self._fws_view_sqlite_viewer_obj.fws_window_control_bar_obj.get_state()
        )
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_TOPMOST] = control_state["topmost"]
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_ALPHA] = control_state["alpha"]
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_DARK_MODE] = control_state["dark_mode"]
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_FONT_SIZE] = control_state[
            "font_size"
        ]

        # 未描画・非表示時の空リストや 0・負値で前回有効なサッシュ位置を上書きしないよう全正数時のみ保存する
        sash_main: list[int] = self._fws_view_sqlite_viewer_obj.pw_main.get_sash_positions()
        if sash_main and all(pos > 0 for pos in sash_main):
            self._session_data[fws_const_sqlite_viewer.SESSION_KEY_SASH_MAIN] = sash_main
        sash_left: list[int] = self._fws_view_sqlite_viewer_obj.pw_left.get_sash_positions()
        if sash_left and all(pos > 0 for pos in sash_left):
            self._session_data[fws_const_sqlite_viewer.SESSION_KEY_SASH_LEFT] = sash_left
        sash_right: list[int] = self._fws_view_sqlite_viewer_obj.pw_right.get_sash_positions()
        if sash_right and all(pos > 0 for pos in sash_right):
            self._session_data[fws_const_sqlite_viewer.SESSION_KEY_SASH_RIGHT] = sash_right

        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_DB_HISTORY] = self._db_history
        main_db, attached_dbs = (
            self._fws_business_sqlite_viewer_obj.get_connected_session_snapshot()
        )
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_MAIN_DB] = main_db
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_ATTACHED_DBS] = attached_dbs

        fws_json.save_json_section(
            fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
            fws_const_sqlite_viewer.SESSION_SECTION_MAIN,
            self._session_data,
        )

    def _save_connected_dbs_to_session(self) -> None:
        """
        Summary:
            接続中メインDB・アタッチDB順序のみをセッション JSON へ即時反映保存します。
        Description:
            ツリーD&D並び替え直後など、アプリ終了前でも順序変更を永続化したい場面で利用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        main_db, attached_dbs = (
            self._fws_business_sqlite_viewer_obj.get_connected_session_snapshot()
        )
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_MAIN_DB] = main_db
        self._session_data[fws_const_sqlite_viewer.SESSION_KEY_ATTACHED_DBS] = attached_dbs
        fws_json.save_json_section(
            fws_const_sqlite_viewer.FWS_APP_PATHS.path_app_session_file,
            fws_const_sqlite_viewer.SESSION_SECTION_MAIN,
            self._session_data,
        )

    def _connect_db_if_valid(self, db_path: str) -> None:
        """
        Summary:
            指定パスのファイル存在を検証した上でメインDBへ接続します。
        Description:
            空文字または存在しないファイルパスの場合は ERROR ステータスを表示して処理を中断します。
        Args:
            db_path: str - 検証および接続対象のDBファイルパス。
        Returns:
            None - 戻り値なし。
        """
        if not db_path or not fws_file.is_file(db_path):
            self._set_status(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_ERR_INVALID_DB_PATH),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return
        self._connect_main_db(db_path)

    def _connect_main_db(self, db_path: str) -> None:
        """
        Summary:
            指定パスをメインDBとして接続し、履歴・ツリー・結果表示を初期化更新します。
        Description:
            接続失敗時は ERROR ステータスを表示して中断し、成功時はパス入力欄・履歴・
            DBツリーを更新した上でスキーマ詳細・結果グリッドおよび直近クエリ状態をクリアします。
        Args:
            db_path: str - 接続先のSQLite DBファイルパス。
        Returns:
            None - 戻り値なし。
        """
        try:
            self._fws_business_sqlite_viewer_obj.connect(db_path)
        except (sqlite3.Error, OSError, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_CONNECT, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_bar_obj.set_db_path(
            db_path
        )
        self._record_db_history(db_path)
        self._refresh_db_tree()

        fws_view_component_sqlite_viewer_schema_grid_obj: (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
        ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_schema_grid_obj
        fws_view_component_sqlite_viewer_schema_grid_obj.clear(clear_columns=False)
        fws_view_component_sqlite_viewer_schema_grid_obj.set_title("Schema Details")
        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_result_grid_obj.clear(
            clear_columns=True
        )
        self._last_query_sql = ""
        self._last_query_result = None

        self._set_status(
            fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_INFO_DB_CONNECTED,
                [db_path],
            ),
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _attach_db(self, db_path: str, alias: str | None = None) -> None:
        """
        Summary:
            指定パスのデータベースをアタッチし、ツリーおよびステータスを更新します。
        Description:
            Business 層経由でアタッチを実行し、失敗時は ERROR ステータスを表示して中断します。
        Args:
            db_path: str - アタッチ対象のSQLite DBファイルパス。
            alias: str | None - 明示指定するエイリアス名（自動決定時は None）。
        Returns:
            None - 戻り値なし。
        """
        try:
            used_alias: str = self._fws_business_sqlite_viewer_obj.attach_db(db_path, alias=alias)
        except (sqlite3.Error, OSError, ValueError, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_ATTACH, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        self._refresh_db_tree()
        self._set_status(
            fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_INFO_DB_ATTACHED,
                [db_path, used_alias],
            ),
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _detach_db(self, alias: str) -> None:
        """
        Summary:
            指定エイリアスのデータベースをデタッチまたはクローズして画面を更新します。
        Description:
            main の場合はスキーマ・結果・DBパス入力欄・直近クエリ状態をクリアし、
            アタッチDBの場合はツリー更新とデタッチ完了ステータス表示を行います。
        Args:
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        try:
            self._fws_business_sqlite_viewer_obj.detach_db(alias)
        except (sqlite3.Error, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_DETACH, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        self._refresh_db_tree()
        if alias == "main":
            fws_view_component_sqlite_viewer_schema_grid_obj: (
                fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
            ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_schema_grid_obj
            fws_view_component_sqlite_viewer_schema_grid_obj.clear(clear_columns=False)
            fws_view_component_sqlite_viewer_schema_grid_obj.set_title("Schema Details")
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_result_grid_obj.clear(
                clear_columns=True
            )
            self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_bar_obj.set_db_path(
                ""
            )
            self._last_query_sql = ""
            self._last_query_result = None
            self._set_status(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_INFO_DB_CLOSED),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
        else:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_DB_DETACHED,
                    [alias],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )

    def _record_db_history(self, db_path: str) -> None:
        """
        Summary:
            渡されたDBパス文字列を重複除去の上で履歴先頭へ追加し、コンボボックスへ反映します。
        Description:
            最大保持件数（MAX_DB_HISTORY_COUNT）で切り詰め、DBバーの履歴ドロップダウンを更新します。
        Args:
            db_path: str - 履歴へ記録するDBパス文字列。
        Returns:
            None - 戻り値なし。
        """
        if not db_path:
            return
        self._db_history = [db_path] + [path for path in self._db_history if path != db_path]
        self._db_history = self._db_history[: fws_const_sqlite_viewer.MAX_DB_HISTORY_COUNT]
        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_bar_obj.set_db_history(
            self._db_history
        )

    def _refresh_db_tree(self) -> None:
        """
        Summary:
            現在の接続状態からDBツリーを再取得して描画を更新します。
        Description:
            取得失敗時は ERROR ステータスを表示し、成功時はツリー部品へ階層辞書を引き渡します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        try:
            tables: dict[str, fws_types_sqlite_viewer.TablesAndViewsEntry] = (
                self._fws_business_sqlite_viewer_obj.get_tables()
            )
        except (sqlite3.Error, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_READ_TABLE, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        # TypedDict をツリー部品が受け取る汎用 dict[str, dict[str, list[str]]] 形式で引き渡す
        tree_data: dict[str, dict[str, list[str]]] = {
            alias: {"Tables": entry["Tables"], "Views": entry["Views"]}
            for alias, entry in tables.items()
        }
        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_db_tree_obj.set_tree_data(
            tree_data
        )

    def _generate_recreate_script(self, table_name: str, alias: str) -> None:
        """
        Summary:
            対象テーブルの再作成スクリプトを生成し、コードエディタ末尾へ追記します。
        Description:
            生成失敗または空結果時は ERROR ステータスを表示し、成功時はエディタ末尾追記後に完了通知を行います。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        try:
            script: str = self._fws_business_sqlite_viewer_obj.generate_recreate_script(
                table_name,
                alias,
            )
        except (sqlite3.Error, RuntimeError) as exc:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_GENERATE_SQL, str(exc)],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        if not script:
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_RECREATE_SCRIPT_FAILED,
                    [table_name],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_code_editor_obj.append_text(
            script
        )
        self._set_status(
            fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_INFO_RECREATE_SCRIPT_GENERATED,
                [table_name],
            ),
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _execute_sql(self, sql: str, is_refresh: bool = False) -> None:
        """
        Summary:
            指定されたSQLを実行し、結果グリッド・ステータスバー・DBツリーを更新します。
        Description:
            複数文実行時（リフレッシュ以外）は実行履歴ダイアログを表示します。
        Args:
            sql: str - 実行するSQL文字列。
            is_refresh: bool - 内部再クエリ呼び出しの場合は True。既定値は False。
        Returns:
            None - 戻り値なし。
        """
        if not sql.strip():
            self._set_status(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_ERR_EMPTY_QUERY),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        result: fws_types_sqlite_viewer.QueryExecutionResult = (
            self._fws_business_sqlite_viewer_obj.execute_query(sql)
        )
        self._last_query_result = result
        fws_view_component_sqlite_viewer_result_grid_obj: (
            fws_view_component_sqlite_viewer_data_grid.FwsViewComponentSqliteViewerDataGrid
        ) = self._fws_view_sqlite_viewer_obj.fws_view_component_sqlite_viewer_result_grid_obj

        if not result["is_success"]:
            if not is_refresh:
                fws_view_component_sqlite_viewer_result_grid_obj.clear(clear_columns=True)
                self._last_query_sql = ""
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_RUN_QUERY, result["error_message"] or ""],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            return

        exec_ms_str: str = f"{result['execution_time_ms']:.2f}"
        if result["columns"]:
            self._last_query_sql = result["executed_select_sql"]
            fws_view_component_sqlite_viewer_result_grid_obj.set_dynamic_result(
                result["columns"],
                result["rows"],
            )
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_QUERY_SELECT_DONE,
                    [result["rowcount"], exec_ms_str],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
        else:
            if not is_refresh:
                fws_view_component_sqlite_viewer_result_grid_obj.clear(clear_columns=True)
                self._last_query_sql = ""
            self._set_status(
                fws_common_master.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_QUERY_EXEC_DONE,
                    [result["rowcount"], exec_ms_str],
                ),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
            self._refresh_db_tree()

        if not is_refresh and len(result["execution_history"]) > 1:
            self._close_history_dialog()
            self._fws_event_sqlite_viewer_history_obj = (
                fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory(
                    self._fws_view_sqlite_viewer_obj,
                    result["execution_history"],
                )
            )

    def _refresh_current_query(self) -> None:
        """
        Summary:
            保持している最終SELECT文を再クエリして結果グリッドを更新します。
        Description:
            最終SELECT文が保持されている場合のみ is_refresh=True で _execute_sql() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._last_query_sql:
            self._execute_sql(self._last_query_sql, is_refresh=True)

    def _extract_editable_table_target(self) -> tuple[str, str] | None:
        """
        Summary:
            直近の成功SELECT結果から編集・挿入可能な単一テーブルの (alias, table_name) を抽出します。
        Description:
            直近クエリが成功しており実行SELECT文が存在する場合のみ Business 層へ解析を委譲します。
        Args:
            なし
        Returns:
            tuple[str, str] | None - 抽出成功時は (alias, table_name)、不可時は None。
        """
        if self._last_query_result is None or not self._last_query_result["is_success"]:
            return None
        executed_sql: str = self._last_query_result["executed_select_sql"]
        if not executed_sql:
            return None
        return self._fws_business_sqlite_viewer_obj.extract_table_name_from_sql(executed_sql)

    def _on_create_table_execute_sql(self, sql: str) -> tuple[bool, str]:
        """
        Summary:
            テーブル作成ダイアログからのSQL実行コールバックを処理します。
        Description:
            失敗時は (False, エラーメッセージ) を返却し、成功時はDBツリーを更新して
            (True, "") を返却します。メッセージダイアログ表示は子画面側（parent=子画面）へ委譲します。
        Args:
            sql: str - 実行する CREATE TABLE 文。
        Returns:
            tuple[bool, str] - (成功フラグ, 失敗時エラーメッセージ)。
        """
        result: fws_types_sqlite_viewer.QueryExecutionResult = (
            self._fws_business_sqlite_viewer_obj.execute_query(sql)
        )
        if not result["is_success"]:
            return (False, str(result["error_message"] or ""))

        self._refresh_db_tree()
        return (True, "")

    def _on_bulk_insert_execute(
        self,
        table_name: str,
        alias: str,
        data: str,
        is_file: bool,
        delimiter: str,
        has_header: bool,
    ) -> int:
        """
        Summary:
            バルクインサートダイアログからの実行コールバックを処理します。
        Description:
            例外は子画面 Event 側で捕捉表示させるためそのまま伝播させ、
            実行後に該当テーブルを表示中であれば再クエリします。
        Args:
            table_name: str - 挿入先のテーブル名。
            alias: str - 対象データベースエイリアス名。
            data: str - ファイルパスまたは生データ文字列。
            is_file: bool - ファイル入力モードかどうか。
            delimiter: str - 区切り文字。
            has_header: bool - ヘッダー行有無フラグ。
        Returns:
            int - 挿入された行数。
        """
        inserted_count: int = self._fws_business_sqlite_viewer_obj.bulk_insert(
            table_name=table_name,
            alias=alias,
            data=data,
            is_file=is_file,
            delimiter=delimiter,
            has_header=has_header,
        )
        target_info: tuple[str, str] | None = self._extract_editable_table_target()
        if (
            target_info is not None
            and target_info[0].lower() == alias.lower()
            and target_info[1].lower() == table_name.lower()
        ):
            self._refresh_current_query()
        return inserted_count

    def _on_insert_row_execute(
        self,
        table_name: str,
        alias: str,
        new_row_dict: dict[str, Any],
    ) -> int:
        """
        Summary:
            レコード挿入ダイアログからの実行コールバックを処理します。
        Description:
            例外は子画面 Event 側で捕捉表示させるためそのまま伝播させ、
            実行後に該当テーブルを表示中であれば再クエリします。
        Args:
            table_name: str - 挿入先のテーブル名。
            alias: str - 対象データベースエイリアス名。
            new_row_dict: dict[str, Any] - 挿入するカラム名と値の辞書。
        Returns:
            int - 挿入された行数。
        """
        inserted_count: int = self._fws_business_sqlite_viewer_obj.insert_record(
            table_name=table_name,
            alias=alias,
            new_row_dict=new_row_dict,
        )
        target_info: tuple[str, str] | None = self._extract_editable_table_target()
        if (
            target_info is not None
            and target_info[0].lower() == alias.lower()
            and target_info[1].lower() == table_name.lower()
        ):
            self._refresh_current_query()
        return inserted_count

    def _copy_text_to_clipboard(self, text: str) -> None:
        """
        Summary:
            指定テキストをクリップボードへコピーします。
        Description:
            再入トラブル回避のため top.update() は呼び出しません。
        Args:
            text: str - クリップボードへ格納する文字列。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_obj.clipboard_clear()
        self._fws_view_sqlite_viewer_obj.clipboard_append(text)

    def _notify_copied_text(self, display_text: str) -> None:
        """
        Summary:
            単体テキストコピー完了メッセージをタイムアウト付きでステータスバーへ表示します。
        Description:
            共通マスタの MSG_INFO_COPIED_TEXT を整形し、STATUS_MESSAGE_TIMEOUT_MS 後に自動復帰させます。
        Args:
            display_text: str - 通知文言に埋め込む表示テキスト。
        Returns:
            None - 戻り値なし。
        """
        self._set_status(
            fws_common_master.get_message(
                fws_const_sqlite_viewer.MSG_INFO_COPIED_TEXT,
                [display_text],
            ),
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
        )

    def _notify_copied_rows(self, row_count: int, include_header: bool) -> None:
        """
        Summary:
            行コピー完了メッセージをタイムアウト付きでステータスバーへ表示します。
        Description:
            ヘッダー有無に応じてメッセージIDを切り替え、STATUS_MESSAGE_TIMEOUT_MS 後に自動復帰させます。
        Args:
            row_count: int - コピーされた行数。
            include_header: bool - ヘッダー行を含むコピーかどうか。
        Returns:
            None - 戻り値なし。
        """
        msg_id: str = (
            fws_const_sqlite_viewer.MSG_INFO_COPIED_ROWS_WITH_HEADER
            if include_header
            else fws_const_sqlite_viewer.MSG_INFO_COPIED_ROWS
        )
        self._set_status(
            fws_common_master.get_message(msg_id, [row_count]),
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
        )

    def _set_status(
        self,
        message: str,
        level: fws_gui_wgt_status_bar.FwsStatusLevelEnum = fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        timeout_ms: int = 0,
    ) -> None:
        """
        Summary:
            ステータスバーの表示を更新し、必要なら待機表示への自動復帰タイマーを設定します。
        Description:
            既存タイマーが予約済みであれば先にキャンセルし、破棄済みウィジェット参照時の
            tk.TclError を安全に抑止します。
        Args:
            message: str - 表示するメッセージ文字列。
            level: fws_gui_wgt_status_bar.FwsStatusLevelEnum - 表示重要度レベル。
            timeout_ms: int - 自動復帰までの時間（ミリ秒、0以下は常時表示）。
        Returns:
            None - 戻り値なし。
        """
        self._cancel_status_timer()
        try:
            self._fws_view_sqlite_viewer_obj.fws_status_bar_obj.set_message(message, level)
            if timeout_ms > 0:
                self._status_timer_id = self._fws_view_sqlite_viewer_obj.after(
                    timeout_ms,
                    self._clear_status_timer,
                )
        except tk.TclError:
            pass

    def _clear_status_timer(self) -> None:
        """
        Summary:
            一時ステータスメッセージ表示のタイムアウト時に待機中表示へ戻します。
        Description:
            タイマーIDを解除し、破棄済みウィジェット参照時の tk.TclError を抑止しつつ待機文言を再表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._status_timer_id = None
        try:
            self._fws_view_sqlite_viewer_obj.fws_status_bar_obj.set_message(
                fws_common_master.get_message(fws_const_sqlite_viewer.MSG_INFO_READY),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
        except tk.TclError:
            pass

    def _cancel_status_timer(self) -> None:
        """
        Summary:
            予約済みのステータス自動復帰タイマーがあればキャンセルします。
        Description:
            保持中のタイマーIDを先に解除した上で、破棄済み時の tk.TclError を抑止して after_cancel() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        timer_id: str | None = self._status_timer_id
        self._status_timer_id = None
        if timer_id is None:
            return
        try:
            self._fws_view_sqlite_viewer_obj.after_cancel(timer_id)
        except tk.TclError:
            pass

    def _close_history_dialog(self) -> None:
        """
        Summary:
            表示中の実行履歴ダイアログが存在すれば破棄して参照を解除します。
        Description:
            FwsEventSqliteViewerHistory.destroy() 側で存在確認とサイズ保存を行うため、
            ここでは参照が保持されている場合のみ destroy() を呼び出して参照を解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_event_sqlite_viewer_history_obj: (
            fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory | None
        ) = self._fws_event_sqlite_viewer_history_obj
        self._fws_event_sqlite_viewer_history_obj = None
        if fws_event_sqlite_viewer_history_obj is None:
            return
        try:
            fws_event_sqlite_viewer_history_obj.destroy()
        except tk.TclError:
            pass
    #endregion
#endregion
