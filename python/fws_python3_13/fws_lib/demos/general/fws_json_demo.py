"""
Summary:
    fws_json 単体動作確認デモモジュール。
Description:
    一時ディレクトリ配下のJSONファイルに対して load_json / save_json、
    load_json_section / save_json_section（セクション分離保存・Lost Update 防止）、
    デフォルト値再帰補完、およびアトミック保存後の .tmp 非残存を確認するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
import json
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_json

_DEMO_JSON_PATH: Path = (
    Path(tempfile.gettempdir()) / "fws_lib_demos" / "fws_json_demo.json"
)
"""Path - デモ用一時JSONファイルパス"""
_DEFAULT_CONFIG: dict[str, Any] = {
    "demo_note": "fws_json デフォルト補完サンプル",
    "auto_expand": True,
    "nested": {"retry_count": 3, "timeout_sec": 10},
}
"""dict[str, Any] - 読み込み補完用のデフォルト設定辞書"""


def _apply_config_to_ui(
    config: dict[str, Any],
    ent_note: ttk.Entry,
    var_auto_expand: tk.BooleanVar,
    txt_json: tk.Text,
) -> None:
    """
    Summary:
        読み込んだ設定辞書を画面入力欄およびJSON表示欄へ反映します。
    Description:
        設定辞書の各項目を Entry / BooleanVar へセットし、整形済み JSON 文字列をテキスト欄へ表示します。
    Args:
        config: dict[str, Any] - 表示対象の設定辞書。
        ent_note: ttk.Entry - demo_note 入力欄。
        var_auto_expand: tk.BooleanVar - auto_expand フラグ変数。
        txt_json: tk.Text - JSON表示用テキストウィジェット。
    Returns:
        None - 戻り値なし。
    """
    ent_note.delete(0, tk.END)
    ent_note.insert(0, str(config["demo_note"]))
    var_auto_expand.set(bool(config["auto_expand"]))

    formatted_json: str = json.dumps(config, ensure_ascii=False, indent=2)
    txt_json.delete("1.0", tk.END)
    txt_json.insert("1.0", formatted_json)
    txt_json.edit_reset()


def _on_load_click(
    ent_note: ttk.Entry,
    var_auto_expand: tk.BooleanVar,
    txt_json: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        load_json を実行して現在の一時JSON設定を再読込します。
    Description:
        一時JSONファイルをデフォルト値補完付きで読み込み、画面表示を更新してログへ記録します。
    Args:
        ent_note: ttk.Entry - demo_note 入力欄。
        var_auto_expand: tk.BooleanVar - auto_expand フラグ変数。
        txt_json: tk.Text - JSON表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    config: dict[str, Any] = fws_json.load_json(
        _DEMO_JSON_PATH, defaults=_DEFAULT_CONFIG
    )
    _apply_config_to_ui(config, ent_note, var_auto_expand, txt_json)
    log_callback("fws_json", f"load_json() 完了: {_DEMO_JSON_PATH.name}")


def _on_save_click(
    ent_note: ttk.Entry,
    var_auto_expand: tk.BooleanVar,
    txt_json: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        画面入力値を save_json で一時JSONファイルへ保存します。
    Description:
        現在の入力値で設定辞書を更新して save_json() で保存し、プレビュー表示とログを更新します。
    Args:
        ent_note: ttk.Entry - demo_note 入力欄。
        var_auto_expand: tk.BooleanVar - auto_expand フラグ変数。
        txt_json: tk.Text - JSON表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    config: dict[str, Any] = fws_json.load_json(
        _DEMO_JSON_PATH, defaults=_DEFAULT_CONFIG
    )
    config["demo_note"] = ent_note.get()
    config["auto_expand"] = bool(var_auto_expand.get())
    fws_json.save_json(_DEMO_JSON_PATH, config)
    remaining_tmps: list[Path] = list(
        _DEMO_JSON_PATH.parent.glob(f".{_DEMO_JSON_PATH.stem}_*.tmp")
    )
    _apply_config_to_ui(config, ent_note, var_auto_expand, txt_json)
    log_callback(
        "fws_json",
        f"save_json() 保存完了: {_DEMO_JSON_PATH} (.tmp 残存数={len(remaining_tmps)} 件)",
    )


def _on_verify_sections_click(
    txt_json: tk.Text,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時ディレクトリ上で load_json_section / save_json_section の分離保存・再帰補完を検証します。
    Description:
        ボタン押下時のみ一時JSONを作成し、"main" と "sub" の2セクションへ順次保存した後に
        ルート全体と再帰補完結果をプレビュー欄およびログへ出力します。
    Args:
        txt_json: tk.Text - JSON表示用テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    with tempfile.TemporaryDirectory(prefix="fws_json_section_demo_") as tmp_dir:
        tmp_path: Path = Path(tmp_dir) / "session.json"
        fws_json.save_json_section(tmp_path, "main", {"width": 1024, "nested": {"a": 1}})
        fws_json.save_json_section(tmp_path, "sub", {"width": 400})
        main_loaded: dict[str, Any] = fws_json.load_json_section(
            tmp_path,
            "main",
            defaults={"width": 800, "nested": {"a": 0, "b": 2}},
        )
        sub_loaded: dict[str, Any] = fws_json.load_json_section(
            tmp_path,
            "sub",
            defaults={"width": 300, "note": "default"},
        )
        root_after: dict[str, Any] = fws_json.load_json(tmp_path)

    formatted_json: str = json.dumps(root_after, ensure_ascii=False, indent=2)
    txt_json.delete("1.0", tk.END)
    txt_json.insert("1.0", formatted_json)
    txt_json.edit_reset()
    log_callback(
        "fws_json",
        f"セクション検証完了: main={main_loaded}, sub={sub_loaded}",
    )


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_json の読込・保存・デフォルト補完確認ステージを構築します。
    Description:
        一時ディレクトリ配下のJSONファイルに対する load_json / save_json 操作と
        JSON整形プレビューを確認できるデモUIを構築します。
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
    frm_root.rowconfigure(4, weight=1)

    lbl_path: ttk.Label = ttk.Label(
        frm_root, text=f"一時JSON保存先: {_DEMO_JSON_PATH}"
    )
    lbl_path.grid(row=0, column=0, columnspan=2, pady=(0, 6), sticky=tk.W)

    lbl_note: ttk.Label = ttk.Label(frm_root, text="demo_note:")
    lbl_note.grid(row=1, column=0, padx=(0, 8), pady=4, sticky=tk.W)

    ent_note: ttk.Entry = ttk.Entry(frm_root)
    ent_note.grid(row=1, column=1, pady=4, sticky=tk.EW)

    var_auto_expand: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_auto_expand: ttk.Checkbutton = ttk.Checkbutton(
        frm_root, text="auto_expand を有効にする", variable=var_auto_expand
    )
    chk_auto_expand.grid(row=2, column=0, columnspan=2, pady=4, sticky=tk.W)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=3, column=0, columnspan=2, pady=(4, 6), sticky=tk.W)

    txt_json: tk.Text = tk.Text(frm_root, height=8, font=("Consolas", 9), undo=True)
    txt_json.grid(row=4, column=0, columnspan=2, sticky=tk.NSEW)

    btn_load: ttk.Button = ttk.Button(
        frm_buttons,
        text="設定読込 (load_json)",
        command=partial(
            _on_load_click, ent_note, var_auto_expand, txt_json, log_callback
        ),
    )
    btn_load.pack(side=tk.LEFT, padx=(0, 6))

    btn_save: ttk.Button = ttk.Button(
        frm_buttons,
        text="設定保存 (save_json)",
        command=partial(
            _on_save_click, ent_note, var_auto_expand, txt_json, log_callback
        ),
    )
    btn_save.pack(side=tk.LEFT, padx=(0, 6))

    btn_verify_sections: ttk.Button = ttk.Button(
        frm_buttons,
        text="セクション分離保存検証 (load/save_json_section)",
        command=partial(_on_verify_sections_click, txt_json, log_callback),
    )
    btn_verify_sections.pack(side=tk.LEFT)

    initial_config: dict[str, Any] = fws_json.load_json(
        _DEMO_JSON_PATH, defaults=_DEFAULT_CONFIG
    )
    _apply_config_to_ui(initial_config, ent_note, var_auto_expand, txt_json)
