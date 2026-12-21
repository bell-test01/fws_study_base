"""
Summary:
    SQLite Viewer メイン画面イベント処理モジュール。
Description:
    fws_sqlite_viewer アプリケーションのメイン画面UIイベント受付、DB接続/アタッチ管理、
    クエリ実行・結果グリッド編集・クリップボードコピー、テーマ・フォント制御、
    およびサブダイアログ連携を制御します。
ScreenName:
    SQLite Viewer メイン画面
Attachment:
    なし
Version:
    3.0.1.0
"""
#region imports
from functools import partial
from pathlib import Path
import re
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_file
from fws_lib.gui.utils import (
    fws_gui_util_dialog,
    fws_gui_util_style,
    fws_gui_util_window,
)
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_apps.tkinter.fws_sqlite_viewer.views.event import (
    fws_event_sqlite_viewer_bulk_insert,
    fws_event_sqlite_viewer_create_table,
    fws_event_sqlite_viewer_history,
    fws_event_sqlite_viewer_insert_row,
)
from fws_apps.tkinter.fws_sqlite_viewer.views.logic import fws_logic_sqlite_viewer
from fws_apps.tkinter.fws_sqlite_viewer.views.view import fws_view_sqlite_viewer
#endregion

#region classes
class FwsEventSqliteViewer:
    """
    Summary:
        SQLite Viewer メイン画面イベントクラス。
    Description:
        メイン画面ViewおよびLogicを初期化し、UI操作イベントのハンドリング、
        セッション復元・保存、テーマ切替、および各サブ画面とのコールバック連携を行います。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            メイン画面のViewとLogicを生成し、イベントバインドおよび初期表示復元を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_obj: fws_view_sqlite_viewer.FwsViewSqliteViewer = (
            fws_view_sqlite_viewer.FwsViewSqliteViewer()
        )
        """fws_view_sqlite_viewer.FwsViewSqliteViewer - メイン画面ビューインスタンス"""
        self._fws_logic_sqlite_viewer_obj: fws_logic_sqlite_viewer.FwsLogicSqliteViewer = (
            fws_logic_sqlite_viewer.FwsLogicSqliteViewer()
        )
        """fws_logic_sqlite_viewer.FwsLogicSqliteViewer - メイン画面ロジックインスタンス"""
        self._fws_event_sqlite_viewer_history_obj: (
            fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory | None
        ) = None
        """fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory | None - 実行履歴ダイアログ参照"""
        self._status_timer_id: str | None = None
        """str | None - ステータスバー一時メッセージリセット用タイマーID"""
        self._last_query_sql: str = ""
        """str - 直近実行SQLクエリ文字列"""
        self._last_query_result: dict[str, Any] | None = None
        """dict[str, Any] | None - 直近実行クエリの結果辞書"""
        self._drag_schema_item: str = ""
        """str - ドラッグ中のスキーマツリーアイテムID（未選択時は空文字）"""
        self._drag_start_y: int = 0
        """int - スキーマD&D開始時のスクリーンY座標"""
        self._is_dragging_schema: bool = False
        """bool - スキーマD&D移動中フラグ"""
        self._drag_target_index: int = -1
        """int - スキーマD&D中の挿入予定インデックス"""

        self._bind_events()
        self._load_initial_display()

    def _bind_events(self) -> None:
        """
        Summary:
            UIイベントをバインドします。
        Description:
            上部ウィンドウ設定、設定タブ操作、DB接続、SQLエディタ、ツリー操作、
            およびウィンドウ終了イベントを各ハンドラに接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_obj.chk_topmost.configure(command=self.chk_topmost_click)
        self._fws_view_sqlite_viewer_obj.scl_alpha.configure(command=self.scl_alpha_change)
        self._fws_view_sqlite_viewer_obj.chk_dark_mode.configure(command=self.chk_dark_mode_click)
        self._fws_view_sqlite_viewer_obj.ent_font_size.bind("<FocusOut>", self.ent_font_size_focus_out)
        self._fws_view_sqlite_viewer_obj.ent_font_size.bind("<Return>", self.ent_font_size_key_press)

        self._fws_view_sqlite_viewer_obj.btn_open_db.configure(command=self.btn_open_db_click)
        self._fws_view_sqlite_viewer_obj.btn_new_db.configure(command=self.btn_new_db_click)
        self._fws_view_sqlite_viewer_obj.ent_db_path.bind("<Return>", self.ent_db_path_key_press)

        self._fws_view_sqlite_viewer_obj.btn_run_query.configure(command=self.btn_run_query_click)
        for key_bind in ("<Alt-x>", "<Alt-X>"):
            self._fws_view_sqlite_viewer_obj.txt_sql.bind(key_bind, self.btn_run_query_click)
        self._fws_view_sqlite_viewer_obj.txt_sql.bind("<Return>", self.txt_sql_key_press)

        # テーブル一覧ツリー：選択・D&D並び替え（Press/Motion/Release）・右クリック・ダブルクリック
        self._fws_view_sqlite_viewer_obj.trv_tables.bind("<<TreeviewSelect>>", self.trv_tables_select)
        self._fws_view_sqlite_viewer_obj.trv_tables.bind("<ButtonPress-1>", self.trv_tables_drag_press)
        self._fws_view_sqlite_viewer_obj.trv_tables.bind("<B1-Motion>", self.trv_tables_drag_motion)
        self._fws_view_sqlite_viewer_obj.trv_tables.bind("<ButtonRelease-1>", self.trv_tables_drag_release)
        self._fws_view_sqlite_viewer_obj.trv_tables.bind("<Button-3>", self.trv_tables_right_click)
        self._fws_view_sqlite_viewer_obj.trv_tables.bind("<Double-1>", self.trv_tables_double_click)

        self._fws_view_sqlite_viewer_obj.trv_schema.bind("<Double-1>", self.trv_schema_double_click)
        self._fws_view_sqlite_viewer_obj.frm_schema.bind("<Double-1>", self.frm_schema_double_click)

        self._fws_view_sqlite_viewer_obj.trv_results.bind("<Button-3>", self.trv_results_right_click)
        self._fws_view_sqlite_viewer_obj.trv_results.bind("<Double-1>", self.trv_results_double_click)
        self._fws_view_sqlite_viewer_obj.mnu_results.entryconfigure("Insert New Row", command=self.mnu_insert_new_row_click)

        for key_bind in ("<Control-c>", "<Control-C>"):
            self._fws_view_sqlite_viewer_obj.trv_schema.bind(key_bind, self.trv_schema_copy_key_press)
            self._fws_view_sqlite_viewer_obj.trv_results.bind(key_bind, self.trv_results_copy_key_press)

        for key_bind in ("<Control-Shift-c>", "<Control-Shift-C>"):
            self._fws_view_sqlite_viewer_obj.trv_schema.bind(key_bind, self.trv_schema_copy_header_key_press)
            self._fws_view_sqlite_viewer_obj.trv_results.bind(key_bind, self.trv_results_copy_header_key_press)

        self._fws_view_sqlite_viewer_obj.protocol("WM_DELETE_WINDOW", self.win_main_close)

    def _load_initial_display(self) -> None:
        """
        Summary:
            起動時の初期表示・セッション復元を行います。
        Description:
            フォントサイズ表示、ダークモード設定の反映、ステータス初期化、
            および前回セッションで接続していたメインDB・アタッチDBの復元を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 1. フォントサイズとカラーモードをセッションから復元して画面全体へ反映
        current_font_size: int = fws_const_sqlite_viewer.load_font_size()
        self._fws_view_sqlite_viewer_obj.ent_font_size.delete(0, tk.END)
        self._fws_view_sqlite_viewer_obj.ent_font_size.insert(0, str(current_font_size))

        is_dark: bool = fws_const_sqlite_viewer.load_dark_mode()
        self._fws_view_sqlite_viewer_obj.var_dark_mode.set(is_dark)
        fws_gui_util_style.apply_color_mode(
            self._fws_view_sqlite_viewer_obj,
            is_dark,
            app_font=self._fws_view_sqlite_viewer_obj.app_font,
        )

        # 2. ステータス初期化および前回接続DB（メイン＋アタッチ）の自動復元
        self._set_status(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_READY))
        self._restore_connected_dbs()
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            メイン画面のイベントループを開始します。
        Description:
            Tkinterのメインループを実行してGUI画面を表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_obj.mainloop()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def chk_topmost_click(self) -> None:
        """
        Summary:
            最前面固定チェックボックス押下時のイベント処理を行います。
        Description:
            チェック状態を取得してメインウィンドウの最前面属性を切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            最前面固定チェックボックスをクリック - ウィンドウの最前面固定が切り替わる。
        """
        is_topmost: bool = self._fws_view_sqlite_viewer_obj.var_topmost.get()
        fws_gui_util_window.set_window_topmost(self._fws_view_sqlite_viewer_obj, is_topmost)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def scl_alpha_change(self, event: Any = None) -> None:
        """
        Summary:
            透過度スライダー変更時のイベント処理を行います。
        Description:
            スライダーの現在値に応じてウィンドウの透過度（alpha）を設定します。
        Args:
            event: Any - スライダーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            透過度スライダーを操作 - ウィンドウの透過度が動的に変化する。
        """
        alpha_val: float = float(self._fws_view_sqlite_viewer_obj.scl_alpha.get())
        fws_gui_util_window.set_window_alpha(self._fws_view_sqlite_viewer_obj, alpha_val)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def chk_dark_mode_click(self) -> None:
        """
        Summary:
            ダークモードチェックボックス押下時のイベント処理を行います。
        Description:
            ダークモード／ライトモードを即時切り替え、session.json への保存とステータス更新を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ダークモードチェックボックスをクリック - 画面全体のカラーモードが切り替わり設定が保存される。
        """
        is_dark: bool = self._fws_view_sqlite_viewer_obj.var_dark_mode.get()
        fws_gui_util_style.apply_color_mode(
            self._fws_view_sqlite_viewer_obj,
            is_dark,
            app_font=self._fws_view_sqlite_viewer_obj.app_font,
        )
        fws_const_sqlite_viewer.save_dark_mode(is_dark)
        mode_param: str = (
            fws_const_sqlite_viewer.MSG_PARAM_DARK_MODE
            if is_dark
            else fws_const_sqlite_viewer.MSG_PARAM_LIGHT_MODE
        )
        self._set_status(
            fws_const_sqlite_viewer.get_message(
                fws_const_sqlite_viewer.MSG_INFO_COLOR_MODE_SWITCHED,
                [fws_const_sqlite_viewer.MSG_PARAM_COLOR_MODE, mode_param],
            )
        )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def ent_font_size_focus_out(self, event: Any = None) -> None:
        """
        Summary:
            フォントサイズ入力欄のフォーカスアウトイベント処理を行います。
        Description:
            入力されたフォントサイズを検証し、有効であれば即時反映・保存を行います。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            フォントサイズ入力欄からフォーカスを離脱 - フォントサイズが検証・反映・保存される。
        """
        self._apply_and_save_font_size()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def ent_font_size_key_press(self, event: Any = None) -> None:
        """
        Summary:
            フォントサイズ入力欄のReturnキー押下イベント処理を行います。
        Description:
            入力されたフォントサイズを検証し、有効であれば即時反映・保存を行います。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            フォントサイズ入力欄でEnterキーを押下 - フォントサイズが検証・反映・保存される。
        """
        self._apply_and_save_font_size()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_open_db_click(self) -> None:
        """
        Summary:
            Open DBボタン押下時の処理を行います。
        Description:
            ファイル選択ダイアログを開き、選択されたデータベースファイルへ接続またはアタッチします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Open DBボタンをクリック - ファイル選択ダイアログが開き、選択したDBを読み込む。
        """
        file_path: str = fws_gui_util_dialog.ask_open_file(
            title="Select SQLite Database",
            filetypes=(("SQLite DB", "*.db *.sqlite *.sqlite3"), ("All Files", "*.*")),
            parent=self._fws_view_sqlite_viewer_obj,
        )
        if file_path:
            self._load_db(file_path)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_new_db_click(self) -> None:
        """
        Summary:
            New DBボタン押下時の処理を行います。
        Description:
            ファイル保存ダイアログで指定されたパスに空のDBファイルを作成し、接続・表示更新を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            New DBボタンをクリック - 指定パスへ新規DBを作成して接続する。
        """
        file_path: str = fws_gui_util_dialog.ask_save_as_file(
            title="Create New SQLite Database",
            filetypes=(("SQLite DB", "*.db *.sqlite *.sqlite3"), ("All Files", "*.*")),
            defaultextension=".db",
            parent=self._fws_view_sqlite_viewer_obj,
        )
        if not file_path:
            return

        try:
            fws_file.create_empty_file(file_path)
            self._load_db(file_path)
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_CREATE, str(exc)],
                ),
                is_error=True,
            )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def ent_db_path_key_press(self, event: Any = None) -> None:
        """
        Summary:
            DBパス入力欄のEnterキー押下イベント処理を行います。
        Description:
            入力欄のパス文字列を取得し、存在するファイルであれば接続・アタッチを実行します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            DB Path入力欄でEnterキーを押下 - 指定パスのデータベースを読み込む。
        """
        db_path: str = self._get_db_path()
        if db_path and Path(db_path).exists():
            self._load_db(db_path)
        else:
            self._set_status(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_INVALID_DB_PATH),
                is_error=True,
            )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def txt_sql_key_press(self, event: Any) -> str:
        """
        Summary:
            SQLエディタでEnterキー押下時のオートインデント処理を行います。
        Description:
            現在行の先頭空白（スペース・タブ）を抽出して改行後へ引き継ぎます。
        Args:
            event: Any - Tkinterキーイベントオブジェクト。
        Returns:
            str - デフォルトの改行を抑止するため "break" を返却。
        UserAction:
            SQLエディタ内でEnterキーを押下 - 直前行のインデントを引き継いで改行される。
        """
        current_line: str = event.widget.get("insert linestart", "insert lineend")
        leading_whitespace: str = ""
        for char in current_line:
            if char in (" ", "\t"):
                leading_whitespace += char
            else:
                break
        event.widget.insert("insert", "\n" + leading_whitespace)
        # 標準の改行挿入を重ねて実行させないため "break" を返す
        return "break"

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_run_query_click(self, event: Any = None) -> None:
        """
        Summary:
            Run Queryボタン押下またはショートカット実行時の処理を行います。
        Description:
            SQLエディタの選択範囲または全文を取得し、クエリを実行して結果を画面へ反映します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            Run QueryボタンクリックまたはControl+Alt+X押下 - 入力SQLが実行され結果グリッドに表示される。
        """
        sql: str = self._get_sql_query()
        self._execute_sql(sql)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_tables_select(self, event: Any = None) -> None:
        """
        Summary:
            テーブル一覧ツリーでアイテム選択時の処理を行います。
        Description:
            テーブルまたはビューノード選択時にスキーマ詳細を取得してスキーマTreeviewへ表示します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧からテーブルまたはビューを選択 - スキーマ詳細ペインに対象の構造が表示される。
        """
        selection: tuple[str, ...] = self._fws_view_sqlite_viewer_obj.trv_tables.selection()
        if not selection:
            return

        item_id: str = selection[0]
        values: Any = self._fws_view_sqlite_viewer_obj.trv_tables.item(item_id, "values")
        # DBノードや Tables/Views フォルダノードは values が空のため、スキーマ詳細をクリアして終了
        if not values:
            self._update_schema_list([])
            self._fws_view_sqlite_viewer_obj.frm_schema.configure(text="Schema Details")
            return

        table_name, alias = self._get_table_info(item_id)
        try:
            schema_list: list[dict[str, Any]] = self._fws_logic_sqlite_viewer_obj.read_table_schema(
                table_name,
                alias,
            )
            self._update_schema_list(schema_list)
            self._fws_view_sqlite_viewer_obj.frm_schema.configure(text=f"Schema Details - {alias}.{table_name}")
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_READ_TABLE, str(exc)],
                ),
                is_error=True,
            )
            self._fws_view_sqlite_viewer_obj.frm_schema.configure(text="Schema Details")

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_tables_right_click(self, event: Any) -> None:
        """
        Summary:
            テーブル一覧での右クリック時にコンテキストメニューを表示します。
        Description:
            クリック位置のノードがDBノードまたはテーブルノードであるかに応じてメニュー状態とコマンドを設定し表示します。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧のDBまたはテーブル上で右クリック - 対象に応じたコンテキストメニューが表示される。
        """
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        item: str = trv_tables.identify_row(event.y)
        if not item:
            return

        trv_tables.selection_set(item)
        parent_id: str = trv_tables.parent(item)
        mnu_tables: tk.Menu = self._fws_view_sqlite_viewer_obj.mnu_tables

        # DBルートノード（親なし）とテーブルノード（tbl_接頭辞）で有効化するメニュー項目を切り替え
        if not parent_id:
            alias: str = str(trv_tables.item(item, "text"))
            mnu_tables.entryconfigure("Refresh", state="normal", command=self.mnu_refresh_db_tables_click)
            mnu_tables.entryconfigure(
                "Detach Database",
                state="normal",
                command=partial(self.mnu_detach_db_click, alias),
            )
            mnu_tables.entryconfigure(
                "Create New Table",
                state="normal",
                command=partial(self.mnu_show_create_table_click, alias),
            )
            mnu_tables.entryconfigure("Select Top 500 Rows", state="disabled")
            mnu_tables.entryconfigure("Generate Recreate Script", state="disabled")
            mnu_tables.entryconfigure("Bulk Insert (Import)", state="disabled")
            mnu_tables.post(event.x_root, event.y_root)

        elif str(item).startswith("tbl_"):
            table_name, alias = self._get_table_info(item)
            mnu_tables.entryconfigure("Refresh", state="disabled")
            mnu_tables.entryconfigure("Detach Database", state="disabled")
            mnu_tables.entryconfigure("Create New Table", state="disabled")
            mnu_tables.entryconfigure(
                "Select Top 500 Rows",
                state="normal",
                command=partial(self.mnu_select_top_500_click, table_name, alias),
            )
            mnu_tables.entryconfigure(
                "Generate Recreate Script",
                state="normal",
                command=partial(self.mnu_generate_recreate_script_click, table_name, alias),
            )
            mnu_tables.entryconfigure(
                "Bulk Insert (Import)",
                state="normal",
                command=partial(self.mnu_show_bulk_insert_click, table_name, alias),
            )
            mnu_tables.post(event.x_root, event.y_root)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_tables_double_click(self, event: Any) -> None:
        """
        Summary:
            ダブルクリックされたテーブル名またはノード名をクリップボードへコピーします。
        Description:
            テーブル・ビューノードの場合は "alias.name"、それ以外はノード表示名をコピーします。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧のノードをダブルクリック - 対象名称がクリップボードにコピーされる。
        """
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        item: str = trv_tables.identify_row(event.y)
        if not item:
            return

        values: Any = trv_tables.item(item, "values")
        if values:
            table_name, alias = self._get_table_info(item)
            copy_text: str = f"{alias}.{table_name}"
        else:
            copy_text = str(trv_tables.item(item, "text"))

        self._copy_text_to_clipboard(copy_text)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_tables_drag_press(self, event: Any) -> None:
        """
        Summary:
            テーブル一覧ツリー押下時にスキーマノードのD&D開始準備を行います。
        Description:
            ルート直下かつ main 以外のアタッチ済みDBノードがクリックされた場合のみ、
            ドラッグ対象アイテムと開始Y座標を記録します（標準の選択・開閉は阻害しません）。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧のアタッチ済みDBノード上で左マウスボタンを押下 - ドラッグ移動の待機状態になる。
        """
        self._reset_schema_drag_state()
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        item_id: str = trv_tables.identify_row(event.y)
        # 並び替え対象はルート直下かつ main 以外のアタッチ済みDBノードのみに限定
        if not item_id or trv_tables.parent(item_id) != "" or item_id == "db_main":
            return

        self._drag_schema_item = item_id
        self._drag_start_y = int(event.y_root)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_tables_drag_motion(self, event: Any) -> str | None:
        """
        Summary:
            スキーマノードD&D中の位置算出、自動スクロール、およびインジケータ更新を行います。
        Description:
            開始Y座標から5px以上移動した時点でドラッグ開始とみなし、上下端25px以内での自動スクロール追従と
            可視行ベースのドロップ位置計算を行い、ドロップ位置インジケータを表示・更新します。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            str | None - ドラッグ中は標準の選択追従を抑止するため "break"、待機時は None。
        UserAction:
            アタッチ済みDBノードを押下したまま上下にドラッグ - 挿入予定位置にインジケータが表示される。
        """
        if not self._drag_schema_item:
            return None

        y_root: int = int(event.y_root)
        # 1. クリック／ダブルクリックの誤判定を防ぐため5px以上の移動でドラッグ開始とみなす
        if not self._is_dragging_schema:
            if abs(y_root - self._drag_start_y) < 5:
                return None
            self._is_dragging_schema = True
            self._fws_view_sqlite_viewer_obj.trv_tables.configure(cursor="fleur")

        # 2. Treeview上下端25px以内での自動スクロール追従と即時レイアウト反映
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        trv_top: int = trv_tables.winfo_rooty()
        trv_bottom: int = trv_top + trv_tables.winfo_height()
        top_frac, bottom_frac = trv_tables.yview()
        scrolled: bool = False
        if y_root < trv_top + 25 and float(top_frac) > 0.0:
            trv_tables.yview("scroll", -1, "units")
            scrolled = True
        elif y_root > trv_bottom - 25 and float(bottom_frac) < 1.0:
            trv_tables.yview("scroll", 1, "units")
            scrolled = True
        if scrolled:
            trv_tables.update_idletasks()

        # 3. 挿入予定位置を算出し、位置変化時またはスクロール時のみインジケータを再描画
        local_y: int = y_root - trv_top
        target_index, indicator_y = self._calc_schema_drop_position(local_y)
        if target_index != self._drag_target_index or scrolled:
            self._drag_target_index = target_index
            self._show_schema_drop_indicator(indicator_y)
        # ドラッグ中の標準の行選択追従を抑制
        return "break"

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_tables_drag_release(self, event: Any) -> None:
        """
        Summary:
            スキーマノードD&D終了時に並び替え確定およびセッション永続化を行います。
        Description:
            ドラッグ状態とインジケータをリセットし、位置が変化した場合のみ全スキーマノードを配下ごと再配置して
            Logic層へ新しい表示順を反映し session.json へ即時保存します。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            ドラッグ中のマウスボタンを離上 - アタッチ済みDBの表示順が確定しセッションへ保存される。
        """
        if not self._drag_schema_item:
            return

        # 早期リターン時もカーソル・インジケータが残らないよう先にドラッグ状態をリセット
        drag_item: str = self._drag_schema_item
        was_dragging: bool = self._is_dragging_schema
        target_index: int = self._drag_target_index
        self._reset_schema_drag_state()

        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        db_nodes: list[str] = list(trv_tables.get_children(""))
        if not was_dragging or target_index < 1 or drag_item not in db_nodes:
            return

        old_index: int = db_nodes.index(drag_item)
        # main(index 0)より前へ移動させない下限1の固定と、後方移動時の自身抜き取りによる1つズレ補正
        new_index: int = max(1, target_index - 1 if target_index > old_index else target_index)
        if new_index == old_index:
            return

        # ドラッグ対象ノードを移動してTreeview順序・選択状態を復元し、Logic層経由で永続化
        db_nodes.pop(old_index)
        db_nodes.insert(new_index, drag_item)
        for idx, node_id in enumerate(db_nodes):
            trv_tables.move(node_id, "", idx)

        trv_tables.selection_set(drag_item)
        trv_tables.focus(drag_item)
        trv_tables.see(drag_item)

        ordered_aliases: list[str] = [str(trv_tables.item(node_id, "text")) for node_id in db_nodes]
        self._fws_logic_sqlite_viewer_obj.reorder_attached_dbs(ordered_aliases)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def frm_schema_double_click(self, event: Any) -> None:
        """
        Summary:
            スキーマ詳細枠タイトルのダブルクリック時にテーブル名をコピーします。
        Description:
            枠タイトルに "Schema Details - alias.table" が含まれている場合、対象テーブル識別子をコピーします。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            スキーマ詳細枠のタイトル付近をダブルクリック - スキーマ.テーブル名がクリップボードにコピーされる。
        """
        frm_schema: ttk.LabelFrame = self._fws_view_sqlite_viewer_obj.frm_schema
        if event.widget != frm_schema:
            return
        title_text: str = str(frm_schema.cget("text"))
        if " - " in title_text:
            schema_info: str = title_text.split(" - ", 1)[1]
            self._copy_text_to_clipboard(schema_info)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_schema_double_click(self, event: Any) -> None:
        """
        Summary:
            スキーマ詳細セルのダブルクリック時にセル値をコピーします。
        Description:
            クリック位置のセル文字列をクリップボードへコピーします。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            スキーマ詳細のセルをダブルクリック - セルの値がクリップボードにコピーされる。
        """
        self._copy_cell_value(self._fws_view_sqlite_viewer_obj.trv_schema, event)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_schema_copy_key_press(self, event: Any = None) -> None:
        """
        Summary:
            スキーマ詳細の選択行をクリップボードへコピーします。
        Description:
            選択中の行をタブ区切りテキストとしてコピーします。
        Args:
            event: Any - Tkinterキーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            スキーマ詳細でControl+Cを押下 - 選択行データがクリップボードにコピーされる。
        """
        self._copy_treeview_selection(self._fws_view_sqlite_viewer_obj.trv_schema, include_header=False)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_schema_copy_header_key_press(self, event: Any = None) -> None:
        """
        Summary:
            スキーマ詳細の選択行をヘッダー付きでクリップボードへコピーします。
        Description:
            カラム見出し行を先頭に付与したタブ区切りテキストとしてコピーします。
        Args:
            event: Any - Tkinterキーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            スキーマ詳細でControl+Shift+Cを押下 - ヘッダー付き選択行データがクリップボードにコピーされる。
        """
        self._copy_treeview_selection(self._fws_view_sqlite_viewer_obj.trv_schema, include_header=True)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_results_copy_key_press(self, event: Any = None) -> None:
        """
        Summary:
            クエリ結果の選択行をクリップボードへコピーします。
        Description:
            選択中の結果行をタブ区切りテキストとしてコピーします。
        Args:
            event: Any - Tkinterキーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果グリッドでControl+Cを押下 - 選択行データがクリップボードにコピーされる。
        """
        self._copy_treeview_selection(self._fws_view_sqlite_viewer_obj.trv_results, include_header=False)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_results_copy_header_key_press(self, event: Any = None) -> None:
        """
        Summary:
            クエリ結果の選択行をヘッダー付きでクリップボードへコピーします。
        Description:
            結果列見出しを先頭に付与したタブ区切りテキストとしてコピーします。
        Args:
            event: Any - Tkinterキーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果グリッドでControl+Shift+Cを押下 - ヘッダー付き選択行データがクリップボードにコピーされる。
        """
        self._copy_treeview_selection(self._fws_view_sqlite_viewer_obj.trv_results, include_header=True)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_results_right_click(self, event: Any) -> None:
        """
        Summary:
            クエリ結果グリッドでの右クリック時にコンテキストメニューを表示します。
        Description:
            直近のSELECTクエリから単一テーブル名が特定できる場合のみ Insert New Row を活性化して表示します。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果グリッドを右クリック - 編集対象テーブルに応じたコンテキストメニューが表示される。
        """
        if self._last_query_result is None or not self._last_query_result["is_success"]:
            return

        last_sql: str = self._get_effective_select_sql()
        parsed: tuple[str, str] | None = self._fws_logic_sqlite_viewer_obj.extract_table_name_from_sql(last_sql)
        menu_state: str = "normal" if parsed is not None else "disabled"
        self._fws_view_sqlite_viewer_obj.mnu_results.entryconfigure("Insert New Row", state=menu_state)
        self._fws_view_sqlite_viewer_obj.mnu_results.post(event.x_root, event.y_root)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def trv_results_double_click(self, event: Any) -> None:
        """
        Summary:
            クエリ結果セルのダブルクリック時にインライン編集ポップアップを開始します。
        Description:
            直近のSELECTクエリからテーブル名が特定可能な場合のみ、対象セル上にテキスト編集枠を表示します。
        Args:
            event: Any - Tkinterマウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            クエリ結果グリッドのセルをダブルクリック - 該当セルの編集ポップアップが表示される。
        """
        # 1. クリックセルの特定と直近SELECT文からの単一更新対象テーブル解決
        trv_results: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_results
        item_id: str = trv_results.identify_row(event.y)
        column_id: str = trv_results.identify_column(event.x)
        if not item_id or not column_id:
            return

        if self._last_query_result is None or not self._last_query_result["is_success"]:
            return

        last_sql: str = self._get_effective_select_sql()
        parsed: tuple[str, str] | None = self._fws_logic_sqlite_viewer_obj.extract_table_name_from_sql(last_sql)
        if parsed is None:
            self._set_status(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_WARN_CANNOT_EDIT_NO_TABLE),
                is_error=True,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
            return

        alias, tbl_name = parsed
        table_name: str = f"{alias}.{tbl_name}" if alias != "main" else tbl_name

        # 2. Treeview行インデックスおよび列ID("#1"始まり)から元レコードタプルと対象カラム名を解決
        try:
            row_index: int = trv_results.index(item_id)
            original_tuple: tuple[Any, ...] = self._last_query_result["rows"][row_index]
        except (ValueError, IndexError):
            return

        col_index: int = int(column_id.replace("#", "")) - 1
        columns: list[str] = self._last_query_result["columns"]
        if col_index < 0 or col_index >= len(columns):
            return

        target_col_name: str = columns[col_index]
        self._start_inline_editing(
            trv_target=trv_results,
            item_id=item_id,
            column_id=column_id,
            table_name=table_name,
            original_tuple=original_tuple,
            columns=columns,
            target_col_name=target_col_name,
        )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_refresh_db_tables_click(self) -> None:
        """
        Summary:
            テーブル一覧コンテキストメニュー「Refresh」押下時の処理を行います。
        Description:
            データベース内のテーブルおよびビュー一覧を再取得してツリーを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧コンテキストメニューのRefreshをクリック - テーブル一覧が最新化される。
        """
        self._refresh_db_tables()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_detach_db_click(self, alias: str) -> None:
        """
        Summary:
            テーブル一覧コンテキストメニュー「Detach Database」押下時の処理を行います。
        Description:
            選択されたデータベースエイリアスをデタッチ（"main" の場合はクローズ）します。
        Args:
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧コンテキストメニューのDetach Databaseをクリック - 対象DBが切断される。
        """
        self._detach_db(alias)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_show_create_table_click(self, alias: str) -> None:
        """
        Summary:
            テーブル一覧コンテキストメニュー「Create New Table」押下時の処理を行います。
        Description:
            新規テーブル作成ダイアログを起動します。
        Args:
            alias: str - 作成先データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧コンテキストメニューのCreate New Tableをクリック - テーブル作成ダイアログが表示される。
        """
        fws_event_sqlite_viewer_create_table.FwsEventSqliteViewerCreateTable(
            parent=self._fws_view_sqlite_viewer_obj,
            alias=alias,
            on_success_callback=self._on_create_table_success,
        )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_select_top_500_click(self, table_name: str, alias: str) -> None:
        """
        Summary:
            テーブル一覧コンテキストメニュー「Select Top 500 Rows」押下時の処理を行います。
        Description:
            対象テーブルの先頭500件を取得するSELECT文を生成して実行します。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧コンテキストメニューのSelect Top 500 Rowsをクリック - 先頭500件のデータが表示される。
        """
        sql: str = self._fws_logic_sqlite_viewer_obj.generate_select_top_500_sql(table_name, alias)
        self._execute_sql(sql)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_generate_recreate_script_click(self, table_name: str, alias: str) -> None:
        """
        Summary:
            テーブル一覧コンテキストメニュー「Generate Recreate Script」押下時の処理を行います。
        Description:
            対象テーブルの再作成トランザクションスクリプトを生成し、SQLエディタへ追記します。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧コンテキストメニューのGenerate Recreate Scriptをクリック - 再作成スクリプトがSQLエディタに挿入される。
        """
        self._generate_recreate_script(table_name, alias)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_show_bulk_insert_click(self, table_name: str, alias: str) -> None:
        """
        Summary:
            テーブル一覧コンテキストメニュー「Bulk Insert (Import)」押下時の処理を行います。
        Description:
            バルクインサート設定ダイアログを起動します。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        UserAction:
            テーブル一覧コンテキストメニューのBulk Insert (Import)をクリック - バルクインサートダイアログが表示される。
        """
        fws_event_sqlite_viewer_bulk_insert.FwsEventSqliteViewerBulkInsert(
            parent=self._fws_view_sqlite_viewer_obj,
            table_name=table_name,
            alias=alias,
            on_execute_callback=self._on_bulk_insert_execute,
        )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def mnu_insert_new_row_click(self) -> None:
        """
        Summary:
            結果グリッドのコンテキストメニュー「Insert New Row」押下時の処理を行います。
        Description:
            対象テーブルのスキーマを取得して新規レコード挿入ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Insert New Rowメニューをクリック - 新規レコード挿入ダイアログが表示される。
        """
        if self._last_query_result is None or not self._last_query_result["is_success"]:
            return

        last_sql: str = self._get_effective_select_sql()
        parsed: tuple[str, str] | None = self._fws_logic_sqlite_viewer_obj.extract_table_name_from_sql(last_sql)
        if parsed is None:
            self._set_status(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_WARN_CANNOT_INSERT_NO_TABLE),
                is_error=True,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
            return

        alias, table_name = parsed
        schema_list: list[dict[str, Any]] = self._fws_logic_sqlite_viewer_obj.read_table_schema(
            table_name,
            alias,
        )
        if not schema_list:
            self._set_status(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_WARN_NO_TABLE_SCHEMA),
                is_error=True,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
            return

        fws_event_sqlite_viewer_insert_row.FwsEventSqliteViewerInsertRow(
            parent_view=self._fws_view_sqlite_viewer_obj,
            table_name=table_name,
            alias=alias,
            schema_list=schema_list,
            on_execute_callback=self._on_insert_row_execute,
        )

    def win_main_close(self) -> None:
        """
        Summary:
            メインウィンドウ終了時の処理を行います。
        Description:
            保留中のステータスタイマーを解除し、通常状態時のウィンドウサイズ・フォントサイズ・
            ダークモード・接続DB情報をセッションへ保存した上で、データベース接続を閉じてウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウの閉じるボタンをクリック - セッション情報が保存されアプリが終了する。
        """
        try:
            # ウィンドウ破棄後のafter発火によるTclErrorを防ぐため、先に待機中タイマーを解除
            if self._status_timer_id is not None:
                try:
                    self._fws_view_sqlite_viewer_obj.after_cancel(self._status_timer_id)
                except tk.TclError:
                    pass
                self._status_timer_id = None
            self._save_session()
        finally:
            # セッション保存やDBクローズで例外が発生しても、DB解放とウィンドウ破棄を確実に実行する
            try:
                self._close_db_on_exit()
            finally:
                self._fws_view_sqlite_viewer_obj.destroy()
    #endregion

    #region Private Methods
    def _restore_connected_dbs(self) -> None:
        """
        Summary:
            前回セッションで接続していたメインDBおよびアタッチDBを復元します。
        Description:
            session.json に記録された main_db および attached_dbs のパスを確認し、
            存在するDBへ順次接続・アタッチしてテーブル一覧を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        try:
            main_db: str = fws_const_sqlite_viewer.load_main_db()
            if not main_db or not Path(main_db).exists():
                return

            self._load_db(main_db, is_main=True)
            for att in fws_const_sqlite_viewer.load_attached_dbs():
                path: str = att.get("path", "")
                alias: str = att.get("alias", "")
                if path and alias and Path(path).exists():
                    # 個別のアタッチ失敗（破損・ロック等）では警告ログに留め、他DBの復元を継続する
                    try:
                        self._fws_logic_sqlite_viewer_obj.attach_db(path, alias)
                    except Exception as exc:
                        fws_const_sqlite_viewer.APP_LOGGER.output_warning(
                            f"Skipping restore for {path}: {exc}"
                        )

            tables: dict[str, dict[str, list[str]]] = self._fws_logic_sqlite_viewer_obj.get_tables()
            self._update_tables_list(tables)
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_CONNECT, str(exc)],
                ),
                is_error=True,
            )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def _save_session(self) -> None:
        """
        Summary:
            現在のウィンドウ状態・設定値・接続DB情報を session.json へ保存します。
        Description:
            通常状態時のウィンドウ幅・高さ、有効なフォントサイズ、ダークモード設定、および接続DB一覧を保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        window_size: tuple[int, int] | None = (
            fws_gui_util_window.get_normal_window_size(
                self._fws_view_sqlite_viewer_obj
            )
        )
        if window_size is not None:
            window_width, window_height = window_size
            fws_const_sqlite_viewer.save_window_geometry(
                fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER,
                window_width,
                window_height,
            )

        raw_font_size: str = self._fws_view_sqlite_viewer_obj.ent_font_size.get().strip()
        valid_font_size: int | None = self._parse_valid_font_size(raw_font_size)
        if valid_font_size is not None:
            fws_const_sqlite_viewer.save_font_size(valid_font_size)

        fws_const_sqlite_viewer.save_dark_mode(self._fws_view_sqlite_viewer_obj.var_dark_mode.get())
        self._fws_logic_sqlite_viewer_obj.save_connected_session()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def _close_db_on_exit(self) -> None:
        """
        Summary:
            アプリ終了時のデータベース接続クローズを実行します。
        Description:
            例外発生時は APP_EVENT_EXCEPTION で捕捉・通知しつつ、
            呼び出し元の finally によるウィンドウ破棄を妨げないようにします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_logic_sqlite_viewer_obj.close_db()

    def _parse_valid_font_size(self, raw_text: str) -> int | None:
        """
        Summary:
            フォントサイズ文字列を検証し、範囲内の整数であれば返却します。
        Description:
            半角数値かつ MIN_APP_FONT_SIZE〜MAX_APP_FONT_SIZE の範囲内であるかを判定します。
        Args:
            raw_text: str - 前後空白除去済みの入力文字列。
        Returns:
            int | None - 有効なフォントサイズ整数値（不正時は None）。
        """
        if not (raw_text.isascii() and raw_text.isdecimal()):
            return None
        size_int: int = int(raw_text)
        if not (
            fws_const_sqlite_viewer.MIN_APP_FONT_SIZE
            <= size_int
            <= fws_const_sqlite_viewer.MAX_APP_FONT_SIZE
        ):
            return None
        return size_int

    def _apply_and_save_font_size(self) -> None:
        """
        Summary:
            フォントサイズ入力値の検証・保存・即時反映を実行します。
        Description:
            有効値の場合は名前付きフォントおよびTreeview行高へ即時反映して保存し、
            不正値の場合はエラーメッセージを表示して直前の有効値へ入力欄を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raw_text: str = self._fws_view_sqlite_viewer_obj.ent_font_size.get().strip()
        new_size: int | None = self._parse_valid_font_size(raw_text)
        if new_size is None:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_INVALID_FONT_SIZE,
                    [
                        fws_const_sqlite_viewer.MIN_APP_FONT_SIZE,
                        fws_const_sqlite_viewer.MAX_APP_FONT_SIZE,
                    ],
                ),
                is_error=True,
            )
            # 不正入力時は警告表示のうえ直前の有効値へ入力欄をロールバック
            current_valid_size: int = fws_const_sqlite_viewer.load_font_size()
            self._fws_view_sqlite_viewer_obj.ent_font_size.delete(0, tk.END)
            self._fws_view_sqlite_viewer_obj.ent_font_size.insert(0, str(current_valid_size))
            return

        fws_const_sqlite_viewer.save_font_size(new_size)
        self._fws_view_sqlite_viewer_obj.app_font.configure(size=new_size)
        # フォント拡大時にTreeviewの行文字切れが起きないよう行高を同期更新
        fws_gui_util_style.sync_treeview_rowheight(
            self._fws_view_sqlite_viewer_obj,
            self._fws_view_sqlite_viewer_obj.app_font,
        )
        self._set_status(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_READY))

    def _execute_sql(self, sql: str) -> None:
        """
        Summary:
            指定されたSQLを実行し、結果と履歴を画面へ反映します。
        Description:
            空クエリの場合はエラー表示を行い、有効であればLogic層でクエリを実行して
            結果グリッド更新、複数実行時履歴ポップアップ表示、およびテーブル一覧再取得を行います。
        Args:
            sql: str - 実行するSQL文字列。
        Returns:
            None - 戻り値なし。
        """
        if not sql:
            self._set_status(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_ERR_EMPTY_QUERY),
                is_error=True,
            )
            return

        self._last_query_sql = sql
        result_data: dict[str, Any] = self._fws_logic_sqlite_viewer_obj.run_query(sql)
        self._last_query_result = result_data

        self._update_results(result_data)
        # セミコロン区切り等で複数ステートメントが実行された場合のみ履歴ポップアップを表示
        if len(result_data["execution_history"]) > 1:
            self._show_execution_history_dialog(result_data["execution_history"])

        self._refresh_tables_after_query(result_data)

    def _refresh_tables_after_query(self, result_data: dict[str, Any]) -> None:
        """
        Summary:
            クエリ成功後にテーブル一覧を再読み込みします。
        Description:
            CREATE/DROP等によるスキーマ変更を反映するため、成功時にテーブルツリーを再取得します。
        Args:
            result_data: dict[str, Any] - クエリ実行結果辞書。
        Returns:
            None - 戻り値なし。
        """
        if result_data["is_success"]:
            try:
                tables: dict[str, dict[str, list[str]]] = self._fws_logic_sqlite_viewer_obj.get_tables()
                self._update_tables_list(tables)
            except Exception:
                pass

    def _get_effective_select_sql(self) -> str:
        """
        Summary:
            直近の有効SELECTクエリ文字列を取得します。
        Description:
            実行結果辞書の executed_select_sql が存在する場合はそれを優先し、
            空の場合は _last_query_sql を返却します。
        Args:
            なし
        Returns:
            str - SELECT文判定用のSQL文字列。
        """
        if self._last_query_result is not None:
            executed_sql: str = str(self._last_query_result.get("executed_select_sql", "")).strip()
            if executed_sql:
                return executed_sql
        return self._last_query_sql.strip()

    def _start_inline_editing(
        self,
        trv_target: ttk.Treeview,
        item_id: str,
        column_id: str,
        table_name: str,
        original_tuple: tuple[Any, ...],
        columns: list[str],
        target_col_name: str,
    ) -> None:
        """
        Summary:
            クエリ結果グリッド上に複数行対応のインライン編集ポップアップを表示します。
        Description:
            Viewの create_inline_edit_popup でポップアップを生成し、
            Enter確定・Shift+Enter改行・Escape/FocusOutキャンセルのイベントを partial で接続します。
        Args:
            trv_target: ttk.Treeview - 結果表示用Treeview。
            item_id: str - 対象の行ID。
            column_id: str - 対象の列ID。
            table_name: str - 更新対象テーブル名。
            original_tuple: tuple[Any, ...] - 編集前の行タプル。
            columns: list[str] - カラム名リスト。
            target_col_name: str - 編集対象カラム名。
        Returns:
            None - 戻り値なし。
        """
        bbox_val: Any = trv_target.bbox(item_id, column_id)
        if not bbox_val:
            return
        x, y, w, h = bbox_val

        current_val: str = str(trv_target.set(item_id, column_id))
        # 狭いセルでも複数行編集しやすいよう最小サイズ (250x80) を確保してポップアップを生成
        frm_edit, fws_text_scrolled_obj = (
            self._fws_view_sqlite_viewer_obj.create_inline_edit_popup(
                x=int(x),
                y=int(y),
                width=max(int(w), 250),
                height=max(int(h) * 4, 80),
                initial_text=current_val,
            )
        )

        fws_text_scrolled_obj.text_widget.bind(
            "<Return>",
            partial(
                self._on_inline_edit_commit,
                trv_target,
                item_id,
                frm_edit,
                fws_text_scrolled_obj,
                current_val,
                table_name,
                original_tuple,
                columns,
                target_col_name,
            ),
        )
        fws_text_scrolled_obj.text_widget.bind(
            "<Escape>",
            partial(self._on_inline_edit_cancel, frm_edit),
        )
        fws_text_scrolled_obj.text_widget.bind(
            "<FocusOut>",
            partial(self._on_inline_edit_cancel, frm_edit),
        )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def _on_inline_edit_commit(
        self,
        trv_target: ttk.Treeview,
        item_id: str,
        frm_edit: ttk.Frame,
        fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled,
        current_val: str,
        table_name: str,
        original_tuple: tuple[Any, ...],
        columns: list[str],
        target_col_name: str,
        event: Any,
    ) -> str:
        """
        Summary:
            インライン編集ポップアップでのEnter確定処理を行います。
        Description:
            Shift+Enterの場合は改行を許容し、通常のEnterの場合は変更有無を確認して
            レコード更新およびグリッド再読み込み・選択状態復元を行います。
        Args:
            trv_target: ttk.Treeview - 結果表示用Treeview。
            item_id: str - 編集開始時の行ID。
            frm_edit: ttk.Frame - 編集ポップアップフレーム。
            fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled - 編集用スクロールテキスト。
            current_val: str - 編集開始時のセル文字列。
            table_name: str - 更新対象テーブル名。
            original_tuple: tuple[Any, ...] - 編集前の行タプル。
            columns: list[str] - カラム名リスト。
            target_col_name: str - 更新対象カラム名。
            event: Any - キーイベントオブジェクト。
        Returns:
            str - Shift+Enter時は空文字、確定時は "break"。
        """
        # Shiftキー押下中（bit 0）は標準の改行挿入を許可し、通常Enterのみで確定処理へ進む
        if event.state & 0x0001:
            return ""

        new_val: str = str(fws_text_scrolled_obj.get("1.0", "end-1c"))
        if frm_edit.winfo_exists():
            frm_edit.destroy()
        if new_val == current_val:
            return "break"

        old_row_dict: dict[str, Any] = {col: val for col, val in zip(columns, original_tuple)}
        try:
            updated_count: int = self._fws_logic_sqlite_viewer_obj.update_record(
                table_name,
                target_col_name,
                new_val,
                old_row_dict,
            )
            if updated_count > 0:
                self._set_status(
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_INFO_RECORDS_UPDATED,
                        [updated_count],
                    ),
                    is_error=False,
                    timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
                )
                # 再クエリ実行でアイテムIDが振り直されるため、事前に選択・フォーカス行の数値インデックスを退避
                selected_indices: list[int] = [trv_target.index(item) for item in trv_target.selection()]
                focus_index: int | None = trv_target.index(item_id) if item_id else None

                self._refresh_current_query()

                # 再描画後のTreeviewアイテムへ退避した選択・フォーカス・スクロール位置を復元
                children: tuple[str, ...] = trv_target.get_children()
                if children:
                    for idx in selected_indices:
                        if 0 <= idx < len(children):
                            trv_target.selection_add(children[idx])
                    if focus_index is not None and 0 <= focus_index < len(children):
                        focus_item: str = children[focus_index]
                        trv_target.focus(focus_item)
                        trv_target.see(focus_item)
            else:
                self._set_status(
                    fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_WARN_NO_RECORDS_UPDATED),
                    is_error=True,
                    timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
                )
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_UPDATE_RECORD, str(exc)],
                ),
                is_error=True,
                timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
            )
        return "break"

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def _on_inline_edit_cancel(self, frm_edit: ttk.Frame, event: Any = None) -> None:
        """
        Summary:
            インライン編集ポップアップを破棄して編集をキャンセルします。
        Description:
            Escapeキー押下またはフォーカス喪失時に編集枠が存在すれば破棄します。
        Args:
            frm_edit: ttk.Frame - 破棄対象の編集ポップアップフレーム。
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        if frm_edit.winfo_exists():
            frm_edit.destroy()

    def _refresh_current_query(self) -> None:
        """
        Summary:
            直近に実行したSELECTクエリを再実行して結果表示を更新します。
        Description:
            更新系SQLの誤再実行を防ぐため、_get_effective_select_sql() を優先して取得し、
            SELECT文である場合のみ再実行を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 更新系SQLを誤って再実行しないよう、直近の有効SELECT文のみを対象とする安全ガード
        effective_sql: str = self._get_effective_select_sql()
        if not effective_sql:
            effective_sql = self._get_sql_query()
        if re.match(r"^\s*SELECT\b", effective_sql, re.IGNORECASE):
            self._execute_sql(effective_sql)

    def _set_db_path(self, db_path: str) -> None:
        """
        Summary:
            DBパス入力欄の文字列を更新します。
        Description:
            既存の入力をクリアし、指定されたデータベースパスを挿入します。
        Args:
            db_path: str - 設定するDBパス文字列。
        Returns:
            None - 戻り値なし。
        """
        ent_db_path: ttk.Entry = self._fws_view_sqlite_viewer_obj.ent_db_path
        ent_db_path.delete(0, tk.END)
        ent_db_path.insert(0, db_path)

    def _get_db_path(self) -> str:
        """
        Summary:
            DBパス入力欄から入力文字列を取得します。
        Description:
            前後空白を除去したDBパス文字列を返却します。
        Args:
            なし
        Returns:
            str - DBパス文字列。
        """
        return self._fws_view_sqlite_viewer_obj.ent_db_path.get().strip()

    def _get_sql_query(self) -> str:
        """
        Summary:
            SQLエディタから実行対象のSQL文字列を取得します。
        Description:
            テキストが選択されている場合は選択範囲、未選択の場合はエディタ全文を返却します。
        Args:
            なし
        Returns:
            str - 実行対象SQL文字列。
        """
        txt_sql: tk.Text = self._fws_view_sqlite_viewer_obj.txt_sql
        sel_ranges: tuple[Any, ...] = txt_sql.tag_ranges(tk.SEL)
        if sel_ranges:
            return str(txt_sql.get(sel_ranges[0], sel_ranges[1])).strip()
        return str(txt_sql.get("1.0", tk.END)).strip()

    def _update_tables_list(self, tables_dict: dict[str, dict[str, list[str]]]) -> None:
        """
        Summary:
            テーブル一覧ツリーを階層化して再描画します。
        Description:
            既存ノードの開閉状態を記憶した上でツリーを再構築し、DB・Tables・Views階層を描画します。
        Args:
            tables_dict: dict[str, dict[str, list[str]]] - DBエイリアス別テーブル・ビュー一覧辞書。
        Returns:
            None - 戻り値なし。
        """
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables

        # 1. 再描画前に全ノードの開閉状態（open）を反復走査で退避
        open_states: dict[str, Any] = {}
        nodes_to_process: list[str] = list(trv_tables.get_children())
        while nodes_to_process:
            node: str = nodes_to_process.pop()
            open_states[node] = trv_tables.item(node, "open")
            nodes_to_process.extend(trv_tables.get_children(node))

        for item in trv_tables.get_children():
            trv_tables.delete(item)

        # 2. DBノード -> Tables/Viewsフォルダ -> 各オブジェクトの階層を再構築し開閉状態を復元
        for db_alias, obj_dict in tables_dict.items():
            db_id: str = f"db_{db_alias}"
            is_open: Any = open_states.get(db_id, True)
            parent_id: str = trv_tables.insert("", tk.END, iid=db_id, text=db_alias, open=is_open)

            tables: list[str] = obj_dict.get("Tables", [])
            if tables:
                tbl_folder_id: str = f"folder_tables_{db_alias}"
                is_tbl_open: Any = open_states.get(tbl_folder_id, False)
                trv_tables.insert(parent_id, tk.END, iid=tbl_folder_id, text="Tables", open=is_tbl_open)
                for table in tables:
                    trv_tables.insert(
                        tbl_folder_id,
                        tk.END,
                        iid=f"tbl_{db_alias}_{table}",
                        text=table,
                        values=(db_alias, table),
                    )

            views: list[str] = obj_dict.get("Views", [])
            if views:
                vw_folder_id: str = f"folder_views_{db_alias}"
                is_vw_open: Any = open_states.get(vw_folder_id, False)
                trv_tables.insert(parent_id, tk.END, iid=vw_folder_id, text="Views", open=is_vw_open)
                for view_name in views:
                    trv_tables.insert(
                        vw_folder_id,
                        tk.END,
                        iid=f"vw_{db_alias}_{view_name}",
                        text=view_name,
                        values=(db_alias, view_name),
                    )

    def _get_table_info(self, item_id: str) -> tuple[str, str]:
        """
        Summary:
            テーブル一覧ツリーのノードIDからテーブル名とエイリアスを取得します。
        Description:
            選択されたツリーノードの text と values からテーブル名・エイリアス名を抽出します。
        Args:
            item_id: str - TreeviewアイテムID。
        Returns:
            tuple[str, str] - (テーブル名, エイリアス名) のタプル。
        """
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        table_name: str = str(trv_tables.item(item_id, "text"))
        values: Any = trv_tables.item(item_id, "values")
        alias: str = str(values[0]) if values else "main"
        return (table_name, alias)

    def _copy_text_to_clipboard(self, text: str) -> None:
        """
        Summary:
            指定された文字列をクリップボードへコピーし、ステータスバーへ通知します。
        Description:
            クリップボードをクリアしてテキストを設定し、タイムアウト付きでコピー完了メッセージを表示します。
        Args:
            text: str - コピーする文字列。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_obj.clipboard_clear()
        self._fws_view_sqlite_viewer_obj.clipboard_append(text)
        self._set_status(
            fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_COPIED_TEXT, [text]),
            timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
        )

    def _update_schema_list(self, schema_list: list[dict[str, Any]]) -> None:
        """
        Summary:
            スキーマ詳細Treeviewの表示内容を更新します。
        Description:
            既存行をすべて削除し、スキーマ情報辞書リストをストライプタグ付きで挿入します。
        Args:
            schema_list: list[dict[str, Any]] - スキーマ情報辞書のリスト。
        Returns:
            None - 戻り値なし。
        """
        trv_schema: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_schema
        for item in trv_schema.get_children():
            trv_schema.delete(item)

        for index, schema in enumerate(schema_list):
            tag: str = "even" if index % 2 == 0 else "odd"
            trv_schema.insert(
                "",
                tk.END,
                values=(
                    schema.get("name", ""),
                    schema.get("type_name", ""),
                    "YES" if int(schema.get("pk", 0)) > 0 else "",
                    "YES" if int(schema.get("notnull", 0)) == 1 else "",
                ),
                tags=(tag,),
            )

    def _clear_results(self) -> None:
        """
        Summary:
            クエリ結果グリッドの表示内容をクリアします。
        Description:
            結果Treeviewの全行と列定義を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        trv_results: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_results
        trv_results.delete(*trv_results.get_children())
        trv_results["columns"] = ()

    def _update_results(self, result_data: dict[str, Any]) -> None:
        """
        Summary:
            クエリ実行結果を結果グリッドおよびステータスバーへ反映します。
        Description:
            エラー時はエラーメッセージを表示し、成功時は結果列と行データをストライプ付きで描画して
            件数・実行時間をステータスバーに表示します。
        Args:
            result_data: dict[str, Any] - クエリ実行結果辞書。
        Returns:
            None - 戻り値なし。
        """
        self._clear_results()

        if not result_data["is_success"]:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_RUN_QUERY, str(result_data["error_message"])],
                ),
                is_error=True,
            )
            return

        trv_results: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_results
        columns: list[str] = result_data["columns"]
        rows: list[tuple[Any, ...]] = result_data["rows"]
        rowcount: int = int(result_data["rowcount"])
        exec_ms: str = f"{float(result_data['execution_time_ms']):.2f}"

        # columns 有無により SELECT系（グリッド描画＋取得件数通知）と更新系（作用件数通知のみ）を分岐
        if columns:
            trv_results["columns"] = columns
            for col in columns:
                trv_results.heading(col, text=col)
                trv_results.column(col, width=100, anchor=tk.W)

            for index, row in enumerate(rows):
                tag: str = "even" if index % 2 == 0 else "odd"
                trv_results.insert("", tk.END, values=row, tags=(tag,))

            status_msg: str = fws_const_sqlite_viewer.get_message(
                fws_const_sqlite_viewer.MSG_INFO_QUERY_SELECT_DONE,
                [rowcount, exec_ms],
            )
        else:
            status_msg = fws_const_sqlite_viewer.get_message(
                fws_const_sqlite_viewer.MSG_INFO_QUERY_EXEC_DONE,
                [rowcount, exec_ms],
            )

        self._set_status(status_msg, is_error=False)

    def _set_status(self, msg: str, is_error: bool = False, timeout_ms: int = 0) -> None:
        """
        Summary:
            ステータスバーのテキストおよび文字色を更新します。
        Description:
            現在のカラーモードに応じた文字色を取得して設定し、タイムアウト指定時はタイマーを登録します。
        Args:
            msg: str - 表示メッセージ文字列。
            is_error: bool - エラー表示フラグ（デフォルト: False）。
            timeout_ms: int - 指定ミリ秒後に待機中へ戻す時間（0で自動復帰なし）。
        Returns:
            None - 戻り値なし。
        """
        # 既存の自動復帰タイマーが残っていると新メッセージが早期上書きされるため先に解除
        if self._status_timer_id is not None:
            self._fws_view_sqlite_viewer_obj.after_cancel(self._status_timer_id)
            self._status_timer_id = None

        fg_color: str = fws_gui_util_style.get_status_fg_color(is_error=is_error)
        self._fws_view_sqlite_viewer_obj.lbl_status.configure(text=msg, foreground=fg_color)

        if timeout_ms > 0:
            self._status_timer_id = self._fws_view_sqlite_viewer_obj.after(timeout_ms, self._reset_status)

    def _reset_status(self) -> None:
        """
        Summary:
            ステータスバーをデフォルト待機状態へ戻します。
        Description:
            タイマーIDをリセットした上で待機中メッセージを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._status_timer_id = None
        self._set_status(fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_READY))

    def _load_db(self, db_path: str, is_main: bool = False) -> None:
        """
        Summary:
            データベースに接続または既存接続へアタッチし、テーブル一覧を更新します。
        Description:
            メイン接続が既に存在し is_main=False の場合はアタッチを実行します。
            メイン接続時は各種一覧・結果グリッドをリセットして接続状態を表示します。
        Args:
            db_path: str - データベースファイルパス。
            is_main: bool - メインDBとして接続する場合は True。
        Returns:
            None - 戻り値なし。
        """
        # 既にメインDB接続済みで明示的な is_main=True でない場合は追加アタッチとして扱う
        if not is_main and self._fws_logic_sqlite_viewer_obj.is_connected():
            self._attach_db(db_path)
            return

        try:
            tables: dict[str, dict[str, list[str]]] = self._fws_logic_sqlite_viewer_obj.load_db(db_path)
            self._set_db_path(db_path)
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_DB_CONNECTED,
                    [db_path],
                )
            )
            self._update_tables_list(tables)
            self._clear_results()
            self._update_schema_list([])
        except Exception as exc:
            # メインDB接続失敗時は不整合状態を残さないよう画面表示と接続をリセット
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_CONNECT, str(exc)],
                ),
                is_error=True,
            )
            self._update_tables_list({})
            self._clear_results()
            self._fws_logic_sqlite_viewer_obj.close_db()

    def _attach_db(self, db_path: str) -> None:
        """
        Summary:
            追加のデータベースを現在の接続へアタッチします。
        Description:
            Logic層でエイリアス決定とATTACHを実行し、テーブルツリー一覧を再描画します。
        Args:
            db_path: str - アタッチ対象DBファイルパス。
        Returns:
            None - 戻り値なし。
        """
        try:
            alias: str = self._fws_logic_sqlite_viewer_obj.attach_db(db_path)
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_DB_ATTACHED,
                    [db_path, alias],
                )
            )
            tables: dict[str, dict[str, list[str]]] = self._fws_logic_sqlite_viewer_obj.get_tables()
            self._update_tables_list(tables)
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_ATTACH, str(exc)],
                ),
                is_error=True,
            )

    def _copy_treeview_selection(self, trv_target: ttk.Treeview, include_header: bool = False) -> None:
        """
        Summary:
            Treeviewの選択行をクリップボードへコピーします。
        Description:
            選択行の各セル値をタブ区切り・行改行区切りでクリップボードへ書き込みます。
            include_header が True の場合は列見出し文字列を先頭行へ付与します。
        Args:
            trv_target: ttk.Treeview - 対象のTreeview。
            include_header: bool - 先頭へヘッダー行を付与する場合は True（デフォルト: False）。
        Returns:
            None - 戻り値なし。
        """
        selected_items: tuple[str, ...] = trv_target.selection()
        if not selected_items:
            return

        copied_lines: list[str] = []
        if include_header:
            columns: Any = trv_target["columns"]
            header_texts: list[str] = [str(trv_target.heading(col, "text")) for col in columns]
            copied_lines.append("\t".join(header_texts))

        for item in selected_items:
            values: Any = trv_target.item(item, "values")
            copied_lines.append("\t".join(str(v) for v in values))

        clipboard_text: str = "\n".join(copied_lines)
        self._fws_view_sqlite_viewer_obj.clipboard_clear()
        self._fws_view_sqlite_viewer_obj.clipboard_append(clipboard_text)
        msg_id: str = (
            fws_const_sqlite_viewer.MSG_INFO_COPIED_ROWS_WITH_HEADER
            if include_header
            else fws_const_sqlite_viewer.MSG_INFO_COPIED_ROWS
        )
        self._set_status(
            fws_const_sqlite_viewer.get_message(msg_id, [len(selected_items)]),
            timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
        )

    def _copy_cell_value(self, trv_target: ttk.Treeview, event: Any) -> None:
        """
        Summary:
            ダブルクリックされたTreeviewセルの値をクリップボードへコピーします。
        Description:
            セル領域を特定して値をクリップボードへ格納し、長い値の場合は省略表示でステータス通知します。
        Args:
            trv_target: ttk.Treeview - 対象のTreeview。
            event: Any - マウスイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        region: str = trv_target.identify("region", event.x, event.y)
        if region != "cell":
            return

        col: str = trv_target.identify_column(event.x)
        item: str = trv_target.identify_row(event.y)
        if not col or not item:
            return

        col_index: int = int(col.replace("#", "")) - 1
        values: Any = trv_target.item(item, "values")
        if col_index < 0 or col_index >= len(values):
            return

        cell_value: str = str(values[col_index])
        self._fws_view_sqlite_viewer_obj.clipboard_clear()
        self._fws_view_sqlite_viewer_obj.clipboard_append(cell_value)

        display_val: str = cell_value if len(cell_value) <= 30 else cell_value[:27] + "..."
        self._set_status(
            fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_COPIED_TEXT, [display_val]),
            timeout_ms=fws_const_sqlite_viewer.STATUS_MESSAGE_TIMEOUT_MS,
        )

    def _show_execution_history_dialog(self, history: list[tuple[str, int]]) -> None:
        """
        Summary:
            複数クエリの実行履歴ダイアログを表示します。
        Description:
            既存の履歴ウィンドウがあれば破棄した上で新規インスタンスを生成し、履歴データを流し込みます。
        Args:
            history: list[tuple[str, int]] - (クエリ文字列, 処理件数) のタプルリスト。
        Returns:
            None - 戻り値なし。
        """
        # 多重起動を防ぐため、既存の履歴ダイアログが生存していれば破棄してから再生成
        if (
            self._fws_event_sqlite_viewer_history_obj is not None
            and self._fws_event_sqlite_viewer_history_obj.winfo_exists()
        ):
            self._fws_event_sqlite_viewer_history_obj.destroy()

        self._fws_event_sqlite_viewer_history_obj = (
            fws_event_sqlite_viewer_history.FwsEventSqliteViewerHistory(
                self._fws_view_sqlite_viewer_obj
            )
        )
        self._fws_event_sqlite_viewer_history_obj.show_dialog(history)

    def _on_create_table_success(self, sql: str) -> None:
        """
        Summary:
            テーブル作成ダイアログからの実行コールバックを処理します。
        Description:
            生成された CREATE TABLE 文を実行し、結果ダイアログ通知とテーブル一覧更新を行います。
        Args:
            sql: str - 実行する CREATE TABLE SQL文字列。
        Returns:
            None - 戻り値なし。
        """
        result_data: dict[str, Any] = self._fws_logic_sqlite_viewer_obj.run_query(sql)
        if not result_data["is_success"]:
            fws_gui_util_dialog.show_error(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_ERROR),
                str(result_data["error_message"]),
                parent=self._fws_view_sqlite_viewer_obj,
            )
            return

        fws_gui_util_dialog.show_info(
            fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_DONE),
            fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_TABLE_CREATED),
            parent=self._fws_view_sqlite_viewer_obj,
        )
        self._refresh_db_tables()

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
            Logic層でバルクインサートを実行し、対象テーブルを表示中であれば再読み込みした上で挿入件数を返却します。
        Args:
            table_name: str - 挿入先テーブル名。
            alias: str - 対象データベースエイリアス名。
            data: str - ファイルパスまたはテキストデータ。
            is_file: bool - ファイル入力の場合は True。
            delimiter: str - 区切り文字。
            has_header: bool - 先頭行ヘッダー有無。
        Returns:
            int - 挿入された行数。
        """
        rowcount: int = self._fws_logic_sqlite_viewer_obj.bulk_insert(
            table_name=table_name,
            alias=alias,
            data=data,
            is_file=is_file,
            delimiter=delimiter,
            has_header=has_header,
        )
        self._refresh_after_insert(table_name)
        return rowcount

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
            Logic層で1レコードを挿入し、1件以上挿入された場合は直近クエリを再実行して件数を返却します。
        Args:
            table_name: str - 挿入先テーブル名。
            alias: str - 対象データベースエイリアス名。
            new_row_dict: dict[str, Any] - 挿入データ辞書。
        Returns:
            int - 挿入された行数。
        """
        inserted_count: int = self._fws_logic_sqlite_viewer_obj.insert_record(
            table_name,
            alias,
            new_row_dict,
        )
        if inserted_count > 0:
            self._refresh_current_query()
        return inserted_count

    def _refresh_after_insert(self, table_name: str) -> None:
        """
        Summary:
            データ挿入後、表示中クエリが対象テーブルを含む場合に結果を再読み込みします。
        Description:
            SQLエディタまたは直近クエリが大文字小文字を区別せず該当テーブルを参照していれば再実行します。
        Args:
            table_name: str - 対象テーブル名。
        Returns:
            None - 戻り値なし。
        """
        current_query: str = self._fws_view_sqlite_viewer_obj.txt_sql.get("1.0", tk.END).strip()
        effective_sql: str = self._get_effective_select_sql()
        escaped_table: str = re.escape(table_name)
        # エイリアス修飾・引用符付きの FROM 句または ."table" 形式から対象テーブル参照を判定
        table_pattern: re.Pattern[str] = re.compile(
            rf'(?:FROM\s+(?:["`\[]?[a-zA-Z0-9_]+["`\]]?\.)?["`\[]?{escaped_table}["`\]]?(?:\s|;|$)|\."{escaped_table}")',
            re.IGNORECASE,
        )
        if table_pattern.search(current_query) or table_pattern.search(effective_sql):
            self._refresh_current_query()

    def _refresh_db_tables(self) -> None:
        """
        Summary:
            テーブルおよびビュー一覧ツリーを再読み込みします。
        Description:
            Logic層から最新のテーブル・ビュー一覧を取得してツリーを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        tables: dict[str, dict[str, list[str]]] = self._fws_logic_sqlite_viewer_obj.get_tables()
        self._update_tables_list(tables)

    def _detach_db(self, alias: str) -> None:
        """
        Summary:
            指定されたエイリアスのデータベースをデタッチします。
        Description:
            デタッチ後にスキーマ詳細をクリアし、"main" の場合は入力欄と結果グリッドも初期化します。
        Args:
            alias: str - デタッチするデータベースのエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        try:
            self._fws_logic_sqlite_viewer_obj.detach_db(alias)
            self._update_schema_list([])
            self._fws_view_sqlite_viewer_obj.frm_schema.configure(text="Schema Details")
            if alias == "main":
                self._set_db_path("")
                self._clear_results()
                self._set_status(
                    fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_DB_CLOSED)
                )
            else:
                self._set_status(
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_INFO_DB_DETACHED,
                        [alias],
                    )
                )
            self._refresh_db_tables()
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_DB_DETACH, str(exc)],
                ),
                is_error=True,
            )

    def _generate_recreate_script(self, table_name: str, alias: str) -> None:
        """
        Summary:
            テーブル再作成スクリプトを生成し、SQLエディタへ挿入します。
        Description:
            Logic層から再作成スクリプトを取得し、SQLエディタ末尾（空なら先頭）へ追記します。
        Args:
            table_name: str - 対象テーブル名。
            alias: str - 対象データベースエイリアス名。
        Returns:
            None - 戻り値なし。
        """
        try:
            script: str = self._fws_logic_sqlite_viewer_obj.generate_recreate_script(table_name, alias)
            if not script:
                self._set_status(
                    fws_const_sqlite_viewer.get_message(
                        fws_const_sqlite_viewer.MSG_ERR_RECREATE_SCRIPT_FAILED,
                        [table_name],
                    ),
                    is_error=True,
                )
                return

            txt_sql: tk.Text = self._fws_view_sqlite_viewer_obj.txt_sql
            current_text: str = txt_sql.get("1.0", tk.END).strip()
            if current_text:
                txt_sql.insert(tk.END, "\n\n" + script)
            else:
                txt_sql.insert(tk.END, script)

            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_RECREATE_SCRIPT_GENERATED,
                    [table_name],
                )
            )
        except Exception as exc:
            self._set_status(
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_GENERATE_SQL, str(exc)],
                ),
                is_error=True,
            )

    def _calc_schema_drop_position(self, local_y: int) -> tuple[int, int | None]:
        """
        Summary:
            ドラッグ位置のY座標からスキーマ挿入インデックスとインジケータY座標を算出します。
        Description:
            展開中の可視行リストと各スキーマセクションの行範囲を構築し、
            可視行アンカー基準で各セクション中央の仮想Y座標と local_y を比較して挿入位置（1以上）と境界Y座標を求めます。
        Args:
            local_y: int - trv_tables 上端基準の相対Y座標。
        Returns:
            tuple[int, int | None] - (挿入インデックス, インジケータ表示Y座標) のタプル。
        """
        trv_tables: ttk.Treeview = self._fws_view_sqlite_viewer_obj.trv_tables
        db_nodes: tuple[str, ...] = trv_tables.get_children("")
        # 1. 展開中の可視行リストと各DBセクションの行インデックス範囲を構築
        visible_rows: list[str] = []
        db_ranges: list[tuple[int, int]] = []
        for node_id in db_nodes:
            start_row: int = len(visible_rows)
            self._collect_visible_tree_rows(trv_tables, node_id, visible_rows)
            end_row: int = len(visible_rows) - 1
            db_ranges.append((start_row, end_row))

        # 2. 画面内に描画済みの先頭可視行から基準Y座標・1行高さを取得（スクロール時でも仮想Y算出可能にする）
        anchor_idx: int = -1
        anchor_y: int = 0
        row_h: int = 0
        for idx, row_id in enumerate(visible_rows):
            bbox_val: Any = trv_tables.bbox(row_id)
            if bbox_val:
                anchor_idx = idx
                anchor_y = int(bbox_val[1])
                row_h = int(bbox_val[3])
                break
        if anchor_idx < 0 or row_h <= 0:
            return (1, None)

        # 3. main(index 0)を除外した各DBセクションの中央Y座標とカーソル位置を比較し挿入位置を決定
        target_index: int = len(db_nodes)
        for idx in range(1, len(db_nodes)):
            start_row, end_row = db_ranges[idx]
            mid_y: float = anchor_y + (((start_row + end_row + 1) / 2.0) - anchor_idx) * row_h
            if float(local_y) < mid_y:
                target_index = idx
                break

        boundary_row_idx: int = (
            db_ranges[target_index][0] if target_index < len(db_nodes) else len(visible_rows)
        )
        indicator_y: int = anchor_y + (boundary_row_idx - anchor_idx) * row_h
        return (target_index, indicator_y)

    def _collect_visible_tree_rows(
        self,
        trv_tables: ttk.Treeview,
        node_id: str,
        visible_rows: list[str],
    ) -> None:
        """
        Summary:
            展開中の可視ツリーノードIDを画面表示順に再帰収集します。
        Description:
            指定ノードを visible_rows へ追加し、ノードが展開（open）状態である場合のみ子ノードを再帰収集します。
        Args:
            trv_tables: ttk.Treeview - 対象のテーブル一覧Treeview。
            node_id: str - 走査開始ノードID。
            visible_rows: list[str] - 収集先の可視行IDリスト。
        Returns:
            None - 戻り値なし。
        """
        visible_rows.append(node_id)
        if trv_tables.item(node_id, "open"):
            for child_id in trv_tables.get_children(node_id):
                self._collect_visible_tree_rows(trv_tables, child_id, visible_rows)

    def _show_schema_drop_indicator(self, indicator_y: int | None) -> None:
        """
        Summary:
            ドロップ位置インジケータの表示位置更新または非表示化を行います。
        Description:
            算出されたY座標がTreeview可視範囲内であれば座標をクランプしてView側インジケータを表示し、
            範囲外または未算出の場合は非表示にします。
        Args:
            indicator_y: int | None - インジケータ表示予定Y座標（表示不可時は None）。
        Returns:
            None - 戻り値なし。
        """
        trv_height: int = self._fws_view_sqlite_viewer_obj.trv_tables.winfo_height()
        if indicator_y is None or indicator_y < 0 or indicator_y > trv_height:
            self._fws_view_sqlite_viewer_obj.hide_tables_drop_indicator()
            return

        # 高さ3pxのインジケータがTreeview下端からはみ出さないよう 0 .. (trv_height - 3) へクランプ
        clamped_y: int = max(0, min(indicator_y - 1, trv_height - 3))
        self._fws_view_sqlite_viewer_obj.show_tables_drop_indicator(clamped_y)

    def _reset_schema_drag_state(self) -> None:
        """
        Summary:
            スキーマノードD&Dに関する内部状態と表示を初期化します。
        Description:
            ドラッグ関連インスタンス変数を初期値へ戻し、インジケータ非表示およびカーソル復元を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._drag_schema_item = ""
        self._drag_start_y = 0
        self._is_dragging_schema = False
        self._drag_target_index = -1
        # アプリ終了時などウィジェット破棄済みのタイミングで呼ばれても安全にリセットを完了させる
        try:
            if self._fws_view_sqlite_viewer_obj.frm_tables_drop_indicator.winfo_exists():
                self._fws_view_sqlite_viewer_obj.hide_tables_drop_indicator()
            if self._fws_view_sqlite_viewer_obj.trv_tables.winfo_exists():
                self._fws_view_sqlite_viewer_obj.trv_tables.configure(cursor="")
        except tk.TclError:
            pass
    #endregion
#endregion
