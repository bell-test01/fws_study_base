"""
Summary:
    SQLite Viewer バルクインサートダイアログ用ビューモジュール。
Description:
    CSV/TSVファイルまたはテキストデータのバルクインサート設定を行うダイアログUIを構築します。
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
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsViewSqliteViewerBulkInsert(fws_gui_wgt_window.FwsToplevel):
    """
    Summary:
        バルクインサート設定ダイアログのビュークラス。
    Description:
        入力ソースラジオボタン（ファイル／テキスト）、ファイル選択欄、スクロール対応テキスト入力欄、
        区切り文字・ヘッダーオプション、および実行・キャンセルボタンを配置し、
        ユーザー操作を emit_event() で中継します。
    Example:
        fws_view_sqlite_viewer_bulk_insert_obj = FwsViewSqliteViewerBulkInsert(root, "users")
        # -> <FwsViewSqliteViewerBulkInsert object>
    """

    EVENT_RDO_SOURCE_SELECT: str = "rdo_source_select"
    """str - 入力ソース選択ラジオボタン変更イベント名"""

    EVENT_BTN_BROWSE_CLICK: str = "btn_browse_click"
    """str - ファイル参照ボタン押下イベント名"""

    EVENT_BTN_EXECUTE_CLICK: str = "btn_execute_click"
    """str - 実行ボタン押下イベント名"""

    EVENT_BTN_CANCEL_CLICK: str = "btn_cancel_click"
    """str - キャンセルボタン押下イベント名"""

    EVENT_WIN_BULK_INSERT_CLOSE: str = "win_bulk_insert_close"
    """str - ダイアログ閉じる要求イベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc, table_name: str) -> None:
        """
        Summary:
            バルクインサートダイアログを生成して画面構成・イベント接続・テーマ適用を完結させます。
        Description:
            非表示状態で全ウィジェットを構築し、テーマ適用後にファイル入力モードを初期設定します。
            表示位置・サイズ確定およびモーダル化は Event 層で行います。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            table_name: str - 挿入先のテーブル名。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_bulk_insert_obj = FwsViewSqliteViewerBulkInsert(root, "users")
            # -> <FwsViewSqliteViewerBulkInsert object>
        """
        super().__init__(parent)
        self._parent: tk.Misc = parent
        """tk.Misc - 親ウィンドウまたは親ウィジェット"""
        self._table_name: str = table_name
        """str - 挿入先のテーブル名"""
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

        self._init_screen()
        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)
        # 初期選択の File モードに合わせて非活性 tk.Text へテーマ配色を反映する
        self.set_input_mode(True)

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
        self.title(f"Bulk Insert to {self._table_name}")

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

    def _bind_events(self) -> None:
        """
        Summary:
            各入力コントロールおよびウィンドウ終了プロトコルを中継専用メソッドへ接続します。
        Description:
            ラジオボタン・参照ボタン・実行／キャンセルボタン・WM_DELETE_WINDOW を接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.rdo_file.configure(command=self._on_rdo_source_select)
        self.rdo_text.configure(command=self._on_rdo_source_select)
        self.btn_browse.configure(command=self._on_btn_browse_click)
        self.btn_execute.configure(command=self._on_btn_execute_click)
        self.btn_cancel.configure(command=self._on_btn_cancel_click)
        self.protocol("WM_DELETE_WINDOW", self._on_win_bulk_insert_close)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_input_values(self) -> dict[str, Any]:
        """
        Summary:
            現在の入力設定一式を辞書形式で取得します。
        Description:
            入力ソース種別（is_file）、入力データ（ファイルパスまたは末尾自動改行を除いたテキスト）、
            実区切り文字（"," または "\\t"）、先頭行ヘッダー有無（has_header）を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - {"is_file", "data", "delimiter", "has_header"} を持つ辞書。
        Example:
            values = fws_view_sqlite_viewer_bulk_insert_obj.get_input_values()
            # -> {'is_file': True, 'data': '', 'delimiter': ',', 'has_header': True}
        """
        is_file: bool = self.var_source.get() == "file"
        data: str = (
            self.var_filepath.get()
            if is_file
            else str(self.txt_data.get("1.0", "end-1c"))
        )
        delimiter: str = "\t" if "\\t" in self.var_delimiter.get() else ","
        return {
            "is_file": is_file,
            "data": data,
            "delimiter": delimiter,
            "has_header": self.var_header.get(),
        }

    def set_file_path(self, file_path: str) -> None:
        """
        Summary:
            ファイルパス入力欄へ指定されたパスを設定します。
        Description:
            self.var_filepath にパス文字列を代入して入力欄へ反映します。
        Args:
            file_path: str - 設定するファイルパス文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_bulk_insert_obj.set_file_path("C:/data/users.csv")
            # -> None
        """
        self.var_filepath.set(file_path)

    def set_input_mode(self, is_file: bool) -> None:
        """
        Summary:
            入力ソース種別に応じて各入力ウィジェットの活性状態および配色を切り替えます。
        Description:
            tk.Text は ttk テーマによる自動グレーアウトが効かないため、
            fws_gui_util_style.get_text_colors() で背景・前景色を明示切替します。
        Args:
            is_file: bool - ファイル入力モードを有効にする場合は True、テキスト入力モードは False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_sqlite_viewer_bulk_insert_obj.set_input_mode(False)
            # -> None
        """
        if is_file:
            self.ent_filepath.configure(state="normal")
            self.btn_browse.configure(state="normal")
            text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=True)
            self.txt_data.configure(
                state="disabled",
                background=text_bg,
                foreground=text_fg,
            )
        else:
            self.ent_filepath.configure(state="disabled")
            self.btn_browse.configure(state="disabled")
            text_bg, text_fg = fws_gui_util_style.get_text_colors(is_disabled=False)
            self.txt_data.configure(
                state="normal",
                background=text_bg,
                foreground=text_fg,
            )
    #endregion
    #endregion

    #region Private Methods
    def _on_rdo_source_select(self) -> None:
        """
        Summary:
            入力ソース選択変更をイベントハンドラへ中継します。
        Description:
            EVENT_RDO_SOURCE_SELECT イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_RDO_SOURCE_SELECT)

    def _on_btn_browse_click(self) -> None:
        """
        Summary:
            ファイル参照ボタン押下をイベントハンドラへ中継します。
        Description:
            EVENT_BTN_BROWSE_CLICK イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_BROWSE_CLICK)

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

    def _on_win_bulk_insert_close(self) -> None:
        """
        Summary:
            ウィンドウ閉じる操作をイベントハンドラへ中継します。
        Description:
            EVENT_WIN_BULK_INSERT_CLOSE イベントを送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_BULK_INSERT_CLOSE)
    #endregion
#endregion
