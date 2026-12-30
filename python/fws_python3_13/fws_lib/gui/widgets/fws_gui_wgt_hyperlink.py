"""
Summary:
    ハイパーリンクコンポーネントモジュール。
Description:
    ttk.Frame を継承し、内部に1行表示の tk.Text と水平 ttk.Scrollbar を配置して、
    文字列の選択・コピーおよびクリック時の遷移先起動を両立する汎用ハイパーリンクウィジェットを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region classes
class FwsHyperlink(ttk.Frame):
    """
    Summary:
        スクロール付きテキスト型ハイパーリンククラス。
    Description:
        ttk.Frame を継承し、読み取り専用・折り返しなしの1行 tk.Text と常時表示の水平 ttk.Scrollbar を配置します。
        短押しクリック時に親ウィンドウへ EVENT_TXT_HYPERLINK_CLICK ハンドラが登録されていれば emit_event() で通知し、
        未登録時は既定の fws_process.open_url() で遷移先を起動します。ドラッグ選択時は選択状態を維持して Ctrl+C コピーを可能にします。
    Example:
        fws_hyperlink_obj = FwsHyperlink(parent_frame, url="https://example.com", width=30)
        # -> <FwsHyperlink object>
    """

    EVENT_TXT_HYPERLINK_CLICK: str = "txt_hyperlink_click"
    """str - ハイパーリンクの短押しクリック時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        url: str = "",
        width: int = 1,
        event_scope: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            内部の1行テキストウィジェットおよび水平スクロールバーを構築・配置し、
            ハイパーリンクタグ設定、イベントバインド、テーマ適用、および初期リンク設定を行います。
        Args:
            parent: Any - 親ウィジェット。
            url: str - 遷移先URLまたはパス文字列（デフォルト ""）。
            width: int - テキストウィジェットの初期幅文字数（デフォルト 1）。
            event_scope: str - 同一イベントを役割別に振り分けるスコープ名（デフォルト ""）。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_hyperlink_obj = FwsHyperlink(parent_frame, url="https://example.com", width=30)
            # -> <FwsHyperlink object>
        """
        super().__init__(parent, **kwargs)
        self._url: str = ""
        """str - クリック時の遷移先URLまたはパス文字列"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与するスコープ名"""
        self._txt_link: tk.Text = tk.Text(
            self,
            height=1,
            width=width,
            wrap=tk.NONE,
            state="disabled",
            borderwidth=0,
            relief=tk.FLAT,
            highlightthickness=1,
            undo=False,
        )
        """tk.Text - ハイパーリンク表示用の1行テキストウィジェット"""
        self.columnconfigure(0, weight=1)
        self._txt_link.grid(row=0, column=0, sticky=tk.EW)
        self._scb_h: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 水平スクロールバー"""
        _, self._scb_h = fws_gui_util_widget.attach_scrollbars(
            self,
            self._txt_link,
            enable_vertical=False,
            enable_horizontal=True,
        )

        self._txt_link.tag_configure("hyperlink", underline=True)
        # ドラッグ選択範囲の視認性を保つため、hyperlinkタグより選択タグ(SEL)を前面に優先する
        self._txt_link.tag_lower("hyperlink", tk.SEL)

        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)
        self.set_link(url=url)

    def _bind_events(self) -> None:
        """
        Summary:
            イベントバインドを行います。
        Description:
            左ボタン押下（<Button-1>）、ドラッグ移動（<B1-Motion>）、
            および左ボタン解放（<ButtonRelease-1>）のイベントハンドラを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._txt_link.bind("<Button-1>", self._on_button_press)
        self._txt_link.bind("<B1-Motion>", self._on_motion)
        self._txt_link.bind("<ButtonRelease-1>", self._on_click)
    #endregion

    #region Public Methods
    def set_link(self, url: str, text: str = "") -> None:
        """
        Summary:
            ハイパーリンクの遷移先URLおよび表示テキストを更新します。
        Description:
            url の前後空白を除去し、非空の場合は hyperlink タグ付きで表示テキストとハンドカーソルを設定します。
            空文字の場合は表示内容をクリアし、カーソルを標準状態に戻して水平スクロール位置を先頭へリセットします。
        Args:
            url: str - 遷移先URLまたはパス文字列。
            text: str - 表示文字列（省略時は url を表示）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_hyperlink_obj.set_link("https://example.com", text="公式サイト")
            # -> None (表示テキストを '公式サイト'、遷移先を 'https://example.com' に設定)
        """
        trimmed_url: str = url
        self._url = trimmed_url

        # disabled状態のままでは編集できないため一時的にnormalへ戻して書き換え、非活性保護へ戻す
        self._txt_link.configure(state="normal")
        self._txt_link.delete("1.0", tk.END)
        if trimmed_url:
            display_text: str = text if text else trimmed_url
            self._txt_link.insert("1.0", display_text, "hyperlink")
            cursor_name: str = "hand2"
        else:
            cursor_name = ""
        self._txt_link.configure(state="disabled", cursor=cursor_name)
        self._txt_link.xview_moveto(0.0)

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じてハイパーリンクの枠線色およびリンク文字色を同期します。
        Description:
            fws_gui_util_style.is_dark_mode() に従い、内部テキストウィジェットの
            ハイライト境界線色および hyperlink タグの前景色・下線設定を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_hyperlink_obj.refresh_theme()
            # -> None（現在テーマに応じた枠線色・リンク色へ更新）
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self._txt_link.configure(
            highlightbackground=palette["border"],
            highlightcolor=palette["accent_bg"],
        )
        self._txt_link.tag_configure("hyperlink", foreground=palette["link_fg"], underline=True)
    #endregion

    #region Private Methods
    def _on_button_press(self, event: Any = None) -> None:
        """
        Summary:
            左ボタン押下時のフォーカス設定処理を行います。
        Description:
            有効なリンクが設定されている場合、ドラッグ選択後の Ctrl+C コピーを可能にするためテキストウィジェットへフォーカスを設定します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        # 有効リンク設定時のみフォーカスを付与し、ドラッグ選択後の Ctrl+C コピーを有効にする
        if self._url:
            self._txt_link.focus_set()

    def _on_motion(self, event: Any = None) -> None:
        """
        Summary:
            左ボタンドラッグ中の縦スクロール位置補正を行います。
        Description:
            1行テキストでドラッグ選択した際に縦方向のスクロール位置がずれるのを防ぐため先頭行へ戻します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        # 1行Textのドラッグ選択で縦スクロールがずれて文字が欠けるのを防ぐ
        self._txt_link.yview_moveto(0.0)

    def _on_click(self, event: Any = None) -> None:
        """
        Summary:
            左ボタン解放時のリンク起動判定を行います。
        Description:
            縦スクロール位置を先頭へ戻した上で、有効なリンクが設定されており且つテキスト選択範囲が存在しない
            短押しクリックの場合のみ処理します。最上位ウィンドウに EVENT_TXT_HYPERLINK_CLICK ハンドラが
            登録済みの場合は emit_event() で通知し、未登録時は既定の fws_process.open_url() で起動します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        self._txt_link.yview_moveto(0.0)
        # 選択範囲(SEL)がある場合はCtrl+Cコピー意図とみなして起動せず、短押しクリック時のみ処理する
        if self._url and not self._txt_link.tag_ranges(tk.SEL):
            if fws_gui_wgt_window.has_event_handler(
                self,
                self.EVENT_TXT_HYPERLINK_CLICK,
                scope=self._event_scope,
            ):
                fws_gui_wgt_window.emit_event(
                    self,
                    self.EVENT_TXT_HYPERLINK_CLICK,
                    self._url,
                    scope=self._event_scope,
                )
            else:
                fws_process.open_url(self._url)
    #endregion
#endregion
