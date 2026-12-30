"""
Summary:
    fws_gui_wgt_directory_explorer 単体動作確認デモモジュール。
Description:
    FwsDirectoryExplorer のルートディレクトリ入力確定（Enter / フォーカスアウト）・参照ダイアログ選択、
    不存在パス入力時の一覧空化とイベント通知、
    交互行背景色・ファイル操作・検索欄（AND: スペース / OR: | / _: 任意1文字 / *: 任意0文字以上）・列ヘッダソート切替、
    複数選択取得（get_selected_paths / get_primary_selected_path）・ソート状態取得（get_sort_state）、
    および内包する FwsDirectoryViewer の全6イベントを含む @on_event 通知を確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
from collections.abc import Callable
from functools import partial
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_directory_explorer
from fws_lib.gui.widgets import fws_gui_wgt_directory_viewer
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsDemoDirectoryExplorerEventHandler:
    """
    Summary:
        FwsDirectoryExplorer および内包 FwsDirectoryViewer の全イベントを受信するハンドラクラス。
    Description:
        ルート変更イベント（1件）およびツリービューアの選択・起動・エクスプローラ表示・
        作成・名前変更・削除イベント（6件）を @on_event で購読し、
        外部プロセス起動を抑止したままラベル表示とログ記録を行います。
    Example:
        fws_demo_directory_explorer_event_handler_obj = (
            FwsDemoDirectoryExplorerEventHandler(lbl_status, log_callback)
        )
        # -> <FwsDemoDirectoryExplorerEventHandler object>
    """

    #region Constructor
    def __init__(
        self,
        lbl_status: ttk.Label,
        log_callback: Callable[[str, str], None],
    ) -> None:
        """
        Summary:
            表示更新先ラベルとログコールバックを保持して初期化します。
        Args:
            lbl_status: ttk.Label - 通知結果表示ラベル。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_demo_directory_explorer_event_handler_obj = (
                FwsDemoDirectoryExplorerEventHandler(lbl_status, log_callback)
            )
            # -> <FwsDemoDirectoryExplorerEventHandler object>
        """
        self._lbl_status: ttk.Label = lbl_status
        """ttk.Label - 通知結果表示ラベル"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_explorer.FwsDirectoryExplorer.EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE
    )
    def ent_directory_explorer_root_change(
        self,
        root_dir: str,
        is_valid: bool,
    ) -> None:
        """
        Summary:
            ルートディレクトリ変更イベント受信時に結果と妥当性を表示・ログ記録します。
        Args:
            root_dir: str - 確定または選択されたルートディレクトリ文字列。
            is_valid: bool - 実在するディレクトリの場合は True。
        Returns:
            None - 戻り値なし。
        UserAction:
            ルート入力確定（Enter / フォーカスアウト）または参照選択 - ルートパスと妥当性フラグが表示・ログ出力される。
        """
        self._lbl_status.configure(
            text=f"ルート変更通知: is_valid={is_valid}, path={root_dir!r}"
        )
        self._log_callback(
            "FwsDirectoryExplorer",
            f"ルート変更検知: is_valid={is_valid}, path={root_dir!r}",
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_SELECT
    )
    def trv_directory_viewer_select(self, selected_path: str) -> None:
        """
        Summary:
            ツリーノード選択イベント受信時に選択パスを表示・ログ記録します。
        Args:
            selected_path: str - 選択されたファイルまたはディレクトリパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            ツリーノード選択 - 選択されたパスがラベル表示およびログ記録される。
        """
        self._lbl_status.configure(text=f"選択通知: {selected_path}")
        self._log_callback("FwsDirectoryViewer", f"選択検知: {selected_path}")

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_FILE_DOUBLE_CLICK
    )
    def trv_directory_viewer_file_double_click(self, file_path: str) -> None:
        """
        Summary:
            ファイル起動イベント受信時に外部起動の代わりにログ記録します。
        Args:
            file_path: str - ダブルクリックまたは Enter キーで起動されたファイルパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            ファイルノードのダブルクリックまたは Enter 押下 - 外部アプリは起動せず、通知されたファイルパスが表示・ログ出力される。
        """
        self._lbl_status.configure(text=f"ファイル起動通知: {file_path}")
        self._log_callback("FwsDirectoryViewer", f"ファイル起動検知: {file_path}")

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_MNU_DIRECTORY_VIEWER_OPEN_EXPLORER_CLICK
    )
    def mnu_directory_viewer_open_explorer_click(self, target_path: str) -> None:
        """
        Summary:
            右クリックメニュー押下イベント受信時に外部起動の代わりにログ記録します。
        Args:
            target_path: str - 対象ファイルまたはディレクトリパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            右クリックメニュー「エクスプローラで開く」クリック - エクスプローラは起動せず、対象パスが表示・ログ出力される。
        """
        self._lbl_status.configure(text=f"エクスプローラ表示通知: {target_path}")
        self._log_callback(
            "FwsDirectoryViewer",
            f"エクスプローラ表示検知: {target_path}",
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_CREATE
    )
    def trv_directory_viewer_create(self, created_path: str) -> None:
        """
        Summary:
            新規ファイル・フォルダ作成イベント受信時に作成パスを表示・ログ記録します。
        Args:
            created_path: str - 作成されたファイルまたはフォルダのパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            新規ファイルまたは新規フォルダの作成確定 - 作成パスがラベル表示およびログ出力される。
        """
        self._lbl_status.configure(text=f"作成通知: {created_path}")
        self._log_callback("FwsDirectoryViewer", f"作成検知: {created_path}")

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_RENAME
    )
    def trv_directory_viewer_rename(self, old_path: str, new_path: str) -> None:
        """
        Summary:
            名前変更イベント受信時に変更前後パスを表示・ログ記録します。
        Args:
            old_path: str - 変更前のファイルまたはフォルダパス。
            new_path: str - 変更後のファイルまたはフォルダパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            F2 または右クリックメニューによる名前変更確定 - 変更前後パスがラベル表示およびログ出力される。
        """
        self._lbl_status.configure(text=f"名前変更通知: {old_path} -> {new_path}")
        self._log_callback(
            "FwsDirectoryViewer",
            f"名前変更検知: {old_path} -> {new_path}",
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer.EVENT_TRV_DIRECTORY_VIEWER_DELETE
    )
    def trv_directory_viewer_delete(self, deleted_path: str) -> None:
        """
        Summary:
            削除完了イベント受信時に削除パスを表示・ログ記録します。
        Args:
            deleted_path: str - 削除されたファイルまたはフォルダのパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            Delete キーまたは右クリックメニューによる削除確定 - 削除パスがラベル表示およびログ出力される。
        """
        self._lbl_status.configure(text=f"削除通知: {deleted_path}")
        self._log_callback("FwsDirectoryViewer", f"削除検知: {deleted_path}")
    #endregion
