"""
Summary:
    fws_gui_util_style 単体動作確認デモモジュール。
Description:
    is_dark_mode / get_text_colors / get_treeview_stripe_colors / get_status_fg_color の
    参照確認およびボタン押下による apply_widget_theme / apply_color_mode / apply_theme の
    動作に加え、FwsStatusBar の refresh_theme() 自動連動を確認するデモUIを構築します
    （初期構築時はグローバルテーマを変更しません）。
Attachment:
    なし
Version:
    5.9.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_status_bar


def _build_palette_summary() -> str:
    """
    Summary:
        現在カラーモードのパレット参照関数群の結果文字列を組み立てます。
    Description:
        is_dark_mode / get_text_colors / get_treeview_stripe_colors / get_status_fg_color を
        呼び出し、画面表示およびログ出力用のサマリー文字列を生成します。
    Args:
        なし
    Returns:
        str - 現在のカラーモードと各種配色値の要約文字列。
    """
    mode_label: str = "ダーク" if fws_gui_util_style.is_dark_mode() else "ライト"
    normal_colors: tuple[str, str] = fws_gui_util_style.get_text_colors(is_disabled=False)
    disabled_colors: tuple[str, str] = fws_gui_util_style.get_text_colors(is_disabled=True)
    stripe_colors: tuple[str, str] = fws_gui_util_style.get_treeview_stripe_colors()
    ok_fg: str = fws_gui_util_style.get_status_fg_color(is_error=False)
    err_fg: str = fws_gui_util_style.get_status_fg_color(is_error=True)
    return (
        f"現在モード: {mode_label} | "
        f"Text(通常)={normal_colors} | Text(無効)={disabled_colors} | "
        f"Stripe={stripe_colors} | StatusFG=(通常:{ok_fg}, エラー:{err_fg})"
    )


def _on_inspect_click(
    lbl_summary: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在のカラーモード・配色関数・利用可能テーマ情報を取得して表示・記録します。
    Description:
        パレット要約文字列と ttk.Style の現在テーマおよびテーマ一覧を取得し、画面とログへ反映します。
    Args:
        lbl_summary: ttk.Label - 配色情報表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    summary: str = _build_palette_summary()
    style_obj: ttk.Style = ttk.Style()
    current_theme: str = style_obj.theme_use()
    available_themes: tuple[str, ...] = style_obj.theme_names()
    lbl_summary.configure(text=summary)
    log_callback(
        "fws_gui_util_style",
        f"{summary} / theme={current_theme} / themes={available_themes}",
    )


def _on_apply_widget_theme_click(
    frm_preview: ttk.LabelFrame,
    lbl_summary: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ステージ内のプレビューコンテナ配下に対してのみ apply_widget_theme を実行します。
    Description:
        プレビュー枠内の tk.Text および ttk.Treeview に現在のパレット配色を適用し、ログへ記録します。
    Args:
        frm_preview: ttk.LabelFrame - 配色適用対象のプレビューコンテナ。
        lbl_summary: ttk.Label - 配色情報表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_gui_util_style.apply_widget_theme(frm_preview)
    lbl_summary.configure(text=_build_palette_summary())
    log_callback("fws_gui_util_style", "apply_widget_theme(frm_preview) 実行完了")


def _on_apply_color_mode_click(
    frm_root: ttk.Frame,
    is_dark: bool,
    lbl_summary: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ボタン押下時のみ apply_color_mode を実行してカラーモードを切り替えます。
    Description:
        トップレベルウィンドウを対象にライト/ダークモードを適用し、サマリーラベルとログを更新します。
    Args:
        frm_root: ttk.Frame - デモルートフレーム。
        is_dark: bool - ダークモードを有効にする場合は True、ライトモードの場合は False。
        lbl_summary: ttk.Label - 配色情報表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_gui_util_style.apply_color_mode(frm_root.winfo_toplevel(), is_dark=is_dark)
    lbl_summary.configure(text=_build_palette_summary())
    mode_label: str = "ダークモード" if is_dark else "ライトモード"
    log_callback("fws_gui_util_style", f"apply_color_mode(is_dark={is_dark}) -> {mode_label}")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_util_style の単体動作確認ステージを構築します。
    Description:
        初期表示時はグローバルテーマを上書きせず、ボタン操作により
        配色参照・部分ウィジェット配色適用・カラーモード切替を確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(frm_stage, log_callback)
        # -> None (デモUIを指定フレーム内へ構築)
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(3, weight=1)

    lbl_note: ttk.Label = ttk.Label(
        frm_root,
        text="初期表示時はグローバルテーマを上書きしません。各ボタン押下でスタイル適用・取得を確認できます。",
    )
    lbl_note.grid(row=0, column=0, pady=(0, 6), sticky=tk.W)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=1, column=0, pady=(0, 6), sticky=tk.EW)

    lbl_summary: ttk.Label = ttk.Label(
        frm_root, text=_build_palette_summary(), wraplength=760, justify=tk.LEFT
    )
    lbl_summary.grid(row=2, column=0, pady=(0, 8), sticky=tk.W)

    frm_preview: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="配色適用プレビュー領域 (tk / ttk 混在)", padding=8
    )
    frm_preview.grid(row=3, column=0, sticky=tk.NSEW)
    frm_preview.columnconfigure(0, weight=1)
    frm_preview.columnconfigure(1, weight=1)
    frm_preview.rowconfigure(0, weight=1)

    txt_sample: tk.Text = tk.Text(
        frm_preview, height=5, width=32, font=("Consolas", 9), undo=True
    )
    txt_sample.insert("1.0", "tk.Text 配色確認エリア\napply_widget_theme でパレット適用")
    txt_sample.grid(row=0, column=0, padx=(0, 6), sticky=tk.NSEW)

    trv_sample: ttk.Treeview = ttk.Treeview(
        frm_preview, columns=("key", "val"), show="headings", height=5
    )
    trv_sample.heading("key", text="キー")
    trv_sample.heading("val", text="値")
    trv_sample.column("key", width=110)
    trv_sample.column("val", width=180)
    trv_sample.insert("", tk.END, values=("Row 0", "even タグ行"), tags=("even",))
    trv_sample.insert("", tk.END, values=("Row 1", "odd タグ行"), tags=("odd",))
    trv_sample.insert("", tk.END, values=("Row 2", "even タグ行"), tags=("even",))
    trv_sample.grid(row=0, column=1, sticky=tk.NSEW)

    fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar = (
        fws_gui_wgt_status_bar.FwsStatusBar(
            frm_preview,
            initial_text="FwsStatusBar (WARNING): apply_color_mode / apply_widget_theme 実行で自動連動",
            initial_level=fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
        )
    )
    fws_status_bar_obj.grid(row=1, column=0, columnspan=2, pady=(6, 0), sticky=tk.EW)

    btn_inspect: ttk.Button = ttk.Button(
        frm_toolbar,
        text="配色・テーマ情報取得",
        command=partial(_on_inspect_click, lbl_summary, log_callback),
    )
    btn_inspect.pack(side=tk.LEFT, padx=(0, 6))

    btn_widget_theme: ttk.Button = ttk.Button(
        frm_toolbar,
        text="プレビュー領域へ配色適用 (apply_widget_theme)",
        command=partial(
            _on_apply_widget_theme_click, frm_preview, lbl_summary, log_callback
        ),
    )
    btn_widget_theme.pack(side=tk.LEFT, padx=(0, 6))

    btn_light: ttk.Button = ttk.Button(
        frm_toolbar,
        text="ライトモード適用",
        command=partial(
            _on_apply_color_mode_click, frm_root, False, lbl_summary, log_callback
        ),
    )
    btn_light.pack(side=tk.LEFT, padx=(0, 6))

    btn_dark: ttk.Button = ttk.Button(
        frm_toolbar,
        text="ダークモード適用",
        command=partial(
            _on_apply_color_mode_click, frm_root, True, lbl_summary, log_callback
        ),
    )
    btn_dark.pack(side=tk.LEFT)
