"""
Summary:
    fws_gui_wgt_folder_file_list 単体動作確認デモモジュール。
Description:
    FwsFolderFileList のフォルダ直下ファイル一覧表示、set_folder_path / refresh /
    set_disabled 操作、選択パス取得（get_selected_file_path）、
    および @on_event によるダブルクリックイベント通知を確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from collections.abc import Callable
from functools import partial
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_folder_file_list
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsDemoFolderFileListEventHandler:
    """
    Summary:
        FwsFolderFileList のダブルクリックイベントを受信してログ記録するハンドラクラス。
    Description:
        @on_event で EVENT_LST_FOLDER_FILE_DOUBLE_CLICK を購読し、
        デモでは OS標準アプリ起動を行わずにラベル表示とログ出力を行います。
    Example:
        fws_demo_folder_file_list_event_handler_obj = FwsDemoFolderFileListEventHandler(lbl_selected, log_callback)
        # -> <FwsDemoFolderFileListEventHandler object>
    """

    #region Constructor
    def __init__(
        self,
        lbl_selected: ttk.Label,
        log_callback: Callable[[str, str], None],
    ) -> None:
        """
        Summary:
            表示更新先ラベルとログコールバックを保持して初期化します。
        Args:
            lbl_selected: ttk.Label - 選択結果表示ラベル。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_demo_folder_file_list_event_handler_obj = FwsDemoFolderFileListEventHandler(lbl_selected, log_callback)
            # -> <FwsDemoFolderFileListEventHandler object>
        """
        self._lbl_selected: ttk.Label = lbl_selected
        """ttk.Label - 選択結果表示ラベル"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_folder_file_list.FwsFolderFileList.EVENT_LST_FOLDER_FILE_DOUBLE_CLICK
    )
    def lst_folder_file_double_click(self, file_path: str) -> None:
        """
        Summary:
            ダブルクリックイベント受信時に外部起動の代わりに選択パスをログ記録します。
        Description:
            EVENT_LST_FOLDER_FILE_DOUBLE_CLICK 受信時に OS標準アプリ起動を行わず、
            ラベル表示とログ出力を行います。
        Args:
            file_path: str - ダブルクリックされたファイルの実パス。
        Returns:
            None - 戻り値なし。
        UserAction:
            ファイル行ダブルクリック - 外部アプリは起動せず、通知されたファイルパスが表示・ログ出力される。
        """
        self._lbl_selected.configure(text=f"ダブルクリック通知: {file_path}")
        self._log_callback("FwsFolderFileList", f"ダブルクリック検知: {file_path}")
    #endregion
#endregion


#region Private Functions


