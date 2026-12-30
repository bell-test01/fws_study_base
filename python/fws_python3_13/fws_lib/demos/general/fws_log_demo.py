"""
Summary:
    fws_log 単体動作確認デモモジュール。
Description:
    一時ディレクトリ配下のログファイルへ FwsLogger を用いて
    INFO / WARNING / ERROR 出力、enable_auto_log(log_internal=False/True) の挙動差分、
    および末尾プレビューを確認するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
import importlib
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
from types import ModuleType
from typing import Any
import uuid

from fws_lib.general import fws_log

_DEMO_LOG_PATH: Path = (
    Path(tempfile.gettempdir()) / "fws_lib_demos" / "fws_log_demo.log"
)
"""Path - デモ用一時ログファイルの出力先パス"""


def _refresh_log_preview(txt_preview: tk.Text) -> None:
    """
    Summary:
        ログファイル末尾20行を読み込んでプレビュー欄へ表示します。
    Description:
        一時ログファイルが存在する場合に末尾20行を抽出し、テキスト欄を更新して末尾へスクロールします。
    Args:
        txt_preview: tk.Text - ログプレビュー表示用テキストウィジェット。
    Returns:
        None - 戻り値なし。
    """
    if not _DEMO_LOG_PATH.is_file():
        return
    lines: list[str] = _DEMO_LOG_PATH.read_text(encoding="utf-8").splitlines()
    tail_text: str = "\n".join(lines[-20:])
    txt_preview.delete("1.0", tk.END)
    txt_preview.insert("1.0", tail_text)
    txt_preview.see(tk.END)


def _on_emit_click(
    level: str,
    fws_logger_obj: fws_log.FwsLogger,
    ent_message: ttk.Entry,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        指定ログレベルで一時ロガーへ出力し、プレビュー欄を更新します。
    Description:
        指定レベルに応じた FwsLogger の出力メソッドを呼び出し、ログファイル末尾プレビューを更新します。
    Args:
        level: str - ログレベル文字列（"INFO", "WARNING", "ERROR"）。
        fws_logger_obj: fws_log.FwsLogger - 出力先ロガーオブジェクト。
        ent_message: ttk.Entry - ログメッセージ入力欄。
        txt_preview: tk.Text - ログプレビュー表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "テストログメッセージ"
    if level == "INFO":
        fws_logger_obj.output_info(message)
    elif level == "WARNING":
        fws_logger_obj.output_warning(message)
    else:
        fws_logger_obj.output_error(message)

    _refresh_log_preview(txt_preview)
    log_callback("fws_log", f"[{level}] 出力完了: {message}")


def _on_auto_log_demo_click(
    log_internal: bool,
    fws_logger_obj: fws_log.FwsLogger,
    txt_preview: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時モジュールに対して enable_auto_log(log_internal=...) を実行しログ差分を確認します。
    Description:
        TemporaryDirectory 内に __init__ / 公開メソッド / _helper 内部メソッドを持つ
        一時モジュールを生成し、公開API enable_auto_log を適用して実行した後に
        sys.modules・sys.path・キャッシュ・一時ディレクトリを確実にクリーンアップしてプレビューを更新します。
    Args:
        log_internal: bool - 内部メソッド(_helper)を自動ロギング対象に含めるかどうか。
        fws_logger_obj: fws_log.FwsLogger - 自動ロギング適用対象のロガーオブジェクト。
        txt_preview: tk.Text - ログプレビュー表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    sample_source: str = (
        "class SampleTarget:\n"
        "    def __init__(self) -> None:\n"
        "        self.value: int = 1\n"
        "\n"
        "    def run_public(self) -> int:\n"
        "        return self._helper()\n"
        "\n"
        "    def _helper(self) -> int:\n"
        "        return self.value + 1\n"
    )
    pkg_name: str = f"fws_auto_sample_{'inc' if log_internal else 'exc'}_{uuid.uuid4().hex[:8]}"

    with tempfile.TemporaryDirectory(prefix="fws_log_auto_demo_") as temp_dir:
        project_root: Path = Path(temp_dir)
        app_path: Path = project_root / pkg_name
        app_path.mkdir(parents=True, exist_ok=True)
        (app_path / "sample_target.py").write_text(sample_source, encoding="utf-8")

        project_root_str: str = str(project_root)
        sys.path.insert(0, project_root_str)
        try:
            fws_logger_obj.output_info(f"=== auto_log demo (log_internal={log_internal}) ===")
            fws_logger_obj.enable_auto_log(app_path, project_root, log_internal=log_internal)
            mod_name: str = f"{pkg_name}.sample_target"
            sample_mod: ModuleType = sys.modules[mod_name]
            sample_target_obj: Any = sample_mod.SampleTarget()
            sample_target_obj.run_public()
        finally:
            # テスト用に読み込んだ一時モジュールと検索パスを確実にクリーンアップ
            for key in list(sys.modules):
                if key == pkg_name or key.startswith(f"{pkg_name}."):
                    sys.modules.pop(key, None)
            if project_root_str in sys.path:
                sys.path.remove(project_root_str)
            importlib.invalidate_caches()

    _refresh_log_preview(txt_preview)
    log_callback("fws_log", f"enable_auto_log(log_internal={log_internal}) 検証完了")


def _on_container_destroy(
    container: ttk.Frame,
    fws_logger_obj: fws_log.FwsLogger,
    event: tk.Event,
) -> None:
    """
    Summary:
        ステージ破棄時にデモ用ロガーのファイルハンドラを確実にクローズします。
    Description:
        ルートコンテナ破棄イベントを受けて FwsLogger.close() を呼び出します。
    Args:
        container: ttk.Frame - デモルートコンテナフレーム。
        fws_logger_obj: fws_log.FwsLogger - クローズ対象のロガーオブジェクト。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is container:
        fws_logger_obj.close()


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_log のレベル別出力と末尾プレビュー確認ステージを構築します。
    Description:
        一時ログファイル向けの FwsLogger を初期化し、INFO / WARNING / ERROR 出力ボタンと
        末尾プレビュー欄を備えたデモUIを構築します。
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
    frm_root.rowconfigure(3, weight=1)

    fws_logger_obj: fws_log.FwsLogger = fws_log.FwsLogger(
        logger_name="fws_log_demo",
        log_file_path=_DEMO_LOG_PATH,
        log_level=fws_log.FwsLogLevelEnum.INFO,
        is_enable_console=False,
    )
    frm_root.bind(
        "<Destroy>", partial(_on_container_destroy, frm_root, fws_logger_obj), add="+"
    )

    lbl_path: ttk.Label = ttk.Label(
        frm_root, text=f"一時ログ出力先: {_DEMO_LOG_PATH}"
    )
    lbl_path.grid(row=0, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lbl_msg: ttk.Label = ttk.Label(frm_root, text="ログ内容:")
    lbl_msg.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_message: ttk.Entry = ttk.Entry(frm_root)
    ent_message.insert(0, "fws_log ローテーションロガー動作確認")
    ent_message.grid(row=1, column=1, pady=4, sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=2, column=0, columnspan=2, pady=6, sticky=tk.W)

    txt_preview: tk.Text = tk.Text(
        frm_root, height=8, font=("Consolas", 9), undo=True
    )
    txt_preview.grid(row=3, column=0, columnspan=2, sticky=tk.NSEW)

    btn_info: ttk.Button = ttk.Button(
        frm_buttons,
        text="INFO 出力",
        command=partial(
            _on_emit_click, "INFO", fws_logger_obj, ent_message, txt_preview, log_callback
        ),
    )
    btn_info.pack(side=tk.LEFT, padx=(0, 6))

    btn_warning: ttk.Button = ttk.Button(
        frm_buttons,
        text="WARNING 出力",
        command=partial(
            _on_emit_click, "WARNING", fws_logger_obj, ent_message, txt_preview, log_callback
        ),
    )
    btn_warning.pack(side=tk.LEFT, padx=(0, 6))

    btn_error: ttk.Button = ttk.Button(
        frm_buttons,
        text="ERROR 出力",
        command=partial(
            _on_emit_click, "ERROR", fws_logger_obj, ent_message, txt_preview, log_callback
        ),
    )
    btn_error.pack(side=tk.LEFT, padx=(0, 12))

    btn_auto_log_false: ttk.Button = ttk.Button(
        frm_buttons,
        text="auto_log (log_internal=False)",
        command=partial(
            _on_auto_log_demo_click,
            False,
            fws_logger_obj,
            txt_preview,
            log_callback,
        ),
    )
    btn_auto_log_false.pack(side=tk.LEFT, padx=(0, 6))

    btn_auto_log_true: ttk.Button = ttk.Button(
        frm_buttons,
        text="auto_log (log_internal=True)",
        command=partial(
            _on_auto_log_demo_click,
            True,
            fws_logger_obj,
            txt_preview,
            log_callback,
        ),
    )
    btn_auto_log_true.pack(side=tk.LEFT)

    _refresh_log_preview(txt_preview)
