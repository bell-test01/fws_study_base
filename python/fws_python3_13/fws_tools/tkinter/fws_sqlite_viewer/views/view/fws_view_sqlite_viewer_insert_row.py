"""
Summary:
    SQLite Viewer レコード挿入ダイアログ用ビューモジュール。
Description:
    対象テーブルのスキーマ定義に基づいて動的に入力フォームを生成するダイアログUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_tools.tkinter.fws_sqlite_viewer.constant import fws_types_sqlite_viewer
#endregion


#region classes
class FwsViewSqliteViewerInsertRow(fws_gui_wgt_window.FwsToplevel):
    """
    Summary:
        新規レコード挿入ダイアログのビュークラス。
    Description:
        スクロール可能フレーム上に各カラムのラベルと入力欄を動的配置し、
        挿入・キャンセルボタン操作を emit_event() で中継します。
    Example:
        fws_view_sqlite_viewer_insert_row_obj = FwsViewSqliteViewerInsertRow(root, "users", schema_list)
        # -> <FwsViewSqliteViewerInsertRow object>
    """

    EVENT_BTN_INSERT_CLICK: str = "btn_insert_click"
    """str - レコード挿入ボタン押下イベント名"""

    EVENT_BTN_CANCEL_CLICK: str = "btn_cancel_click"
    """str - キャンセルボタン押下イベント名"""

    EVENT_WIN_INSERT_ROW_CLOSE: str = "win_insert_row_close"
    """str - ダイアログ閉じる要求イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        table_name: str,
        schema_list: list[fws_types_sqlite_viewer.TableSchemaRow],
    ) -> None:
        """
        Summary:
            レコード挿入ダイアログを生成して動的フォーム構築・イベント接続・テーマ適用を完結させます。
        Description:
            非表示状態でスキーマ定義に応じたラベルと Entry 群を生成し、テーマ適用と要求サイズ確定を行います。
            表示位置・サイズ確定およびモーダル化は Event 層で行います。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            table_name: str - 対象のテーブル名。
            schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] - テーブルカラムのスキーマリスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_insert_row_obj = FwsViewSqliteViewerInsertRow(root, "users", schema_list)
            # -> <FwsViewSqliteViewerInsertRow object>
        """
        super().__init__(parent)
        self._parent: tk.Misc = parent
        """tk.Misc - 親ウィンドウまたは親ウィジェット"""
        self._table_name: str = table_name
        """str - 対象のテーブル名"""
        self._schema_list: list[fws_types_sqlite_viewer.TableSchemaRow] = schema_list
        """list[fws_types_sqlite_viewer.TableSchemaRow] - カラムスキーマ情報リスト"""
        self.entries: dict[str, ttk.Entry] = {}
        """dict[str, ttk.Entry] - カラム名をキーとする入力エントリー辞書"""
        self.scr_form: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 入力フォーム用スクロールフレーム"""
        self.btn_insert: ttk.Button
        """ttk.Button - レコード挿入実行ボタン"""
        self.btn_cancel: ttk.Button
        """ttk.Button - キャンセルボタン"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)
        # 動的生成した入力フォームの要求サイズを確定させ、Event 層の中央配置計算に備える
        self.update_idletasks()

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
        self.title(f"Insert New Row - {self._table_name}")

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            スクロール可能フレーム内にスキーマ分のラベル・Entry を生成し、
            下部に Insert / Cancel ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_main: ttk.Frame = ttk.Frame(self)
        frm_main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.scr_form = fws_gui_wgt_frame_scrolled.FwsFrameScrolled(frm_main)
        self.scr_form.pack(fill=tk.BOTH, expand=True)

        content_frame: ttk.Frame = self.scr_form.content_frame
        if self._schema_list:
            content_frame.columnconfigure(1, weight=1)

        for idx, schema in enumerate(self._schema_list):
            col_name: str = schema["name"]
            # 主キー（pk > 0）および NOT NULL（notnull == 1）の制約情報をラベル表記へ付加する
            lbl_text: str = col_name
            if schema["pk"] > 0:
                lbl_text += " (PK)"
            if schema["notnull"] == 1:
                lbl_text += " *"

            lbl_col: ttk.Label = ttk.Label(content_frame, text=lbl_text)
            lbl_col.grid(row=idx, column=0, sticky=tk.W, pady=2, padx=(0, 10))

            ent_val: ttk.Entry = ttk.Entry(content_frame)
            ent_val.grid(row=idx, column=1, sticky=tk.EW, pady=2, padx=(0, 5))

            # PRAGMA table_info の dflt_value は SQL リテラルの外周クォートを含む場合があるため除去して設定する
            dflt_value: Any = schema["dflt_value"]
            if dflt_value is not None:
                ent_val.insert(0, str(dflt_value).strip("'\""))

            self.entries[col_name] = ent_val

        frm_btn: ttk.Frame = ttk.Frame(frm_main)
        frm_btn.pack(fill=tk.X, pady=(10, 0))

        self.btn_insert = ttk.Button(frm_btn, text="Insert")
        self.btn_insert.pack(side=tk.RIGHT, padx=(5, 0))

        self.btn_cancel = ttk.Button(frm_btn, text="Cancel")
        self.btn_cancel.pack(side=tk.RIGHT)

    def _bind_events(self) -> None:
        """
        Summary:
            各ボタンおよびウィンドウ終了プロトコルを中継専用メソッドへ接続します。
        Description:
            挿入ボタン・キャンセルボタン・WM_DELETE_WINDOW を内部の _on_* メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_insert.configure(command=self._on_btn_insert_click)
        self.btn_cancel.configure(command=self._on_btn_cancel_click)
        self.protocol("WM_DELETE_WINDOW", self._on_win_insert_row_close)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_raw_values(self) -> dict[str, str]:
        """
        Summary:
            全カラム入力欄の生文字列を辞書形式で取得します。
        Description:
            カラム名をキー、各 ttk.Entry の入力文字列を値とした辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, str] - カラム名と入力文字列の辞書。
        Example:
            raw_values = fws_view_sqlite_viewer_insert_row_obj.get_raw_values()
            # -> {'id': '', 'name': 'Alice'}
        """
        return {col_name: ent_val.get() for col_name, ent_val in self.entries.items()}
    #endregion
    #endregion

    #region Private Methods
    def _on_btn_insert_click(self) -> None:
        """
        Summary:
            挿入ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_INSERT_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_INSERT_CLICK)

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

    def _on_win_insert_row_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Description:
            EVENT_WIN_INSERT_ROW_CLOSE イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_INSERT_ROW_CLOSE)
    #endregion
#endregion
