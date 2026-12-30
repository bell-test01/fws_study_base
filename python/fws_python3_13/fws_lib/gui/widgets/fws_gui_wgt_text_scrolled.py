"""
Summary:
    スクロール付きテキストウィジェットコンポーネントモジュール。
Description:
    内部に tk.Text と縦・横スクロールバーを grid で交差配置し、
    主要なテキスト操作メソッドを委譲する複合テキストコンポーネントを提供します。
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
from fws_lib.gui.utils import fws_gui_util_widget
#endregion

#region classes
class FwsTextScrolled(ttk.Frame):
    """
    Summary:
        スクロール付きテキストウィジェットクラス。
    Description:
        ttk.Frame を継承し、内部に tk.Text と縦・横スクロールバーを OS標準の交差レイアウトで配置します。
        get, insert, delete, configure, cget, focus_set 等のメソッドを内部 Text ウィジェットへ委譲します。
    Example:
        fws_text_scrolled_obj = FwsTextScrolled(parent_frame, height=10)
        fws_text_scrolled_obj.insert("1.0", "sample")
        fws_text_scrolled_obj.get("1.0", "end-1c")
        # -> 'sample'
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        undo: bool = True,
        wrap: str = tk.NONE,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            undo や wrap などの Text オプションを受け取り、内部 Text ウィジェットおよびスクロールバーを構築・連携配置します。
        Args:
            parent: Any - 親ウィジェット。
            undo: bool - Undo 機能を有効にするか。既定値は True。
            wrap: str - テキスト折り返しモード。既定値は tk.NONE。
            **kwargs: Any - tk.Text に渡す追加オプション（font, height 等）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_scrolled_obj = FwsTextScrolled(parent_frame, height=10, undo=True)
            # -> <FwsTextScrolled object>
        """
        super().__init__(parent)
        self.text_widget: tk.Text
        """tk.Text - 内部テキストウィジェット本体"""
        self.scb_v: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_h: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 水平スクロールバー"""

        self._init_layout(undo=undo, wrap=wrap, **kwargs)

    def _init_layout(
        self,
        undo: bool = True,
        wrap: str = tk.NONE,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            レイアウト初期化を行います。
        Description:
            内部 Text ウィジェットと縦横スクロールバーを生成し、交差 grid 配置およびスクロール連動を設定し、
            現在テーマの配色を self.text_widget へ自動適用します。
        Args:
            undo: bool - Undo 機能を有効にするか。既定値は True。
            wrap: str - テキスト折り返しモード。既定値は tk.NONE。
            **kwargs: Any - tk.Text 生成オプション。
        Returns:
            None - 戻り値なし。
        """
        # Text本体セルのみ伸縮させ、縦横スクロールバーは外辺に追従させる
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.text_widget = tk.Text(self, undo=undo, wrap=wrap, **kwargs)
        self.text_widget.grid(row=0, column=0, sticky="nsew")
        self.scb_v, self.scb_h = fws_gui_util_widget.attach_scrollbars(
            self,
            self.text_widget,
            enable_vertical=True,
            enable_horizontal=True,
        )
        fws_gui_util_style.apply_widget_theme(self.text_widget)
    #endregion

    #region Public Methods
    def get(self, *args: Any, **kwargs: Any) -> Any:
        """
        Summary:
            テキストウィジェットから文字列を取得します。
        Description:
            内部の Text.get メソッドに処理を委譲します。
        Args:
            *args: Any - 可変長引数（例: "1.0", tk.END 等）。
            **kwargs: Any - キーワード引数。
        Returns:
            Any - 取得したテキスト。
        Example:
            text = fws_text_scrolled_obj.get("1.0", "end-1c")
            # -> 'sample'
        """
        return self.text_widget.get(*args, **kwargs)

    def insert(self, *args: Any, **kwargs: Any) -> Any:
        """
        Summary:
            テキストウィジェットに文字列を挿入します。
        Description:
            内部の Text.insert メソッドに処理を委譲します。
        Args:
            *args: Any - 可変長引数（例: tk.INSERT, "文字列" 等）。
            **kwargs: Any - キーワード引数。
        Returns:
            Any - 戻り値。
        Example:
            fws_text_scrolled_obj.insert(tk.END, "Hello")
            fws_text_scrolled_obj.get("1.0", "end-1c")
            # -> 'Hello'
        """
        return self.text_widget.insert(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> Any:
        """
        Summary:
            テキストウィジェットから文字列を削除します。
        Description:
            内部の Text.delete メソッドに処理を委譲します。
        Args:
            *args: Any - 可変長引数（例: "1.0", tk.END 等）。
            **kwargs: Any - キーワード引数。
        Returns:
            Any - 戻り値。
        Example:
            fws_text_scrolled_obj.delete("1.0", tk.END)
            fws_text_scrolled_obj.get("1.0", "end-1c")
            # -> ''
        """
        return self.text_widget.delete(*args, **kwargs)

    def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
        """
        Summary:
            テキストウィジェットの設定属性を変更または取得します。
        Description:
            内部の Text.configure メソッドに処理を委譲します。
        Args:
            cnf: Any - 設定辞書（省略可）。
            **kwargs: Any - 設定キーワード引数。
        Returns:
            Any - 設定情報またはNone。
        Example:
            fws_text_scrolled_obj.configure(wrap=tk.WORD)
            fws_text_scrolled_obj.cget("wrap")
            # -> 'word'
        """
        return self.text_widget.configure(cnf, **kwargs)

    # tk.Text 互換の config() エイリアスを公開
    config = configure

    def cget(self, key: str) -> Any:
        """
        Summary:
            テキストウィジェットの設定属性値を取得します。
        Description:
            内部の Text.cget メソッドに処理を委譲します。
        Args:
            key: str - 設定キー名。
        Returns:
            Any - 設定値。
        Example:
            wrap_mode = fws_text_scrolled_obj.cget("wrap")
            # -> 'none'
        """
        return self.text_widget.cget(key)

    def focus_set(self) -> None:
        """
        Summary:
            テキストウィジェットにフォーカスを設定します。
        Description:
            内部の Text.focus_set メソッドに処理を委譲します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_scrolled_obj.focus_set()
            # -> None (内部 Text ウィジェットへフォーカスを移動)
        """
        self.text_widget.focus_set()

    def see(self, index: Any) -> None:
        """
        Summary:
            指定インデックスのテキストを表示領域内にスクロールします。
        Description:
            内部の Text.see メソッドに処理を委譲します。
        Args:
            index: Any - 表示対象の位置。
        Returns:
            None - 戻り値なし。
        Example:
            fws_text_scrolled_obj.see(tk.END)
            # -> None (末尾位置が表示領域に入るようスクロール)
        """
        self.text_widget.see(index)
    #endregion
#endregion
