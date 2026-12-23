"""
Summary:
    fws_csv 単体動作確認デモモジュール。
Description:
    一時ディレクトリ配下の CSV/TSV ファイルに対して write_csv_dicts / read_csv_dicts を実行し、
    日本語・カンマ・改行を含むデータの可逆往復、UTF-8 BOM 有無、空行非混入、および
    アトミック保存（.tmp 非残存・失敗時既存ファイル非破壊）を確認するデモUIを構築します。
Attachment:
    なし
Version:
    5.9.0.0
"""

#region imports
from collections.abc import Callable
from functools import partial
import json
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_csv
#endregion


#region constants
_DEMO_DIR: Path = Path(tempfile.gettempdir()) / "fws_lib_demos"
"""Path - デモ用一時ファイル出力ディレクトリ"""
_DEMO_CSV_PATH: Path = _DEMO_DIR / "fws_csv_demo.csv"
"""Path - デモ用一時CSVファイルパス"""
_DEMO_TSV_PATH: Path = _DEMO_DIR / "fws_csv_demo.tsv"
"""Path - デモ用一時TSVファイルパス"""

_SAMPLE_ROWS: list[dict[str, Any]] = [
    {
        "id": "1",
        "name": "機器A, ラック1",
        "note": "日本語テスト\n改行を含む備考",
    },
    {
        "id": "2",
        "name": "機器B, ラック2",
        "note": "カンマ, と \"引用符\" の確認",
    },
]
"""list[dict[str, Any]] - サンプル書き出し用の辞書行リスト"""
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_csv の書き出し・読み込み確認ステージを構築します。
    Description:
        CSV/TSV 形式切替、サンプル行書き出し（BOM・空行混入チェック付き）、
        および読み込み復元結果プレビューを行えるデモUIを構築します。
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
    frm_root.rowconfigure(4, weight=1)

    var_format: tk.StringVar = tk.StringVar(value="csv")
    initial_path, _ = _resolve_target_spec(var_format)

    lbl_path: ttk.Label = ttk.Label(frm_root, text=f"一時保存先: {initial_path}")
    lbl_path.grid(row=0, column=0, pady=(0, 6), sticky=tk.W)

    frm_format: ttk.Frame = ttk.Frame(frm_root)
    frm_format.grid(row=1, column=0, pady=(0, 6), sticky=tk.W)

    lbl_format: ttk.Label = ttk.Label(frm_format, text="形式:")
    lbl_format.pack(side=tk.LEFT, padx=(0, 6))

    rdo_csv: ttk.Radiobutton = ttk.Radiobutton(
        frm_format,
        text="CSV (,)",
        variable=var_format,
        value="csv",
        command=partial(_on_format_select, var_format, lbl_path, log_callback),
    )
    rdo_csv.pack(side=tk.LEFT, padx=(0, 10))

    rdo_tsv: ttk.Radiobutton = ttk.Radiobutton(
        frm_format,
        text="TSV (\\t)",
        variable=var_format,
        value="tsv",
        command=partial(_on_format_select, var_format, lbl_path, log_callback),
    )
    rdo_tsv.pack(side=tk.LEFT)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=2, column=0, pady=(0, 6), sticky=tk.W)

    lbl_status: ttk.Label = ttk.Label(
        frm_root, text="状態: 「サンプル書き出し」でファイルを生成してください"
    )
    lbl_status.grid(row=3, column=0, pady=(0, 6), sticky=tk.W)

    txt_preview: tk.Text = tk.Text(
        frm_root, height=10, font=("Consolas", 9), undo=True
    )
    txt_preview.grid(row=4, column=0, sticky=tk.NSEW)

    btn_write: ttk.Button = ttk.Button(
        frm_buttons,
        text="サンプル書き出し (write_csv_dicts)",
        command=partial(
            _on_write_sample_click, var_format, lbl_status, txt_preview, log_callback
        ),
    )
    btn_write.pack(side=tk.LEFT, padx=(0, 6))

    btn_read: ttk.Button = ttk.Button(
        frm_buttons,
        text="読み込み確認 (read_csv_dicts)",
        command=partial(
            _on_read_confirm_click, var_format, lbl_status, txt_preview, log_callback
        ),
    )
    btn_read.pack(side=tk.LEFT, padx=(0, 6))

    btn_atomic_error: ttk.Button = ttk.Button(
        frm_buttons,
        text="失敗時非破壊確認 (cp932)",
        command=partial(
            _on_atomic_error_check_click,
            var_format,
            lbl_status,
            txt_preview,
            log_callback,
        ),
    )
    btn_atomic_error.pack(side=tk.LEFT)
