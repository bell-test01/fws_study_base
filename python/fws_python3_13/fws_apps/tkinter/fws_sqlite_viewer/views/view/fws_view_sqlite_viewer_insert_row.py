"""
Summary:
    SQLite Viewer レコード挿入ダイアログ用ビューモジュール。
Description:
    対象テーブルのスキーマ定義に基づいて動的に入力フォームを生成するダイアログUIを構築します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
#endregion

#region classes
class FwsViewSqliteViewerInsertRow(tk.Toplevel):
    """
    Summary:
        新規レコード挿入ダイアログのビュークラス。
    Description:
        スクロール可能フレーム上に各カラムのラベルと入力欄を動的配置し、挿入・キャンセルボタンを備えます。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Widget,
        table_name: str,
        schema_list: list[dict[str, Any]],
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ウィンドウおよびスキーマ情報辞書リストに基づき、動的入力フォームを初期化・配置します。
        Args:
            parent: tk.Widget - 親ウィンドウ。
            table_name: str - 対象のテーブル名。
            schema_list: list[dict[str, Any]] - テーブルカラムのスキーマ辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent)
        self.transient(parent)
        self.grab_set()
        self.title(f"Insert New Row - {table_name}")

        self._schema_list: list[dict[str, Any]] = schema_list
        """list[dict[str, Any]] - カラムスキーマ情報リスト"""
        self.entries: dict[str, ttk.Entry] = {}
        """dict[str, ttk.Entry] - カラム名をキーとする入力エントリー辞書"""
        self.scr_form: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 入力フォーム用スクロールフレーム"""
        self.btn_insert: ttk.Button
        """ttk.Button - レコード挿入実行ボタン"""
        self.btn_cancel: ttk.Button
        """ttk.Button - キャンセルボタン"""

        self._create_widgets()
        # 動的生成した入力フォームの要求サイズを確定させ、呼び出し元のウィンドウ配置計算に備える
        self.update_idletasks()

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            スクロール可能フレーム内にスキーマ分のラベル・Entryを生成し、下部にInsert/Cancelボタンを配置します。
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
        content_frame.columnconfigure(1, weight=1)

        for idx, schema in enumerate(self._schema_list):
            col_name: str = str(schema.get("name", ""))
            # 主キー（pk > 0）および NOT NULL（notnull == 1）の制約情報をラベル表記へ付加
            lbl_text: str = col_name
            if int(schema.get("pk", 0)) > 0:
                lbl_text += " (PK)"
            if int(schema.get("notnull", 0)) == 1:
                lbl_text += " *"

            lbl_col: ttk.Label = ttk.Label(content_frame, text=lbl_text)
            lbl_col.grid(row=idx, column=0, sticky=tk.W, pady=2, padx=(0, 10))

            ent_val: ttk.Entry = ttk.Entry(content_frame)
            ent_val.grid(row=idx, column=1, sticky=tk.EW, pady=2, padx=(0, 5))

            # PRAGMA table_info の dflt_value は SQL リテラルの外周クォートを含む場合があるため除去して設定
            dflt_value: Any = schema.get("dflt_value")
            if dflt_value is not None:
                ent_val.insert(0, str(dflt_value).strip("'\""))

            self.entries[col_name] = ent_val

        frm_btn: ttk.Frame = ttk.Frame(frm_main)
        frm_btn.pack(fill=tk.X, pady=(10, 0))

        self.btn_insert = ttk.Button(frm_btn, text="Insert")
        self.btn_insert.pack(side=tk.RIGHT, padx=(5, 0))

        self.btn_cancel = ttk.Button(frm_btn, text="Cancel")
        self.btn_cancel.pack(side=tk.RIGHT)
    #endregion
#endregion
