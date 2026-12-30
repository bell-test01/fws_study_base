"""
Summary:
    fws_gui_util_dialog 単体動作確認デモモジュール。
Description:
    show_info / show_warning / show_error / ask_yes_no / ask_ok_cancel / ask_string /
    ask_open_file / ask_open_dir / ask_save_as_file の各種ダイアログ、
    子ウィジェット（ttk.Frame）を parent に渡す表示ケース、
    および最前面(-topmost)・透過(-alpha)親からの継承・Enter/Escape応答をボタン操作トリガーで確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_dialog


def _get_parent_window(widget: tk.Misc) -> tk.Misc:
    """
    Summary:
        ダイアログの親として使用するトップレベルウィンドウを取得します。
    Description:
        指定されたウィジェットが所属するトップレベルウィンドウを返却します。
    Args:
        widget: tk.Misc - 基準となるウィジェット。
    Returns:
        tk.Misc - トップレベルウィンドウオブジェクト。
    """
    return widget.winfo_toplevel()


def _on_show_info_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        show_info ダイアログを表示します。
    Description:
        入力欄のメッセージを取得して情報ダイアログを表示し、閉じた後に結果ラベルとログを更新します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "情報ダイアログのテストメッセージです。"
    fws_gui_util_dialog.show_info(
        "情報 (show_info)", message, parent=_get_parent_window(parent_frame)
    )
    lbl_result.configure(text="結果: show_info を閉じました")
    log_callback("fws_gui_util_dialog", "show_info() 完了")


def _on_frame_parent_info_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        子ウィジェット（ttk.Frame）を parent に直接渡して show_info ダイアログを表示します。
    Description:
        トップレベルウィンドウへ変換せず ttk.Frame をそのまま parent へ渡し、
        正常にモーダル表示・中央配置されることを確認します。
    Args:
        parent_frame: ttk.Frame - 親として直接渡すデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "子ウィジェット(ttk.Frame)を親として表示した情報ダイアログです。"
    fws_gui_util_dialog.show_info(
        "情報 (Frame親)", message, parent=parent_frame
    )
    lbl_result.configure(text="結果: show_info (Frame親) を閉じました")
    log_callback("fws_gui_util_dialog", "show_info(parent=ttk.Frame) 完了")


def _on_show_warning_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        show_warning ダイアログを表示します。
    Description:
        入力欄のメッセージを取得して警告ダイアログを表示し、閉じた後に結果ラベルとログを更新します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "警告ダイアログのテストメッセージです。"
    fws_gui_util_dialog.show_warning(
        "警告 (show_warning)", message, parent=_get_parent_window(parent_frame)
    )
    lbl_result.configure(text="結果: show_warning を閉じました")
    log_callback("fws_gui_util_dialog", "show_warning() 完了")


def _on_show_error_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        show_error ダイアログを表示します。
    Description:
        入力欄のメッセージを取得してエラーダイアログを表示し、閉じた後に結果ラベルとログを更新します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "エラーダイアログのテストメッセージです。"
    fws_gui_util_dialog.show_error(
        "エラー (show_error)", message, parent=_get_parent_window(parent_frame)
    )
    lbl_result.configure(text="結果: show_error を閉じました")
    log_callback("fws_gui_util_dialog", "show_error() 完了")


def _on_ask_yes_no_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ask_yes_no ダイアログを表示し、選択結果をログ出力します。
    Description:
        「はい / いいえ」確認ダイアログを表示し、戻り値の真偽値を結果ラベルとログへ記録します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "処理を実行してもよろしいですか？"
    result: bool = fws_gui_util_dialog.ask_yes_no(
        "確認 (ask_yes_no)", message, parent=_get_parent_window(parent_frame)
    )
    lbl_result.configure(text=f"結果: ask_yes_no -> {result}")
    log_callback("fws_gui_util_dialog", f"ask_yes_no() -> {result}")


def _on_topmost_yes_no_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時的な -topmost・-alpha 親ウィンドウから ask_yes_no を呼び出して属性継承とキー応答を確認します。
    Description:
        プレビュー本体ウィンドウの属性を変更せず、一時生成した Toplevel ウィンドウへ
        -topmost=True および -alpha=0.75 を設定して ask_yes_no を呼び出し、
        終了後に try/finally で確実に破棄します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "最前面(-topmost)・透過(-alpha=0.75)親ウィンドウ上での確認ダイアログです。"
    base_parent: tk.Misc = _get_parent_window(parent_frame)
    top_win: tk.Toplevel = tk.Toplevel(base_parent)
    try:
        top_win.title("最前面(-topmost)・透過(-alpha)一時親ウィンドウ")
        top_win.geometry("320x120")
        top_win.attributes("-topmost", True)
        top_win.attributes("-alpha", 0.75)
        top_win.update_idletasks()
        result: bool = fws_gui_util_dialog.ask_yes_no(
            "最前面・透過親からの確認 (ask_yes_no)", message, parent=top_win
        )
        lbl_result.configure(text=f"結果: topmost/alpha親 ask_yes_no -> {result}")
        log_callback(
            "fws_gui_util_dialog",
            f"-topmost/-alpha(0.75) 親からの ask_yes_no() -> {result}",
        )
    finally:
        if top_win.winfo_exists():
            top_win.destroy()


def _on_ask_ok_cancel_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ask_ok_cancel ダイアログを表示し、選択結果をログ出力します。
    Description:
        「OK / キャンセル」確認ダイアログを表示し、戻り値の真偽値を結果ラベルとログへ記録します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "続行しますか？（OK / キャンセル）"
    result: bool = fws_gui_util_dialog.ask_ok_cancel(
        "確認 (ask_ok_cancel)", message, parent=_get_parent_window(parent_frame)
    )
    lbl_result.configure(text=f"結果: ask_ok_cancel -> {result}")
    log_callback("fws_gui_util_dialog", f"ask_ok_cancel() -> {result}")


def _on_ask_string_click(
    parent_frame: ttk.Frame,
    ent_message: ttk.Entry,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ask_string ダイアログ（必須入力モード）を表示し、入力結果をログ出力します。
    Description:
        allow_empty=False で文字列入力ダイアログを開き、確定値またはキャンセル状態を
        結果ラベルとログへ記録します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        ent_message: ttk.Entry - メッセージ入力欄。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    message: str = ent_message.get().strip() or "文字列を入力してください。（必須入力）"
    entered: str | None = fws_gui_util_dialog.ask_string(
        "入力 (ask_string)",
        message,
        allow_empty=False,
        empty_message="値を入力してください。",
        parent=_get_parent_window(parent_frame),
    )
    display: str = entered if entered is not None else "(キャンセル)"
    lbl_result.configure(text=f"結果: ask_string -> {display}")
    log_callback("fws_gui_util_dialog", f"ask_string() -> {display}")


def _on_ask_open_file_click(
    parent_frame: ttk.Frame,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ask_open_file ダイアログを表示し、選択されたファイルパスをログ出力します。
    Description:
        ファイル選択ダイアログを開き、選択パスまたはキャンセル状態を結果ラベルとログへ記録します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    selected: str = fws_gui_util_dialog.ask_open_file(
        title="ファイル選択 (ask_open_file)",
        filetypes=(("Pythonファイル", "*.py"), ("すべてのファイル", "*.*")),
        parent=_get_parent_window(parent_frame),
    )
    display: str = selected if selected else "(キャンセル)"
    lbl_result.configure(text=f"結果: ask_open_file -> {display}")
    log_callback("fws_gui_util_dialog", f"ask_open_file() -> {display}")


def _on_ask_open_dir_click(
    parent_frame: ttk.Frame,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ask_open_dir ダイアログを表示し、選択されたディレクトリパスをログ出力します。
    Description:
        フォルダ選択ダイアログを開き、選択パスまたはキャンセル状態を結果ラベルとログへ記録します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    selected: str = fws_gui_util_dialog.ask_open_dir(
        title="フォルダ選択 (ask_open_dir)",
        parent=_get_parent_window(parent_frame),
    )
    display: str = selected if selected else "(キャンセル)"
    lbl_result.configure(text=f"結果: ask_open_dir -> {display}")
    log_callback("fws_gui_util_dialog", f"ask_open_dir() -> {display}")


def _on_ask_save_as_file_click(
    parent_frame: ttk.Frame,
    lbl_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ask_save_as_file ダイアログを表示し、指定された保存先パスをログ出力します。
    Description:
        名前を付けて保存ダイアログを開き、指定パスまたはキャンセル状態を結果ラベルとログへ記録します。
    Args:
        parent_frame: ttk.Frame - 親となるデモルートフレーム。
        lbl_result: ttk.Label - 実行結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    selected: str = fws_gui_util_dialog.ask_save_as_file(
        title="保存先選択 (ask_save_as_file)",
        filetypes=(("テキストファイル", "*.txt"), ("すべてのファイル", "*.*")),
        defaultextension=".txt",
        parent=_get_parent_window(parent_frame),
    )
    display: str = selected if selected else "(キャンセル)"
    lbl_result.configure(text=f"結果: ask_save_as_file -> {display}")
    log_callback("fws_gui_util_dialog", f"ask_save_as_file() -> {display}")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_util_dialog の単体動作確認ステージを構築します。
    Description:
        各種メッセージダイアログ、文字列入力ダイアログ、およびファイル/フォルダ選択ダイアログを
        ボタン押下時のみ呼び出すデモUIを parent 内に構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None（各種ダイアログ起動ボタンを備えたデモUIを構築）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(1, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "各ボタンを押下するとモーダルダイアログが表示されます"
            "（Enter=確定 / Escape・×ボタン=キャンセル の応答を確認可能。初期構築時には表示しません）。"
        ),
    )
    lbl_guide.grid(row=0, column=0, columnspan=2, pady=(0, 8), sticky=tk.W)

    lbl_msg: ttk.Label = ttk.Label(frm_root, text="表示メッセージ:")
    lbl_msg.grid(row=1, column=0, padx=(0, 8), pady=(0, 8), sticky=tk.W)

    ent_message: ttk.Entry = ttk.Entry(frm_root)
    ent_message.insert(0, "fws_gui_util_dialog 動作確認メッセージ")
    ent_message.grid(row=1, column=1, pady=(0, 8), sticky=tk.EW)

    frm_msg_buttons: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="メッセージ系ダイアログ (FwsCustomDialog)", padding=8
    )
    frm_msg_buttons.grid(row=2, column=0, columnspan=2, pady=(0, 8), sticky=tk.EW)

    frm_topmost_buttons: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="最前面(-topmost)・透過(-alpha)継承確認", padding=8
    )
    frm_topmost_buttons.grid(row=3, column=0, columnspan=2, pady=(0, 8), sticky=tk.EW)

    frm_input_buttons: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="文字列入力ダイアログ (FwsInputDialog)", padding=8
    )
    frm_input_buttons.grid(row=4, column=0, columnspan=2, pady=(0, 8), sticky=tk.EW)

    frm_file_buttons: ttk.LabelFrame = ttk.LabelFrame(
        frm_root, text="ファイル・フォルダ選択ダイアログ", padding=8
    )
    frm_file_buttons.grid(row=5, column=0, columnspan=2, pady=(0, 8), sticky=tk.EW)

    lbl_result: ttk.Label = ttk.Label(frm_root, text="結果: 待機中")
    lbl_result.grid(row=6, column=0, columnspan=2, sticky=tk.W)

    btn_info: ttk.Button = ttk.Button(
        frm_msg_buttons,
        text="show_info",
        command=partial(
            _on_show_info_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_info.pack(side=tk.LEFT, padx=(0, 6))

    btn_warning: ttk.Button = ttk.Button(
        frm_msg_buttons,
        text="show_warning",
        command=partial(
            _on_show_warning_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_warning.pack(side=tk.LEFT, padx=(0, 6))

    btn_error: ttk.Button = ttk.Button(
        frm_msg_buttons,
        text="show_error",
        command=partial(
            _on_show_error_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_error.pack(side=tk.LEFT, padx=(0, 6))

    btn_yes_no: ttk.Button = ttk.Button(
        frm_msg_buttons,
        text="ask_yes_no",
        command=partial(
            _on_ask_yes_no_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_yes_no.pack(side=tk.LEFT, padx=(0, 6))

    btn_ok_cancel: ttk.Button = ttk.Button(
        frm_msg_buttons,
        text="ask_ok_cancel",
        command=partial(
            _on_ask_ok_cancel_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_ok_cancel.pack(side=tk.LEFT, padx=(0, 6))

    btn_info_frame_parent: ttk.Button = ttk.Button(
        frm_msg_buttons,
        text="show_info (Frame親)",
        command=partial(
            _on_frame_parent_info_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_info_frame_parent.pack(side=tk.LEFT)

    btn_topmost_yes_no: ttk.Button = ttk.Button(
        frm_topmost_buttons,
        text="最前面(-topmost)・透過(-alpha)継承確認",
        command=partial(
            _on_topmost_yes_no_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_topmost_yes_no.pack(side=tk.LEFT)

    btn_ask_string: ttk.Button = ttk.Button(
        frm_input_buttons,
        text="ask_string (必須入力)",
        command=partial(
            _on_ask_string_click, frm_root, ent_message, lbl_result, log_callback
        ),
    )
    btn_ask_string.pack(side=tk.LEFT)

    btn_open_file: ttk.Button = ttk.Button(
        frm_file_buttons,
        text="ask_open_file",
        command=partial(_on_ask_open_file_click, frm_root, lbl_result, log_callback),
    )
    btn_open_file.pack(side=tk.LEFT, padx=(0, 6))

    btn_open_dir: ttk.Button = ttk.Button(
        frm_file_buttons,
        text="ask_open_dir",
        command=partial(_on_ask_open_dir_click, frm_root, lbl_result, log_callback),
    )
    btn_open_dir.pack(side=tk.LEFT, padx=(0, 6))

    btn_save_as: ttk.Button = ttk.Button(
        frm_file_buttons,
        text="ask_save_as_file",
        command=partial(
            _on_ask_save_as_file_click, frm_root, lbl_result, log_callback
        ),
    )
    btn_save_as.pack(side=tk.LEFT)
