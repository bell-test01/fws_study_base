"""
Summary:
    SQLite Viewer テーブル作成ダイアログ用ビューモジュール。
Description:
    新規テーブル作成用ダイアログ（FwsViewSqliteViewerCreateTable）および
    カラム定義行コンポーネント（FwsViewSqliteViewerCreateTableColumnRow）のUIレイアウトを構築します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import (
    fws_gui_wgt_frame_scrolled,
    fws_gui_wgt_text_scrolled,
)

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsViewSqliteViewerCreateTable(tk.Toplevel):
    """
    Summary:
        テーブル作成ダイアログのビュークラス。
    Description:
        テーブル名入力欄、スクロール対応のカラム定義一覧、SQLプレビューエリア、
        およびSQL生成・実行・キャンセルボタンを配置します。
    """

    #region Constructor
    def __init__(self, parent: tk.Widget) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ウィンドウに紐づくモーダルダイアログを初期化し、ウィジェットの生成と配置を行います。
        Args:
            parent: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent)
        self.transient(parent)
        self.grab_set()
        self.title("Create New Table")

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

        self._create_widgets()

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            テーブル名入力欄、カラム見出し、スクロール可能カラム一覧、SQLプレビュー、操作ボタンを構築します。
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
        # スクロールバー幅分（右22px）の余白を設け、下部のカラム定義行と列幅・最小幅を一致させて整列させる
        frm_header.pack(fill=tk.X, padx=(5, 22), pady=2)

        frm_header.columnconfigure(0, weight=1)
        frm_header.columnconfigure(1, weight=0, minsize=150)
        frm_header.columnconfigure(2, weight=0, minsize=40)
        frm_header.columnconfigure(3, weight=0, minsize=60)
        frm_header.columnconfigure(4, weight=0, minsize=90)
        frm_header.columnconfigure(5, weight=0, minsize=40)

        ttk.Label(frm_header, text="Name").grid(row=0, column=0, sticky="w", padx=2)
        ttk.Label(frm_header, text="Type").grid(row=0, column=1, sticky="w", padx=2)
        ttk.Label(frm_header, text="PK").grid(row=0, column=2, sticky="w", padx=2)
        ttk.Label(frm_header, text="Not Null").grid(row=0, column=3, sticky="w", padx=2)
        ttk.Label(frm_header, text="Default").grid(row=0, column=4, sticky="w", padx=2)
        ttk.Label(frm_header, text="Del").grid(row=0, column=5, sticky="w", padx=2)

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
    #endregion

    #region Public Methods
    def add_column_row(self) -> FwsViewSqliteViewerCreateTableColumnRow:
        """
        Summary:
            新しいカラム定義行を生成して追加します。
        Description:
            FwsViewSqliteViewerCreateTableColumnRow を生成し、スクロール領域内へ配置して管理リストに追加します。
        Args:
            なし
        Returns:
            FwsViewSqliteViewerCreateTableColumnRow - 追加されたカラム定義行オブジェクト。
        """
        fws_view_sqlite_viewer_create_table_column_row_obj: FwsViewSqliteViewerCreateTableColumnRow = (
            FwsViewSqliteViewerCreateTableColumnRow(
                self.scr_columns.content_frame,
                on_delete=self.remove_column_row,
            )
        )
        fws_view_sqlite_viewer_create_table_column_row_obj.pack(fill=tk.X, padx=5, pady=2)
        # 動的に追加された行ウィジェットへ現在のダーク／ライトテーマ配色を即時反映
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
            管理リストから除外し、行ウィジェットを破棄します。0件到達時はコンテナ高さを縮小します。
        Args:
            fws_view_sqlite_viewer_create_table_column_row_obj: FwsViewSqliteViewerCreateTableColumnRow - 削除対象の行オブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if fws_view_sqlite_viewer_create_table_column_row_obj in self.column_rows:
            self.column_rows.remove(fws_view_sqlite_viewer_create_table_column_row_obj)
        fws_view_sqlite_viewer_create_table_column_row_obj.delete()
        # 全行削除時はスクロールコンテナの残留高さを1pxへ縮小し、不要な余白やスクロール領域を残さない
        if not self.column_rows:
            self.scr_columns.content_frame.configure(height=1)
        self.update_idletasks()

    def get_columns_data(self) -> list[dict[str, Any]]:
        """
        Summary:
            全カラム定義行の入力データを取得します。
        Description:
            保持している全カラム行オブジェクトから get_data() で値を収集して返却します。
        Args:
            なし
        Returns:
            list[dict[str, Any]] - 各カラムの入力値辞書のリスト。
        """
        return [
            fws_view_sqlite_viewer_create_table_column_row_obj.get_data()
            for fws_view_sqlite_viewer_create_table_column_row_obj in self.column_rows
        ]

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
        """
        return self.ent_table_name.get().strip()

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
        """
        return str(self.txt_preview.get("1.0", tk.END)).strip()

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
        """
        self.txt_preview.delete("1.0", tk.END)
        self.txt_preview.insert("1.0", sql_text)
    #endregion


