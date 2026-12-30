"""
Summary:
    メッセージ種別（INFO / WARNING / ERROR）に応じて配色切替するステータスバーウィジェット。
Description:
    枠線付きコンテナ内のラベルへメッセージと種別を保持し、ライト／ダークのカラーモードに
    連動して背景色・文字色を切り替える共通ウィジェットを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from enum import StrEnum
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
#endregion

#region classes
class FwsStatusLevelEnum(StrEnum):
    """
    Summary:
        ステータスバーの表示重要度レベルを表す列挙型。
    Description:
        通常情報（INFO）、警告（WARNING）、エラー（ERROR）の3種別を定義します。
    Example:
        level = FwsStatusLevelEnum.WARNING
        # -> 'WARNING'
    """

    INFO = "INFO"
    """str - 通常情報レベル（通常配色）"""
    WARNING = "WARNING"
    """str - 警告レベル（黄色系背景）"""
    ERROR = "ERROR"
    """str - エラーレベル（赤系背景）"""


LIGHT_STATUS_COLORS: dict[FwsStatusLevelEnum, tuple[str, str]] = {
    FwsStatusLevelEnum.INFO: (
        fws_gui_util_style.LIGHT_PALETTE["panel_bg"],
        fws_gui_util_style.LIGHT_PALETTE["fg"],
    ),
    FwsStatusLevelEnum.WARNING: ("#fff4cc", "#5c4300"),
    FwsStatusLevelEnum.ERROR: ("#fde2e1", "#8b1a1a"),
}
"""dict[FwsStatusLevelEnum, tuple[str, str]] - ライトモード用レベル別 (背景色, 文字色) マップ"""

DARK_STATUS_COLORS: dict[FwsStatusLevelEnum, tuple[str, str]] = {
    FwsStatusLevelEnum.INFO: (
        fws_gui_util_style.DARK_PALETTE["panel_bg"],
        fws_gui_util_style.DARK_PALETTE["fg"],
    ),
    FwsStatusLevelEnum.WARNING: ("#4d3e00", "#ffe082"),
    FwsStatusLevelEnum.ERROR: ("#522121", "#ffb4ab"),
}
"""dict[FwsStatusLevelEnum, tuple[str, str]] - ダークモード用レベル別 (背景色, 文字色) マップ"""


class FwsStatusBar(ttk.Frame):
    """
    Summary:
        重要度レベル別の背景色・文字色切替を備えたステータスバークラス。
    Description:
        ttk.Frame（既定 Border.TFrame）内に tk.Label を配置し、
        メッセージ本文と重要度レベルを保持してテーマ切替に自動追従します。
    Example:
        fws_status_bar_obj = FwsStatusBar(root, initial_text="待機中")
        fws_status_bar_obj.pack(side=tk.TOP, fill=tk.X)
        # -> <FwsStatusBar object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        initial_text: str = "",
        initial_level: FwsStatusLevelEnum = FwsStatusLevelEnum.INFO,
        style: str = "Border.TFrame",
        padding: Any = 1,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ステータスバーを生成し、初期メッセージとテーマ配色を適用します。
        Description:
            既定スタイル・余白として Border.TFrame / 1 を適用し、
            内部ラベルの構築後に現在テーマの配色を反映します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            initial_text: str - 初期表示メッセージ文字列。既定値は空文字。
            initial_level: FwsStatusLevelEnum - 初期の重要度レベル。既定値は INFO。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は 1。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_status_bar_obj = FwsStatusBar(root, initial_text="待機中", initial_level=FwsStatusLevelEnum.INFO)
            # -> <FwsStatusBar object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._message: str = initial_text
        """str - 現在保持しているステータスメッセージ"""
        self._level: FwsStatusLevelEnum = initial_level
        """FwsStatusLevelEnum - 現在保持している重要度レベル"""
        self._lbl_message: tk.Label
        """tk.Label - メッセージ表示およびレベル別背景色適用用ラベル"""

        self._init_layout()
        fws_gui_util_style.apply_widget_theme(self)

    def _init_layout(self) -> None:
        """
        Summary:
            ステータスバー内部のメッセージ表示ラベルを生成して配置します。
        Description:
            レベル別の背景色・文字色を直接反映するため tk.Label を全幅配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._lbl_message = tk.Label(
            self,
            text=self._message,
            anchor=tk.W,
            justify=tk.LEFT,
            padx=6,
            pady=3,
        )
        self._lbl_message.pack(fill=tk.BOTH, expand=True)
    #endregion

    #region Public Methods
    def set_message(
        self,
        text: str,
        level: FwsStatusLevelEnum = FwsStatusLevelEnum.INFO,
    ) -> None:
        """
        Summary:
            ステータスバーの表示メッセージと重要度レベルを更新します。
        Description:
            内部保持するメッセージ・レベルを更新してラベル文言と現在テーマの配色を反映します。
        Args:
            text: str - 表示するメッセージ文字列。
            level: FwsStatusLevelEnum - 表示重要度レベル。既定値は INFO。
        Returns:
            None - 戻り値なし。
        Example:
            fws_status_bar_obj.set_message("保存しました。", FwsStatusLevelEnum.INFO)
            # -> None（メッセージとレベル別配色を更新）
        """
        self._message = text
        self._level = level
        self._lbl_message.configure(text=text)
        self.refresh_theme()

    def get_message(self) -> str:
        """
        Summary:
            現在表示中のステータスメッセージを取得します。
        Description:
            内部に保持しているメッセージ文字列を返却します。
        Args:
            なし
        Returns:
            str - 現在のステータスメッセージ。
        Example:
            msg = fws_status_bar_obj.get_message()
            print(msg)
            # -> 保存しました。
        """
        return self._message

    def get_level(self) -> FwsStatusLevelEnum:
        """
        Summary:
            現在のステータス重要度レベルを取得します。
        Description:
            内部に保持している FwsStatusLevelEnum の値を返却します。
        Args:
            なし
        Returns:
            FwsStatusLevelEnum - 現在の重要度レベル。
        Example:
            level = fws_status_bar_obj.get_level()
            print(level)
            # -> INFO
        """
        return self._level

    def clear(self) -> None:
        """
        Summary:
            ステータスバーのメッセージを消去して通常表示へ戻します。
        Description:
            空文字かつ INFO レベルで set_message を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_status_bar_obj.clear()
            # -> None（メッセージを空文字・INFO 配色へリセット）
        """
        self.set_message("", FwsStatusLevelEnum.INFO)

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードと重要度レベルに応じて配色を更新します。
        Description:
            fws_gui_util_style.is_dark_mode() に応じた配色マップから現在のレベルの色ペアを取得し、
            内部ラベルの背景色・文字色へ適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_status_bar_obj.refresh_theme()
            # -> None（現在テーマと重要度レベルに応じた配色を適用）
        """
        color_map: dict[FwsStatusLevelEnum, tuple[str, str]] = (
            DARK_STATUS_COLORS if fws_gui_util_style.is_dark_mode() else LIGHT_STATUS_COLORS
        )
        bg_color, fg_color = color_map[self._level]
        self._lbl_message.configure(background=bg_color, foreground=fg_color)
    #endregion
#endregion
