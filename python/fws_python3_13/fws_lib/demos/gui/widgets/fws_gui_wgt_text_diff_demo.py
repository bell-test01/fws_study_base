"""
Summary:
    fws_gui_wgt_text_diff 単体動作確認デモモジュール。
Description:
    FwsTextDiff の行単位差分整列、行内文字差分強調、縦横スクロール同期、
    サマリー取得、およびライト／ダークテーマ追従を確認するデモUIを構築します。
Attachment:
    なし
Version:
    5.1.0.0
"""

#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_text_diff
#endregion

#region constants
_SAMPLE_LEFT_TEXT: str = "\n".join(
    [
        "[メンテナンス詳細]",
        "チケット番号: TKT-20260101-00001",
        "県域: 東京",
        "ビル名: 本社ビル 3F",
        "削除される行: 旧機器ルータ撤去予定（暫定メモ）",
        "連絡先: 03-1111-2222 / 担当: 山田太郎",
        "横スクロール確認用の長い行: ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789_OLD_VERSION_LINE_END",
        *[f"共通確認項目 {idx:02d}: 異常なし" for idx in range(1, 16)],
    ]
)
"""str - 差分変更サンプル（変更前）"""

_SAMPLE_RIGHT_TEXT: str = "\n".join(
    [
        "[メンテナンス詳細]",
        "チケット番号: TKT-20260101-00001",
        "県域: 東京",
        "ビル名: 本社ビル 5F (DC)",
        "連絡先: 03-1111-9999 / 担当: 佐藤花子",
        "追加された行: 新規スイッチ疎通確認を実施すること",
        "横スクロール確認用の長い行: ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789_NEW_VERSION_LINE_END",
        *[f"共通確認項目 {idx:02d}: 異常なし" for idx in range(1, 16)],
    ]
)
"""str - 差分変更サンプル（変更後）"""

_SAMPLE_EQUAL_TEXT: str = "\n".join(
    [
        "[メンテナンス詳細]",
        "チケット番号: TKT-20260101-00001",
        "県域: 大阪",
        "ビル名: 西日本ビル",
        "状態: 変更前と変更後が完全一致しているサンプルです。",
    ]
)
"""str - 完全一致サンプルテキスト"""
#endregion

#region Private Functions
def _on_diff_sample_click(
    fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        変更差分を含むサンプルテキストを左右ペインへ表示します。
    Description:
        置換・削除・追加および長い横スクロール行を含む比較サンプルをセットします。
    Args:
        fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff - 対象の差分表示ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_diff_obj.set_texts(_SAMPLE_LEFT_TEXT, _SAMPLE_RIGHT_TEXT)
    log_callback("FwsTextDiff", "変更サンプルを表示しました")


def _on_equal_sample_click(
    fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        完全一致のサンプルテキストを左右ペインへ表示します。
    Description:
        差分が存在しない場合の通常表示とサマリー件数を確認します。
    Args:
        fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff - 対象の差分表示ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_diff_obj.set_texts(_SAMPLE_EQUAL_TEXT, _SAMPLE_EQUAL_TEXT)
    log_callback("FwsTextDiff", "完全一致サンプルを表示しました")


def _on_clear_click(
    fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        差分表示内容をクリアします。
    Description:
        clear() を呼び出して左右テキスト・行番号ガター・サマリーを初期化します。
    Args:
        fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff - 対象の差分表示ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_diff_obj.clear()
    log_callback("FwsTextDiff", "clear() 実行")


def _on_summary_click(
    fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        直近の差分比較サマリーを取得してログ出力します。
    Description:
        get_diff_summary() の戻り値をフォーマットしてログへ追記します。
    Args:
        fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff - 対象の差分表示ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    summary: dict[str, int] = fws_text_diff_obj.get_diff_summary()
    log_callback("FwsTextDiff", f"get_diff_summary(): {summary}")
#endregion

#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTextDiff の単体動作確認ステージを構築します。
    Description:
        サンプル切替・クリア・サマリー取得ボタンと FwsTextDiff 本体を配置し、
        初期状態として変更サンプルを表示します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None（FwsTextDiff デモUIを配置し、初期サンプルを表示）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    fws_text_diff_obj: fws_gui_wgt_text_diff.FwsTextDiff = (
        fws_gui_wgt_text_diff.FwsTextDiff(
            frm_root,
            left_title="変更前",
            right_title="変更後",
        )
    )
    fws_text_diff_obj.grid(row=1, column=0, sticky=tk.NSEW)

    btn_diff_sample: ttk.Button = ttk.Button(
        frm_toolbar,
        text="変更サンプル",
        command=partial(_on_diff_sample_click, fws_text_diff_obj, log_callback),
    )
    btn_diff_sample.pack(side=tk.LEFT, padx=(0, 6))

    btn_equal_sample: ttk.Button = ttk.Button(
        frm_toolbar,
        text="完全一致サンプル",
        command=partial(_on_equal_sample_click, fws_text_diff_obj, log_callback),
    )
    btn_equal_sample.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear: ttk.Button = ttk.Button(
        frm_toolbar,
        text="クリア",
        command=partial(_on_clear_click, fws_text_diff_obj, log_callback),
    )
    btn_clear.pack(side=tk.LEFT, padx=(0, 6))

    btn_summary: ttk.Button = ttk.Button(
        frm_toolbar,
        text="サマリー取得",
        command=partial(_on_summary_click, fws_text_diff_obj, log_callback),
    )
    btn_summary.pack(side=tk.LEFT)

    fws_text_diff_obj.set_texts(_SAMPLE_LEFT_TEXT, _SAMPLE_RIGHT_TEXT)
#endregion
