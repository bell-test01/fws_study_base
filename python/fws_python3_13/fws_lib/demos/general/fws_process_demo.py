"""
Summary:
    fws_process 単体動作確認デモモジュール。
Description:
    初期構築時には外部プロセス・エクスプローラ・ブラウザを一切起動せず、
    ボタン押下時のみ無害なサブプロセス起動（start_process）や
    一時ディレクトリのOS参照（open_in_explorer / open_by_os / open_url）を確認できるデモUIを構築します。
Attachment:
    なし
Version:
    2.5.0.0
"""

from collections.abc import Callable
from functools import partial
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import ttk

from fws_lib.general import fws_process


def _on_start_python_version_click(
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        start_process() でウィンドウを表示しない無害な Python バージョン確認プロセスを起動します。
    Description:
        ボタン押下時のみ sys.executable を用いた短いサブプロセスを実行し、PID と終了コードを出力します。
    Args:
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    command_args: list[str] = [sys.executable, "-c", "import sys; print(sys.version_info[:3])"]
    proc: subprocess.Popen[bytes] = fws_process.start_process(
        command_args, cwd=Path(tempfile.gettempdir())
    )
    return_code: int = proc.wait(timeout=5)
    summary: str = f"start_process() 完了: PID={proc.pid}, returncode={return_code}"
    lbl_result.configure(text=summary)
    log_callback("fws_process", summary)


def _on_open_in_explorer_click(
    ent_path: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ボタン押下時のみ open_in_explorer() を実行します。
    Description:
        入力された対象パス文字列（空時は一時ディレクトリ）をそのまま open_in_explorer() へ渡し、
        相対パス手入力時も含めて解決後のパスとあわせて結果ラベルとログを更新します。
    Args:
        ent_path: ttk.Entry - 対象パス入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path_str: str = ent_path.get().strip() or tempfile.gettempdir()
    fws_process.open_in_explorer(target_path_str)
    resolved_path: Path = Path(target_path_str).resolve()
    summary: str = f"open_in_explorer() 実行: 入力='{target_path_str}' -> 解決='{resolved_path}'"
    lbl_result.configure(text=summary)
    log_callback("fws_process", summary)


def _on_open_relative_in_explorer_click(
    ent_path: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        相対パスかつ / 区切り文字列で open_in_explorer() を実行します。
    Description:
        本デモファイルを基準とした相対パス（/ 区切り）を生成して入力欄へ反映し、
        open_in_explorer() で正規化されて選択表示されることを検証します。
        別ドライブ等で相対パス化できない場合のみ POSIX 絶対パスへフォールバックします。
    Args:
        ent_path: ttk.Entry - 対象パス入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    current_file: Path = Path(__file__).resolve()
    try:
        rel_path_str: str = current_file.relative_to(Path.cwd().resolve(), walk_up=True).as_posix()
    except ValueError:
        rel_path_str = current_file.as_posix()

    ent_path.delete(0, tk.END)
    ent_path.insert(0, rel_path_str)

    fws_process.open_in_explorer(rel_path_str)
    resolved_path: Path = Path(rel_path_str).resolve()
    summary: str = (
        f"open_in_explorer(相対パス) 実行: 相対='{rel_path_str}' -> 解決='{resolved_path}'"
    )
    lbl_result.configure(text=summary)
    log_callback("fws_process", summary)


def _on_open_by_os_click(
    ent_path: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ボタン押下時のみ open_by_os() を実行します。
    Description:
        入力された対象パスを OS 標準の関連付けアプリケーションで開き、結果ラベルとログを更新します。
    Args:
        ent_path: ttk.Entry - 対象パス入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path: Path = Path(ent_path.get().strip() or tempfile.gettempdir())
    fws_process.open_by_os(target_path)
    summary: str = f"open_by_os() 実行: {target_path}"
    lbl_result.configure(text=summary)
    log_callback("fws_process", summary)


def _on_open_url_click(
    ent_url: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ボタン押下時のみ open_url() を実行します。
    Description:
        入力された URL を既定の Web ブラウザで開き、結果ラベルとログを更新します。
    Args:
        ent_url: ttk.Entry - 対象URL入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    url: str = ent_url.get().strip() or "https://example.com"
    fws_process.open_url(url)
    summary: str = f"open_url() 実行: {url}"
    lbl_result.configure(text=summary)
    log_callback("fws_process", summary)


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_process の単体動作確認ステージを構築します。
    Description:
        初期構築時は外部プロセスやブラウザを起動せず、ボタン操作時のみ各起動関数を実行できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)

    lbl_notice: ttk.Label = ttk.Label(
        frm_root,
        text="構築時は外部プロセスを起動しません。以下の各ボタン押下時のみ対象操作を実行します。",
    )
    lbl_notice.grid(row=0, column=0, columnspan=2, pady=(0, 8), sticky=tk.W)

    lbl_path: ttk.Label = ttk.Label(frm_root, text="対象パス:")
    lbl_path.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    ent_path: ttk.Entry = ttk.Entry(frm_root)
    ent_path.insert(0, tempfile.gettempdir())
    ent_path.grid(row=1, column=1, pady=4, sticky=tk.EW)

    lbl_url: ttk.Label = ttk.Label(frm_root, text="対象URL:")
    lbl_url.grid(row=2, column=0, padx=(0, 8), pady=4, sticky=tk.W)
    ent_url: ttk.Entry = ttk.Entry(frm_root)
    ent_url.insert(0, "https://example.com")
    ent_url.grid(row=2, column=1, pady=4, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=3, column=0, columnspan=2, pady=8, sticky=tk.W)

    lbl_result: ttk.Label = ttk.Label(frm_root, text="状態: 待機中")
    lbl_result.grid(row=4, column=0, columnspan=2, sticky=tk.W)

    btn_proc: ttk.Button = ttk.Button(
        frm_buttons,
        text="無害プロセス実行 (start_process)",
        command=partial(_on_start_python_version_click, lbl_result, log_callback),
    )
    btn_proc.pack(side=tk.LEFT, padx=(0, 6))

    btn_explorer: ttk.Button = ttk.Button(
        frm_buttons,
        text="エクスプローラ表示 (open_in_explorer)",
        command=partial(_on_open_in_explorer_click, ent_path, lbl_result, log_callback),
    )
    btn_explorer.pack(side=tk.LEFT, padx=(0, 6))

    btn_explorer_rel: ttk.Button = ttk.Button(
        frm_buttons,
        text="相対パス(/)で選択表示 (open_in_explorer)",
        command=partial(_on_open_relative_in_explorer_click, ent_path, lbl_result, log_callback),
    )
    btn_explorer_rel.pack(side=tk.LEFT, padx=(0, 6))

    btn_os: ttk.Button = ttk.Button(
        frm_buttons,
        text="OS関連付け起動 (open_by_os)",
        command=partial(_on_open_by_os_click, ent_path, lbl_result, log_callback),
    )
    btn_os.pack(side=tk.LEFT, padx=(0, 6))

    btn_url: ttk.Button = ttk.Button(
        frm_buttons,
        text="ブラウザ起動 (open_url)",
        command=partial(_on_open_url_click, ent_url, lbl_result, log_callback),
    )
    btn_url.pack(side=tk.LEFT)
