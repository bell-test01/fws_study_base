"""
Summary:
    SQLite Viewer テーブル作成ダイアログ用ビューモジュール。
Description:
    新規テーブル作成用ダイアログ（FwsViewSqliteViewerCreateTable）および
    カラム定義行コンポーネント（FwsViewSqliteViewerCreateTableColumnRow）のUIレイアウトを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_types_sqlite_viewer
#endregion


#region classes
class FwsViewSqliteViewerCreateTable(fws_gui_wgt_window.FwsToplevel):
    """
    Summary:
        テーブル作成ダイアログのビュークラス。
    Description:
        テーブル名入力欄、スクロール対応のカラム定義一覧、SQLプレビューエリア、
        およびSQL生成・実行・キャンセルボタンを配置し、ユーザー操作を emit_event() で中継します。
    Example:
        fws_view_sqlite_viewer_create_table_obj = FwsViewSqliteViewerCreateTable(root, "main")
        # -> <FwsViewSqliteViewerCreateTable object>
    """

    EVENT_BTN_ADD_COLUMN_CLICK: str = "btn_add_column_click"
    """str - カラム行追加ボタン押下イベント名"""

    EVENT_BTN_GENERATE_SQL_CLICK: str = "btn_generate_sql_click"
    """str - SQL生成ボタン押下イベント名"""

    EVENT_BTN_EXECUTE_CLICK: str = "btn_execute_click"
    """str - SQL実行ボタン押下イベント名"""

    EVENT_BTN_CANCEL_CLICK: str = "btn_cancel_click"
    """str - キャンセルボタン押下イベント名"""

    EVENT_WIN_CREATE_TABLE_CLOSE: str = "win_create_table_close"
    """str - ダイアログ閉じる要求イベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, alias: str) -> None:
        """
        Summary:
            テーブル作成ダイアログを生成して画面構成・イベント接続・テーマ適用を完結させます。
        Description:
            非表示状態で画面要素と初期空行1行を構築し、現在のテーマ配色を適用します。
            表示位置・サイズ確定およびモーダル化は Event 層で行います。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            alias: str - 作成対象のデータベースエイリアス名。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_create_table_obj = FwsViewSqliteViewerCreateTable(root, "main")
            # -> <FwsViewSqliteViewerCreateTable object>
        """
        super().__init__(parent)
        self._parent: tk.Misc = parent
        """tk.Misc - 親ウィンドウまたは親ウィジェット"""
        self._alias: str = alias
        """str - 作成対象のデータベースエイリアス名"""
        self.column_rows: list[FwsViewSqliteViewerCreateTableColumnRow] = []
        """list[FwsViewSqliteViewerCreateTableColumnRow] - カラム定義行オブジェクトリスト"""
        self.ent_table_name: ttk.Entry
        """ttk.Entry - テーブル名入力欄"""
        self.scr_columns: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - カラム定義一覧用スクロールフレーム"""
        self.btn_add_column: ttk.Button
        """ttk.Button - カラム行追加ボタン"""
        self.txt_preview: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - SQLプレビューテキストエリア"""
        self.btn_cancel: ttk.Button
        """ttk.Button - キャンセルボタン"""
        self.btn_execute: ttk.Button
        """ttk.Button - 実行ボタン"""
        self.btn_generate_sql: ttk.Button
        """ttk.Button - SQL生成ボタン"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)
        # 初期表示として空のカラム定義行を1行用意する
        self.add_column_row()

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
        # setup_child_window と deiconify() 完了まで非表示にし、早期実体化による座標ズレを防止する
        self.withdraw()
        self.transient(self._parent.winfo_toplevel())
        self.title(f"Create New Table [{self._alias}]")

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            テーブル名入力欄、カラム見出し、スクロール可能カラム一覧、
            SQLプレビューエリア、および操作ボタンを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_main: ttk.Frame = ttk.Frame(self)
        frm_main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        frm_top: ttk.Frame = ttk.Frame(frm_main)
        frm_top.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(frm_top, text="Table Name:").pack(side=tk.LEFT, padx=(0, 5))
        self.ent_table_name = ttk.Entry(frm_top)
        self.ent_table_name.pack(side=tk.LEFT, fill=tk.X, expand=True)

        pw_main: ttk.PanedWindow = ttk.PanedWindow(frm_main, orient=tk.VERTICAL)
        pw_main.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        frm_middle: ttk.LabelFrame = ttk.LabelFrame(pw_main, text="Columns")
        pw_main.add(frm_middle, weight=3)

        frm_header: ttk.Frame = ttk.Frame(frm_middle)
        # スクロールバー幅分（右22px）の余白を設け、下部のカラム定義行と列位置を一致させる
        frm_header.pack(fill=tk.X, padx=(5, 22), pady=2)

        frm_header.columnconfigure(0, weight=1)
        ttk.Label(frm_header, text="Name").grid(row=0, column=0, sticky=tk.W, padx=2)
        frm_header.columnconfigure(1, weight=0, minsize=150)
        ttk.Label(frm_header, text="Type").grid(row=0, column=1, sticky=tk.W, padx=2)
        frm_header.columnconfigure(2, weight=0, minsize=40)
        ttk.Label(frm_header, text="PK").grid(row=0, column=2, sticky=tk.W, padx=2)
        frm_header.columnconfigure(3, weight=0, minsize=60)
        ttk.Label(frm_header, text="Not Null").grid(row=0, column=3, sticky=tk.W, padx=2)
        frm_header.columnconfigure(4, weight=0, minsize=90)
        ttk.Label(frm_header, text="Default").grid(row=0, column=4, sticky=tk.W, padx=2)
        frm_header.columnconfigure(5, weight=0, minsize=40)
        ttk.Label(frm_header, text="Del").grid(row=0, column=5, sticky=tk.W, padx=2)

        self.scr_columns = fws_gui_wgt_frame_scrolled.FwsFrameScrolled(frm_middle)
        self.scr_columns.pack(fill=tk.BOTH, expand=True)

        frm_middle_btn: ttk.Frame = ttk.Frame(frm_middle)
        frm_middle_btn.pack(fill=tk.X, pady=(5, 5), padx=5)

        self.btn_add_column = ttk.Button(frm_middle_btn, text="Add Column")
        self.btn_add_column.pack(side=tk.LEFT)

        frm_preview: ttk.LabelFrame = ttk.LabelFrame(pw_main, text="SQL Preview")
        pw_main.add(frm_preview, weight=1)

        self.txt_preview = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_preview,
            height=5,
            wrap=tk.WORD,
            undo=True,
        )
        self.txt_preview.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        frm_bottom: ttk.Frame = ttk.Frame(frm_main)
        frm_bottom.pack(fill=tk.X)

        self.btn_cancel = ttk.Button(frm_bottom, text="Cancel")
        self.btn_execute = ttk.Button(frm_bottom, text="Execute")
        self.btn_generate_sql = ttk.Button(frm_bottom, text="Generate SQL")

        self.btn_execute.pack(side=tk.RIGHT, padx=(5, 0))
        self.btn_generate_sql.pack(side=tk.RIGHT, padx=(5, 0))
        self.btn_cancel.pack(side=tk.RIGHT)

    def _bind_events(self) -> None:
        """
        Summary:
            各ボタンおよびウィンドウ終了プロトコルを中継専用メソッドへ接続します。
        Description:
            ボタン押下・WM_DELETE_WINDOW を内部の _on_* メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_add_column.configure(command=self._on_btn_add_column_click)
        self.btn_generate_sql.configure(command=self._on_btn_generate_sql_click)
        self.btn_execute.configure(command=self._on_btn_execute_click)
        self.btn_cancel.configure(command=self._on_btn_cancel_click)
        self.protocol("WM_DELETE_WINDOW", self._on_win_create_table_close)
    #endregion

    #region Public Methods
    def add_column_row(self) -> FwsViewSqliteViewerCreateTableColumnRow:
        """
        Summary:
            新しいカラム定義行を生成して一覧へ追加します。
        Description:
            FwsViewSqliteViewerCreateTableColumnRow を生成してスクロール領域へ配置し、
            現在テーマを即時適用した上で管理リストへ追加して返却します。
        Args:
            なし
        Returns:
            FwsViewSqliteViewerCreateTableColumnRow - 追加されたカラム定義行オブジェクト。
        Example:
            fws_view_sqlite_viewer_create_table_column_row_obj = (
                fws_view_sqlite_viewer_create_table_obj.add_column_row()
            )
            # -> <FwsViewSqliteViewerCreateTableColumnRow object>
        """
        fws_view_sqlite_viewer_create_table_column_row_obj: FwsViewSqliteViewerCreateTableColumnRow = (
            FwsViewSqliteViewerCreateTableColumnRow(
                self.scr_columns.content_frame,
                on_delete=self.remove_column_row,
            )
        )
        fws_view_sqlite_viewer_create_table_column_row_obj.pack(fill=tk.X, padx=5, pady=2)
        # 動的に追加された行ウィジェットへ現在のダーク／ライトテーマ配色を即時反映する
        fws_gui_util_style.apply_widget_theme(fws_view_sqlite_viewer_create_table_column_row_obj)
        self.column_rows.append(fws_view_sqlite_viewer_create_table_column_row_obj)
        return fws_view_sqlite_viewer_create_table_column_row_obj

    def remove_column_row(
        self,
        fws_view_sqlite_viewer_create_table_column_row_obj: FwsViewSqliteViewerCreateTableColumnRow,
    ) -> None:
        """
        Summary:
            指定されたカラム定義行を削除します。
        Description:
            管理リストから除外して行ウィジェットを破棄し、0件到達時はコンテナ高さを1pxへ縮小します。
        Args:
            fws_view_sqlite_viewer_create_table_column_row_obj: FwsViewSqliteViewerCreateTableColumnRow - 削除対象の行オブジェクト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_create_table_obj.remove_column_row(
                fws_view_sqlite_viewer_create_table_column_row_obj
            )
            # -> None
        """
        if fws_view_sqlite_viewer_create_table_column_row_obj in self.column_rows:
            self.column_rows.remove(fws_view_sqlite_viewer_create_table_column_row_obj)
        fws_view_sqlite_viewer_create_table_column_row_obj.delete()
        # 全行削除時はスクロールコンテナの残留高さを1pxへ縮小し、不要な余白やスクロール領域を残さない
        if not self.column_rows:
            self.scr_columns.content_frame.configure(height=1)
        self.update_idletasks()

    #region Getter / Setter
    def get_table_name(self) -> str:
        """
        Summary:
            入力されているテーブル名を取得します。
        Description:
            テーブル名入力欄の文字列を前後空白除去して返却します。
        Args:
            なし
        Returns:
            str - テーブル名文字列。
        Example:
            name = fws_view_sqlite_viewer_create_table_obj.get_table_name()
            # -> 'users'
        """
        return self.ent_table_name.get().strip()

    def get_columns_data(self) -> list[fws_types_sqlite_viewer.CreateTableColumnInput]:
        """
        Summary:
            全カラム定義行の入力データを取得します。
        Description:
            保持している全カラム行オブジェクトから get_data() で値を収集して返却します。
        Args:
            なし
        Returns:
            list[fws_types_sqlite_viewer.CreateTableColumnInput] - 各カラム入力データのリスト。
        Example:
            columns = fws_view_sqlite_viewer_create_table_obj.get_columns_data()
            # -> [{'name': 'id', 'type': 'INTEGER', 'pk': True, 'notnull': True, 'default': ''}]
        """
        return [
            fws_view_sqlite_viewer_create_table_column_row_obj.get_data()
            for fws_view_sqlite_viewer_create_table_column_row_obj in self.column_rows
        ]

    def get_preview_sql(self) -> str:
        """
        Summary:
            SQLプレビュー欄に入力されているSQL文字列を取得します。
        Description:
            SQLプレビュー用テキストエリアの全文を前後空白除去して返却します。
        Args:
            なし
        Returns:
            str - SQL文字列。
        Example:
            sql = fws_view_sqlite_viewer_create_table_obj.get_preview_sql()
            # -> 'CREATE TABLE "users" (...);'
        """
        return str(self.txt_preview.get("1.0", "end-1c")).strip()

    def set_preview_sql(self, sql_text: str) -> None:
        """
        Summary:
            SQLプレビュー欄へSQL文字列を設定します。
        Description:
            既存のプレビュー内容を消去し、新しいSQL文字列を挿入します。
        Args:
            sql_text: str - 表示するSQL文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_create_table_obj.set_preview_sql('CREATE TABLE "users" ("id" INTEGER);')
            # -> None
        """
        self.txt_preview.delete("1.0", tk.END)
        self.txt_preview.insert("1.0", sql_text)
    #endregion
    #endregion

    #region Private Methods
    def _on_btn_add_column_click(self) -> None:
        """
        Summary:
            カラム追加ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_ADD_COLUMN_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_ADD_COLUMN_CLICK)

    def _on_btn_generate_sql_click(self) -> None:
        """
        Summary:
            SQL生成ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_GENERATE_SQL_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_GENERATE_SQL_CLICK)

    def _on_btn_execute_click(self) -> None:
        """
        Summary:
            実行ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_EXECUTE_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_EXECUTE_CLICK)

    def _on_btn_cancel_click(self) -> None:
        """
        Summary:
            キャンセルボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_CANCEL_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_CANCEL_CLICK)

    def _on_win_create_table_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Description:
            EVENT_WIN_CREATE_TABLE_CLOSE イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_CREATE_TABLE_CLOSE)
    #endregion


