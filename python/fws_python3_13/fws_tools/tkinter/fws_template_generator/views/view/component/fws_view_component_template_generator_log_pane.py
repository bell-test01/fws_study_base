"""
Summary:
    FWS テンプレートジェネレータ右下ペイン（実行ログ）コンポーネントモジュール。
Description:
    読み取り専用のスクロール付きログ表示領域（FwsTextScrolled）とログクリアボタンを提供し、
    タイムスタンプおよびログレベル付きの追記表示を行います。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_string
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsViewComponentTemplateGeneratorLogPane(ttk.Frame):
    """
    Summary:
        実行ログ表示およびログクリア操作を提供する右下ペインコンポーネント。
    Description:
        読み取り専用の FwsTextScrolled を保持し、追記時の自動末尾スクロールおよび
        ログクリアボタン押下イベントの @on_event 中継を行います。
    Example:
        fws_view_component_template_generator_log_pane_obj = (
            FwsViewComponentTemplateGeneratorLogPane(parent_frame)
        )
        # -> <FwsViewComponentTemplateGeneratorLogPane object>
    """

    EVENT_BTN_CLEAR_LOG_CLICK: str = "btn_clear_log_click"
    """str - ログクリアボタン押下時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        style: str = "Border.TFrame",
        padding: Any = 8,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            実行ログペインを生成し、ログ表示領域・クリアボタン・イベントを初期化します。
        Description:
            既定スタイル・余白として Border.TFrame / 8 を適用し、
            読み取り専用のスクロール付きテキスト領域とクリアボタンを構築します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 8。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_log_pane_obj = (
                FwsViewComponentTemplateGeneratorLogPane(parent_frame)
            )
            # -> <FwsViewComponentTemplateGeneratorLogPane object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self.btn_clear_log: ttk.Button
        """ttk.Button - 実行ログクリアボタン"""
        self.fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 読み取り専用ログ表示ウィジェット"""

        self._create_widgets()
        self._bind_events()

    def _create_widgets(self) -> None:
        """
        Summary:
            ヘッダー行・クリアボタン・スクロール付きログ表示領域を生成・配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)
        lbl_log_title: ttk.Label = ttk.Label(self, text="実行ログ")
        lbl_log_title.grid(row=0, column=0, sticky=tk.W)

        self.btn_clear_log = ttk.Button(self, text="ログクリア")
        self.btn_clear_log.grid(row=0, column=1, sticky=tk.E)

        self.rowconfigure(1, weight=1)
        # 読み取り専用ログ表示のため、メモリ消費と誤操作を防ぐ目的で Undo 履歴を保持しない
        self.fws_text_scrolled_obj = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self,
            undo=False,
            wrap=tk.NONE,
            state="disabled",
        )
        self.fws_text_scrolled_obj.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky=tk.NSEW,
            pady=(6, 0),
        )

    def _bind_events(self) -> None:
        """
        Summary:
            ログクリアボタン押下イベントを内部中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_clear_log.configure(command=self._on_clear_log_click)
    #endregion

    #region Public Methods
    def append_log(self, message: str, level: str = "INFO") -> None:
        """
        Summary:
            実行ログ末尾にタイムスタンプおよびレベル付きで1行追記します。
        Description:
            読み取り専用状態を一時的に normal へ切り替えて追記・末尾スクロールし、
            再度 disabled へ戻します。
        Args:
            message: str - 追記するログメッセージ本文。
            level: str - 表示ログレベル文字列。既定値は "INFO"。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_log_pane_obj.append_log("完了しました。", "INFO")
            # -> None
        """
        timestamp: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        line: str = f"[{timestamp}] [{level}] {message}\n"
        self.fws_text_scrolled_obj.configure(state="normal")
        self.fws_text_scrolled_obj.insert(tk.END, line)
        self.fws_text_scrolled_obj.see(tk.END)
        self.fws_text_scrolled_obj.configure(state="disabled")

    def clear_log(self) -> None:
        """
        Summary:
            実行ログ領域に表示されている全テキストを消去します。
        Description:
            読み取り専用状態を一時的に normal へ切り替えて全削除し、再度 disabled へ戻します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_component_template_generator_log_pane_obj.clear_log()
            # -> None
        """
        self.fws_text_scrolled_obj.configure(state="normal")
        self.fws_text_scrolled_obj.delete("1.0", tk.END)
        self.fws_text_scrolled_obj.configure(state="disabled")
    #endregion

    #region Private Methods
    def _on_clear_log_click(self) -> None:
        """
        Summary:
            ログクリアボタン押下をイベントハンドラへ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_wgt_window.emit_event(self, self.EVENT_BTN_CLEAR_LOG_CLICK)
    #endregion
#endregion
