"""
Summary:
    ウィンドウの最前面固定と透過度を制御する2段コントロールバーウィジェット。
Description:
    上段に見た目1pxの細い水平線バー（当たり判定5px・ホバー時の視覚変化なし）、
    下段に最前面固定チェックボタンと透過度スライダー（パーセント表示付き）を配置します。
    上端の1px水平線バーへホバー中のみ一時的に不透明（1.0）へ復帰し、
    下の操作行はホバー検知対象外として設定透過度を維持します。
Attachment:
    なし
Version:
    5.9.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_window
#endregion

#region constants
DEFAULT_MIN_ALPHA: float = 0.2
"""float - 透過度スライダーのデフォルト最小値"""

DEFAULT_MAX_ALPHA: float = 1.0
"""float - 透過度の最大値（完全不透明）"""

DEFAULT_INITIAL_ALPHA: float = 1.0
"""float - 透過度のデフォルト初期値"""

DEFAULT_SCALE_LENGTH: int = 120
"""int - 透過度スライダーのデフォルト幅（px）"""

HOVER_BAR_HEIGHT: int = 5
"""int - 上端ホバー専用バーの当たり判定高さ（px、視覚上は中央1px線）"""

HOVER_LINE_Y: int = 2
"""int - ホバー専用バー中央の1px水平線Y座標（px）"""
#endregion

#region classes
class FwsWindowControlBar(ttk.Frame):
    """
    Summary:
        上端ホバー専用バーと操作行の2段で構成されるウィンドウ制御バークラス。
    Description:
        ttk.Frame を継承し、配置先トップレベルウィンドウの topmost 属性と
        alpha 属性を自律的に制御します。上端の1px水平線バー（当たり判定5px・
        ホバー時の視覚変化なし）へのホバー中のみ透過度を一時的に 1.0 へ復帰し、
        下段の操作行はホバー検知対象外として設定透過度をそのまま反映します。
    Example:
        fws_window_control_bar_obj = FwsWindowControlBar(root)
        fws_window_control_bar_obj.pack(side=tk.TOP, fill=tk.X)
        # -> <FwsWindowControlBar object>
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        min_alpha: float = DEFAULT_MIN_ALPHA,
        initial_alpha: float = DEFAULT_INITIAL_ALPHA,
        initial_topmost: bool = False,
        scale_length: int = DEFAULT_SCALE_LENGTH,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ウィンドウ制御バーを生成し、初期状態とイベントを登録します。
        Description:
            未指定時のスタイル・余白として Border.TFrame / (6, 2) を適用し、
            レイアウト構築・イベントバインド・初期のウィンドウ属性反映を順に実行します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            min_alpha: float - 設定可能な最小透過度。既定値は DEFAULT_MIN_ALPHA。
            initial_alpha: float - 初期透過度。既定値は DEFAULT_INITIAL_ALPHA。
            initial_topmost: bool - 初期の最前面固定状態。既定値は False。
            scale_length: int - 透過度スライダーの長さ（px）。既定値は DEFAULT_SCALE_LENGTH。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj = FwsWindowControlBar(root, initial_alpha=0.8, initial_topmost=True)
            # -> <FwsWindowControlBar object>
        """
        style: str = kwargs.pop("style", "Border.TFrame")
        padding: Any = kwargs.pop("padding", (6, 2))
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._min_alpha: float = min_alpha
        """float - 設定可能な最小透過度"""
        self._alpha: float = max(min_alpha, min(DEFAULT_MAX_ALPHA, initial_alpha))
        """float - 現在設定されている透過度（ホバー一時復帰前の保持値）"""
        self._is_hovered: bool = False
        """bool - マウスポインタが上端ホバー専用バー上にあるかどうか"""
        self._var_topmost: tk.BooleanVar = tk.BooleanVar(master=self, value=initial_topmost)
        """tk.BooleanVar - 最前面固定チェックボタンのバインド変数"""
        self.cvs_hover_bar: tk.Canvas
        """tk.Canvas - 上端ホバー専用バーキャンバス（1px水平線描画・5px当たり判定）"""
        self._hover_line_id: int
        """int - ホバー専用バー中央1px水平線のキャンバスアイテムID"""
        self._frm_controls: ttk.Frame
        """ttk.Frame - 下段の操作コントロール配置フレーム"""
        self.chk_topmost: ttk.Checkbutton
        """ttk.Checkbutton - 最前面固定チェックボタン"""
        self._lbl_alpha_title: ttk.Label
        """ttk.Label - 透過度タイトルラベル"""
        self.scl_alpha: ttk.Scale
        """ttk.Scale - 透過度調整スライダー"""
        self._lbl_alpha_value: ttk.Label
        """ttk.Label - 透過度パーセント表示ラベル"""

        self._init_layout(scale_length)
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)
        self._apply_topmost()
        self._apply_effective_alpha()

    def _init_layout(self, scale_length: int) -> None:
        """
        Summary:
            上端ホバー専用バーと下段操作行の2段レイアウトを構築します。
        Description:
            1行目に見た目1px水平線（当たり判定5px・ホバー時視覚変化なし）の tk.Canvas、
            2行目に最前面固定チェックボタン・透過度ラベル・スライダー・パーセント表示ラベルを配置します。
            初期化中のコールバック発火による未生成属性参照を防ぐため、
            スライダーの command は _bind_events で設定します。
        Args:
            scale_length: int - 透過度スライダーの長さ（px）。
        Returns:
            None - 戻り値なし。
        """
        # 見た目はフレーム枠線と同等の1px線に抑えつつ、手ブレで離脱しないよう高さ5pxの当たり判定を確保する
        self.cvs_hover_bar = tk.Canvas(
            self,
            height=HOVER_BAR_HEIGHT,
            highlightthickness=0,
            bd=0,
        )
        self.cvs_hover_bar.pack(side=tk.TOP, fill=tk.X, pady=(0, 2))
        self._hover_line_id = self.cvs_hover_bar.create_line(
            0,
            HOVER_LINE_Y,
            1,
            HOVER_LINE_Y,
        )

        self._frm_controls = ttk.Frame(self)
        self._frm_controls.pack(side=tk.TOP, fill=tk.X)

        self.chk_topmost = ttk.Checkbutton(
            self._frm_controls,
            text="最前面固定",
            variable=self._var_topmost,
            command=self._on_topmost_toggle,
        )
        self.chk_topmost.pack(side=tk.LEFT, padx=(0, 12))

        self._lbl_alpha_title = ttk.Label(self._frm_controls, text="透過度:")
        self._lbl_alpha_title.pack(side=tk.LEFT, padx=(0, 4))

        # 初期化完了前のコールバック発火を防ぐため command は _bind_events で登録する
        self.scl_alpha = ttk.Scale(
            self._frm_controls,
            from_=self._min_alpha,
            to=DEFAULT_MAX_ALPHA,
            value=self._alpha,
            orient=tk.HORIZONTAL,
            length=scale_length,
        )
        self.scl_alpha.pack(side=tk.LEFT, padx=(0, 4))

        self._lbl_alpha_value = ttk.Label(
            self._frm_controls,
            text=self._format_alpha_percent(self._alpha),
            width=4,
            anchor=tk.E,
        )
        self._lbl_alpha_value.pack(side=tk.LEFT)

    def _bind_events(self) -> None:
        """
        Summary:
            スライダー値変更および上端ホバー専用バーのホバーイベントをバインドします。
        Description:
            1px水平線の幅追従イベント（<Configure>）およびホバーイベント（<Enter> / <Leave>）を
            上端ホバー専用バーのみに登録し、下段の操作行をホバー検知対象外とします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.scl_alpha.configure(command=self._on_alpha_change)
        self.cvs_hover_bar.bind("<Configure>", self._on_hover_bar_configure)
        self.cvs_hover_bar.bind("<Enter>", self._on_hover_bar_enter)
        self.cvs_hover_bar.bind("<Leave>", self._on_hover_bar_leave)
    #endregion

    #region Public Methods
    def get_topmost(self) -> bool:
        """
        Summary:
            現在の最前面固定状態を取得します。
        Description:
            チェックボタンのバインド変数から最前面固定の真偽値を返却します。
        Args:
            なし
        Returns:
            bool - 最前面固定が有効な場合は True、無効な場合は False。
        Example:
            is_topmost = fws_window_control_bar_obj.get_topmost()
            print(is_topmost)
            # -> False
        """
        return bool(self._var_topmost.get())

    def set_topmost(self, is_topmost: bool) -> None:
        """
        Summary:
            最前面固定状態を設定して対象ウィンドウへ反映します。
        Description:
            チェックボタンの選択状態を更新した上で、対象ウィンドウの topmost 属性を反映します。
        Args:
            is_topmost: bool - 最前面固定を有効にする場合は True、解除する場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.set_topmost(True)
            # -> None（最前面固定を有効化し、ウィンドウ属性へ反映）
        """
        self._var_topmost.set(is_topmost)
        self._apply_topmost()

    def get_alpha(self) -> float:
        """
        Summary:
            現在設定されている透過度を取得します。
        Description:
            ホバー中の一時不透明復帰中であっても、ユーザーが設定した透過度保持値を返却します。
        Args:
            なし
        Returns:
            float - 設定透過度（min_alpha 〜 1.0）。
        Example:
            alpha = fws_window_control_bar_obj.get_alpha()
            print(alpha)
            # -> 1.0
        """
        return self._alpha

    def set_alpha(self, alpha: float) -> None:
        """
        Summary:
            透過度を設定してスライダー表示とウィンドウ属性へ反映します。
        Description:
            指定値を [min_alpha, DEFAULT_MAX_ALPHA] 範囲へクランプし、
            内部保持値・スライダー位置・パーセント表示・実効透過度を更新します。
        Args:
            alpha: float - 設定する透過度。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.set_alpha(0.5)
            # -> None（透過度を 50% に設定し、表示とウィンドウ属性を更新）
        """
        self._alpha = max(self._min_alpha, min(DEFAULT_MAX_ALPHA, alpha))
        self.scl_alpha.set(self._alpha)
        self._lbl_alpha_value.configure(text=self._format_alpha_percent(self._alpha))
        self._apply_effective_alpha()

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて上端ホバー専用バーの配色を更新します。
        Description:
            現在のダーク／ライトパレットを参照し、通常時・ホバー中を問わず一律で
            背景に panel_bg、中央1px水平線に border を適用します（ホバー時の視覚変化なし）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.refresh_theme()
            # -> None（現在テーマに応じた背景色・1px水平線色を上端バーへ反映）
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self.cvs_hover_bar.configure(background=palette["panel_bg"])
        self.cvs_hover_bar.itemconfigure(self._hover_line_id, fill=palette["border"])
    #endregion

    #region Private Methods
    def _get_target_window(self) -> Any:
        """
        Summary:
            制御対象のトップレベルウィンドウを取得します。
        Description:
            本ウィジェットが配置されている最上位のウィンドウオブジェクトを返却します。
        Args:
            なし
        Returns:
            Any - 配置先トップレベルウィンドウ。
        """
        return self.winfo_toplevel()

    def _format_alpha_percent(self, alpha: float) -> str:
        """
        Summary:
            透過度の実数値をパーセント表示文字列へ変換します。
        Description:
            0.0 〜 1.0 の値を四捨五入した整数パーセント表記（例: "80%"）に整形します。
        Args:
            alpha: float - 変換対象の透過度。
        Returns:
            str - パーセント表示文字列。
        """
        return f"{round(alpha * 100)}%"

    def _apply_topmost(self) -> None:
        """
        Summary:
            現在の最前面固定状態をトップレベルウィンドウへ適用します。
        Description:
            fws_gui_util_window.set_window_topmost を用いて topmost 属性を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_window.set_window_topmost(self._get_target_window(), self.get_topmost())

    def _apply_effective_alpha(self) -> None:
        """
        Summary:
            ホバー状態に応じた実効透過度をウィンドウへ適用します。
        Description:
            上端ホバー専用バーへのホバー中のみ DEFAULT_MAX_ALPHA（1.0）へ一時復帰し、
            それ以外は設定透過度（self._alpha）を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 上端ホバー専用バー上にある間のみ一時的に不透明へ復帰し、通常操作時は設定透過度をそのまま反映する
        effective_alpha: float = DEFAULT_MAX_ALPHA if self._is_hovered else self._alpha
        fws_gui_util_window.set_window_alpha(self._get_target_window(), effective_alpha)

    def _on_topmost_toggle(self) -> None:
        """
        Summary:
            最前面固定チェックボタン切替時の処理を行います。
        Description:
            更新後の最前面固定状態をトップレベルウィンドウへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._apply_topmost()

    def _on_alpha_change(self, value: str) -> None:
        """
        Summary:
            透過度スライダー値変更時の処理を行います。
        Description:
            変更値を範囲内へクランプして保持値と表示ラベルを更新し、実効透過度を反映します。
        Args:
            value: str - ttk.Scale から通知される現在値文字列。
        Returns:
            None - 戻り値なし。
        """
        self._alpha = max(self._min_alpha, min(DEFAULT_MAX_ALPHA, float(value)))
        self._lbl_alpha_value.configure(text=self._format_alpha_percent(self._alpha))
        self._apply_effective_alpha()

    def _on_hover_bar_configure(self, event: Any) -> None:
        """
        Summary:
            上端ホバー専用バーの幅変更に合わせて1px水平線を全幅へ追従させます。
        Description:
            キャンバスの <Configure> イベントで通知された幅を使用し、中央1px水平線の終端X座標を更新します。
        Args:
            event: Any - Tkinter Configure イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_hover_bar.coords(
            self._hover_line_id,
            0,
            HOVER_LINE_Y,
            event.width,
            HOVER_LINE_Y,
        )

    def _on_hover_bar_enter(self, _event: Any = None) -> None:
        """
        Summary:
            上端ホバー専用バーへのポインタ進入時の処理を行います。
        Description:
            ホバー状態を True へ更新し、視覚変化は行わず実効透過度のみ反映します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._is_hovered = True
        self._apply_effective_alpha()

    def _on_hover_bar_leave(self, _event: Any = None) -> None:
        """
        Summary:
            上端ホバー専用バーからのポインタ退出時の処理を行います。
        Description:
            ホバー状態を False へ戻し、視覚変化は行わず実効透過度のみ反映します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._is_hovered = False
        self._apply_effective_alpha()
    #endregion
#endregion
