"""
Summary:
    オートインデントおよび実行ボタン付き汎用コードエディタコンポーネントモジュール。
Description:
    上段見出しラベル、中段 FwsTextScrolled（wrap=NONE・undo=True・オートインデント）、
    下段右寄せ実行ボタンを配置し、ボタン押下および Ctrl+Alt+X で実行イベントを送出します。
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
from fws_lib.gui.widgets import (
    fws_gui_wgt_text_scrolled,
    fws_gui_wgt_window,
)
#endregion


#region classes
class FwsViewComponentSqliteViewerCodeEditor(ttk.Frame):
    """
    Summary:
        SQL 等のコード入力と実行操作を提供する汎用エディタコンポーネント。
    Description:
        ttk.Frame を継承し、オートインデント・選択範囲優先取得・末尾追記機能、
        および実行ボタン／Ctrl+Alt+X ショートカットによるイベント通知機能を備えます。
    Example:
        fws_view_component_sqlite_viewer_code_editor_obj = (
            FwsViewComponentSqliteViewerCodeEditor(root, title_text="SQL Query Editor")
        )
        fws_view_component_sqlite_viewer_code_editor_obj.grid(row=0, column=0, sticky=tk.NSEW)
        # -> <FwsViewComponentSqliteViewerCodeEditor object>
    """

    EVENT_BTN_EDITOR_RUN_CLICK: str = "btn_editor_run_click"
    """str - エディタ実行操作（ボタン押下・Ctrl+Alt+X）イベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title_text: str = "SQL Query Editor",
        run_button_text: str = "Run Query (Ctrl+Alt+X)",
        event_scope: str = "",
        style: str = "Border.TFrame",
        padding: Any = 4,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コードエディタコンポーネントを生成してウィジェット配置・イベント接続・初期テーマ適用を完結させます。
        Description:
            見出し文字列・実行ボタン文字列・イベントスコープ・スタイル・余白を設定し、
            内部ウィジェット生成・イベント中継バインド・テーマ適用を順に実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            title_text: str - 上段見出しラベルの表示文字列。既定値は "SQL Query Editor"。
            run_button_text: str - 実行ボタンの表示文字列。既定値は "Run Query (Ctrl+Alt+X)"。
            event_scope: str - 同一部品複数配置時にイベントを振り分けるスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 4。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_code_editor_obj = (
                FwsViewComponentSqliteViewerCodeEditor(root)
            )
            # -> <FwsViewComponentSqliteViewerCodeEditor object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._title_text: str = title_text
        """str - 上段見出しラベル表示文字列"""
        self._run_button_text: str = run_button_text
        """str - 実行ボタン表示文字列"""
        self._event_scope: str = event_scope
        """str - イベント送出時スコープ名"""
        self.lbl_title: ttk.Label
        """ttk.Label - 上段見出しラベル"""
        self.fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - スクロール付きコード入力エリア"""
        self.btn_run: ttk.Button
        """ttk.Button - コード実行ボタン"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _create_widgets(self) -> None:
        """
        Summary:
            見出しラベル・コード入力エリア・実行ボタンを縦3段で生成・配置します。
        Description:
            中段の FwsTextScrolled を伸縮主体（row=1, weight=1）とし、下段右寄せで実行ボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self.lbl_title = ttk.Label(self, text=self._title_text)
        self.lbl_title.grid(row=0, column=0, sticky=tk.W, pady=(0, 2))

        self.rowconfigure(1, weight=1)
        self.fws_text_scrolled_obj = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            wrap=tk.NONE,
            height=10,
            undo=True,
        )
        self.fws_text_scrolled_obj.grid(row=1, column=0, sticky=tk.NSEW)

        self.btn_run = ttk.Button(self, text=self._run_button_text)
        self.btn_run.grid(row=2, column=0, sticky=tk.E, pady=(4, 0))

    def _bind_events(self) -> None:
        """
        Summary:
            オートインデントおよび実行操作イベントを内部中継メソッドへ接続します。
        Description:
            Return キーのオートインデント、Ctrl+Alt+X（大文字・小文字）の実行ショートカット、
            および実行ボタンの押下操作を登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        text_widget: tk.Text = self.fws_text_scrolled_obj.text_widget
        text_widget.bind("<Return>", self._on_editor_return_key_press)
        text_widget.bind("<Control-Alt-x>", self._on_run_shortcut_key_press)
        text_widget.bind("<Control-Alt-X>", self._on_run_shortcut_key_press)
        self.btn_run.configure(command=self._on_run_click)
    #endregion

    #region Public Methods
    def get_target_text(self) -> str:
        """
        Summary:
            実行対象のテキスト（選択範囲優先、未選択時は全文）を取得します。
        Description:
            テキストが選択されている場合は選択範囲、未選択の場合は全文を前後空白除去して返却します。
        Args:
            なし
        Returns:
            str - 前後空白除去済みの対象テキスト。
        Example:
            target_sql = fws_view_component_sqlite_viewer_code_editor_obj.get_target_text()
            print(target_sql)
            # -> SELECT * FROM users;
        """
        text_widget: tk.Text = self.fws_text_scrolled_obj.text_widget
        sel_ranges: tuple[Any, ...] = text_widget.tag_ranges(tk.SEL)
        if sel_ranges:
            return str(text_widget.get(sel_ranges[0], sel_ranges[1])).strip()
        return str(text_widget.get("1.0", "end-1c")).strip()

    def get_all_text(self) -> str:
        """
        Summary:
            エディタ内の全文をトリムせず取得します。
        Description:
            末尾の内部改行のみを除外した生テキストをそのまま返却します。
        Args:
            なし
        Returns:
            str - エディタ全文文字列（非トリム）。
        Example:
            all_sql = fws_view_component_sqlite_viewer_code_editor_obj.get_all_text()
            print(all_sql)
            # ->   SELECT 1;\n
        """
        return str(self.fws_text_scrolled_obj.get("1.0", "end-1c"))

    def append_text(self, text: str) -> None:
        """
        Summary:
            エディタ末尾へ指定テキストを追記します。
        Description:
            既存内容が空白以外を含む場合は空行区切り（"\\n\\n"）を挟んで追記し、
            空の場合はそのまま末尾へ挿入します。
        Args:
            text: str - 追記するテキスト文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_code_editor_obj.append_text("SELECT 2;")
            # -> None（エディタ末尾へテキストを追記）
        """
        current_text: str = str(self.fws_text_scrolled_obj.get("1.0", "end-1c")).strip()
        if current_text:
            self.fws_text_scrolled_obj.insert(tk.END, "\n\n" + text)
        else:
            self.fws_text_scrolled_obj.insert(tk.END, text)

    def set_text(self, text: str) -> None:
        """
        Summary:
            エディタ内容を全置換します。
        Description:
            既存テキストを全削除した上で、指定文字列を先頭から挿入します。
        Args:
            text: str - 設定するテキスト文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_sqlite_viewer_code_editor_obj.set_text("SELECT * FROM users;")
            # -> None（エディタ内容を置換）
        """
        self.fws_text_scrolled_obj.delete("1.0", tk.END)
        self.fws_text_scrolled_obj.insert("1.0", text)
    #endregion

    #region Private Methods
    def _on_editor_return_key_press(self, event: Any) -> str:
        """
        Summary:
            エディタ内で Enter キー押下時のオートインデント処理を行います。
        Description:
            現在行の先頭空白（スペース・タブ）を抽出して改行後へ引き継ぎます。
        Args:
            event: Any - Tkinter キーイベントオブジェクト。
        Returns:
            str - 標準の改行挿入を抑止するため "break" を返却。
        """
        current_line: str = event.widget.get("insert linestart", "insert lineend")
        leading_whitespace: str = ""
        for char in current_line:
            if char in (" ", "\t"):
                leading_whitespace += char
            else:
                break
        event.widget.insert("insert", "\n" + leading_whitespace)
        # 標準の改行挿入が重複実行されないよう "break" を返す
        return "break"

    def _on_run_shortcut_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            Ctrl+Alt+X ショートカット押下を実行イベントへ中継します。
        Description:
            EVENT_BTN_EDITOR_RUN_CLICK を送出し、標準キー処理を停止するため "break" を返します。
        Args:
            _event: Any - Tkinter キーイベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_BTN_EDITOR_RUN_CLICK,
            scope=self._event_scope,
        )
        return "break"

    def _on_run_click(self) -> None:
        """
        Summary:
            実行ボタン押下を実行イベントへ中継します。
        Description:
            EVENT_BTN_EDITOR_RUN_CLICK を emit_event() で送出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_BTN_EDITOR_RUN_CLICK,
            scope=self._event_scope,
        )
    #endregion
#endregion