class FwsViewSqliteViewerCreateTableColumnRow(ttk.Frame):
    """
    Summary:
        テーブル作成ダイアログ用のカラム定義行コンポーネントクラス。
    Description:
        1カラム分の入力ウィジェット群（名前、型、PK、NotNull、デフォルト値、削除ボタン）と
        データ型コンボボックスの部分一致フィルタ・全件復元および自己削除処理をカプセル化します。
    Example:
        fws_view_sqlite_viewer_create_table_column_row_obj = FwsViewSqliteViewerCreateTableColumnRow(
            parent_frame,
            on_delete=handle_delete,
        )
        # -> <FwsViewSqliteViewerCreateTableColumnRow object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        on_delete: Callable[[FwsViewSqliteViewerCreateTableColumnRow], None],
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            カラム定義1行分のウィジェット群を構築し、削除コールバックと型フィルタを接続します。
        Description:
            見出し行と列幅を揃えた入力ウィジェットを生成し、削除通知および
            データ型コンボボックスの絞り込み・全件復元を登録します。
        Args:
            parent: tk.Misc - 配置先の親コンテナフレーム。
            on_delete: Callable[[FwsViewSqliteViewerCreateTableColumnRow], None] - 行削除通知コールバック。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_create_table_column_row_obj = FwsViewSqliteViewerCreateTableColumnRow(
                parent_frame,
                on_delete=handle_delete,
            )
            # -> <FwsViewSqliteViewerCreateTableColumnRow object>
        """
        super().__init__(parent, **kwargs)
        self._on_delete: Callable[[FwsViewSqliteViewerCreateTableColumnRow], None] = on_delete
        """Callable[[FwsViewSqliteViewerCreateTableColumnRow], None] - 行削除通知コールバック"""
        self.ent_name: ttk.Entry
        """ttk.Entry - カラム名入力欄"""
        self.cmb_type: ttk.Combobox
        """ttk.Combobox - データ型選択・入力コンボボックス"""
        self.var_pk: tk.BooleanVar
        """tk.BooleanVar - 主キーフラグ変数"""
        self.chk_pk: ttk.Checkbutton
        """ttk.Checkbutton - 主キーチェックボックス"""
        self.var_notnull: tk.BooleanVar
        """tk.BooleanVar - NOT NULLフラグ変数"""
        self.chk_notnull: ttk.Checkbutton
        """ttk.Checkbutton - NOT NULLチェックボックス"""
        self.ent_default: ttk.Entry
        """ttk.Entry - デフォルト値入力欄"""
        self.btn_del: ttk.Button
        """ttk.Button - 行削除ボタン"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            行内の各入力ウィジェットを生成・配置します。
        Description:
            親画面の見出し行（frm_header）と同一の列ウェイト・最小幅を設定して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        self.ent_name = ttk.Entry(self)
        self.ent_name.grid(row=0, column=0, sticky=tk.EW, padx=2)

        self.columnconfigure(1, weight=0, minsize=150)
        self.cmb_type = ttk.Combobox(self, values=fws_const_sqlite_viewer.SQL_DATA_TYPES, width=20)
        self.cmb_type.grid(row=0, column=1, sticky=tk.W, padx=2)

        self.columnconfigure(2, weight=0, minsize=40)
        self.var_pk = tk.BooleanVar()
        self.chk_pk = ttk.Checkbutton(self, variable=self.var_pk)
        self.chk_pk.grid(row=0, column=2, sticky=tk.W, padx=2)

        self.columnconfigure(3, weight=0, minsize=60)
        self.var_notnull = tk.BooleanVar()
        self.chk_notnull = ttk.Checkbutton(self, variable=self.var_notnull)
        self.chk_notnull.grid(row=0, column=3, sticky=tk.W, padx=2)

        self.columnconfigure(4, weight=0, minsize=90)
        self.ent_default = ttk.Entry(self, width=12)
        self.ent_default.grid(row=0, column=4, sticky=tk.W, padx=2)

        self.columnconfigure(5, weight=0, minsize=40)
        self.btn_del = ttk.Button(self, text="Del", width=4)
        self.btn_del.grid(row=0, column=5, sticky=tk.W, padx=2)

    def _bind_events(self) -> None:
        """
        Summary:
            行内ウィジェットのイベントを接続します。
        Description:
            削除ボタン押下と、データ型コンボボックスの部分一致絞り込みおよび
            ドロップダウン展開時・選択完了時の全件復元を登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_del.configure(command=self._on_delete_click)
        fws_gui_util_widget.bind_combobox_filter(
            self.cmb_type,
            fws_const_sqlite_viewer.SQL_DATA_TYPES,
        )
        # ドロップダウン展開時・選択完了時は絞り込み前の全データ型リストへ復元する
        self.cmb_type.configure(postcommand=self._reset_type_values)
        self.cmb_type.bind("<<ComboboxSelected>>", self._on_type_selected, add="+")
    #endregion

    #region Public Methods
    def get_data(self) -> fws_types_sqlite_viewer.CreateTableColumnInput:
        """
        Summary:
            行に入力されたカラム定義データを TypedDict 形式で取得します。
        Description:
            カラム名、データ型、PK、Not Null、デフォルト値を収集して返却します。
        Args:
            なし
        Returns:
            fws_types_sqlite_viewer.CreateTableColumnInput - 1カラム分の入力データ辞書。
        Example:
            data = fws_view_sqlite_viewer_create_table_column_row_obj.get_data()
            # -> {'name': 'id', 'type': 'INTEGER', 'pk': True, 'notnull': True, 'default': ''}
        """
        return {
            "name": self.ent_name.get().strip(),
            "type": self.cmb_type.get().strip(),
            "pk": self.var_pk.get(),
            "notnull": self.var_notnull.get(),
            "default": self.ent_default.get().strip(),
        }

    def delete(self) -> None:
        """
        Summary:
            自身の行ウィジェットを破棄します。
        Description:
            フレームと内包する子ウィジェットをすべて destroy() します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_create_table_column_row_obj.delete()
            # -> None
        """
        self.destroy()
    #endregion

    #region Private Methods
    def _on_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時の内部ハンドラです。
        Description:
            親から登録された削除コールバックへ自身のインスタンスを渡して通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._on_delete(self)

    def _reset_type_values(self) -> None:
        """
        Summary:
            データ型コンボボックスの選択肢を全件へ復元します。
        Description:
            絞り込み前の全 SQL データ型候補をコンボボックスへ再設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_type.configure(values=fws_const_sqlite_viewer.SQL_DATA_TYPES)

    def _on_type_selected(self, _event: Any = None) -> None:
        """
        Summary:
            データ型コンボボックス選択時に候補リストを全件へ復元します。
        Description:
            選択確定後に _reset_type_values() を呼び出してドロップダウン候補を戻します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._reset_type_values()
    #endregion
#endregion
