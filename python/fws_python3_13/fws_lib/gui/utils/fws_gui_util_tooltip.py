"""
Summary:
    任意ウィジェットへのツールチップ表示機能付与ユーティリティモジュール。
Description:
    マウスホバー時の遅延表示、カーソル追従、画面端はみ出し時の表示位置補正、
    同一ウィジェットへのオプション再設定（重複バインド防止）、クリック・離脱・破棄時の自動非表示、
    および現在のライト/ダークカラーモードに応じた配色切替を備えたツールチップ機能を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import tkinter as tk
from typing import Any
import weakref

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
        # _TOOLTIP_HANDLERS の Value→Key 強参照循環によるメモリリークを防ぐため弱参照で保持する
        self._widget_ref: weakref.ref[tk.Misc] = weakref.ref(widget)
        """weakref.ref[tk.Misc] - ツールチップ付与対象ウィジェットへの弱参照"""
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

        self._bind_events(widget)

    def _bind_events(self, widget: tk.Misc) -> None:
        """
        Summary:
            対象ウィジェットへホバーおよび非表示トリガーのイベントをバインドします。
        Description:
            Enter, Motion, Leave, ButtonPress, Destroy の各イベントを add="+" で登録します。
        Args:
            widget: tk.Misc - イベントをバインドする対象ウィジェット。
        Returns:
            None - 戻り値なし。
        """
        # 対象ウィジェット側の既存バインドを潰さないよう add="+" で追記登録
        widget.bind("<Enter>", self._on_enter, add="+")
        widget.bind("<Motion>", self._on_motion, add="+")
        widget.bind("<Leave>", self._hide_tooltip, add="+")
        widget.bind("<ButtonPress>", self._hide_tooltip, add="+")
        widget.bind("<Destroy>", self._on_destroy, add="+")
    #endregion

    #region Public Methods
    def update_options(
        self,
        text: str,
        delay_ms: int,
        offset_x: int,
        offset_y: int,
    ) -> None:
        """
        Summary:
            既存ハンドラのツールチップ表示設定を更新します。
        Description:
            同一ウィジェットへ再適用された際、イベントバインドを重複させずに
            表示テキスト・待機時間・表示オフセットを更新します。
        Args:
            text: str - 更新後の表示文字列。
            delay_ms: int - 更新後の待機時間（ミリ秒）。
            offset_x: int - 更新後のX方向オフセット（ピクセル）。
            offset_y: int - 更新後のY方向オフセット（ピクセル）。
        Returns:
            None - 戻り値なし。
        Example:
            handler.update_options("更新後の説明", delay_ms=200, offset_x=12, offset_y=16)
            # -> None
        """
        self._text = text
        self._delay_ms = delay_ms
        self._offset_x = offset_x
        self._offset_y = offset_y
        # 設定変更前の旧タイマーや表示中ポップアップが残留しないよう一旦リセットする
        self._hide_tooltip()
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
            widget: tk.Misc | None = self._widget_ref()
            if widget is not None:
                try:
                    widget.after_cancel(self._after_id)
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
        widget: tk.Misc | None = self._widget_ref()
        try:
            # 遅延タイマー発火前にウィジェットが破棄された場合は安全に中断
            if self._popup is not None or widget is None or not widget.winfo_exists():
                return
        except tk.TclError:
            return

        if fws_gui_util_style.is_dark_mode():
            bg_color: str = fws_gui_util_style.DARK_PALETTE["panel_bg"]
            fg_color: str = fws_gui_util_style.DARK_PALETTE["fg"]
            border_color: str = fws_gui_util_style.DARK_PALETTE["border"]
        else:
            bg_color = "#ffffe0"
            fg_color = "#1f1f1f"
            border_color = fws_gui_util_style.LIGHT_PALETTE["border"]

        popup: tk.Toplevel = tk.Toplevel(widget)
        # 初期座標(0, 0)で一瞬ちらつくのを防ぐため、サイズ計測と位置決め完了まで非表示化する
        popup.withdraw()
        # タイトルバー・OS枠を持たないツールチップ専用の枠なしフローティングウィンドウ化
        popup.wm_overrideredirect(True)
        popup.configure(background=border_color)
        try:
            # 親が最前面固定(-topmost)の場合、ツールチップが背面に隠れないよう最前面属性を継承
            if bool(widget.winfo_toplevel().attributes("-topmost")):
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

        # Label 配置後に要求サイズを計測し、画面端からのはみ出しを補正した座標で表示する
        pos_x, pos_y = _calculate_position(
            popup, self._x_root, self._y_root, self._offset_x, self._offset_y
        )
        popup.wm_geometry(f"+{pos_x}+{pos_y}")
        popup.deiconify()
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
        widget: tk.Misc | None = self._widget_ref()
        if widget is None:
            return
        self._after_id = widget.after(self._delay_ms, self._show_tooltip)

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
            pos_x, pos_y = _calculate_position(
                self._popup, event.x_root, event.y_root, self._offset_x, self._offset_y
            )
            self._popup.wm_geometry(f"+{pos_x}+{pos_y}")

    def _on_destroy(self, event: tk.Event) -> None:
        """
        Summary:
            対象ウィジェット破棄時にツールチップおよび管理辞書エントリを解放します。
        Description:
            Destroy イベントの発生元が対象ウィジェット自身である場合のみツールチップを非表示化し、
            モジュール管理辞書 _TOOLTIP_HANDLERS から該当エントリを削除します。
        Args:
            event: tk.Event - Destroy イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        widget: tk.Misc | None = self._widget_ref()
        # 親コンテナ等への付与時に子ウィジェット破棄の <Destroy> で誤発火しないよう対象一致を確認する
        if widget is not None and event.widget is not widget:
            return
        self._hide_tooltip()
        if widget is not None:
            _TOOLTIP_HANDLERS.pop(widget, None)
    #endregion
