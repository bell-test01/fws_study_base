"""
Summary:
    任意ウィジェットへのツールチップ表示機能付与ユーティリティモジュール。
Description:
    マウスホバー時の遅延表示、カーソル追従、クリック・離脱・破棄時の自動非表示、
    および現在のライト/ダークカラーモードに応じた配色切替を備えたツールチップ機能を提供します。
Attachment:
    なし
Version:
    2.3.0.1
"""
#region imports
import tkinter as tk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
#endregion

#region classes
class _FwsTooltipHandler:
    """
    Summary:
        単一ウィジェットのツールチップ表示状態とイベントを制御する内部クラス。
    Description:
        ホバー待機タイマー（after）の予約・解除とポップアップウィンドウの生成・移動・破棄を管理します。
    """

    #region Constructor
    def __init__(
        self,
        widget: tk.Misc,
        text: str,
        delay_ms: int,
        offset_x: int,
        offset_y: int,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            対象ウィジェットへのイベントバインドとツールチップ状態変数の初期化を行います。
        Args:
            widget: tk.Misc - ツールチップ付与対象ウィジェット。
            text: str - 表示する説明文字列。
            delay_ms: int - 表示までの待機時間（ミリ秒）。
            offset_x: int - X方向オフセット（ピクセル）。
            offset_y: int - Y方向オフセット（ピクセル）。
        Returns:
            None - 戻り値なし。
        """
        self._widget: tk.Misc = widget
        """tk.Misc - ツールチップ付与対象ウィジェット"""
        self._text: str = text
        """str - ツールチップ表示テキスト"""
        self._delay_ms: int = delay_ms
        """int - ホバーから表示までの待機時間（ミリ秒）"""
        self._offset_x: int = offset_x
        """int - カーソルからのX方向表示オフセット"""
        self._offset_y: int = offset_y
        """int - カーソルからのY方向表示オフセット"""
        self._after_id: str | None = None
        """str | None - 遅延表示用 after ジョブID"""
        self._popup: tk.Toplevel | None = None
        """tk.Toplevel | None - 表示中のツールチップウィンドウ"""
        self._x_root: int = 0
        """int - 直近のマウスカーソルX座標（スクリーン座標）"""
        self._y_root: int = 0
        """int - 直近のマウスカーソルY座標（スクリーン座標）"""

        self._bind_events()

    def _bind_events(self) -> None:
        """
        Summary:
            対象ウィジェットへホバーおよび非表示トリガーのイベントをバインドします。
        Description:
            Enter, Motion, Leave, ButtonPress, Destroy の各イベントを add="+" で登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 対象ウィジェット側の既存バインドを潰さないよう add="+" で追記登録
        self._widget.bind("<Enter>", self._on_enter, add="+")
        self._widget.bind("<Motion>", self._on_motion, add="+")
        self._widget.bind("<Leave>", self._hide_tooltip, add="+")
        self._widget.bind("<ButtonPress>", self._hide_tooltip, add="+")
        self._widget.bind("<Destroy>", self._hide_tooltip, add="+")
    #endregion

    #region Private Methods
    def _cancel_timer(self) -> None:
        """
        Summary:
            予約済みの遅延表示タイマーを安全にキャンセルします。
        Description:
            after_id が存在する場合は after_cancel を呼び出し、TclError を安全に保護します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._after_id is not None:
            try:
                self._widget.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def _hide_tooltip(self, _event: Any = None) -> None:
        """
        Summary:
            タイマーを解除し、表示中のツールチップウィンドウを破棄します。
        Description:
            待機タイマーのキャンセルおよびポップアップ Toplevel の破棄を行います。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._cancel_timer()
        if self._popup is not None:
            popup: tk.Toplevel = self._popup
            self._popup = None
            try:
                popup.destroy()
            except tk.TclError:
                pass

    def _show_tooltip(self) -> None:
        """
        Summary:
            現在テーマに応じた配色でツールチップウィンドウを生成・表示します。
        Description:
            fws_gui_util_style.is_dark_mode() に応じて背景色・文字色・枠線色を切り替え、
            ウィジェット生存確認後にツールチップを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._after_id = None
        try:
            # 遅延タイマー発火前にウィジェットが破棄された場合は安全に中断
            if self._popup is not None or not self._widget.winfo_exists():
                return
        except tk.TclError:
            return

        pos_x: int = self._x_root + self._offset_x
        pos_y: int = self._y_root + self._offset_y

        if fws_gui_util_style.is_dark_mode():
            bg_color: str = fws_gui_util_style.DARK_PALETTE["panel_bg"]
            fg_color: str = fws_gui_util_style.DARK_PALETTE["fg"]
            border_color: str = fws_gui_util_style.DARK_PALETTE["border"]
        else:
            bg_color = "#ffffe0"
            fg_color = "#1f1f1f"
            border_color = fws_gui_util_style.LIGHT_PALETTE["border"]

        popup: tk.Toplevel = tk.Toplevel(self._widget)
        # タイトルバー・OS枠を持たないツールチップ専用の枠なしフローティングウィンドウ化
        popup.wm_overrideredirect(True)
        popup.wm_geometry(f"+{pos_x}+{pos_y}")
        popup.configure(background=border_color)
        try:
            # 親が最前面固定(-topmost)の場合、ツールチップが背面に隠れないよう最前面属性を継承
            if bool(self._widget.winfo_toplevel().attributes("-topmost")):
                popup.wm_attributes("-topmost", True)
        except tk.TclError:
            pass

        lbl_tip: tk.Label = tk.Label(
            popup,
            text=self._text,
            justify=tk.LEFT,
            background=bg_color,
            foreground=fg_color,
            relief=tk.FLAT,
            borderwidth=0,
            padx=6,
            pady=3,
        )
        # 外側 Toplevel の背景色を1px枠線として見せるため、内側 Label に 1px の外周余白を設定
        lbl_tip.pack(padx=1, pady=1)
        self._popup = popup

    def _on_enter(self, event: tk.Event) -> None:
        """
        Summary:
            マウス進入時の座標記録と表示タイマー予約を行います。
        Description:
            カーソル座標を保持し、既存タイマーを解除した上で遅延表示を予約します。
        Args:
            event: tk.Event - Enter イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._x_root = event.x_root
        self._y_root = event.y_root
        self._cancel_timer()
        self._after_id = self._widget.after(self._delay_ms, self._show_tooltip)

    def _on_motion(self, event: tk.Event) -> None:
        """
        Summary:
            マウス移動に合わせてツールチップの表示位置を更新します。
        Description:
            カーソル座標を更新し、ツールチップが表示中であればウィンドウ座標を移動します。
        Args:
            event: tk.Event - Motion イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._x_root = event.x_root
        self._y_root = event.y_root
        if self._popup is not None:
            pos_x: int = event.x_root + self._offset_x
            pos_y: int = event.y_root + self._offset_y
            self._popup.wm_geometry(f"+{pos_x}+{pos_y}")
    #endregion
#endregion

#region Public Functions
def attach_tooltip(
    widget: tk.Misc,
    text: str,
    delay_ms: int = 400,
    offset_x: int = 12,
    offset_y: int = 16,
) -> None:
    """
    Summary:
        指定されたウィジェットにマウスホバー時のツールチップ表示機能を付与します。
    Description:
        対象ウィジェットの各種マウスイベントおよび破棄イベントにツールチップ制御をバインドし、
        現在のカラーモード（ライト／ダーク）に適した配色でツールチップを表示できるようにします。
    Args:
        widget: tk.Misc - ツールチップを付与する対象ウィジェット。
        text: str - ツールチップに表示する説明文字列。
        delay_ms: int - ホバー開始から表示するまでの待機時間（ミリ秒）。デフォルトは 400。
        offset_x: int - マウスカーソル位置からのX方向オフセット（ピクセル）。デフォルトは 12。
        offset_y: int - マウスカーソル位置からのY方向オフセット（ピクセル）。デフォルトは 16。
    Returns:
        None - 戻り値なし。
    """
    _FwsTooltipHandler(
        widget=widget,
        text=text,
        delay_ms=delay_ms,
        offset_x=offset_x,
        offset_y=offset_y,
    )
#endregion