class FwsViewSqliteViewerCreateTableColumnRow(ttk.Frame):
    """
    Summary:
        テーブル作成ダイアログ用のカラム定義行コンポーネントクラス。
    Description:
        1カラム分の入力ウィジェット群（名前、型、PK、NotNull、デフォルト値、削除ボタン）と
        データ型コンボボックスの曖昧検索・オートコンプリートおよび自己削除処理を自律カプセル化します。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Widget,
        on_delete: Callable[[FwsViewSqliteViewerCreateTableColumnRow], None],
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            カラム定義1行分のウィジェット群を構築し、削除コールバックと型入力イベントをバインドします。
        Args:
            parent: tk.Widget - 親コンテナフレーム。
            on_delete: Callable[[FwsViewSqliteViewerCreateTableColumnRow], None] - 行削除通知コールバック。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent)
        self._on_delete: Callable[[FwsViewSqliteViewerCreateTableColumnRow], None] = on_delete
        """Callable[[FwsViewSqliteViewerCreateTableColumnRow], None] - 削除時コールバック"""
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

        self._init_layout()
        self._bind_events()

    def _init_layout(self) -> None:
        """
        Summary:
            行内のウィジェットを配置します。
        Description:
            見出し行と列幅が一致するように grid 列設定を行い、各ウィジェットを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 親画面の見出し行（frm_header）と同一の列ウェイト・最小幅を設定して列位置を揃える
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0, minsize=150)
        self.columnconfigure(2, weight=0, minsize=40)
        self.columnconfigure(3, weight=0, minsize=60)
        self.columnconfigure(4, weight=0, minsize=90)
        self.columnconfigure(5, weight=0, minsize=40)

        self.ent_name = ttk.Entry(self)
        self.ent_name.grid(row=0, column=0, sticky="ew", padx=2)

        self.cmb_type = ttk.Combobox(self, values=fws_const_sqlite_viewer.SQL_DATA_TYPES, width=20)
        self.cmb_type.grid(row=0, column=1, sticky="w", padx=2)

        self.var_pk = tk.BooleanVar()
        self.chk_pk = ttk.Checkbutton(self, variable=self.var_pk)
        self.chk_pk.grid(row=0, column=2, sticky="w", padx=2)

        self.var_notnull = tk.BooleanVar()
        self.chk_notnull = ttk.Checkbutton(self, variable=self.var_notnull)
        self.chk_notnull.grid(row=0, column=3, sticky="w", padx=2)

        self.ent_default = ttk.Entry(self, width=12)
        self.ent_default.grid(row=0, column=4, sticky="w", padx=2)

        self.btn_del = ttk.Button(self, text="Del", width=4)
        self.btn_del.grid(row=0, column=5, sticky="w", padx=2)

    def _bind_events(self) -> None:
        """
        Summary:
            行内ウィジェットの内部イベントをバインドします。
        Description:
            削除ボタン押下およびデータ型コンボボックスのドロップダウン・キー入力イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_del.configure(command=self._on_delete_click)
        # ドロップダウン展開時・選択完了時は候補を全件に戻し、文字入力中のみ部分一致フィルタを適用する
        self.cmb_type.configure(postcommand=self._reset_type_values)
        self.cmb_type.bind("<<ComboboxSelected>>", self._on_type_selected)
        self.cmb_type.bind("<KeyRelease>", self._on_type_key_release)
    #endregion

    #region Public Methods
    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            行に入力されたカラム定義データを辞書形式で取得します。
        Description:
            カラム名、データ型、PK、Not Null、デフォルト値を辞書へまとめて返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 1カラム分の入力データ辞書。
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
            データ型コンボボックスの選択肢を全件へリセットします。
        Description:
            ドロップダウン展開時に絞り込み前の全データ型リストを再設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cmb_type.configure(values=fws_const_sqlite_viewer.SQL_DATA_TYPES)

    def _on_type_selected(self, event: Any = None) -> None:
        """
        Summary:
            データ型コンボボックス選択時の候補リセット処理を行います。
        Description:
            候補選択完了後にドロップダウン選択肢を全件へ戻します。
        Args:
            event: Any - ComboboxSelected イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        self._reset_type_values()

    def _on_type_key_release(self, event: Any = None) -> None:
        """
        Summary:
            データ型コンボボックスのキー入力時に部分一致で候補を絞り込みます。
        Description:
            現在の入力文字列を小文字化し、SQL_DATA_TYPES に対する部分一致（空文字時は全件一致）で
            ドロップダウン選択肢を更新します。
        Args:
            event: Any - キーリリースイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        value: str = self.cmb_type.get().lower()
        # 空文字はすべての候補文字列に部分一致するため分岐なしで全件復元される
        filtered: list[str] = [
            t for t in fws_const_sqlite_viewer.SQL_DATA_TYPES if value in t.lower()
        ]
        self.cmb_type.configure(values=filtered)
    #endregion
#endregion