#endregion

_TOOLTIP_HANDLERS: weakref.WeakKeyDictionary[tk.Misc, _FwsTooltipHandler] = (
    weakref.WeakKeyDictionary()
)
"""weakref.WeakKeyDictionary[tk.Misc, _FwsTooltipHandler] - ウィジェットごとのツールチップハンドラ管理辞書"""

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
        同一ウィジェットへ再呼び出しされた場合は既存ハンドラの表示設定のみを更新します。
    Args:
        widget: tk.Misc - ツールチップを付与する対象ウィジェット。
        text: str - ツールチップに表示する説明文字列。
        delay_ms: int - ホバー開始から表示するまでの待機時間（ミリ秒）。デフォルトは 400。
        offset_x: int - マウスカーソル位置からのX方向オフセット（ピクセル）。デフォルトは 12。
        offset_y: int - マウスカーソル位置からのY方向オフセット（ピクセル）。デフォルトは 16。
    Returns:
        None - 戻り値なし。
    Example:
        attach_tooltip(btn_save, "変更内容を保存します。", delay_ms=400)
        # -> None（ボタンへホバー時のツールチップ表示を付与）
    """
    existing: _FwsTooltipHandler | None = _TOOLTIP_HANDLERS.get(widget)
    if existing is not None:
        existing.update_options(
            text=text,
            delay_ms=delay_ms,
            offset_x=offset_x,
            offset_y=offset_y,
        )
        return

    handler: _FwsTooltipHandler = _FwsTooltipHandler(
        widget=widget,
        text=text,
        delay_ms=delay_ms,
        offset_x=offset_x,
        offset_y=offset_y,
    )
    _TOOLTIP_HANDLERS[widget] = handler
#endregion

#region Private Functions
def _calculate_position(
    popup: tk.Toplevel,
    x_root: int,
    y_root: int,
    offset_x: int,
    offset_y: int,
) -> tuple[int, int]:
    """
    Summary:
        ツールチップウィンドウの画面端はみ出しを補正した表示座標を算出します。
    Description:
        ポップアップの要求サイズと画面サイズを比較し、右端または下端からはみ出す場合は
        カーソルの反対側（左側・上側）へ折り返したスクリーン座標を返却します。
    Args:
        popup: tk.Toplevel - 表示対象のツールチップウィンドウ。
        x_root: int - マウスカーソルのX座標（スクリーン座標）。
        y_root: int - マウスカーソルのY座標（スクリーン座標）。
        offset_x: int - X方向オフセット（ピクセル）。
        offset_y: int - Y方向オフセット（ピクセル）。
    Returns:
        tuple[int, int] - 補正後の (pos_x, pos_y) スクリーン座標。
    """
    # Label パック直後の正確な要求サイズを取得するためレイアウト計算を確定する
    popup.update_idletasks()
    tip_w: int = popup.winfo_reqwidth()
    tip_h: int = popup.winfo_reqheight()
    screen_w: int = popup.winfo_screenwidth()
    screen_h: int = popup.winfo_screenheight()

    pos_x: int = x_root + offset_x
    pos_y: int = y_root + offset_y

    # 画面右端・下端を超える場合はカーソル反対側へ反転し、画面左端・上端未満にはしない
    if pos_x + tip_w > screen_w:
        pos_x = max(0, x_root - tip_w - offset_x)
    if pos_y + tip_h > screen_h:
        pos_y = max(0, y_root - tip_h - offset_y)
    return pos_x, pos_y
#endregion
