"""
Summary:
    ウィンドウの最前面固定・透過度・ダークモード・文字サイズを制御する2段コントロールバーウィジェット。
Description:
    上段に見た目1pxの細い水平線バー（当たり判定5px・ホバー時の視覚変化なし）、
    下段に最前面固定チェックボタン・透過度スライダー（パーセント表示付き）・
    ダークモード切替チェックボタン・文字サイズスピンボックスを配置します。
    上端の1px水平線バーへホバー中のみ一時的に不透明（1.0）へ復帰し、
    下の操作行はホバー検知対象外として設定透過度を維持します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from functools import partial
import math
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

DEFAULT_MIN_FONT_SIZE: int = 6
"""int - 文字サイズスピンボックスのデフォルト最小値（pt）"""

DEFAULT_MAX_FONT_SIZE: int = 32
"""int - 文字サイズスピンボックスのデフォルト最大値（pt）"""

DEFAULT_FONT_SPINBOX_WIDTH: int = 4
"""int - 文字サイズスピンボックスの表示幅（文字数）"""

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
        ttk.Frame を継承し、配置先トップレベルウィンドウの topmost 属性・
        alpha 属性、アプリケーション全体のカラーモード（ライト／ダーク）および
        フォントサイズを自律的に制御します。
        上端の1px水平線バー（当たり判定5px・ホバー時の視覚変化なし）へのホバー中のみ透過度を一時的に
        1.0 へ復帰し、下段の操作行はホバー検知対象外として設定透過度をそのまま反映します。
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
        min_font_size: int = DEFAULT_MIN_FONT_SIZE,
        max_font_size: int = DEFAULT_MAX_FONT_SIZE,
        initial_font_size: int | None = None,
        font_family: str | None = None,
        style: str = "Border.TFrame",
        padding: Any = (6, 2),
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ウィンドウ制御バーを生成し、初期状態とイベントを登録します。
        Description:
            既定スタイル・余白として Border.TFrame / (6, 2) を適用し、
            ウィジェット生成・イベント登録・テーマ適用・初期のウィンドウ属性反映を順に実行します。
            initial_font_size または font_family が指定された場合のみ、初期構築時にグローバルフォントへ反映します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            min_alpha: float - 設定可能な最小透過度。既定値は DEFAULT_MIN_ALPHA。
            initial_alpha: float - 初期透過度。既定値は DEFAULT_INITIAL_ALPHA。
            initial_topmost: bool - 初期の最前面固定状態。既定値は False。
            scale_length: int - 透過度スライダーの長さ（px）。既定値は DEFAULT_SCALE_LENGTH。
            min_font_size: int - 設定可能な最小文字サイズ（pt）。既定値は DEFAULT_MIN_FONT_SIZE。
            max_font_size: int - 設定可能な最大文字サイズ（pt）。既定値は DEFAULT_MAX_FONT_SIZE。
            initial_font_size: int | None - 初期文字サイズ（pt）。None の場合は現在フォントサイズを表示のみ同期。
            font_family: str | None - 文字サイズ適用時に揃えるフォントファミリ名。既定値は None。
            style: str - フレームスタイル名。既定値は "Border.TFrame"。
            padding: Any - フレーム内側余白。既定値は (6, 2)。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj = FwsWindowControlBar(root, initial_alpha=0.8, initial_topmost=True)
            # -> <FwsWindowControlBar object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)

        self._min_alpha: float = min_alpha
        """float - 設定可能な最小透過度"""
        self._alpha: float = max(min_alpha, min(DEFAULT_MAX_ALPHA, initial_alpha))
        """float - 現在設定されている透過度（ホバー一時復帰前の保持値）"""
        self._min_font_size: int = min_font_size
        """int - 設定可能な最小文字サイズ（pt）"""
        self._max_font_size: int = max_font_size
        """int - 設定可能な最大文字サイズ（pt）"""
        self._font_family: str | None = font_family
        """str | None - 文字サイズ適用時に指定するフォントファミリ名"""
        raw_font_size: int = (
            fws_gui_util_style.get_font_size(self)
            if initial_font_size is None
            else initial_font_size
        )
        self._font_size: int = max(min_font_size, min(max_font_size, raw_font_size))
        """int - 現在設定されている文字サイズ（pt）"""
        self._is_hovered: bool = False
        """bool - マウスポインタが上端ホバー専用バー上にあるかどうか"""
        self._var_topmost: tk.BooleanVar = tk.BooleanVar(master=self, value=initial_topmost)
        """tk.BooleanVar - 最前面固定チェックボタンのバインド変数"""
        self._var_dark_mode: tk.BooleanVar = tk.BooleanVar(
            master=self,
            value=fws_gui_util_style.is_dark_mode(),
        )
        """tk.BooleanVar - ダークモードチェックボタンのバインド変数"""
        self._var_font_size: tk.StringVar = tk.StringVar(
            master=self,
            value=str(self._font_size),
        )
        """tk.StringVar - 文字サイズスピンボックスのバインド変数"""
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
        self.chk_dark_mode: ttk.Checkbutton
        """ttk.Checkbutton - ダークモード切替チェックボタン"""
        self._lbl_font_size_title: ttk.Label
        """ttk.Label - 文字サイズタイトルラベル"""
        self.spn_font_size: ttk.Spinbox
        """ttk.Spinbox - 文字サイズ調整スピンボックス"""

        self._create_widgets(scale_length)
        self._bind_events()
        # apply_widget_theme 内の refresh_theme() が旧グローバルフォントサイズで _font_size を上書きしないよう先に適用する
        if initial_font_size is not None or font_family:
            self._apply_font_size()
        fws_gui_util_style.apply_widget_theme(self)
        self._apply_topmost()
        self._apply_effective_alpha()

    def _create_widgets(self, scale_length: int) -> None:
        """
        Summary:
            上端ホバー専用バーと下段操作行の2段レイアウトのウィジェットを生成・配置します。
        Description:
            1行目に見た目1px水平線（当たり判定5px・ホバー時視覚変化なし）の tk.Canvas、
            2行目に最前面固定チェックボタン・透過度ラベル・スライダー・パーセント表示ラベル・
            ダークモード切替チェックボタン・文字サイズタイトルラベル・文字サイズスピンボックスを配置します。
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
        )
        self.chk_topmost.pack(side=tk.LEFT, padx=(0, 12))

        self._lbl_alpha_title = ttk.Label(self._frm_controls, text="透過度:")
        self._lbl_alpha_title.pack(side=tk.LEFT, padx=(0, 4))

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
            text=f"{round(self._alpha * 100)}%",
            width=5,
            anchor=tk.E,
        )
        self._lbl_alpha_value.pack(side=tk.LEFT)

        self.chk_dark_mode = ttk.Checkbutton(
            self._frm_controls,
            text="ダークモード",
            variable=self._var_dark_mode,
        )
        self.chk_dark_mode.pack(side=tk.LEFT, padx=(12, 0))

        self._lbl_font_size_title = ttk.Label(self._frm_controls, text="文字サイズ:")
        self._lbl_font_size_title.pack(side=tk.LEFT, padx=(12, 4))

        self.spn_font_size = ttk.Spinbox(
            self._frm_controls,
            from_=self._min_font_size,
            to=self._max_font_size,
            increment=1,
            width=DEFAULT_FONT_SPINBOX_WIDTH,
            textvariable=self._var_font_size,
        )
        self.spn_font_size.pack(side=tk.LEFT)

    def _bind_events(self) -> None:
        """
        Summary:
            全コントロールのコマンドおよび上端ホバー専用バーのイベントを登録します。
        Description:
            最前面固定チェックボタン・透過度スライダー・ダークモード切替チェックボタン・
            文字サイズスピンボックスの command および確定イベント、
            ならびに上端ホバー専用バーの <Configure> / <Enter> / <Leave> イベントを一括登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 全ウィジェット生成後にコマンドおよびイベントを一括登録し、初期化中の意図しない発火を防ぐ
        self.chk_topmost.configure(command=self._apply_topmost)
        self.scl_alpha.configure(command=self._on_alpha_change)
        self.chk_dark_mode.configure(command=self._apply_dark_mode)
        self.spn_font_size.configure(command=self._on_font_size_commit)
        self.spn_font_size.bind("<Return>", self._on_font_size_commit)
        self.spn_font_size.bind("<FocusOut>", self._on_font_size_commit)
        self.cvs_hover_bar.bind("<Configure>", self._on_hover_bar_configure)
        self.cvs_hover_bar.bind("<Enter>", partial(self._on_hover_change, True))
        self.cvs_hover_bar.bind("<Leave>", partial(self._on_hover_change, False))
    #endregion

    #region Public Methods
    #region Getter / Setter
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
        self._lbl_alpha_value.configure(text=f"{round(self._alpha * 100)}%")
        self._apply_effective_alpha()

    def get_dark_mode(self) -> bool:
        """
        Summary:
            現在のダークモード状態を取得します。
        Description:
            ダークモードチェックボタンのバインド変数から真偽値を返却します。
        Args:
            なし
        Returns:
            bool - ダークモードが有効な場合は True、ライトモードの場合は False。
        Example:
            is_dark = fws_window_control_bar_obj.get_dark_mode()
            print(is_dark)
            # -> False
        """
        return bool(self._var_dark_mode.get())

    def set_dark_mode(self, is_dark: bool) -> None:
        """
        Summary:
            ダークモード状態を設定してアプリケーション全体へ反映します。
        Description:
            チェックボタンの選択状態を更新した上で、ルートウィンドウに対してカラーモードを適用します。
        Args:
            is_dark: bool - ダークモードを有効にする場合は True、ライトモードへ戻す場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.set_dark_mode(True)
            # -> None（ダークモードを有効化し、アプリ全体のテーマを更新）
        """
        self._var_dark_mode.set(is_dark)
        self._apply_dark_mode()

    def get_font_size(self) -> int:
        """
        Summary:
            現在設定されている文字サイズ（pt）を取得します。
        Description:
            コントロールバーが保持している文字サイズの整数値を返却します。
        Args:
            なし
        Returns:
            int - 設定文字サイズ（min_font_size 〜 max_font_size）。
        Example:
            font_size = fws_window_control_bar_obj.get_font_size()
            print(font_size)
            # -> 9
        """
        return self._font_size

    def set_font_size(self, font_size: int) -> None:
        """
        Summary:
            文字サイズを設定してスピンボックス表示とアプリ全体へ反映します。
        Description:
            指定値を [min_font_size, max_font_size] 範囲へクランプし、
            内部保持値・スピンボックス表示値・アプリケーション全体のフォント設定を更新します。
        Args:
            font_size: int - 設定する文字サイズ（pt）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.set_font_size(12)
            # -> None（文字サイズを 12pt に設定し、表示とアプリ全体のフォントを更新）
        """
        self._font_size = max(self._min_font_size, min(self._max_font_size, font_size))
        self._var_font_size.set(str(self._font_size))
        self._apply_font_size()

    def get_state(self) -> dict[str, Any]:
        """
        Summary:
            最前面固定・透過度・ダークモード・文字サイズの現在状態を一括取得します。
        Description:
            セッション保存等での一括参照用に topmost / alpha / dark_mode / font_size の辞書を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - {"topmost": bool, "alpha": float, "dark_mode": bool, "font_size": int} の辞書。
        Example:
            state = fws_window_control_bar_obj.get_state()
            # -> {'topmost': False, 'alpha': 1.0, 'dark_mode': False, 'font_size': 9}
        """
        return {
            "topmost": self.get_topmost(),
            "alpha": self.get_alpha(),
            "dark_mode": self.get_dark_mode(),
            "font_size": self.get_font_size(),
        }

    def set_state(
        self,
        dark_mode: Any = None,
        topmost: Any = None,
        alpha: Any = None,
        font_size: Any = None,
    ) -> None:
        """
        Summary:
            ダークモード・文字サイズ・最前面固定・透過度のうち有効な値のみ一括上書きします。
        Description:
            テーマ再配色との競合を避けるため dark_mode → font_size → topmost → alpha の順で適用します。
            各引数は有効値（dark_mode / topmost は bool、font_size は bool 以外の int、
            alpha は bool 以外の有限数値）の場合のみ反映し、None や不正値の場合は現在状態を維持します。
        Args:
            dark_mode: Any - ダークモード有効状態（bool 以外はスキップ、既定値は None）。
            topmost: Any - 最前面固定有効状態（bool 以外はスキップ、既定値は None）。
            alpha: Any - 透過度（有限数値以外はスキップ、既定値は None）。
            font_size: Any - 文字サイズ（bool 以外の int 以外はスキップ、既定値は None）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.set_state(dark_mode=True, topmost=True, alpha=0.8, font_size=11)
            # -> None（ダークモード → 文字サイズ → 最前面固定 → 透過度の順で有効値のみ一括反映）
        """
        # テーマ再配色や alpha 不正値による早期 return と競合しないよう dark_mode → font_size → topmost → alpha の順で反映する
        if isinstance(dark_mode, bool):
            self.set_dark_mode(dark_mode)
        if isinstance(font_size, int) and not isinstance(font_size, bool):
            self.set_font_size(font_size)
        if isinstance(topmost, bool):
            self.set_topmost(topmost)
        if not isinstance(alpha, bool):
            try:
                parsed_alpha: float = float(alpha)
            except (ValueError, TypeError):
                return
            if math.isfinite(parsed_alpha):
                self.set_alpha(parsed_alpha)
    #endregion

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて上端ホバー専用バーの配色および各表示状態を更新します。
        Description:
            現在のダーク／ライトパレットを参照し、通常時・ホバー中を問わず一律で
            背景に panel_bg、中央1px水平線に border を適用します（ホバー時の視覚変化なし）。
            また、外部からのカラーモード・フォントサイズ変更にも追従できるよう、
            ダークモードチェックボタンおよび文字サイズスピンボックスの表示値を現在値と同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_window_control_bar_obj.refresh_theme()
            # -> None（現在テーマに応じた背景色・1px水平線色と表示状態を同期）
        """
        is_dark: bool = fws_gui_util_style.is_dark_mode()
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if is_dark
            else fws_gui_util_style.LIGHT_PALETTE
        )
        self.cvs_hover_bar.configure(background=palette["panel_bg"])
        self.cvs_hover_bar.itemconfigure(self._hover_line_id, fill=palette["border"])
        self._var_dark_mode.set(is_dark)
        current_size: int = max(
            self._min_font_size,
            min(self._max_font_size, fws_gui_util_style.get_font_size(self)),
        )
        self._font_size = current_size
        self._var_font_size.set(str(current_size))
    #endregion

    #region Private Methods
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
        fws_gui_util_window.set_window_topmost(self.winfo_toplevel(), self.get_topmost())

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
        fws_gui_util_window.set_window_alpha(self.winfo_toplevel(), effective_alpha)

    def _apply_dark_mode(self) -> None:
        """
        Summary:
            現在のダークモード状態をアプリケーション全体へ適用します。
        Description:
            ルートウィンドウを対象に fws_gui_util_style.apply_color_mode を呼び出し、
            アプリ全体の ttk.Style と全子孫ウィジェットへカラーモードを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # Toplevel 配置時も含めアプリ全体の ttk.Style と全子孫ウィジェットへ統一適用するため、ルートウィンドウ（"."）を対象に反映する
        fws_gui_util_style.apply_color_mode(
            self.nametowidget("."),
            is_dark=self.get_dark_mode(),
        )

    def _apply_font_size(self) -> None:
        """
        Summary:
            現在の文字サイズをアプリケーション全体へ適用します。
        Description:
            ルートウィンドウを対象に fws_gui_util_style.apply_font_size を呼び出し、
            アプリ全体の名前付きフォントサイズと Treeview 行高を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # Toplevel 配置時も含めアプリ全体のフォント設定へ統一適用するため、ルートウィンドウ（"."）を対象に反映する
        fws_gui_util_style.apply_font_size(
            self.nametowidget("."),
            self._font_size,
            font_family=self._font_family,
        )

    def _on_font_size_commit(self, _event: Any = None) -> None:
        """
        Summary:
            文字サイズスピンボックスの入力確定時の処理を行います。
        Description:
            ASCII 整数として解釈できた場合は set_font_size でクランプ・反映し、
            不正入力の場合は直前の有効値へ表示をロールバックします。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        raw_text: str = self._var_font_size.get().strip()
        # 全角数字等を誤って受理しないよう ASCII 文字列に限定して整数変換する
        if not raw_text.isascii():
            self._var_font_size.set(str(self._font_size))
            return
        try:
            parsed_size: int = int(raw_text)
        except ValueError:
            self._var_font_size.set(str(self._font_size))
            return
        self.set_font_size(parsed_size)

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
        self._lbl_alpha_value.configure(text=f"{round(self._alpha * 100)}%")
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

    def _on_hover_change(self, is_hovered: bool, _event: Any = None) -> None:
        """
        Summary:
            上端ホバー専用バーのホバー状態変化時の処理を行います。
        Description:
            ホバー状態を更新し、視覚変化は行わず実効透過度のみ反映します。
        Args:
            is_hovered: bool - ポインタ進入時は True、退出時は False。
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._is_hovered = is_hovered
        self._apply_effective_alpha()
    #endregion
#endregion
