"""
Summary:
    fws_string 単体動作確認デモモジュール。
Description:
    is_empty_or_whitespace 判定、get_datetime_to_format_string による日時書式変換、
    escape_newlines / unescape_newlines による可逆改行エスケープ、
    truncate_text による文字数省略整形、および normalize_search_text による
    検索用テキスト正規化を確認するデモUIを構築します。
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
from typing import get_args

from fws_lib.general import fws_string
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_string の単体動作確認ステージを構築します。
    Description:
        空文字判定・日時書式変換・可逆改行エスケープ・文字数省略整形・検索用テキスト正規化の5セクションを配置したデモUIを構築します。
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
    frm_root.rowconfigure(2, weight=1)

    frm_empty: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="1. 空文字・空白判定 (is_empty_or_whitespace)", padding=6
    )
    frm_empty.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)
    frm_empty.columnconfigure(0, weight=1)

    ent_empty: ttk.Entry = ttk.Entry(frm_empty)
    ent_empty.insert(0, "   ")
    ent_empty.grid(row=0, column=0, padx=(0, 6), sticky=tk.EW)

    lbl_empty_result: ttk.Label = ttk.Label(frm_empty, text="判定結果: -", width=16)
    lbl_empty_result.grid(row=0, column=2, padx=(6, 0))

    btn_empty: ttk.Button = ttk.Button(
        frm_empty,
        text="判定実行",
        command=partial(
            _on_check_empty_click, ent_empty, lbl_empty_result, log_callback
        ),
    )
    btn_empty.grid(row=0, column=1)

    frm_dt: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="2. 日時フォーマット (get_datetime_to_format_string)", padding=6
    )
    frm_dt.grid(row=1, column=0, pady=(0, 6), sticky=tk.EW)
    frm_dt.columnconfigure(2, weight=1)

    formats: tuple[str, ...] = get_args(fws_string.DateTimeFormatType)
    cmb_format: ttk.Combobox = ttk.Combobox(
        frm_dt, values=formats, state="readonly", width=26
    )
    cmb_format.set(formats[0])
    cmb_format.grid(row=0, column=0, padx=(0, 6))

    lbl_dt_result: ttk.Label = ttk.Label(frm_dt, text="出力: -")
    lbl_dt_result.grid(row=0, column=2, padx=(8, 0), sticky=tk.W)

    btn_dt: ttk.Button = ttk.Button(
        frm_dt,
        text="現在時刻変換",
        command=partial(
            _on_format_datetime_click, cmb_format, lbl_dt_result, log_callback
        ),
    )
    btn_dt.grid(row=0, column=1)

    frm_escape: ttk.LabelFrame = ttk.LabelFrame(
        frm_root,
        text="3. 改行・バックスラッシュ可逆エスケープ (escape_newlines / unescape_newlines)",
        padding=6,
    )
    frm_escape.grid(row=2, column=0, sticky=tk.NSEW)
    frm_escape.columnconfigure(0, weight=1)
    frm_escape.rowconfigure(1, weight=1)

    frm_esc_btns: ttk.Frame = ttk.Frame(frm_escape)
    frm_esc_btns.grid(row=0, column=0, pady=(0, 6), sticky=tk.W)

    txt_newlines: tk.Text = tk.Text(
        frm_escape, height=5, font=("Consolas", 9), undo=True
    )
    txt_newlines.insert(
        "1.0",
        "1行目: C:\\Users\\sample\n2行目: 改行を含むテキスト\n3行目: 可逆変換確認",
    )
    txt_newlines.grid(row=1, column=0, sticky=tk.NSEW)

    btn_escape: ttk.Button = ttk.Button(
        frm_esc_btns,
        text="エスケープ (escape_newlines)",
        command=partial(_on_escape_click, txt_newlines, log_callback),
    )
    btn_escape.pack(side=tk.LEFT, padx=(0, 6))

    btn_unescape: ttk.Button = ttk.Button(
        frm_esc_btns,
        text="復元 (unescape_newlines)",
        command=partial(_on_unescape_click, txt_newlines, log_callback),
    )
    btn_unescape.pack(side=tk.LEFT)

    frm_truncate: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="4. 文字数省略整形 (truncate_text)", padding=6
    )
    frm_truncate.grid(row=3, column=0, pady=(6, 0), sticky=tk.EW)
    frm_truncate.columnconfigure(1, weight=1)

    lbl_truncate_text: ttk.Label = ttk.Label(frm_truncate, text="対象:")
    lbl_truncate_text.grid(row=0, column=0, padx=(0, 4))

    ent_truncate_text: ttk.Entry = ttk.Entry(frm_truncate)
    ent_truncate_text.insert(0, "長すぎるタイトル文字列です")
    ent_truncate_text.grid(row=0, column=1, padx=(0, 6), sticky=tk.EW)

    lbl_truncate_max: ttk.Label = ttk.Label(frm_truncate, text="最大:")
    lbl_truncate_max.grid(row=0, column=2, padx=(0, 4))

    ent_truncate_max: ttk.Entry = ttk.Entry(frm_truncate, width=6)
    ent_truncate_max.insert(0, "8")
    ent_truncate_max.grid(row=0, column=3, padx=(0, 6))

    lbl_truncate_suffix: ttk.Label = ttk.Label(frm_truncate, text="記号:")
    lbl_truncate_suffix.grid(row=0, column=4, padx=(0, 4))

    ent_truncate_suffix: ttk.Entry = ttk.Entry(frm_truncate, width=8)
    ent_truncate_suffix.insert(0, "...")
    ent_truncate_suffix.grid(row=0, column=5, padx=(0, 6))

    lbl_truncate_result: ttk.Label = ttk.Label(frm_truncate, text="結果: -")
    lbl_truncate_result.grid(
        row=1, column=0, columnspan=7, pady=(6, 0), sticky=tk.W
    )

    btn_truncate: ttk.Button = ttk.Button(
        frm_truncate,
        text="省略実行",
        command=partial(
            _on_truncate_click,
            ent_truncate_text,
            ent_truncate_max,
            ent_truncate_suffix,
            lbl_truncate_result,
            log_callback,
        ),
    )
    btn_truncate.grid(row=0, column=6)

    frm_normalize: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="5. 検索用テキスト正規化 (normalize_search_text)", padding=6
    )
    frm_normalize.grid(row=4, column=0, pady=(6, 0), sticky=tk.EW)
    frm_normalize.columnconfigure(0, weight=1)

    ent_normalize: ttk.Entry = ttk.Entry(frm_normalize)
    ent_normalize.insert(0, "　ＡＢＣ　ｱｲｳ　123 ")
    ent_normalize.grid(row=0, column=0, padx=(0, 6), sticky=tk.EW)

    lbl_normalize_result: ttk.Label = ttk.Label(frm_normalize, text="結果: -")
    lbl_normalize_result.grid(
        row=1, column=0, columnspan=2, pady=(6, 0), sticky=tk.W
    )

    btn_normalize: ttk.Button = ttk.Button(
        frm_normalize,
        text="正規化実行",
        command=partial(
            _on_normalize_search_click,
            ent_normalize,
            lbl_normalize_result,
            log_callback,
        ),
    )
    btn_normalize.grid(row=0, column=1)
#endregion


#region Private Functions
def _on_check_empty_click(
    ent_empty: ttk.Entry,
    lbl_empty_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        is_empty_or_whitespace() の判定結果を表示・記録します。
    Description:
        入力文字列に対して空文字・空白判定を実行し、結果ラベルとログを更新します。
    Args:
        ent_empty: ttk.Entry - 判定対象文字列の入力欄。
        lbl_empty_result: ttk.Label - 判定結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    text_value: str = ent_empty.get()
    is_empty: bool = fws_string.is_empty_or_whitespace(text_value)
    lbl_empty_result.configure(text=f"判定結果: {is_empty}")
    log_callback("fws_string", f"is_empty_or_whitespace({text_value!r}) -> {is_empty}")


def _on_format_datetime_click(
    cmb_format: ttk.Combobox,
    lbl_dt_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        選択フォーマットで現在日時を文字列化します。
    Description:
        コンボボックスで選択された書式を指定し、target_datetime 省略で
        呼び出し時点の現在日時をフォーマットしてラベルとログへ出力します。
    Args:
        cmb_format: ttk.Combobox - 日時フォーマット選択用コンボボックス。
        lbl_dt_result: ttk.Label - フォーマット結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fmt: fws_string.DateTimeFormatType = cmb_format.get()  # type: ignore[assignment]
    formatted: str = fws_string.get_datetime_to_format_string(fmt)
    lbl_dt_result.configure(text=f"出力 (target_datetime 省略): {formatted}")
    log_callback(
        "fws_string",
        f"get_datetime_to_format_string('{fmt}') [target_datetime 省略] -> {formatted}",
    )


def _on_escape_click(
    txt_newlines: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキスト欄の文字列を escape_newlines() で可逆エスケープします。
    Description:
        テキスト欄の内容を取得してバックスラッシュと改行コードをエスケープ表現へ変換し、欄内へ反映します。
    Args:
        txt_newlines: tk.Text - 変換対象テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    raw_text: str = txt_newlines.get("1.0", "end-1c")
    escaped: str = fws_string.escape_newlines(raw_text)
    txt_newlines.delete("1.0", tk.END)
    txt_newlines.insert("1.0", escaped)
    log_callback("fws_string", f"escape_newlines() 完了: {escaped!r}")


def _on_unescape_click(
    txt_newlines: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキスト欄のエスケープ済み文字列を unescape_newlines() で復元します。
    Description:
        エスケープ表現から元の改行およびバックスラッシュへ復元し、テキスト欄へ再表示します。
    Args:
        txt_newlines: tk.Text - 復元対象テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    escaped_text: str = txt_newlines.get("1.0", "end-1c")
    restored: str = fws_string.unescape_newlines(escaped_text)
    txt_newlines.delete("1.0", tk.END)
    txt_newlines.insert("1.0", restored)
    log_callback("fws_string", f"unescape_newlines() 完了: {restored!r}")


def _on_truncate_click(
    ent_truncate_text: ttk.Entry,
    ent_truncate_max: ttk.Entry,
    ent_truncate_suffix: ttk.Entry,
    lbl_truncate_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        truncate_text() の実行結果を表示・記録します。
    Description:
        入力文字列・最大文字数・省略記号を取得して文字数省略整形を実行し、
        結果文字列と文字数をラベルとログへ出力します。非整数または負数指定時は
        ValueError を捕捉してエラー内容を表示・記録します。
    Args:
        ent_truncate_text: ttk.Entry - 整形対象文字列の入力欄。
        ent_truncate_max: ttk.Entry - 最大文字数の入力欄。
        ent_truncate_suffix: ttk.Entry - 省略記号の入力欄。
        lbl_truncate_result: ttk.Label - 整形結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_text: str = ent_truncate_text.get()
    suffix: str = ent_truncate_suffix.get()
    try:
        max_length: int = int(ent_truncate_max.get())
        truncated: str = fws_string.truncate_text(target_text, max_length, suffix)
    except ValueError as err:
        lbl_truncate_result.configure(text=f"結果: エラー ({err})")
        log_callback("fws_string", f"truncate_text() エラー: {err}")
        return
    lbl_truncate_result.configure(text=f"結果: {truncated!r} ({len(truncated)} 文字)")
    log_callback(
        "fws_string",
        f"truncate_text({target_text!r}, {max_length}, {suffix!r}) -> {truncated!r} ({len(truncated)} 文字)",
    )


def _on_normalize_search_click(
    ent_normalize: ttk.Entry,
    lbl_normalize_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        normalize_search_text() の正規化結果を表示・記録します。
    Description:
        入力文字列を検索照合向けに正規化し、結果ラベルとログへ出力します。
    Args:
        ent_normalize: ttk.Entry - 正規化対象文字列の入力欄。
        lbl_normalize_result: ttk.Label - 正規化結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    raw_text: str = ent_normalize.get()
    normalized: str = fws_string.normalize_search_text(raw_text)
    lbl_normalize_result.configure(text=f"結果: {normalized!r}")
    log_callback(
        "fws_string",
        f"normalize_search_text({raw_text!r}) -> {normalized!r}",
    )
#endregion
