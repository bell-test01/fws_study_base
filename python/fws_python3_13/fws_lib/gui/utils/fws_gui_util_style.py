"""
Summary:
    Tkinterのスタイル・テーマ操作に関するユーティリティモジュール。
Description:
    フォント設定やカラーテーマなど、
    アプリ全体の外観を制御する共通操作を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any

LIGHT_PALETTE: dict[str, str] = {
    "root_bg": "#e4e4e4",
    "panel_bg": "#f0f0f0",
    "input_bg": "white",
    "button_bg": "#e1e1e1",
    "hover_bg": "#e5f1fb",
    "select_bg": "#0078d7",
    "accent_bg": "#0078d7",
    "disabled_bg": "#f0f0f0",
    "fg": "black",
    "muted_fg": "#555555",
    "select_fg": "white",
    "disabled_fg": "#6d6d6d",
    "border": "#b8b8b8",
    "stripe_even_bg": "#f0f0f0",
    "stripe_odd_bg": "#ffffff",
    "error_fg": "#d32f2f",
    "link_fg": "#0066cc",
}
"""dict[str, str] - ライトモード用カラーパレット"""

DARK_PALETTE: dict[str, str] = {
    "root_bg": "#1e1e1e",
    "panel_bg": "#252526",
    "input_bg": "#2d2d30",
    "button_bg": "#333337",
    "hover_bg": "#3e3e42",
    "select_bg": "#264f78",
    "accent_bg": "#0e639c",
    "disabled_bg": "#1e1e1e",
    "fg": "#e0e0e0",
    "muted_fg": "#b0b0b0",
    "select_fg": "#ffffff",
    "disabled_fg": "#808080",
    "border": "#3c3c3c",
    "stripe_even_bg": "#252526",
    "stripe_odd_bg": "#2d2d30",
    "error_fg": "#f48771",
    "link_fg": "#4daafc",
}
"""dict[str, str] - ダークモード用カラーパレット"""

_is_dark_mode: bool = False
"""bool - 現在のダークモード有効状態"""


def is_dark_mode() -> bool:
    """
    Summary:
        現在のダークモード状態を取得します。
    Description:
        カラーモードがダークモードに設定されているかどうかを返却します。
    Args:
        なし
    Returns:
        bool - ダークモードの場合は True、ライトモードの場合は False。
    Example:
        dark_enabled = is_dark_mode()
        print(dark_enabled)
        # -> False
    """
    return _is_dark_mode


def get_text_colors(is_disabled: bool = False) -> tuple[str, str]:
    """
    Summary:
        現在のモードおよび活性状態に応じた tk.Text 用配色を取得します。
    Description:
        ダークモード・ライトモードの切り替え状態と、ウィジェットの無効化状態に応じて
        tk.Text に適用すべき (background, foreground) のタプルを返却します。
    Args:
        is_disabled: bool - 無効化状態（disabled）の場合は True。デフォルトは False。
    Returns:
        tuple[str, str] - (background, foreground) のカラーコードタプル。
    Example:
        bg_color, fg_color = get_text_colors(is_disabled=False)
        print((bg_color, fg_color))
        # -> ('white', 'black')
    """
    palette: dict[str, str] = DARK_PALETTE if _is_dark_mode else LIGHT_PALETTE
    if is_disabled:
        return (palette["disabled_bg"], palette["disabled_fg"])
    return (palette["input_bg"], palette["fg"])


def get_treeview_stripe_colors() -> tuple[str, str]:
    """
    Summary:
        現在のカラーモードに応じた Treeview ストライプ背景色を取得します。
    Description:
        ダークモード・ライトモードの切り替え状態に応じて、
        偶数行と奇数行の背景色 (stripe_even_bg, stripe_odd_bg) をタプルで返却します。
    Args:
        なし
    Returns:
        tuple[str, str] - (stripe_even_bg, stripe_odd_bg) のカラーコードタプル。
    Example:
        even_bg, odd_bg = get_treeview_stripe_colors()
        print((even_bg, odd_bg))
        # -> ('#f0f0f0', '#ffffff')
    """
    palette: dict[str, str] = DARK_PALETTE if _is_dark_mode else LIGHT_PALETTE
    return (palette["stripe_even_bg"], palette["stripe_odd_bg"])


def get_status_fg_color(is_error: bool = False) -> str:
    """
    Summary:
        現在のカラーモードおよびエラー状態に応じたステータス文字色を取得します。
    Description:
        is_error が True の場合は現在パレットの error_fg、False の場合は fg を返却します。
    Args:
        is_error: bool - エラー状態の場合は True。デフォルトは False。
    Returns:
        str - ステータス文字のカラーコード。
    Example:
        fg_color = get_status_fg_color(is_error=True)
        print(fg_color)
        # -> #d32f2f
    """
    palette: dict[str, str] = DARK_PALETTE if _is_dark_mode else LIGHT_PALETTE
    return palette["error_fg"] if is_error else palette["fg"]


def apply_widget_theme(widget: tk.Misc) -> None:
    """
    Summary:
        指定ウィジェットおよび全子孫の tk ウィジェットへ現在モードの配色を適用します。
    Description:
        現在のカラーモードに応じたパレットを使用し、ttk.Widget 以外の tk 系ウィジェット
        （Tk, Toplevel, Canvas, Listbox, Text, Menu）および ttk.Treeview のストライプタグへ
        再帰的に背景色・前景色・選択色等を設定します。
        また、refresh_theme() メソッドを持つウィジェットについては子孫走査後に自動実行して
        独自配色・タグを再適用します。
    Args:
        widget: tk.Misc - 配色適用対象のルートまたは親ウィジェット。
    Returns:
        None - 戻り値なし。
    Example:
        apply_widget_theme(root)
        # -> None（配下の tk ウィジェットと Treeview タグへ現在モードの配色を適用）
    """
    palette: dict[str, str] = DARK_PALETTE if _is_dark_mode else LIGHT_PALETTE
    _apply_widget_theme_recursive(widget, palette)


def _apply_widget_theme_recursive(widget: tk.Misc, palette: dict[str, str]) -> None:
    """
    Summary:
        ウィジェット階層を再帰走査して tk 系ウィジェットおよび Treeview タグへパレットを適用します。
    Description:
        ttk.Widget 以外の Tk, Toplevel, Canvas, Listbox, Text, Menu に対して現在パレットの配色を適用し、
        ttk.Treeview には even / odd ストライプ行タグを適用して子ウィジェットへ再帰展開します。
        さらに、refresh_theme() メソッドを持つウィジェットは子孫走査後に自動実行して独自配色・タグを更新します。
    Args:
        widget: tk.Misc - 処理対象ウィジェット。
        palette: dict[str, str] - 適用するカラーパレット。
    Returns:
        None - 戻り値なし。
    """
    # ttk.Widget は ttk.Style 側で一括制御されるため、生 tk ウィジェットと Treeview のタグのみ個別に配色更新
    if not isinstance(widget, ttk.Widget):
        if isinstance(widget, tk.Tk):
            widget.configure(background=palette["root_bg"])
        elif isinstance(widget, tk.Toplevel):
            widget.configure(background=palette["panel_bg"])
        elif isinstance(widget, tk.Canvas):
            widget.configure(background=palette["panel_bg"])
        elif isinstance(widget, tk.Listbox):
            widget.configure(
                background=palette["input_bg"],
                foreground=palette["fg"],
                selectbackground=palette["select_bg"],
                selectforeground=palette["select_fg"],
            )
        elif isinstance(widget, tk.Text):
            is_disabled: bool = str(widget.cget("state")) == "disabled"
            text_bg, text_fg = get_text_colors(is_disabled=is_disabled)
            widget.configure(
                background=text_bg,
                foreground=text_fg,
                insertbackground=palette["fg"],
                selectbackground=palette["select_bg"],
                selectforeground=palette["select_fg"],
            )
        elif isinstance(widget, tk.Menu):
            widget.configure(
                background=palette["panel_bg"],
                foreground=palette["fg"],
                activebackground=palette["select_bg"],
                activeforeground=palette["select_fg"],
                disabledforeground=palette["disabled_fg"],
            )
    elif isinstance(widget, ttk.Treeview):
        widget.tag_configure("even", background=palette["stripe_even_bg"], foreground=palette["fg"])
        widget.tag_configure("odd", background=palette["stripe_odd_bg"], foreground=palette["fg"])

    for child in widget.winfo_children():
        _apply_widget_theme_recursive(child, palette)

    # FwsStatusBar / FwsWindowControlBar / FwsTextDiff / FwsTreeviewHierarchyEditable / FwsHyperlink 等の独自テーマ更新メソッドを子孫適用後に自動連動させる
    refresh_theme_func: Any = getattr(widget, "refresh_theme", None)
    if callable(refresh_theme_func):
        refresh_theme_func()


def _configure_ttk_styles(style: ttk.Style, palette: dict[str, str]) -> None:
    """
    Summary:
        clam テーマをベースに ttk ウィジェット全般のスタイルおよびカラー配色を設定します。
    Description:
        基本スタイル "." および主要な ttk ウィジェットのレイアウト（Border.TFrame の
        Entry.field ベース構成やスクロールバーのフラット・スリム構成を含む）やスタイル・
        状態マップ（style.map）へ、指定されたパレットの配色を適用します（ライト／ダーク両モード共通）。
    Args:
        style: ttk.Style - 設定対象の Style オブジェクト。
        palette: dict[str, str] - 適用するカラーパレット。
    Returns:
        None - 戻り値なし。
    """
    style.configure(
        ".",
        background=palette["panel_bg"],
        foreground=palette["fg"],
        fieldbackground=palette["input_bg"],
        selectbackground=palette["select_bg"],
        selectforeground=palette["select_fg"],
        insertcolor=palette["fg"],
        bordercolor=palette["border"],
        darkcolor=palette["border"],
        lightcolor=palette["button_bg"],
        troughcolor=palette["root_bg"],
        focuscolor=palette["accent_bg"],
    )
    style.map(
        ".",
        background=[("disabled", palette["panel_bg"]), ("active", palette["panel_bg"])],
        foreground=[("disabled", palette["disabled_fg"])],
    )
    style.configure("TFrame", background=palette["panel_bg"])
    # clam には枠線付きFrameの標準スタイルが無いため、Entry.field 要素を流用してテーマ統一の1px枠線フレームを定義
    style.layout(
        "Border.TFrame",
        [("Entry.field", {"sticky": "nswe", "border": "1", "children": [("Frame.padding", {"sticky": "nswe"})]})],
    )
    style.configure(
        "Border.TFrame",
        fieldbackground=palette["panel_bg"],
        background=palette["panel_bg"],
        bordercolor=palette["border"],
        lightcolor=palette["panel_bg"],
    )
    style.configure("TPanedwindow", background=palette["panel_bg"])
    style.configure("TLabel", background=palette["panel_bg"], foreground=palette["fg"])
    style.map(
        "TLabel",
        background=[("disabled", palette["panel_bg"]), ("active", palette["panel_bg"])],
        foreground=[("disabled", palette["disabled_fg"])],
    )

    style.configure(
        "TButton",
        background=palette["button_bg"],
        foreground=palette["fg"],
        bordercolor=palette["border"],
        lightcolor=palette["button_bg"],
        darkcolor=palette["border"],
        padding=(5, 1),
    )
    style.map(
        "TButton",
        background=[
            ("disabled", palette["disabled_bg"]),
            ("pressed", palette["accent_bg"]),
            ("active", palette["hover_bg"]),
        ],
        foreground=[
            ("disabled", palette["disabled_fg"]),
            ("pressed", palette["select_fg"]),
        ],
        lightcolor=[("pressed", palette["accent_bg"])],
        darkcolor=[("pressed", palette["border"])],
        bordercolor=[("alternate", palette["accent_bg"])],
    )

    style.configure(
        "TCheckbutton",
        background=palette["panel_bg"],
        foreground=palette["fg"],
        indicatorbackground=palette["input_bg"],
        indicatorforeground=palette["fg"],
    )
    style.map(
        "TCheckbutton",
        background=[("disabled", palette["panel_bg"]), ("active", palette["panel_bg"])],
        foreground=[("disabled", palette["disabled_fg"])],
        indicatorbackground=[
            ("disabled", palette["disabled_bg"]),
            ("selected", palette["accent_bg"]),
            ("active", palette["hover_bg"]),
        ],
        indicatorforeground=[
            ("disabled", palette["disabled_fg"]),
            ("selected", palette["select_fg"]),
        ],
    )

    style.configure(
        "TEntry",
        fieldbackground=palette["input_bg"],
        foreground=palette["fg"],
        insertcolor=palette["fg"],
        bordercolor=palette["border"],
        selectbackground=palette["select_bg"],
        selectforeground=palette["select_fg"],
    )
    style.map(
        "TEntry",
        fieldbackground=[("disabled", palette["disabled_bg"]), ("readonly", palette["disabled_bg"])],
        foreground=[("disabled", palette["disabled_fg"]), ("readonly", palette["disabled_fg"])],
        bordercolor=[("focus", palette["accent_bg"])],
        lightcolor=[("focus", palette["accent_bg"])],
    )

    style.configure(
        "TCombobox",
        fieldbackground=palette["input_bg"],
        background=palette["button_bg"],
        foreground=palette["fg"],
        arrowcolor=palette["fg"],
        bordercolor=palette["border"],
        selectbackground=palette["select_bg"],
        selectforeground=palette["select_fg"],
    )
    style.map(
        "TCombobox",
        fieldbackground=[("disabled", palette["disabled_bg"]), ("readonly", palette["input_bg"])],
        background=[
            ("disabled", palette["disabled_bg"]),
            ("pressed", palette["accent_bg"]),
            ("active", palette["hover_bg"]),
        ],
        foreground=[("disabled", palette["disabled_fg"])],
        arrowcolor=[("disabled", palette["disabled_fg"]), ("pressed", palette["select_fg"])],
        bordercolor=[("focus", palette["accent_bg"])],
    )

    style.configure(
        "TSpinbox",
        fieldbackground=palette["input_bg"],
        background=palette["button_bg"],
        foreground=palette["fg"],
        arrowcolor=palette["fg"],
        bordercolor=palette["border"],
        insertcolor=palette["fg"],
        selectbackground=palette["select_bg"],
        selectforeground=palette["select_fg"],
    )
    style.map(
        "TSpinbox",
        fieldbackground=[("disabled", palette["disabled_bg"]), ("readonly", palette["input_bg"])],
        background=[
            ("disabled", palette["disabled_bg"]),
            ("pressed", palette["accent_bg"]),
            ("active", palette["hover_bg"]),
        ],
        foreground=[("disabled", palette["disabled_fg"])],
        arrowcolor=[("disabled", palette["disabled_fg"]), ("pressed", palette["select_fg"])],
        bordercolor=[("focus", palette["accent_bg"])],
    )

    style.configure("TNotebook", background=palette["root_bg"], bordercolor=palette["border"])
    style.configure(
        "TNotebook.Tab",
        background=palette["button_bg"],
        foreground=palette["muted_fg"],
        bordercolor=palette["border"],
        lightcolor=palette["button_bg"],
        darkcolor=palette["border"],
    )
    style.map(
        "TNotebook.Tab",
        background=[
            ("disabled", palette["disabled_bg"]),
            ("selected", palette["panel_bg"]),
            ("active", palette["hover_bg"]),
        ],
        foreground=[
            ("disabled", palette["disabled_fg"]),
            ("selected", palette["fg"]),
            ("active", palette["fg"]),
        ],
        lightcolor=[
            ("disabled", palette["disabled_bg"]),
            ("selected", palette["panel_bg"]),
            ("active", palette["hover_bg"]),
            ("!selected", palette["button_bg"]),
        ],
    )

    # 矢印ボタンを排除したフラット・スリム構成のスクロールバーレイアウトを定義
    style.layout(
        "Vertical.TScrollbar",
        [
            (
                "Vertical.Scrollbar.trough",
                {
                    "sticky": "ns",
                    "children": [
                        (
                            "Vertical.Scrollbar.thumb",
                            {"expand": "1", "unit": "1", "sticky": "nswe"},
                        ),
                    ],
                },
            ),
        ],
    )
    style.layout(
        "Horizontal.TScrollbar",
        [
            (
                "Horizontal.Scrollbar.trough",
                {
                    "sticky": "ew",
                    "children": [
                        (
                            "Horizontal.Scrollbar.thumb",
                            {"expand": "1", "unit": "1", "sticky": "nswe"},
                        ),
                    ],
                },
            ),
        ],
    )
    style.configure(
        "TScrollbar",
        background=palette["border"],
        troughcolor=palette["panel_bg"],
        bordercolor=palette["panel_bg"],
        lightcolor=palette["border"],
        darkcolor=palette["border"],
        relief=tk.FLAT,
        troughrelief=tk.FLAT,
        borderwidth=0,
        gripcount=0,
        arrowsize=10,
    )
    style.map(
        "TScrollbar",
        background=[
            ("disabled", palette["disabled_bg"]),
            ("pressed", palette["accent_bg"]),
            ("active", palette["disabled_fg"]),
        ],
        lightcolor=[
            ("disabled", palette["disabled_bg"]),
            ("pressed", palette["accent_bg"]),
            ("active", palette["disabled_fg"]),
        ],
        darkcolor=[
            ("disabled", palette["disabled_bg"]),
            ("pressed", palette["accent_bg"]),
            ("active", palette["disabled_fg"]),
        ],
    )

    style.configure("TSeparator", background=palette["border"])
    style.configure(
        "TScale",
        background=palette["panel_bg"],
        troughcolor=palette["input_bg"],
        bordercolor=palette["border"],
    )
    style.map(
        "TScale",
        background=[("disabled", palette["panel_bg"]), ("active", palette["hover_bg"])],
    )

    style.configure(
        "TLabelframe",
        background=palette["panel_bg"],
        foreground=palette["fg"],
        bordercolor=palette["border"],
        lightcolor=palette["panel_bg"],
        darkcolor=palette["border"],
    )
    style.configure(
        "TLabelframe.Label",
        background=palette["panel_bg"],
        foreground=palette["fg"],
    )

    style.configure(
        "TRadiobutton",
        background=palette["panel_bg"],
        foreground=palette["fg"],
        indicatorbackground=palette["input_bg"],
        indicatorforeground=palette["fg"],
    )
    style.map(
        "TRadiobutton",
        background=[("disabled", palette["panel_bg"]), ("active", palette["panel_bg"])],
        foreground=[("disabled", palette["disabled_fg"])],
        indicatorbackground=[
            ("disabled", palette["disabled_bg"]),
            ("selected", palette["accent_bg"]),
            ("active", palette["hover_bg"]),
        ],
        indicatorforeground=[
            ("disabled", palette["disabled_fg"]),
            ("selected", palette["select_fg"]),
        ],
    )

    style.configure(
        "Treeview",
        background=palette["input_bg"],
        foreground=palette["fg"],
        fieldbackground=palette["input_bg"],
        bordercolor=palette["border"],
        lightcolor=palette["input_bg"],
        darkcolor=palette["border"],
    )
    style.map(
        "Treeview",
        background=[("selected", palette["select_bg"])],
        foreground=[("selected", palette["select_fg"])],
    )

    style.configure(
        "Treeview.Heading",
        background=palette["button_bg"],
        foreground=palette["fg"],
        bordercolor=palette["border"],
        lightcolor=palette["button_bg"],
        darkcolor=palette["border"],
    )
    style.map(
        "Treeview.Heading",
        background=[("active", palette["hover_bg"]), ("pressed", palette["accent_bg"])],
        foreground=[("pressed", palette["select_fg"])],
    )


def _resolve_named_font(root: tk.Misc, font_spec: Any) -> tkfont.Font | None:
    """
    Summary:
        フォント指定から tkfont.Font オブジェクトを解決します。
    Description:
        font_spec が tkfont.Font の場合はそのまま返却し、名前付きフォント名
        （文字列または Tcl オブジェクト）として登録済みの場合は nametofont で解決して返却します。
    Args:
        root: tk.Misc - フォント名解決の基準ウィジェット。
        font_spec: Any - tkfont.Font インスタンスまたはフォント名指定。
    Returns:
        tkfont.Font | None - 解決された名前付きフォント。解決できない場合は None。
    """
    if isinstance(font_spec, tkfont.Font):
        return font_spec
    if font_spec is None:
        return None
    font_name: str = str(font_spec)
    if font_name in tkfont.names(root):
        return tkfont.nametofont(font_name, root=root)
    return None


def get_font_size(root: tk.Misc) -> int:
    """
    Summary:
        アプリケーションの現在の基準フォントサイズ（pt）を取得します。
    Description:
        ルートウィンドウの ttk.Style(".") に設定されたフォントを解決してサイズを返し、
        未設定または解決不可の場合は TkDefaultFont のサイズを正の整数で返却します。
    Args:
        root: tk.Misc - 基準ウィジェット。
    Returns:
        int - 現在の基準フォントサイズ（絶対値）。
    Example:
        current_size = get_font_size(root)
        print(current_size)
        # -> 9
    """
    top_root: tk.Misc = root.nametowidget(".")
    style: ttk.Style = ttk.Style(top_root)
    font_obj: tkfont.Font | None = _resolve_named_font(top_root, style.configure(".", "font"))
    if font_obj is None:
        font_obj = tkfont.nametofont("TkDefaultFont", root=top_root)
    return abs(int(font_obj.cget("size")))


def apply_font_size(
    root: tk.Misc,
    font_size: int,
    font_family: str | None = None,
) -> tkfont.Font:
    """
    Summary:
        アプリケーション全体のフォントサイズ（および任意でファミリ）を一括適用します。
    Description:
        ルートウィンドウの ttk.Style(".") フォントと Tk 標準の名前付きフォント群を更新し、
        Treeview の行高（rowheight）も同期します。
        等幅フォントのファミリ保護のため、TkFixedFont はサイズのみ更新します。
    Args:
        root: tk.Misc - 基準ウィジェット。
        font_size: int - 適用するフォントサイズ（pt）。
        font_family: str | None - 適用するフォントファミリ名。省略または空文字時はサイズのみ更新。
    Returns:
        tkfont.Font - 更新後の基準フォントオブジェクト。
    Example:
        updated_font = apply_font_size(root, 11)
        # -> <tkinter.font.Font object>（アプリ全体の文字サイズを 11 に更新し Treeview 行高を同期）
    """
    top_root: tk.Misc = root.nametowidget(".")
    style: ttk.Style = ttk.Style(top_root)
    target_font: tkfont.Font | None = _resolve_named_font(top_root, style.configure(".", "font"))
    # スタイル側に名前付きフォントが未登録の場合は TkDefaultFont を基準フォントとして割り当てる
    if target_font is None:
        target_font = tkfont.nametofont("TkDefaultFont", root=top_root)
        top_root.option_add("*Font", target_font)
        style.configure(".", font=target_font)
        style.configure("Treeview.Heading", font=target_font)

    if font_family:
        target_font.configure(size=font_size, family=font_family)
    else:
        target_font.configure(size=font_size)

    named_fonts: set[str] = set(tkfont.names(top_root))
    for font_name in (
        "TkDefaultFont",
        "TkTextFont",
        "TkFixedFont",
        "TkMenuFont",
        "TkHeadingFont",
    ):
        if font_name not in named_fonts:
            continue
        std_font: tkfont.Font = tkfont.nametofont(font_name, root=top_root)
        # TkFixedFont は等幅レイアウトを崩さないためサイズのみ同期する
        if font_family and font_name != "TkFixedFont":
            std_font.configure(size=font_size, family=font_family)
        else:
            std_font.configure(size=font_size)

    sync_treeview_rowheight(top_root, target_font)
    return target_font


def sync_treeview_rowheight(root: tk.Misc, app_font: Any) -> None:
    """
    Summary:
        フォントサイズに合わせて Treeview の行高（rowheight）を同期します。
    Description:
        app_font を名前付きフォントとして解決し、linespace を計測して
        適切な余白を加えた行高を ttk.Style の Treeview スタイルへ設定します。
    Args:
        root: tk.Misc - スタイル適用対象のルートウィンドウまたは基準ウィジェット。
        app_font: Any - 行高計測対象の名前付きフォントオブジェクトまたはフォント名。
    Returns:
        None - 戻り値なし。
    Example:
        sync_treeview_rowheight(root, app_font)
        # -> None（フォントの linespace に合わせて Treeview の rowheight を更新）
    """
    resolved_font: tkfont.Font | None = _resolve_named_font(root, app_font)
    if resolved_font is not None:
        rowheight: int = max(int(resolved_font.metrics("linespace")) + 6, 20)
        ttk.Style(root).configure("Treeview", rowheight=rowheight)


def apply_color_mode(root: tk.Misc, is_dark: bool, app_font: Any = None) -> None:
    """
    Summary:
        アプリケーション全体のカラーモード（ダークモード / ライトモード）を切り替えます。
    Description:
        ライトモード・ダークモードともに ttk.Style のテーマを "clam" へ統一して
        パレット配色のみを切り替え、フォント設定の維持、Combobox ドロップダウンリスト配色更新、
        および既存の全 tk 系子孫ウィジェットへの配色適用を一括で実行します。
    Args:
        root: tk.Misc - アプリケーションのルートウィンドウまたは基準ウィジェット。
        is_dark: bool - ダークモードを有効にする場合は True、ライトモードに戻す場合は False。
        app_font: Any - 維持・適用するフォント指定。省略時は切替前の "." フォント設定を維持します。
    Returns:
        None - 戻り値なし。
    Example:
        apply_color_mode(root, is_dark=True)
        # -> None（ダークモードへ切り替え、全ウィジェットへ配色を適用）
    """
    global _is_dark_mode

    style: ttk.Style = ttk.Style(root)
    # テーマ切替時のフォントリセットを防ぐため、呼び出し指定または現行のフォント設定を退避
    target_font: Any = app_font if app_font is not None else style.configure(".", "font")
    _is_dark_mode = is_dark
    palette: dict[str, str] = DARK_PALETTE if is_dark else LIGHT_PALETTE

    # OS標準テーマ(vista等)は配色カスタマイズ制限が強いため、ライト/ダーク問わず clam テーマへ統一
    if style.theme_use() != "clam":
        style.theme_use("clam")
    _configure_ttk_styles(style, palette)

    if target_font:
        style.configure(".", font=target_font)
        style.configure("Treeview.Heading", font=target_font)
        sync_treeview_rowheight(root, target_font)

    # Comboboxのドロップダウンリストは内部が tk.Listbox のため option_add 経由で配色を指定
    root.option_add("*TCombobox*Listbox.background", palette["input_bg"])
    root.option_add("*TCombobox*Listbox.foreground", palette["fg"])
    root.option_add("*TCombobox*Listbox.selectBackground", palette["select_bg"])
    root.option_add("*TCombobox*Listbox.selectForeground", palette["select_fg"])

    apply_widget_theme(root)