#endregion


#region Private Functions
def _resolve_target_spec(var_format: tk.StringVar) -> tuple[Path, str]:
    """
    Summary:
        選択された形式に対応する一時ファイルパスと区切り文字を返します。
    Description:
        ラジオボタンの選択値（csv / tsv）に応じて、出力先 Path と delimiter を解決します。
    Args:
        var_format: tk.StringVar - 形式選択変数（"csv" または "tsv"）。
    Returns:
        tuple[Path, str] - (対象ファイルパス, 区切り文字)。
    """
    if var_format.get() == "tsv":
        return _DEMO_TSV_PATH, "\t"
    return _DEMO_CSV_PATH, ","


def _update_text_preview(txt_preview: tk.Text, content: str) -> None:
    """
    Summary:
        プレビュー用テキスト欄の内容を置き換えます。
    Description:
        テキスト欄の内容を全消去して新しい文字列を挿入し、Undo履歴をリセットします。
    Args:
        txt_preview: tk.Text - 表示対象のテキストウィジェット。
        content: str - 表示する文字列。
    Returns:
        None - 戻り値なし。
    """
    txt_preview.delete("1.0", tk.END)
    txt_preview.insert("1.0", content)
    txt_preview.edit_reset()


def _on_format_select(
    var_format: tk.StringVar,
    lbl_path: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        形式（CSV / TSV）切替時に表示パスラベルを更新します。
    Description:
        ラジオボタン切替に応じて対象ファイルパス表示を更新し、ログへ記録します。
    Args:
        var_format: tk.StringVar - 形式選択変数。
        lbl_path: ttk.Label - 保存先パス表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path, delimiter = _resolve_target_spec(var_format)
    lbl_path.configure(text=f"一時保存先: {target_path}")
    log_callback(
        "fws_csv",
        f"形式切替: {var_format.get().upper()} (delimiter={delimiter!r}, path={target_path.name})",
    )


def _on_write_sample_click(
    var_format: tk.StringVar,
    lbl_status: ttk.Label,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        サンプル行を write_csv_dicts で書き出し、BOM と空行混入の有無を検証します。
    Description:
        日本語・カンマ・改行を含むサンプル行を指定形式で書き出した後、
        生成されたバイト列・テキストから UTF-8 BOM の有無と余分な空行非混入を確認し、
        プレビュー欄とログへ結果を出力します。
    Args:
        var_format: tk.StringVar - 形式選択変数。
        lbl_status: ttk.Label - 検証結果ステータスラベル。
        txt_preview: tk.Text - ファイル生テキスト表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path, delimiter = _resolve_target_spec(var_format)
    fws_csv.write_csv_dicts(target_path, _SAMPLE_ROWS, delimiter=delimiter)

    raw_bytes: bytes = target_path.read_bytes()
    has_bom: bool = raw_bytes.startswith(b"\xef\xbb\xbf")
    # newline="" 欠落時に生じる余分な空行（\r\r\n または連続 \r\n\r\n）が混入していないか検証する
    has_extra_blank_lines: bool = (b"\r\r\n" in raw_bytes) or (b"\r\n\r\n" in raw_bytes)
    raw_text: str = raw_bytes.decode("utf-8-sig")
    remaining_tmps: list[Path] = list(
        target_path.parent.glob(f".{target_path.stem}_*.tmp")
    )

    _update_text_preview(txt_preview, raw_text)
    status_text: str = (
        f"書き出し完了: {target_path.name} / BOM={'あり' if has_bom else 'なし'} / "
        f"空行混入={'あり' if has_extra_blank_lines else 'なし'} / "
        f".tmp 残存数={len(remaining_tmps)} 件"
    )
    lbl_status.configure(text=status_text)
    log_callback(
        "fws_csv",
        f"write_csv_dicts() 完了: {target_path} (BOM={has_bom}, 空行混入={has_extra_blank_lines}, "
        f".tmp 残存数={len(remaining_tmps)} 件)",
    )


def _on_read_confirm_click(
    var_format: tk.StringVar,
    lbl_status: ttk.Label,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        書き出し済みファイルを read_csv_dicts で読み込み、復元結果を表示します。
    Description:
        対象ファイルが存在しない場合は書き出し実行を促すログを出力し、
        存在する場合は read_csv_dicts で辞書リストへ復元してプレビュー欄へ整形表示します。
    Args:
        var_format: tk.StringVar - 形式選択変数。
        lbl_status: ttk.Label - 検証結果ステータスラベル。
        txt_preview: tk.Text - 復元辞書リスト表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path, delimiter = _resolve_target_spec(var_format)
    if not target_path.exists():
        lbl_status.configure(
            text=f"未作成: 先に「サンプル書き出し」を実行してください ({target_path.name})"
        )
        log_callback(
            "fws_csv",
            f"対象ファイル未作成のため読込スキップ: {target_path}",
        )
        return

    rows: list[dict[str, str]] = fws_csv.read_csv_dicts(
        target_path, delimiter=delimiter
    )
    formatted_rows: str = json.dumps(rows, ensure_ascii=False, indent=2)
    _update_text_preview(txt_preview, formatted_rows)

    lbl_status.configure(
        text=f"読み込み完了: {target_path.name} ({len(rows)} 件復元)"
    )
    log_callback(
        "fws_csv",
        f"read_csv_dicts() 完了: {target_path.name} -> {len(rows)} 件復元",
    )


def _on_atomic_error_check_click(
    var_format: tk.StringVar,
    lbl_status: ttk.Label,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        エンコードエラー発生時に既存ファイルが破壊されず .tmp が残存しないことを検証します。
    Description:
        対象ファイルが未作成の場合は先にサンプル行を書き出し、書き込み前バイト列を記録します。
        続いて cp932 非対応文字を含む行を書き込み、送出される UnicodeEncodeError を捕捉した上で、
        既存ファイル内容の一致および一時ファイル（.tmp）残存数を表示・記録します。
    Args:
        var_format: tk.StringVar - 形式選択変数。
        lbl_status: ttk.Label - 検証結果ステータスラベル。
        txt_preview: tk.Text - 検証詳細表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path, delimiter = _resolve_target_spec(var_format)
    if not target_path.exists():
        fws_csv.write_csv_dicts(target_path, _SAMPLE_ROWS, delimiter=delimiter)

    before_bytes: bytes = target_path.read_bytes()
    try:
        fws_csv.write_csv_dicts(
            target_path,
            [{"id": "err", "name": "😀", "note": "cp932不可"}],
            encoding="cp932",
            delimiter=delimiter,
        )
    except UnicodeEncodeError as err:
        after_bytes: bytes = target_path.read_bytes()
        is_preserved: bool = before_bytes == after_bytes
        remaining_tmps: list[Path] = list(
            target_path.parent.glob(f".{target_path.stem}_*.tmp")
        )
        preserved_label: str = "保護OK（一致）" if is_preserved else "破損（不一致）"
        status_text: str = (
            f"失敗時検証完了: 例外={type(err).__name__} / "
            f"既存内容={preserved_label} / .tmp 残存数={len(remaining_tmps)} 件"
        )
        preview_text: str = (
            f"対象ファイル: {target_path}\n"
            f"捕捉例外: {type(err).__name__}: {err}\n"
            f"既存内容保護: {preserved_label}\n"
            f".tmp 残存数: {len(remaining_tmps)} 件\n"
            f"\n--- 既存ファイル内容 ---\n"
            f"{after_bytes.decode('utf-8-sig')}"
        )
        _update_text_preview(txt_preview, preview_text)
        lbl_status.configure(text=status_text)
        log_callback("fws_csv", f"失敗時非破壊確認: {status_text}")
        return

    status_text = f"失敗時検証異常: UnicodeEncodeError が発生しませんでした ({target_path.name})"
    _update_text_preview(txt_preview, status_text)
    lbl_status.configure(text=status_text)
    log_callback("fws_csv", status_text)
#endregion
