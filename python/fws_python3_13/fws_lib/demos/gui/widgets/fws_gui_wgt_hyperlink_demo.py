"""
Summary:
    fws_gui_wgt_hyperlink 単体動作確認デモモジュール。
Description:
    FwsHyperlink の @on_event によるクリックイベント通知、set_link によるURL/表示テキスト切替、
    ドラッグ選択コピー、水平スクロール動作、および refresh_theme() によるテーマ連動を確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion

#region constants
_LONG_SAMPLE_URL: str = (
    "https://example.invalid/fws_lib/gui/widgets/fws_gui_wgt_hyperlink"
    "?mode=horizontal_scroll_check&drag_select=ctrl_c_copy_enabled"
)
#endregion


#region classes
class FwsDemoHyperlinkEventHandler:
    """
    Summary:
        FwsHyperlink のクリックイベントを受信してログ記録するハンドラクラス。
    Description:
        @on_event で EVENT_TXT_HYPERLINK_CLICK を購読し、
        デモでは外部ブラウザ起動を行わずにラベル表示とログ出力を行います。
    Example:
        fws_demo_hyperlink_event_handler_obj = FwsDemoHyperlinkEventHandler(lbl_status, log_callback)
        # -> <FwsDemoHyperlinkEventHandler object>
    """

    #region Constructor
    def __init__(
        self,
        lbl_status: ttk.Label,
        log_callback: Callable[[str, str], None],
    ) -> None:
        """
        Summary:
            状態表示ラベルとログコールバックを保持して初期化します。
        Args:
            lbl_status: ttk.Label - 状態表示ラベル。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_demo_hyperlink_event_handler_obj = FwsDemoHyperlinkEventHandler(lbl_status, log_callback)
            # -> <FwsDemoHyperlinkEventHandler object>
        """
        self._lbl_status: ttk.Label = lbl_status
        """ttk.Label - 状態表示ラベル"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_hyperlink.FwsHyperlink.EVENT_TXT_HYPERLINK_CLICK
    )
    def txt_hyperlink_click(self, url: str) -> None:
        """
        Summary:
            ハイパーリンククリックイベント受信時に外部ブラウザ起動を行わず遷移先URLをログ記録します。
        Description:
            EVENT_TXT_HYPERLINK_CLICK 受信時にクリックされた URL を画面表示とログへ記録します。
        Args:
            url: str - クリックされた遷移先URL文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            ハイパーリンククリック - 外部ブラウザは起動せず、遷移先URLが表示・ログ出力される。
        """
        self._lbl_status.configure(text=f"クリック通知受信: {url}")
        self._log_callback("FwsHyperlink", f"リンククリック検知: {url}")
    #endregion
#endregion


#region Private Functions


