"""
Summary:
    SQLite Viewer バルクインサートダイアログ用イベントモジュール。
Description:
    バルクインサート設定ダイアログのUIイベント制御、入力ソース切替による活性・非活性配色同期、
    コールバック経由のバルクインサート実行、およびウィンドウサイズ復元/保存を行います。
ScreenName:
    バルクインサートダイアログ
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
from fws_apps.tkinter.fws_sqlite_viewer.views.logic import fws_logic_sqlite_viewer_bulk_insert
from fws_apps.tkinter.fws_sqlite_viewer.views.view import fws_view_sqlite_viewer_bulk_insert
#endregion

#region classes
class FwsEventSqliteViewerBulkInsert:
    """
    Summary:
        バルクインサート設定ダイアログのイベントハンドラクラス。
    Description:
        View・Logicを初期化し、入力ソース切替、ファイル選択、バリデーション、
        コールバック経由のバルクインサート実行を制御します。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Widget,
        table_name: str,
        alias: str,
        on_execute_callback: Callable[[str, str, str, bool, str, bool], int],
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ダイアログViewおよびLogicを生成し、テーマ・最前面継承・中央配置ジオメトリを適用してイベントを接続します。
        Args:
            parent: tk.Widget - 親ウィンドウ。
            table_name: str - 挿入先のテーブル名。
            alias: str - 対象データベースエイリアス名。
            on_execute_callback: Callable[[str, str, str, bool, str, bool], int] - バルクインサート実行コールバック。
        Returns:
            None - 戻り値なし。
        """
        self._table_name: str = table_name
        """str - 挿入先テーブル名"""
        self._alias: str = alias
        """str - 対象データベースエイリアス名"""
        self._on_execute_callback: Callable[[str, str, str, bool, str, bool], int] = on_execute_callback
        """Callable[[str, str, str, bool, str, bool], int] - バルクインサート実行コールバック"""
        self._fws_logic_sqlite_viewer_bulk_insert_obj: (
            fws_logic_sqlite_viewer_bulk_insert.FwsLogicSqliteViewerBulkInsert
        ) = fws_logic_sqlite_viewer_bulk_insert.FwsLogicSqliteViewerBulkInsert()
        """fws_logic_sqlite_viewer_bulk_insert.FwsLogicSqliteViewerBulkInsert - バルクインサートロジックオブジェクト"""
        self._fws_view_sqlite_viewer_bulk_insert_obj: (
            fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert
        ) = fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert(parent)
        """fws_view_sqlite_viewer_bulk_insert.FwsViewSqliteViewerBulkInsert - バルクインサートビューオブジェクト"""

        self._init_window(parent)
        self._bind_events()
        self._update_states()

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
        self._fws_view_sqlite_viewer_bulk_insert_obj.title(f"Bulk Insert to {self._table_name}")
        fws_gui_util_style.apply_widget_theme(self._fws_view_sqlite_viewer_bulk_insert_obj)

        # セッション保存サイズまたは既定サイズを親ウィンドウ中央へ配置し最前面属性を継承
        geom: str = fws_const_sqlite_viewer.load_window_geometry(
            fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_BULK_INSERT,
            "600x400",
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_sqlite_viewer_bulk_insert_obj,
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
            ラジオボタン・参照ボタン・実行ボタン・キャンセルボタンおよび終了・破棄イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_sqlite_viewer_bulk_insert_obj.rdo_file.configure(command=self.rdo_source_select)
        self._fws_view_sqlite_viewer_bulk_insert_obj.rdo_text.configure(command=self.rdo_source_select)
        self._fws_view_sqlite_viewer_bulk_insert_obj.btn_browse.configure(command=self.btn_browse_click)
        self._fws_view_sqlite_viewer_bulk_insert_obj.btn_execute.configure(command=self.btn_execute_click)
        self._fws_view_sqlite_viewer_bulk_insert_obj.btn_cancel.configure(command=self.btn_cancel_click)
        self._fws_view_sqlite_viewer_bulk_insert_obj.protocol("WM_DELETE_WINDOW", self.btn_cancel_click)
        # "+" 指定により既存のDestroyバインドを上書きせず追加登録する
        self._fws_view_sqlite_viewer_bulk_insert_obj.bind("<Destroy>", self._win_bulk_insert_close, "+")
    #endregion

    #region Public Methods
    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def rdo_source_select(self) -> None:
        """
        Summary:
            入力ソース選択ラジオボタン押下時の処理を行います。
        Description:
            選択された入力ソース（ファイルまたはテキスト）に応じて入力欄の活性状態および配色を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            FileまたはTextラジオボタンをクリック - 選択に応じてファイル欄またはテキスト欄が活性化する。
        """
        self._update_states()

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_browse_click(self) -> None:
        """
        Summary:
            ファイル参照ボタン押下時の処理を行います。
        Description:
            ファイル選択ダイアログを開き、選択されたCSV/TSVファイルパスを入力欄に設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Browse...ボタンをクリック - ファイル選択ダイアログが開き、選択パスが入力欄に設定される。
        """
        file_path: str = fws_gui_util_dialog.ask_open_file(
            title="Select Import File",
            filetypes=(("CSV/TSV Files", "*.csv *.tsv"), ("All Files", "*.*")),
            parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
        )
        if file_path:
            self._fws_view_sqlite_viewer_bulk_insert_obj.var_filepath.set(file_path)

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_execute_click(self) -> None:
        """
        Summary:
            実行ボタン押下時の処理を行います。
        Description:
            入力データの検証を行い、問題がなければコールバック経由でバルクインサートを実行し、
            挿入件数ダイアログを表示してダイアログを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Executeボタンをクリック - バリデーション後にバルクインサートが実行され、結果が通知される。
        """
        # 1. 入力ソースに応じたデータ取得（Text末尾の自動改行を除外するため "end-1c" を使用）と検証
        is_file: bool = self._fws_view_sqlite_viewer_bulk_insert_obj.var_source.get() == "file"
        data: str = (
            self._fws_view_sqlite_viewer_bulk_insert_obj.var_filepath.get()
            if is_file
            else str(self._fws_view_sqlite_viewer_bulk_insert_obj.txt_data.get("1.0", "end-1c"))
        )

        is_valid, warn_msg = self._fws_logic_sqlite_viewer_bulk_insert_obj.validate_input(data, is_file)
        if not is_valid:
            fws_gui_util_dialog.show_warning(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_WARNING),
                warn_msg,
                parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
            )
            return

        # 2. UI表示ラベルから実区切り文字・ヘッダー有無を解決
        delimiter: str = (
            "\t"
            if "\\t" in self._fws_view_sqlite_viewer_bulk_insert_obj.var_delimiter.get()
            else ","
        )
        has_header: bool = self._fws_view_sqlite_viewer_bulk_insert_obj.var_header.get()

        # 3. コールバック経由で一括挿入を実行し、結果ダイアログ通知後にダイアログを閉じる
        try:
            rowcount: int = self._on_execute_callback(
                self._table_name,
                self._alias,
                data,
                is_file,
                delimiter,
                has_header,
            )
            fws_gui_util_dialog.show_info(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_DONE),
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_INFO_RECORDS_INSERTED,
                    [rowcount],
                ),
                parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
            )
            self._fws_view_sqlite_viewer_bulk_insert_obj.destroy()
        except Exception as exc:
            fws_gui_util_dialog.show_error(
                fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_PARAM_ERROR),
                fws_const_sqlite_viewer.get_message(
                    fws_const_sqlite_viewer.MSG_ERR_ACTION_FAILED,
                    [fws_const_sqlite_viewer.MSG_PARAM_BULK_INSERT, str(exc)],
                ),
                parent=self._fws_view_sqlite_viewer_bulk_insert_obj,
            )

    @fws_const_sqlite_viewer.APP_EVENT_EXCEPTION.catch_exception
    def btn_cancel_click(self) -> None:
        """
        Summary:
            キャンセルボタン押下時の処理を行います。
        Description:
            バルクインサートダイアログを破棄して閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Cancelボタンをクリック - ダイアログが閉じる。
        """
        self._fws_view_sqlite_viewer_bulk_insert_obj.destroy()
    #endregion

    #region Private Methods
    def _update_states(self) -> None:
        """
        Summary:
            入力ソースの選択状態に応じて各入力ウィジェットの活性状態および配色を切り替えます。
        Description:
            ファイル選択時はファイル入力欄を活性化しテキスト入力欄を非活性＋グレーアウトします。
            テキスト選択時はその逆の状態と配色を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_file_mode: bool = self._fws_view_sqlite_viewer_bulk_insert_obj.var_source.get() == "file"
        # tk.Text は ttk テーマによる自動グレーアウトが効かないため、背景・前景色を明示切替する
        if is_file_mode:
            self._fws_view_sqlite_viewer_bulk_insert_obj.ent_filepath.configure(state="normal")
            self._fws_view_sqlite_viewer_bulk_insert_obj.btn_browse.configure(state="normal")
            text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=True)
            self._fws_view_sqlite_viewer_bulk_insert_obj.txt_data.configure(
                state="disabled",
                background=text_bg,
                foreground=text_fg,
            )
        else:
            self._fws_view_sqlite_viewer_bulk_insert_obj.ent_filepath.configure(state="disabled")
            self._fws_view_sqlite_viewer_bulk_insert_obj.btn_browse.configure(state="disabled")
            text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=False)
            self._fws_view_sqlite_viewer_bulk_insert_obj.txt_data.configure(
                state="normal",
                background=text_bg,
                foreground=text_fg,
            )

    def _win_bulk_insert_close(self, event: Any = None) -> None:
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
        if event is not None and event.widget is not self._fws_view_sqlite_viewer_bulk_insert_obj:
            return
        w: int = self._fws_view_sqlite_viewer_bulk_insert_obj.winfo_width()
        h: int = self._fws_view_sqlite_viewer_bulk_insert_obj.winfo_height()
        # 未描画時の初期サイズ (1x1) によるセッション値上書きを防止
        if w > 1 and h > 1:
            fws_const_sqlite_viewer.save_window_geometry(
                fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER_BULK_INSERT,
                w,
                h,
            )
    #endregion
#endregion
