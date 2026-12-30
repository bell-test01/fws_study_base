"""
Summary:
    fws_gui_wgt_directory_viewer 単体動作確認デモモジュール。
Description:
    FwsDirectoryViewer の遅延展開ロード、ルートディレクトリ切替、
    状態保持リフレッシュ（refresh・F5 キーによるツリーリフレッシュ確認）、
    複数選択パス取得（get_selected_paths / get_primary_selected_path）、
    列ヘッダ（名前 / 更新日時 / サイズ）昇降順ソート切替および表示切替（enable_sort_header / get_sort_state）、
    交互行背景色（ストライプ表示）・ファイル操作機能（enable_file_operations）・検索欄（enable_search）の切替、
    ノード単体名に対する AND（スペース）/ OR（|）/ ワイルドカード（_: 任意1文字, *: 任意0文字以上）検索と検索対象区分切替、
    安全な一時サンドボックス上での新規ファイル・新規フォルダ作成・F2リネーム・Delete一括削除・Enter起動／開閉トグル、
    ならびに @on_event による全通知イベントを確認するデモUIを構築します。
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

from fws_lib.gui.widgets import fws_gui_wgt_directory_viewer
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsDemoDirectoryViewerEventHandler:
    """
    Summary:
        FwsDirectoryViewer の全イベントを受信してログ記録するハンドラクラス。
    Description:
        @on_event で選択・ダブルクリック・エクスプローラ表示・作成・名前変更・削除の
        全6イベントを購読し、外部プロセス起動を行わずにラベル表示とログ記録を行います。
    Example:
        fws_demo_directory_viewer_event_handler_obj = (
            FwsDemoDirectoryViewerEventHandler(lbl_status, log_callback)
        )
        # -> <FwsDemoDirectoryViewerEventHandler object>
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
            fws_demo_directory_viewer_event_handler_obj = (
                FwsDemoDirectoryViewerEventHandler(lbl_status, log_callback)
            )
            # -> <FwsDemoDirectoryViewerEventHandler object>
        """
        self._lbl_status: ttk.Label = lbl_status
        """ttk.Label - 通知結果表示ラベル"""
        self._log_callback: Callable[[str, str], None] = log_callback
        """Callable[[str, str], None] - イベントログ追記コールバック"""
    #endregion

    #region Public Methods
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
def _on_apply_root_click(
    ent_root: ttk.Entry,
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力欄のルートディレクトリを FwsDirectoryViewer へ適用します。
    Args:
        ent_root: ttk.Entry - ルートディレクトリ入力欄。
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    target_path: str = ent_root.get()
    fws_directory_viewer_obj.set_root_dir(target_path)
    log_callback("FwsDirectoryViewer", f"set_root_dir(): {target_path}")


def _on_preset_root_click(
    preset_path: Path,
    preset_label: str,
    ent_root: ttk.Entry,
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    var_file_operations: tk.BooleanVar,
    log_callback: Callable[[str, str], None],
    enable_file_ops: bool | None = None,
) -> None:
    """
    Summary:
        プリセットの実在ディレクトリへツリーを切り替えます。
    Args:
        preset_path: Path - 切替先ディレクトリパス。
        preset_label: str - ログ表示用プリセット名。
        ent_root: ttk.Entry - ルートディレクトリ入力欄。
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        var_file_operations: tk.BooleanVar - ファイル操作チェック状態変数。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        enable_file_ops: bool | None - 切替時に連動して変更するファイル操作有効状態（省略時は変更なし）。
    Returns:
        None - 戻り値なし。
    """
    path_str: str = str(preset_path)
    ent_root.delete(0, tk.END)
    ent_root.insert(0, path_str)
    if enable_file_ops is not None:
        var_file_operations.set(enable_file_ops)
        fws_directory_viewer_obj.set_file_operations(enable_file_ops)
    fws_directory_viewer_obj.set_root_dir(path_str)
    log_callback("FwsDirectoryViewer", f"ルート切替: {preset_label}")


def _on_refresh_click(
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        展開・選択状態を保持したままツリーを更新します。
    Args:
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_directory_viewer_obj.refresh(preserve_state=True)
    log_callback("FwsDirectoryViewer", "refresh(preserve_state=True) 実行")


def _on_get_selected_path_click(
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_selected_paths() および get_primary_selected_path() の戻り値をラベル・ログへ出力します。
    Args:
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        lbl_status: ttk.Label - 通知結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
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
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_sort_state() の戻り値をラベルおよびログへ出力します。
    Args:
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        lbl_status: ttk.Label - 通知結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    column, descending = fws_directory_viewer_obj.get_sort_state()
    order_text: str = "降順" if descending else "昇順"
    lbl_status.configure(text=f"ソート状態: column={column.value}, {order_text}")
    log_callback(
        "FwsDirectoryViewer",
        f"get_sort_state(): ({column.value}, {descending})",
    )


def _on_toggle_sort_header_click(
    var_sort_header: tk.BooleanVar,
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて FwsDirectoryViewer の列ヘッダ表示を切り替えます。
    Args:
        var_sort_header: tk.BooleanVar - 列ヘッダチェック状態変数。
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_sort_header.get()
    fws_directory_viewer_obj.set_sort_header_enabled(enabled)
    log_callback(
        "FwsDirectoryViewer",
        f"set_sort_header_enabled({enabled}) -> get_sort_header_enabled()={fws_directory_viewer_obj.get_sort_header_enabled()}",
    )


def _on_toggle_row_stripe_click(
    var_row_stripe: tk.BooleanVar,
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて FwsDirectoryViewer の交互背景色（ストライプ表示）を切り替えます。
    Args:
        var_row_stripe: tk.BooleanVar - 交互背景色チェック状態変数。
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_row_stripe.get()
    fws_directory_viewer_obj.set_row_stripe(enabled)
    log_callback(
        "FwsDirectoryViewer",
        f"set_row_stripe({enabled}) -> get_row_stripe()={fws_directory_viewer_obj.get_row_stripe()}",
    )


def _on_toggle_file_operations_click(
    var_file_operations: tk.BooleanVar,
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて FwsDirectoryViewer のファイル操作機能を切り替えます。
    Args:
        var_file_operations: tk.BooleanVar - ファイル操作チェック状態変数。
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_file_operations.get()
    fws_directory_viewer_obj.set_file_operations(enabled)
    log_callback(
        "FwsDirectoryViewer",
        f"set_file_operations({enabled}) -> get_file_operations()={fws_directory_viewer_obj.get_file_operations()}",
    )


def _on_toggle_search_enabled_click(
    var_search_enabled: tk.BooleanVar,
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        チェック状態に応じて FwsDirectoryViewer の検索コントロール表示を切り替えます。
    Args:
        var_search_enabled: tk.BooleanVar - 検索欄チェック状態変数。
        fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 対象ツリービューア。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    enabled: bool = var_search_enabled.get()
    fws_directory_viewer_obj.set_search_enabled(enabled)
    log_callback(
        "FwsDirectoryViewer",
        f"set_search_enabled({enabled}) -> get_search_enabled()={fws_directory_viewer_obj.get_search_enabled()}",
    )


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
        FwsDirectoryViewer の単体動作確認ステージを構築します。
    Description:
        安全な一時サンドボックスフォルダ（docs/readme.txt, docs/guide.md, src/sample.py, src/utils/helper.py, memo.txt）を初期ディレクトリとして
        FwsDirectoryViewer（交互背景色・ファイル操作・検索欄有効）を配置し、
        ルート切替・状態保持リフレッシュ・選択パス取得・交互背景色／ファイル操作／検索欄切替・全 @on_event 通知を確認できるデモUIを構築します。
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
    frm_root.columnconfigure(1, weight=1)

    # 実リポジトリ配下を誤って作成・削除しないよう一時サンドボックスを初期ルートとする
    temp_dir_obj: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory(
        prefix="fws_dir_viewer_demo_"
    )
    sandbox_dir: Path = Path(temp_dir_obj.name)
    (sandbox_dir / "docs").mkdir()
    (sandbox_dir / "docs" / "readme.txt").write_text(
        "サンプル README ファイル\n",
        encoding="utf-8",
    )
    (sandbox_dir / "docs" / "guide.md").write_text(
        "# 操作ガイド\n",
        encoding="utf-8",
    )
    (sandbox_dir / "src").mkdir()
    (sandbox_dir / "src" / "sample.py").write_text(
        'print("hello")\n',
        encoding="utf-8",
    )
    (sandbox_dir / "src" / "utils").mkdir()
    (sandbox_dir / "src" / "utils" / "helper.py").write_text(
        "def helper() -> None:\n    pass\n",
        encoding="utf-8",
    )
    (sandbox_dir / "memo.txt").write_text("メモ用サンプルファイル\n", encoding="utf-8")
    frm_root.bind(
        "<Destroy>",
        partial(_on_root_destroy, frm_root, temp_dir_obj),
        add="+",
    )

    widgets_demos_dir: Path = Path(__file__).resolve().parent

    lbl_root: ttk.Label = ttk.Label(frm_root, text="ルートフォルダ:")
    lbl_root.grid(row=0, column=0, padx=(0, 6), pady=(0, 6), sticky=tk.W)

    ent_root: ttk.Entry = ttk.Entry(frm_root)
    ent_root.insert(0, str(sandbox_dir))
    ent_root.grid(row=0, column=1, pady=(0, 6), sticky=tk.EW)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=1, column=0, columnspan=3, pady=(0, 8), sticky=tk.EW)
    frm_toolbar_row1: ttk.Frame = ttk.Frame(frm_toolbar)
    frm_toolbar_row1.pack(fill=tk.X)
    frm_toolbar_row2: ttk.Frame = ttk.Frame(frm_toolbar)
    frm_toolbar_row2.pack(fill=tk.X, pady=(4, 0))

    lbl_status: ttk.Label = ttk.Label(
        frm_root,
        text="検索構文: スペース=AND / |=OR / _=任意1文字 / *=任意0文字以上。複数選択Delete一括削除・列ヘッダソート対応。",
    )
    lbl_status.grid(row=3, column=0, columnspan=3, pady=(6, 0), sticky=tk.W)

    fws_demo_directory_viewer_event_handler_obj: FwsDemoDirectoryViewerEventHandler = (
        FwsDemoDirectoryViewerEventHandler(lbl_status, log_callback)
    )
    top_window: tk.Misc = parent.winfo_toplevel()
    if isinstance(
        top_window,
        (fws_gui_wgt_window.FwsTk, fws_gui_wgt_window.FwsToplevel),
    ):
        top_window.set_event_handler(fws_demo_directory_viewer_event_handler_obj)

    frm_root.rowconfigure(2, weight=1)
    fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer = (
        fws_gui_wgt_directory_viewer.FwsDirectoryViewer(
            frm_root,
            root_dir=str(sandbox_dir),
            enable_row_stripe=True,
            enable_file_operations=True,
            enable_search=True,
            enable_sort_header=True,
        )
    )
    fws_directory_viewer_obj.grid(row=2, column=0, columnspan=3, sticky=tk.NSEW)

    btn_apply: ttk.Button = ttk.Button(
        frm_root,
        text="パス反映",
        command=partial(
            _on_apply_root_click, ent_root, fws_directory_viewer_obj, log_callback
        ),
    )
    btn_apply.grid(row=0, column=2, padx=(6, 0), pady=(0, 6), sticky=tk.E)

    var_file_operations: tk.BooleanVar = tk.BooleanVar(value=True)

    btn_preset_sandbox: ttk.Button = ttk.Button(
        frm_toolbar_row1,
        text="一時テストフォルダ",
        command=partial(
            _on_preset_root_click,
            sandbox_dir,
            "一時テストフォルダ",
            ent_root,
            fws_directory_viewer_obj,
            var_file_operations,
            log_callback,
            True,
        ),
    )
    btn_preset_sandbox.pack(side=tk.LEFT, padx=(0, 6))

    btn_preset_widgets: ttk.Button = ttk.Button(
        frm_toolbar_row1,
        text="demos/gui/widgets",
        command=partial(
            _on_preset_root_click,
            widgets_demos_dir,
            "demos/gui/widgets",
            ent_root,
            fws_directory_viewer_obj,
            var_file_operations,
            log_callback,
            False,
        ),
    )
    btn_preset_widgets.pack(side=tk.LEFT, padx=(0, 6))

    btn_refresh: ttk.Button = ttk.Button(
        frm_toolbar_row1,
        text="再読込 (refresh)",
        command=partial(_on_refresh_click, fws_directory_viewer_obj, log_callback),
    )
    btn_refresh.pack(side=tk.LEFT, padx=(0, 6))

    btn_selected_path: ttk.Button = ttk.Button(
        frm_toolbar_row1,
        text="選択パス取得",
        command=partial(
            _on_get_selected_path_click,
            fws_directory_viewer_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_selected_path.pack(side=tk.LEFT, padx=(0, 6))

    btn_sort_state: ttk.Button = ttk.Button(
        frm_toolbar_row1,
        text="ソート状態取得",
        command=partial(
            _on_get_sort_state_click,
            fws_directory_viewer_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_sort_state.pack(side=tk.LEFT)

    var_row_stripe: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_row_stripe: ttk.Checkbutton = ttk.Checkbutton(
        frm_toolbar_row2,
        text="交互背景色",
        variable=var_row_stripe,
        command=partial(
            _on_toggle_row_stripe_click,
            var_row_stripe,
            fws_directory_viewer_obj,
            log_callback,
        ),
    )
    chk_row_stripe.pack(side=tk.LEFT, padx=(0, 8))

    chk_file_operations: ttk.Checkbutton = ttk.Checkbutton(
        frm_toolbar_row2,
        text="ファイル操作",
        variable=var_file_operations,
        command=partial(
            _on_toggle_file_operations_click,
            var_file_operations,
            fws_directory_viewer_obj,
            log_callback,
        ),
    )
    chk_file_operations.pack(side=tk.LEFT, padx=(0, 8))

    var_search_enabled: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_search_enabled: ttk.Checkbutton = ttk.Checkbutton(
        frm_toolbar_row2,
        text="検索欄",
        variable=var_search_enabled,
        command=partial(
            _on_toggle_search_enabled_click,
            var_search_enabled,
            fws_directory_viewer_obj,
            log_callback,
        ),
    )
    chk_search_enabled.pack(side=tk.LEFT, padx=(0, 8))

    var_sort_header: tk.BooleanVar = tk.BooleanVar(value=True)
    chk_sort_header: ttk.Checkbutton = ttk.Checkbutton(
        frm_toolbar_row2,
        text="ソートヘッダ",
        variable=var_sort_header,
        command=partial(
            _on_toggle_sort_header_click,
            var_sort_header,
            fws_directory_viewer_obj,
            log_callback,
        ),
    )
    chk_sort_header.pack(side=tk.LEFT)
#endregion
