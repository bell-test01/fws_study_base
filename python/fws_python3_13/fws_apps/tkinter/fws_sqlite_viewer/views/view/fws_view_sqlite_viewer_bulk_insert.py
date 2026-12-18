"""
Summary:
    SQLite Viewer バルクインサートダイアログ用ビューモジュール。
Description:
    CSV/TSVファイルまたはテキストデータのバルクインサート設定を行うダイアログUIを構築します。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
#endregion

#region classes
class FwsViewSqliteViewerBulkInsert(tk.Toplevel):
    """
    Summary:
        バルクインサート設定ダイアログのビュークラス。
    Description:
        入力ソースラジオボタン（ファイル／テキスト）、ファイル選択欄、スクロール対応テキスト入力欄、
        区切り文字・ヘッダーオプション、および実行・キャンセルボタンを配置します。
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
        # 親ウィンドウに紐づくモーダルダイアログとして最前面関係と入力専有を設定
        self.transient(parent)
        self.grab_set()
        self.title("Bulk Insert")

        self.var_source: tk.StringVar
        """tk.StringVar - 入力ソース選択状態変数（"file" または "text"）"""
        self.rdo_file: ttk.Radiobutton
        """ttk.Radiobutton - ファイル入力選択ラジオボタン"""
        self.rdo_text: ttk.Radiobutton
        """ttk.Radiobutton - テキスト入力選択ラジオボタン"""
        self.var_filepath: tk.StringVar
        """tk.StringVar - 取り込みファイルパス変数"""
        self.ent_filepath: ttk.Entry
        """ttk.Entry - 取り込みファイルパス入力欄"""
        self.btn_browse: ttk.Button
        """ttk.Button - ファイル参照ボタン"""
        self.txt_data: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 取り込みテキストデータ入力欄"""
        self.var_delimiter: tk.StringVar
        """tk.StringVar - 区切り文字選択変数"""
        self.cmb_delimiter: ttk.Combobox
        """ttk.Combobox - 区切り文字コンボボックス"""
        self.var_header: tk.BooleanVar
        """tk.BooleanVar - 先頭行ヘッダー有無フラグ変数"""
        self.chk_header: ttk.Checkbutton
        """ttk.Checkbutton - 先頭行ヘッダーチェックボックス"""
        self.btn_execute: ttk.Button
        """ttk.Button - インサート実行ボタン"""
        self.btn_cancel: ttk.Button
        """ttk.Button - キャンセルボタン"""

        self._create_widgets()

    def _create_widgets(self) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            入力ソース選択、ファイルパス入力、テキストデータ入力、オプション設定、操作ボタンを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_source: ttk.LabelFrame = ttk.LabelFrame(self, text="Input Source")
        frm_source.pack(fill=tk.X, padx=10, pady=5)

        self.var_source = tk.StringVar(value="file")
        self.rdo_file = ttk.Radiobutton(
            frm_source,
            text="File (CSV/TSV)",
            variable=self.var_source,
            value="file",
        )
        self.rdo_text = ttk.Radiobutton(
            frm_source,
            text="Text (Clipboard)",
            variable=self.var_source,
            value="text",
        )
        self.rdo_file.pack(side=tk.LEFT, padx=5, pady=5)
        self.rdo_text.pack(side=tk.LEFT, padx=5, pady=5)

        frm_file: ttk.Frame = ttk.Frame(self)
        frm_file.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(frm_file, text="File Path:").pack(side=tk.LEFT)
        self.var_filepath = tk.StringVar()
        self.ent_filepath = ttk.Entry(frm_file, textvariable=self.var_filepath)
        self.ent_filepath.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        self.btn_browse = ttk.Button(frm_file, text="Browse...")
        self.btn_browse.pack(side=tk.LEFT)

        frm_text: ttk.LabelFrame = ttk.LabelFrame(self, text="Text Data")
        frm_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.txt_data = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_text,
            height=10,
            undo=True,
        )
        self.txt_data.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        frm_options: ttk.LabelFrame = ttk.LabelFrame(self, text="Options")
        frm_options.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(frm_options, text="Delimiter:").pack(side=tk.LEFT, padx=5)
        self.var_delimiter = tk.StringVar(value=", (Comma)")
        # 表示用ラベルから実際の区切り文字（"," / "\t"）への変換はイベント層で実施
        self.cmb_delimiter = ttk.Combobox(
            frm_options,
            textvariable=self.var_delimiter,
            values=[", (Comma)", "\\t (Tab)"],
            state="readonly",
            width=15,
        )
        self.cmb_delimiter.pack(side=tk.LEFT, padx=5)

        self.var_header = tk.BooleanVar(value=True)
        self.chk_header = ttk.Checkbutton(
            frm_options,
            text="First row is header",
            variable=self.var_header,
        )
        self.chk_header.pack(side=tk.LEFT, padx=20)

        frm_buttons: ttk.Frame = ttk.Frame(self)
        frm_buttons.pack(fill=tk.X, padx=10, pady=10)

        self.btn_execute = ttk.Button(frm_buttons, text="Execute")
        self.btn_execute.pack(side=tk.RIGHT, padx=5)
        self.btn_cancel = ttk.Button(frm_buttons, text="Cancel")
        self.btn_cancel.pack(side=tk.RIGHT, padx=5)
    #endregion
#endregion