#endregion


#region Private Functions
def _on_set_invalid_root_click(
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    invalid_path: str,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        存在しないパスを set_root_dir() へ設定し、一覧空化を確認します。
    Args:
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        invalid_path: str - 存在しないディレクトリパス文字列。
        lbl_status: ttk.Label - 通知結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_directory_explorer_obj.set_root_dir(invalid_path)
    lbl_status.configure(text=f"不存在パス設定（イベント非通知）: {invalid_path}")
    log_callback(
        "FwsDirectoryExplorer",
        f"set_root_dir({invalid_path!r}) 実行 -> 一覧空化",
    )


def _on_restore_sandbox_click(
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    sandbox_dir: Path,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        一時テストフォルダを set_root_dir() で再設定してツリー表示を復帰します。
    Args:
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        sandbox_dir: Path - 初期作成した一時サンドボックスディレクトリ。
        lbl_status: ttk.Label - 通知結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    path_str: str = str(sandbox_dir)
    fws_directory_explorer_obj.set_root_dir(path_str)
    lbl_status.configure(text=f"一時テストフォルダ復帰（イベント非通知）: {path_str}")
    log_callback("FwsDirectoryExplorer", f"set_root_dir({path_str!r}) 実行 -> 復帰")


def _on_toggle_row_stripe_click(
    var_row_stripe: tk.BooleanVar,
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて内包ツリーの交互背景色（ストライプ表示）を切り替えます。
    Args:
        var_row_stripe: tk.BooleanVar - 交互背景色チェック状態変数。
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_row_stripe.get()
    fws_directory_explorer_obj.fws_directory_viewer_obj.set_row_stripe(enabled)
    log_callback("FwsDirectoryViewer", f"set_row_stripe({enabled})")


def _on_toggle_file_operations_click(
    var_file_operations: tk.BooleanVar,
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて内包ツリーのファイル操作機能を切り替えます。
    Args:
        var_file_operations: tk.BooleanVar - ファイル操作チェック状態変数。
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_file_operations.get()
    fws_directory_explorer_obj.fws_directory_viewer_obj.set_file_operations(enabled)
    log_callback("FwsDirectoryViewer", f"set_file_operations({enabled})")


def _on_get_selected_paths_click(
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        内包ツリーの複数選択パスと基準選択パスをラベルおよびログへ出力します。
    Args:
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        lbl_status: ttk.Label - 通知結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer = (
        fws_directory_explorer_obj.fws_directory_viewer_obj
    )
    selected_paths: list[str] = fws_directory_viewer_obj.get_selected_paths()
    primary_path: str = fws_directory_viewer_obj.get_primary_selected_path()
    primary_text: str = primary_path if primary_path else "（未選択）"
    lbl_status.configure(
        text=f"選択取得: {len(selected_paths)}件 / 基準={primary_text}"
    )
    log_callback(
        "FwsDirectoryViewer",
        f"get_selected_paths()={selected_paths} / get_primary_selected_path()={primary_text}",
    )


def _on_get_sort_state_click(
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        内包ツリーの現在のソート状態をラベルおよびログへ出力します。
    Args:
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        lbl_status: ttk.Label - 通知結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    column, descending = (
        fws_directory_explorer_obj.fws_directory_viewer_obj.get_sort_state()
    )
    order_text: str = "降順" if descending else "昇順"
    lbl_status.configure(text=f"ソート状態: column={column.value}, {order_text}")
    log_callback(
        "FwsDirectoryViewer",
        f"get_sort_state(): ({column.value}, {descending})",
    )


def _on_toggle_sort_header_click(
    var_sort_header: tk.BooleanVar,
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて内包ツリーの列ヘッダ表示を切り替えます。
    Args:
        var_sort_header: tk.BooleanVar - 列ヘッダチェック状態変数。
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_sort_header.get()
    fws_directory_explorer_obj.fws_directory_viewer_obj.set_sort_header_enabled(enabled)
    log_callback("FwsDirectoryViewer", f"set_sort_header_enabled({enabled})")


def _on_toggle_search_enabled_click(
    var_search_enabled: tk.BooleanVar,
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて内包ツリーの検索コントロール表示を切り替えます。
    Args:
        var_search_enabled: tk.BooleanVar - 検索欄チェック状態変数。
        fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer - 対象エクスプローラ。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_search_enabled.get()
    fws_directory_explorer_obj.fws_directory_viewer_obj.set_search_enabled(enabled)
    log_callback("FwsDirectoryViewer", f"set_search_enabled({enabled})")


def _on_root_destroy(
    frm_root: ttk.Frame,
    temp_dir_obj: tempfile.TemporaryDirectory[str],
    event: tk.Event,
) -> None:
    """
    Summary:
        デモUIルートフレーム破棄時に一時サンドボックスディレクトリを清掃します。
    Args:
        frm_root: ttk.Frame - 監視対象のルートフレーム。
        temp_dir_obj: tempfile.TemporaryDirectory[str] - 清掃対象の一時ディレクトリオブジェクト。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    # 子ウィジェット破棄のイベントバブリングで早期削除しないようルート自身の一致を確認する
    if event.widget is not frm_root:
        return
    temp_dir_obj.cleanup()
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsDirectoryExplorer の単体動作確認ステージを構築します。
    Description:
        安全な一時サンドボックスフォルダを初期ルートとして FwsDirectoryExplorer
        （title_text="ルートディレクトリ", 交互背景色・ファイル操作・検索欄有効）を配置し、
        不存在パス設定による一覧空化・一時フォルダ復帰・オプション切替・全 @on_event 通知を確認できます。
        デモルートフレーム破棄時に一時サンドボックスフォルダを自動削除します。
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

    # 実リポジトリ配下を誤って作成・削除しないよう一時サンドボックスを初期ルートとする
    temp_dir_obj: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory(
        prefix="fws_dir_explorer_demo_"
    )
    sandbox_dir: Path = Path(temp_dir_obj.name)
    (sandbox_dir / "docs").mkdir()
    (sandbox_dir / "docs" / "readme.txt").write_text(
        "サンプル README ファイル\n",
        encoding="utf-8",
    )
    (sandbox_dir / "src").mkdir()
    (sandbox_dir / "src" / "sample.py").write_text(
        'print("hello")\n',
        encoding="utf-8",
    )
    (sandbox_dir / "memo.txt").write_text("メモ用サンプルファイル\n", encoding="utf-8")
    frm_root.bind(
        "<Destroy>",
        partial(_on_root_destroy, frm_root, temp_dir_obj),
        add="+",
    )

    frm_controls: ttk.Frame = ttk.Frame(frm_root)
    frm_controls.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)
    frm_controls_row1: ttk.Frame = ttk.Frame(frm_controls)
    frm_controls_row1.pack(fill=tk.X)
    frm_controls_row2: ttk.Frame = ttk.Frame(frm_controls)
    frm_controls_row2.pack(fill=tk.X, pady=(4, 0))

    lbl_status: ttk.Label = ttk.Label(
        frm_root,
        text="検索構文: スペース=AND / |=OR / _=任意1文字 / *=任意0文字以上。複数選択・列ヘッダソート対応（外部起動は抑止済み）。",
    )
    lbl_status.grid(row=2, column=0, pady=(6, 0), sticky=tk.W)

    fws_demo_directory_explorer_event_handler_obj: FwsDemoDirectoryExplorerEventHandler = (
        FwsDemoDirectoryExplorerEventHandler(lbl_status, log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(
        top_window,
        (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel),
    ):
        top_window.set_event_handler(fws_demo_directory_explorer_event_handler_obj)

    frm_root.rowconfigure(1, weight=1)
    fws_directory_explorer_obj: fws_gui_wgt_directory_explorer.FwsDirectoryExplorer = (
        fws_gui_wgt_directory_explorer.FwsDirectoryExplorer(
            frm_root,
            title_text="ルートディレクトリ",
            root_dir=str(sandbox_dir),
            enable_row_stripe=True,
            enable_file_operations=True,
            enable_search=True,
            enable_sort_header=True,
        )
    )
    fws_directory_explorer_obj.grid(row=1, column=0, sticky=tk.NSEW)

    invalid_path: str = str(sandbox_dir / "__nonexistent_root__")
    btn_set_invalid: ttk.Button = ttk.Button(
        frm_controls_row1,
        text="存在しないパスをセット",
        command=partial(
            _on_set_invalid_root_click,
            fws_directory_explorer_obj,
            invalid_path,
            lbl_status,
            log_callback,
        ),
    )
    btn_set_invalid.pack(side=tk.LEFT, padx=(0, 6))

    btn_restore: ttk.Button = ttk.Button(
        frm_controls_row1,
        text="一時テストフォルダへ戻す",
        command=partial(
            _on_restore_sandbox_click,
            fws_directory_explorer_obj,
            sandbox_dir,
            lbl_status,
            log_callback,
        ),
    )
    btn_restore.pack(side=tk.LEFT, padx=(0, 6))

    btn_selected_paths: ttk.Button = ttk.Button(
        frm_controls_row1,
        text="選択取得",
        command=partial(
            _on_get_selected_paths_click,
            fws_directory_explorer_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_selected_paths.pack(side=tk.LEFT, padx=(0, 6))

    btn_sort_state: ttk.Button = ttk.Button(
        frm_controls_row1,
        text="ソート状態",
        command=partial(
            _on_get_sort_state_click,
            fws_directory_explorer_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_sort_state.pack(side=tk.LEFT)

    var_row_stripe: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_row_stripe: ttk.Checkbutton = ttk.Checkbutton(
        frm_controls_row2,
        text="交互背景色",
        variable=var_row_stripe,
        command=partial(
            _on_toggle_row_stripe_click,
            var_row_stripe,
            fws_directory_explorer_obj,
            log_callback,
        ),
    )
    chk_row_stripe.pack(side=tk.LEFT, padx=(0, 8))

    var_file_operations: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_file_operations: ttk.Checkbutton = ttk.Checkbutton(
        frm_controls_row2,
        text="ファイル操作",
        variable=var_file_operations,
        command=partial(
            _on_toggle_file_operations_click,
            var_file_operations,
            fws_directory_explorer_obj,
            log_callback,
        ),
    )
    chk_file_operations.pack(side=tk.LEFT, padx=(0, 8))

    var_search_enabled: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_search_enabled: ttk.Checkbutton = ttk.Checkbutton(
        frm_controls_row2,
        text="検索欄",
        variable=var_search_enabled,
        command=partial(
            _on_toggle_search_enabled_click,
            var_search_enabled,
            fws_directory_explorer_obj,
            log_callback,
        ),
    )
    chk_search_enabled.pack(side=tk.LEFT, padx=(0, 8))

    var_sort_header: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_sort_header: ttk.Checkbutton = ttk.Checkbutton(
        frm_controls_row2,
        text="ソートヘッダ",
        variable=var_sort_header,
        command=partial(
            _on_toggle_sort_header_click,
            var_sort_header,
            fws_directory_explorer_obj,
            log_callback,
        ),
    )
    chk_sort_header.pack(side=tk.LEFT)
#endregion