def _on_apply_folder_click(
    ent_folder: ttk.Entry,
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力欄のフォルダパスを FwsFolderFileList へ設定します。
    Description:
        対象フォルダ入力欄からパス文字列を取得して set_folder_path() を呼び出し、件数をログへ記録します。
    Args:
        ent_folder: ttk.Entry - フォルダパス入力欄。
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path: str = ent_folder.get().strip()
    fws_folder_file_list_obj.set_folder_path(target_path)
    file_count: int = len(fws_folder_file_list_obj.get_file_names())
    log_callback(
        "FwsFolderFileList",
        f"set_folder_path(): {target_path} ({file_count} 件)",
    )


def _on_preset_folder_click(
    preset_path: Path,
    ent_folder: ttk.Entry,
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        プリセットの安全な実在フォルダへ切り替えます。
    Description:
        入力欄および FwsFolderFileList の表示対象を指定ディレクトリへ変更し、件数をログ出力します。
    Args:
        preset_path: Path - 切替先のディレクトリパス。
        ent_folder: ttk.Entry - フォルダパス入力欄。
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    path_str: str = str(preset_path)
    ent_folder.delete(0, tk.END)
    ent_folder.insert(0, path_str)
    fws_folder_file_list_obj.set_folder_path(path_str)
    file_count: int = len(fws_folder_file_list_obj.get_file_names())
    log_callback(
        "FwsFolderFileList",
        f"フォルダ切替: {preset_path.name} ({file_count} 件)",
    )


def _on_refresh_click(
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在設定中のフォルダを再走査して一覧を更新します。
    Description:
        refresh() を呼び出してファイル名一覧を再読み込みし、取得件数をログへ記録します。
    Args:
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_folder_file_list_obj.refresh()
    file_names: list[str] = fws_folder_file_list_obj.get_file_names()
    log_callback("FwsFolderFileList", f"refresh() 実行: {len(file_names)} 件")


def _on_toggle_disabled_click(
    var_disabled: tk.BooleanVar,
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一覧の活性/非活性状態を切り替えます。
    Description:
        チェックボタンの状態に応じて set_disabled() を呼び出し、変更後の状態をログへ記録します。
    Args:
        var_disabled: tk.BooleanVar - 非活性状態フラグ変数。
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    is_disabled: bool = bool(var_disabled.get())
    fws_folder_file_list_obj.set_disabled(is_disabled)
    state_label: str = "非活性 (disabled)" if is_disabled else "活性 (normal)"
    log_callback("FwsFolderFileList", f"set_disabled({is_disabled}): {state_label}")


def _on_log_items_click(
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_file_names() および get_file_paths() の取得結果をログへ出力します。
    Description:
        現在保持されているファイル名および実ファイルパスの一覧を取得し、件数と先頭項目をログ記録します。
    Args:
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    file_names: list[str] = fws_folder_file_list_obj.get_file_names()
    file_paths: list[str] = fws_folder_file_list_obj.get_file_paths()
    log_callback(
        "FwsFolderFileList",
        f"取得件数={len(file_paths)} 件, 先頭={file_names[0] if file_names else '(なし)'}",
    )


def _on_get_selected_path_click(
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    lbl_selected: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_selected_file_path() の戻り値をラベルおよびログへ出力します。
    Description:
        現在選択中のファイルパスを get_selected_file_path() で取得し、
        未選択時は None である旨、選択時は実ファイルパスを表示・記録します。
    Args:
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        lbl_selected: ttk.Label - 選択結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    selected_path: str | None = fws_folder_file_list_obj.get_selected_file_path()
    if selected_path is None:
        lbl_selected.configure(text="選択パス取得結果: None（未選択）")
        log_callback("FwsFolderFileList", "get_selected_file_path(): None（未選択）")
        return
    lbl_selected.configure(text=f"選択パス取得結果: {selected_path}")
    log_callback("FwsFolderFileList", f"get_selected_file_path(): {selected_path}")


def _on_list_select(
    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList,
    lbl_selected: ttk.Label,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        リスト項目選択時に選択ファイル名と実パスを表示・記録します。
    Description:
        get_selected_file_path() から選択中ファイルの実パスを取得し、ステータスラベルとログを更新します。
    Args:
        fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList - 対象リストウィジェット。
        lbl_selected: ttk.Label - 選択結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter 選択イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    selected_path: str | None = fws_folder_file_list_obj.get_selected_file_path()
    if selected_path is None:
        return
    lbl_selected.configure(text=f"選択中: {selected_path}")
    log_callback("FwsFolderFileList", f"項目選択: {Path(selected_path).name}")


#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsFolderFileList の単体動作確認ステージを構築します。
    Description:
        demos/gui/widgets を初期ディレクトリとして FwsFolderFileList を配置し、
        フォルダ切替・更新・活性切替・選択/ダブルクリック通知を確認できるデモUIを構築します。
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
    frm_root.rowconfigure(2, weight=1)

    initial_dir: Path = Path(__file__).resolve().parent
    general_demos_dir: Path = initial_dir.parents[1] / "general"

    lbl_folder: ttk.Label = ttk.Label(frm_root, text="対象フォルダ:")
    lbl_folder.grid(row=0, column=0, padx=(0, 6), pady=(0, 6), sticky=tk.W)

    ent_folder: ttk.Entry = ttk.Entry(frm_root)
    ent_folder.insert(0, str(initial_dir))
    ent_folder.grid(row=0, column=1, pady=(0, 6), sticky=tk.EW)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=1, column=0, columnspan=3, pady=(0, 8), sticky=tk.EW)

    lbl_selected: ttk.Label = ttk.Label(
        frm_root,
        text="行の選択またはダブルクリックで @on_event 通知を確認できます（外部起動は抑止済み）。",
    )
    lbl_selected.grid(row=3, column=0, columnspan=3, pady=(6, 0), sticky=tk.W)

    fws_demo_folder_file_list_event_handler_obj: FwsDemoFolderFileListEventHandler = (
        FwsDemoFolderFileListEventHandler(lbl_selected, log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(
        top_window,
        (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel),
    ):
        top_window.set_event_handler(fws_demo_folder_file_list_event_handler_obj)

    fws_folder_file_list_obj: fws_gui_wgt_folder_file_list.FwsFolderFileList = (
        fws_gui_wgt_folder_file_list.FwsFolderFileList(
            frm_root,
            folder_path=str(initial_dir),
            height=8,
        )
    )
    fws_folder_file_list_obj.grid(row=2, column=0, columnspan=3, sticky=tk.NSEW)
    fws_folder_file_list_obj.lst_files.bind(
        "<<ListboxSelect>>",
        partial(_on_list_select, fws_folder_file_list_obj, lbl_selected, log_callback),
        add="+",
    )

    btn_apply: ttk.Button = ttk.Button(
        frm_root,
        text="パス反映",
        command=partial(
            _on_apply_folder_click, ent_folder, fws_folder_file_list_obj, log_callback
        ),
    )
    btn_apply.grid(row=0, column=2, padx=(6, 0), pady=(0, 6), sticky=tk.E)

    btn_preset_widgets: ttk.Button = ttk.Button(
        frm_toolbar,
        text="demos/gui/widgets",
        command=partial(
            _on_preset_folder_click,
            initial_dir,
            ent_folder,
            fws_folder_file_list_obj,
            log_callback,
        ),
    )
    btn_preset_widgets.pack(side=tk.LEFT, padx=(0, 6))

    btn_preset_general: ttk.Button = ttk.Button(
        frm_toolbar,
        text="demos/general",
        command=partial(
            _on_preset_folder_click,
            general_demos_dir,
            ent_folder,
            fws_folder_file_list_obj,
            log_callback,
        ),
    )
    btn_preset_general.pack(side=tk.LEFT, padx=(0, 6))

    btn_refresh: ttk.Button = ttk.Button(
        frm_toolbar,
        text="再読込 (refresh)",
        command=partial(_on_refresh_click, fws_folder_file_list_obj, log_callback),
    )
    btn_refresh.pack(side=tk.LEFT, padx=(0, 6))

    btn_log_items: ttk.Button = ttk.Button(
        frm_toolbar,
        text="一覧情報取得",
        command=partial(_on_log_items_click, fws_folder_file_list_obj, log_callback),
    )
    btn_log_items.pack(side=tk.LEFT, padx=(0, 6))

    btn_selected_path: ttk.Button = ttk.Button(
        frm_toolbar,
        text="選択パス取得",
        command=partial(
            _on_get_selected_path_click,
            fws_folder_file_list_obj,
            lbl_selected,
            log_callback,
        ),
    )
    btn_selected_path.pack(side=tk.LEFT, padx=(0, 10))

    var_disabled: tk.BooleanVar = tk.BooleanVar(value=False)
    chk_disabled: ttk.Checkbutton = ttk.Checkbutton(
        frm_toolbar,
        text="非活性 (set_disabled)",
        variable=var_disabled,
        command=partial(
            _on_toggle_disabled_click,
            var_disabled,
            fws_folder_file_list_obj,
            log_callback,
        ),
    )
    chk_disabled.pack(side=tk.LEFT)
#endregion