def _on_apply_link_click(
    ent_url: ttk.Entry,
    ent_text: ttk.Entry,
    fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力欄のURLと表示テキストを set_link() でリンクへ反映します。
    Description:
        遷移先 URL および表示テキスト入力欄の値を読み取り、FwsHyperlink の表示を更新します。
    Args:
        ent_url: ttk.Entry - 遷移先URL入力欄。
        ent_text: ttk.Entry - 表示テキスト入力欄。
        fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink - 対象ハイパーリンクウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    url_value: str = ent_url.get().strip()
    display_text: str = ent_text.get().strip()
    fws_hyperlink_obj.set_link(url=url_value, text=display_text)
    lbl_status.configure(text=f"set_link 更新: url={url_value or '(空)'}")
    log_callback(
        "FwsHyperlink",
        f"set_link() 実行: url={url_value or '(空)'}, text={display_text or '(URLと同値)'}",
    )


def _on_set_long_url_click(
    ent_url: ttk.Entry,
    ent_text: ttk.Entry,
    fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        水平スクロール確認用の長文URLを設定します。
    Description:
        定数の長文サンプルURLを入力欄とハイパーリンクへ反映し、水平スクロールバー確認用の状態にします。
    Args:
        ent_url: ttk.Entry - 遷移先URL入力欄。
        ent_text: ttk.Entry - 表示テキスト入力欄。
        fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink - 対象ハイパーリンクウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    ent_url.delete(0, tk.END)
    ent_url.insert(0, _LONG_SAMPLE_URL)
    ent_text.delete(0, tk.END)
    fws_hyperlink_obj.set_link(url=_LONG_SAMPLE_URL)
    lbl_status.configure(text="長文URLを設定しました（水平スクロールバーを確認できます）")
    log_callback("FwsHyperlink", "長文URLを設定しました")


def _on_clear_link_click(
    ent_url: ttk.Entry,
    ent_text: ttk.Entry,
    fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        リンクを空文字に設定して表示をクリアします。
    Description:
        入力欄を空にし、set_link(url="") を呼び出してリンク表示とカーソル状態をリセットします。
    Args:
        ent_url: ttk.Entry - 遷移先URL入力欄。
        ent_text: ttk.Entry - 表示テキスト入力欄。
        fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink - 対象ハイパーリンクウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    ent_url.delete(0, tk.END)
    ent_text.delete(0, tk.END)
    fws_hyperlink_obj.set_link(url="")
    lbl_status.configure(text="リンク表示をクリアしました")
    log_callback("FwsHyperlink", "set_link('') によりリンクをクリアしました")


def _on_refresh_theme_click(
    fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在カラーモードに合わせてハイパーリンクのテーマ配色を再適用します。
    Description:
        fws_hyperlink_obj.refresh_theme() を呼び出し、枠線色・リンク文字色の再同期結果を
        ステータスラベルおよびログへ出力します。
    Args:
        fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink - 対象ハイパーリンクウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_hyperlink_obj.refresh_theme()
    lbl_status.configure(text="refresh_theme() を実行し現在テーマの配色を再適用しました")
    log_callback("FwsHyperlink", "refresh_theme() 実行完了")


#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsHyperlink の単体動作確認ステージを構築します。
    Description:
        外部ブラウザ起動を抑止する @on_event ハンドラを登録した FwsHyperlink と、
        set_link / 長文URL設定 / クリアを操作できるデモUIを構築します。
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
    frm_root.columnconfigure(1, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "短押しクリックで @on_event 通知発火、ドラッグ選択＋Ctrl+Cで文字列コピーができます"
            "（デモでは外部起動を抑止しログ出力します）。"
        ),
        wraplength=680,
        justify=tk.LEFT,
    )
    lbl_guide.grid(row=0, column=0, columnspan=2, pady=(0, 8), sticky=tk.W)

    lbl_link_title: ttk.Label = ttk.Label(frm_root, text="リンク表示:")
    lbl_link_title.grid(row=1, column=0, padx=(0, 8), pady=(0, 8), sticky=tk.NW)

    fws_hyperlink_obj: fws_gui_wgt_hyperlink.FwsHyperlink = (
        fws_gui_wgt_hyperlink.FwsHyperlink(
            frm_root,
            url=_LONG_SAMPLE_URL,
            width=40,
        )
    )
    fws_hyperlink_obj.grid(row=1, column=1, pady=(0, 8), sticky=tk.EW)

    lbl_url: ttk.Label = ttk.Label(frm_root, text="遷移先 URL:")
    lbl_url.grid(row=2, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_url: ttk.Entry = ttk.Entry(frm_root)
    ent_url.insert(0, _LONG_SAMPLE_URL)
    ent_url.grid(row=2, column=1, pady=4, sticky=tk.EW)

    lbl_text: ttk.Label = ttk.Label(frm_root, text="表示テキスト (任意):")
    lbl_text.grid(row=3, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_text: ttk.Entry = ttk.Entry(frm_root)
    ent_text.grid(row=3, column=1, pady=4, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=4, column=0, columnspan=2, pady=8, sticky=tk.W)

    lbl_status: ttk.Label = ttk.Label(frm_root, text="状態: 初期リンク設定済み")
    lbl_status.grid(row=5, column=0, columnspan=2, pady=(4, 0), sticky=tk.W)

    fws_demo_hyperlink_event_handler_obj: FwsDemoHyperlinkEventHandler = (
        FwsDemoHyperlinkEventHandler(lbl_status, log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(
        top_window,
        (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel),
    ):
        top_window.set_event_handler(fws_demo_hyperlink_event_handler_obj)

    btn_apply: ttk.Button = ttk.Button(
        frm_buttons,
        text="リンク設定 (set_link)",
        command=partial(
            _on_apply_link_click,
            ent_url,
            ent_text,
            fws_hyperlink_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_apply.pack(side=tk.LEFT, padx=(0, 6))

    btn_long: ttk.Button = ttk.Button(
        frm_buttons,
        text="長文URLを設定",
        command=partial(
            _on_set_long_url_click,
            ent_url,
            ent_text,
            fws_hyperlink_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_long.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear: ttk.Button = ttk.Button(
        frm_buttons,
        text="クリア",
        command=partial(
            _on_clear_link_click,
            ent_url,
            ent_text,
            fws_hyperlink_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_clear.pack(side=tk.LEFT, padx=(0, 6))

    btn_refresh_theme: ttk.Button = ttk.Button(
        frm_buttons,
        text="テーマ再適用 (refresh_theme)",
        command=partial(
            _on_refresh_theme_click,
            fws_hyperlink_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_refresh_theme.pack(side=tk.LEFT)
#endregion
