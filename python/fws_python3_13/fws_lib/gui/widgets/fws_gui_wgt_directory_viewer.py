"""
Summary:
    遅延展開ロード・ファイル操作対応の汎用ディレクトリツリービューアウィジェットモジュール。
Description:
    指定ルートディレクトリ配下のフォルダおよびファイルを ttk.Treeview で階層表示し、
    ノード展開時の遅延ロード、リフレッシュ時の展開・選択状態保持、
    ファイルダブルクリックおよび Enter キーによる起動／フォルダ開閉トグル、
    F5 キーによるツリーリフレッシュ、
    ならびに右クリックメニュー（「エクスプローラで開く」）を提供します。
    enable_search オプションまたは set_search_enabled() を有効化すると、
    ツールバー左側に検索入力欄・クリアボタン・検索対象コンボボックス（両方 / フォルダ / ファイル）を表示し、
    相対パスに対するスペース区切り AND 検索（大文字小文字無視・デバウンス実行）を利用できます。
    enable_file_operations オプションまたは set_file_operations() を有効化すると、
    VS Code 風ツールバーアイコン（新規ファイル・新規フォルダ・更新）、
    インライン入力による作成・F2 リネーム、確認ダイアログ付き Delete 削除を利用できます。
    既定ではディレクトリ除外を行わず全ディレクトリを表示し、必要時に除外集合を指定できます。
    また、オプションで可視行の交互背景色（ストライプ表示）を有効化・切替できます。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from enum import StrEnum
import os
from pathlib import Path
import shutil
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_tooltip
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region constants
_DUMMY_NODE_PREFIX: str = "__fws_dummy__:"
"""str - 遅延ロード用ダミー子ノードの iid 接頭辞"""

_INLINE_EDIT_NODE_PREFIX: str = "__fws_inline_edit__:"
"""str - インライン新規作成時の仮ノードの iid 接頭辞"""

_SEARCH_DEBOUNCE_MS: int = 250
"""int - 検索入力時のデバウンス待機時間（ミリ秒）"""

_INVALID_NAME_CHARS: frozenset[str] = frozenset('\\/:*?"<>|')
"""frozenset[str] - Windows ファイル・フォルダ名で使用禁止の文字集合"""

_WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
"""frozenset[str] - Windows 予約デバイス名集合（大文字）"""

_MENU_NEW_FILE: str = "新規ファイル"
"""str - 右クリックメニュー「新規ファイル」表示ラベル"""

_MENU_NEW_FOLDER: str = "新規フォルダ"
"""str - 右クリックメニュー「新規フォルダ」表示ラベル"""

_MENU_RENAME: str = "名前の変更 (F2)"
"""str - 右クリックメニュー「名前の変更」表示ラベル"""

_MENU_DELETE: str = "削除 (Delete)"
"""str - 右クリックメニュー「削除」表示ラベル"""

_MENU_OPEN_EXPLORER: str = "エクスプローラで開く"
"""str - 右クリックメニュー「エクスプローラで開く」表示ラベル"""

_ICON_NEW_FILE_PATTERN: tuple[str, ...] = (
    "................",
    "..######........",
    "..#....##.......",
    "..#....#.#......",
    "..#....####.....",
    "..#.......#.....",
    "..#.......#.....",
    "..#.......#.....",
    "..#.......#.....",
    "..#.........#...",
    "..#.........#...",
    "..#.......#####.",
    "..#.........#...",
    "..#######...#...",
    "................",
    "................",
)
"""tuple[str, ...] - 新規ファイル 16x16 アイコンのビットマップパターン"""

_ICON_NEW_FOLDER_PATTERN: tuple[str, ...] = (
    "................",
    "................",
    ".#####..........",
    ".#....#.........",
    ".#.....#######..",
    ".#...........#..",
    ".#...........#..",
    ".#...........#..",
    ".#..............",
    ".#..........#...",
    ".#..........#...",
    ".#........#####.",
    ".#..........#...",
    ".########...#...",
    "................",
    "................",
)
"""tuple[str, ...] - 新規フォルダ 16x16 アイコンのビットマップパターン"""

_ICON_REFRESH_PATTERN: tuple[str, ...] = (
    "................",
    "................",
    ".....######..#..",
    "...##......#.#..",
    "..#.........##..",
    "..#.......####..",
    ".#..............",
    ".#..............",
    ".#............#.",
    ".#............#.",
    "..#..........#..",
    "..#..........#..",
    "...##......##...",
    ".....######.....",
    "................",
    "................",
)
"""tuple[str, ...] - 更新 16x16 アイコンのビットマップパターン"""
#endregion


#region classes
class FwsDirectorySearchTargetEnum(StrEnum):
    """
    Summary:
        ディレクトリツリー検索の対象種別を表す列挙型。
    Description:
        フォルダ・ファイル両方、フォルダのみ、ファイルのみの検索対象区分を定義します。
    Example:
        target = FwsDirectorySearchTargetEnum.FILE
        # -> <FwsDirectorySearchTargetEnum.FILE: 'FILE'>
    """

    BOTH = "BOTH"
    """str - フォルダおよびファイルの両方を検索対象とする"""
    FOLDER = "FOLDER"
    """str - フォルダのみを検索対象とする"""
    FILE = "FILE"
    """str - ファイルのみを検索対象とする"""


_SEARCH_TARGET_LABELS: dict[FwsDirectorySearchTargetEnum, str] = {
    FwsDirectorySearchTargetEnum.BOTH: "両方",
    FwsDirectorySearchTargetEnum.FOLDER: "フォルダ",
    FwsDirectorySearchTargetEnum.FILE: "ファイル",
}
"""dict[FwsDirectorySearchTargetEnum, str] - 検索対象区分と表示ラベルの対応辞書"""

_SEARCH_LABEL_TO_TARGET: dict[str, FwsDirectorySearchTargetEnum] = {
    label: target for target, label in _SEARCH_TARGET_LABELS.items()
}
"""dict[str, FwsDirectorySearchTargetEnum] - 表示ラベルと検索対象区分の逆引き辞書"""


class FwsDirectoryViewer(ttk.Frame):
    """
    Summary:
        遅延展開ロード・検索・右クリックメニュー・任意のファイル操作機能を備えた汎用ディレクトリツリービューア。
    Description:
        ディレクトリ選択・ファイル起動・右クリックメニュー選択・作成・リネーム・削除の各操作を
        @on_event ハンドラへ通知します。既定の excluded_dirnames は空集合（全ディレクトリ表示）です。
        ファイル起動（ダブルクリックおよび Enter キー）およびエクスプローラ表示は
        ハンドラ未登録時に OS 既定処理を実行します。
        F5 キー（Control / Alt 非併用）によるツリーリフレッシュは閲覧操作のため常時利用可能です。
        enable_search オプション（既定 False）または set_search_enabled() で、
        ツールバー左側に相対パスのスペース区切り AND 検索コントロール（検索欄・クリア・対象切替）を表示できます。
        enable_file_operations オプション（既定 False）または set_file_operations() で、
        VS Code 風ツールバーアイコン（新規ファイル・新規フォルダ・更新）、
        インライン入力による作成・F2 リネーム、確認ダイアログ付き Delete 削除を有効化できます。
        enable_row_stripe オプションまたは set_row_stripe() で可視行の交互背景色（ストライプ表示）を
        切り替えられます（配色は fws_gui_util_style が設定する "odd" / "even" タグを利用）。
    Example:
        fws_directory_viewer_obj = FwsDirectoryViewer(
            parent_frame,
            root_dir="C:/work",
            enable_file_operations=True,
            enable_search=True,
        )
        # -> <FwsDirectoryViewer object>
    """

    EVENT_TRV_DIRECTORY_VIEWER_SELECT: str = "trv_directory_viewer_select"
    """str - ツリーノード選択時に送出するイベント名"""

    EVENT_TRV_DIRECTORY_VIEWER_FILE_DOUBLE_CLICK: str = (
        "trv_directory_viewer_file_double_click"
    )
    """str - ファイルノードダブルクリック・Enter 起動時に送出するイベント名"""

    EVENT_MNU_DIRECTORY_VIEWER_OPEN_EXPLORER_CLICK: str = (
        "mnu_directory_viewer_open_explorer_click"
    )
    """str - 右クリックメニュー「エクスプローラで開く」選択時に送出するイベント名"""

    EVENT_TRV_DIRECTORY_VIEWER_CREATE: str = "trv_directory_viewer_create"
    """str - ファイルまたはフォルダ作成完了時に送出するイベント名"""

    EVENT_TRV_DIRECTORY_VIEWER_RENAME: str = "trv_directory_viewer_rename"
    """str - ファイルまたはフォルダの名前変更完了時に送出するイベント名"""

    EVENT_TRV_DIRECTORY_VIEWER_DELETE: str = "trv_directory_viewer_delete"
    """str - ファイルまたはフォルダ削除完了時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        root_dir: str = "",
        excluded_dirnames: frozenset[str] | set[str] | tuple[str, ...] = frozenset(),
        enable_row_stripe: bool = False,
        enable_file_operations: bool = False,
        enable_search: bool = False,
        event_scope: str = "",
        style: str = "TFrame",
        padding: Any = 0,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ディレクトリツリービューアを生成し、ツールバー・検索欄・スクロールバー・メニュー・イベントを初期化します。
        Description:
            オプションの検索コントロール／VS Code 風ツールバーと ttk.Treeview・縦横スクロールバー・右クリックメニューを構築し、
            テーマ適用（ツールバーアイコン色反映を含む）後に指定された初期ルートディレクトリを読み込みます。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            root_dir: str - 初期表示するルートディレクトリパス。既定値は空文字。
            excluded_dirnames: frozenset[str] | set[str] | tuple[str, ...] - 除外ディレクトリ名集合。既定値は空集合（除外なし）。
            enable_row_stripe: bool - 可視行の交互背景色（ストライプ表示）を有効にする場合は True。既定値は False。
            enable_file_operations: bool - ツールバーおよび作成・リネーム・削除のファイル操作を有効にする場合は True。既定値は False。
            enable_search: bool - ツールバー左側の検索コントロール（検索欄・クリア・対象切替）を有効にする場合は True。既定値は False。
            event_scope: str - 同一イベントを役割別に振り分けるスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "TFrame"。
            padding: Any - フレーム内側余白。既定値は 0。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj = FwsDirectoryViewer(
                parent_frame,
                root_dir="C:/work",
                enable_row_stripe=True,
                enable_file_operations=True,
                enable_search=True,
            )
            # -> <FwsDirectoryViewer object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._root_dir: str = ""
        """str - 現在設定されているルートディレクトリパス"""
        self._excluded_dirnames: frozenset[str] = frozenset(excluded_dirnames)
        """frozenset[str] - 表示除外対象のディレクトリ名集合"""
        self._enable_row_stripe: bool = enable_row_stripe
        """bool - 可視行の交互背景色（ストライプ表示）有効フラグ"""
        self._enable_file_operations: bool = enable_file_operations
        """bool - ファイル作成・リネーム・削除およびツールバー表示の有効フラグ"""
        self._enable_search: bool = enable_search
        """bool - 検索コントロール表示の有効フラグ"""
        self._var_search_query: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - 検索キーワード入力欄のバインド変数"""
        self._var_search_target: tk.StringVar = tk.StringVar(
            master=self,
            value=_SEARCH_TARGET_LABELS[FwsDirectorySearchTargetEnum.BOTH],
        )
        """tk.StringVar - 検索対象コンボボックスのバインド変数"""
        self._active_search_tokens: tuple[str, ...] = ()
        """tuple[str, ...] - 現在ツリーへ適用中の検索トークン列（小文字）"""
        self._active_search_target: FwsDirectorySearchTargetEnum = (
            FwsDirectorySearchTargetEnum.BOTH
        )
        """FwsDirectorySearchTargetEnum - 現在ツリーへ適用中の検索対象区分"""
        self._pre_search_open_paths: list[str] = []
        """list[str] - 検索開始前に退避した通常ツリーの展開ノード iid 一覧"""
        self._pre_search_selected_path: str = ""
        """str - 検索開始前に退避した通常ツリーの選択ノード iid"""
        self._has_saved_pre_search_state: bool = False
        """bool - 検索前の通常ツリー状態を退避済みかを示すフラグ"""
        self._suppress_search_trace: bool = False
        """bool - プログラム的な検索文字列変更時に trace_add 発火を抑止するフラグ"""
        self._fws_debouncer_search_obj: fws_gui_util_widget.FwsDebouncer
        """fws_gui_util_widget.FwsDebouncer - 検索入力遅延集約用デバウンサー"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与するスコープ名"""
        self._is_rebuilding: bool = False
        """bool - ツリー再構築中の不要なイベント発火を抑止する再入防止フラグ"""
        self._context_target_path: str = ""
        """str - 右クリックメニュー対象として退避したパス"""
        self._ent_active_editor: ttk.Entry | None = None
        """ttk.Entry | None - 現在表示中のインライン入力エディタ"""
        self._inline_edit_mode: str = ""
        """str - インライン編集種別（"", "new_file", "new_folder", "rename"）"""
        self._inline_edit_target_iid: str = ""
        """str - インライン編集対象ノードの iid"""
        self._inline_edit_parent_dir: str = ""
        """str - インライン編集対象の親ディレクトリパス"""
        self._is_committing_edit: bool = False
        """bool - インライン確定処理中の FocusOut 再入防止フラグ"""
        self._img_new_file: tk.PhotoImage | None = None
        """tk.PhotoImage | None - 新規ファイルボタン用アイコン画像（GC 防止参照）"""
        self._img_new_folder: tk.PhotoImage | None = None
        """tk.PhotoImage | None - 新規フォルダボタン用アイコン画像（GC 防止参照）"""
        self._img_refresh: tk.PhotoImage | None = None
        """tk.PhotoImage | None - 更新ボタン用アイコン画像（GC 防止参照）"""
        self._frm_toolbar: ttk.Frame
        """ttk.Frame - 検索コントロールおよびファイル操作アイコンボタンを収容するツールバーフレーム"""
        self._frm_search_controls: ttk.Frame
        """ttk.Frame - 検索欄・クリアボタン・検索対象コンボボックスを収容する左側フレーム"""
        self._frm_file_ops_controls: ttk.Frame
        """ttk.Frame - ファイル操作アイコンボタンを収容する右側フレーム"""
        self.ent_search: ttk.Entry
        """ttk.Entry - 相対パス AND 検索キーワード入力欄"""
        self.btn_clear_search: ttk.Button
        """ttk.Button - 検索キーワードクリアボタン"""
        self.cmb_search_target: ttk.Combobox
        """ttk.Combobox - 検索対象（両方 / フォルダ / ファイル）選択コンボボックス"""
        self.btn_new_file: ttk.Button
        """ttk.Button - 新規ファイル作成アイコンボタン"""
        self.btn_new_folder: ttk.Button
        """ttk.Button - 新規フォルダ作成アイコンボタン"""
        self.btn_refresh: ttk.Button
        """ttk.Button - 最新状態へ更新するアイコンボタン"""
        self._frm_tree_container: ttk.Frame
        """ttk.Frame - Treeview とスクロールバーを収容するコンテナフレーム"""
        self.trv_directory: ttk.Treeview
        """ttk.Treeview - ディレクトリ階層表示ツリー本体"""
        self.scb_v: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_h: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 水平スクロールバー"""
        self.mnu_context: tk.Menu
        """tk.Menu - 右クリックコンテキストメニュー"""

        self._create_widgets()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)
        if root_dir:
            self.set_root_dir(root_dir)

    def _create_widgets(self) -> None:
        """
        Summary:
            ツールバー・Treeview・スクロールバー・右クリックメニューを生成して配置します。
        Description:
            attach_scrollbars() がコンテナの row=0/1 を使用するため、
            ツールバー（self の row=0）とツリーコンテナ（self の row=1）を分離して配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.columnconfigure(0, weight=1)

        self._frm_toolbar = ttk.Frame(self)
        self._frm_toolbar.grid(row=0, column=0, sticky=tk.EW, pady=(0, 2))
        self._frm_toolbar.columnconfigure(0, weight=1)

        self._frm_search_controls = ttk.Frame(self._frm_toolbar)
        self._frm_search_controls.grid(row=0, column=0, sticky=tk.EW)
        self._frm_search_controls.columnconfigure(0, weight=1)
        # sticky=EW で親幅に合わせて伸縮させ、既定幅による最小幅拡張を防ぐ
        self.ent_search = ttk.Entry(
            self._frm_search_controls,
            textvariable=self._var_search_query,
            width=1,
        )
        self.ent_search.grid(row=0, column=0, sticky=tk.EW, padx=(0, 2))
        self.btn_clear_search = ttk.Button(
            self._frm_search_controls,
            text="×",
            width=2,
            padding=(2, 1),
        )
        self.btn_clear_search.grid(row=0, column=1, padx=(0, 4))
        self.cmb_search_target = ttk.Combobox(
            self._frm_search_controls,
            textvariable=self._var_search_target,
            values=tuple(_SEARCH_TARGET_LABELS.values()),
            state="readonly",
            width=7,
        )
        self.cmb_search_target.grid(row=0, column=2)

        fws_gui_util_tooltip.attach_tooltip(
            self.ent_search,
            "相対パスをスペース区切りAND検索 (Enter: 即時実行 / Esc: クリア)",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.btn_clear_search,
            "検索をクリア (Esc)",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.cmb_search_target,
            "検索対象（両方 / フォルダ / ファイル）",
        )

        self._frm_file_ops_controls = ttk.Frame(self._frm_toolbar)
        self._frm_file_ops_controls.grid(row=0, column=1, sticky=tk.E, padx=(4, 0))
        self.btn_new_file = ttk.Button(self._frm_file_ops_controls, padding=(3, 2))
        self.btn_new_file.pack(side=tk.LEFT, padx=(2, 0))
        self.btn_new_folder = ttk.Button(self._frm_file_ops_controls, padding=(3, 2))
        self.btn_new_folder.pack(side=tk.LEFT, padx=(2, 0))
        self.btn_refresh = ttk.Button(self._frm_file_ops_controls, padding=(3, 2))
        self.btn_refresh.pack(side=tk.LEFT, padx=(2, 0))

        fws_gui_util_tooltip.attach_tooltip(self.btn_new_file, "新しいファイル")
        fws_gui_util_tooltip.attach_tooltip(self.btn_new_folder, "新しいフォルダー")
        fws_gui_util_tooltip.attach_tooltip(self.btn_refresh, "最新の情報に更新 (F5)")
        self._update_toolbar_visibility()

        self.rowconfigure(1, weight=1)
        self._frm_tree_container = ttk.Frame(self)
        self._frm_tree_container.grid(row=1, column=0, sticky=tk.NSEW)
        self._frm_tree_container.rowconfigure(0, weight=1)
        self._frm_tree_container.columnconfigure(0, weight=1)
        self.trv_directory = ttk.Treeview(
            self._frm_tree_container,
            show="tree",
            selectmode="browse",
        )
        self.trv_directory.grid(row=0, column=0, sticky=tk.NSEW)
        self.scb_v, self.scb_h = fws_gui_util_widget.attach_scrollbars(
            self._frm_tree_container,
            self.trv_directory,
            enable_vertical=True,
            enable_horizontal=True,
        )
        self.mnu_context = tk.Menu(self.trv_directory, tearoff=0)
        self._rebuild_context_menu()

    def _bind_events(self) -> None:
        """
        Summary:
            ツールバーボタンおよびツリーの操作イベントを中継メソッドへ接続します。
        Description:
            すべてのイベントを内部中継専用メソッド経由で接続し、発火追跡性を確保します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_debouncer_search_obj = fws_gui_util_widget.FwsDebouncer(
            self.ent_search,
            _SEARCH_DEBOUNCE_MS,
            self._apply_search,
        )
        self._var_search_query.trace_add("write", self._on_search_query_change)
        self.ent_search.bind("<Return>", self._on_search_return_key_press)
        self.ent_search.bind("<KP_Enter>", self._on_search_return_key_press)
        self.ent_search.bind("<Escape>", self._on_search_escape_key_press)
        self.btn_clear_search.configure(command=self._on_clear_search_click)
        self.cmb_search_target.bind(
            "<<ComboboxSelected>>",
            self._on_search_target_select,
        )

        self.btn_new_file.configure(command=self._on_new_file_click)
        self.btn_new_folder.configure(command=self._on_new_folder_click)
        self.btn_refresh.configure(command=self._on_refresh_click)

        self.trv_directory.bind("<<TreeviewOpen>>", self._on_tree_open)
        self.trv_directory.bind("<<TreeviewClose>>", self._on_tree_close)
        self.trv_directory.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.trv_directory.bind("<Double-1>", self._on_double_click)
        self.trv_directory.bind("<Button-3>", self._on_right_click)
        self.trv_directory.bind("<Return>", self._on_return_key_press)
        self.trv_directory.bind("<KP_Enter>", self._on_return_key_press)
        self.trv_directory.bind("<F2>", self._on_f2_key_press)
        self.trv_directory.bind("<F5>", self._on_f5_key_press)
        self.trv_directory.bind("<Delete>", self._on_delete_key_press)
        self.trv_directory.bind("<MouseWheel>", self._on_mouse_wheel)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def set_root_dir(self, root_dir: str) -> None:
        """
        Summary:
            表示対象のルートディレクトリを設定し、ツリーを先頭から再構築します。
        Description:
            インライン編集中であればキャンセルした上で、指定文字列を自動トリムせずそのまま評価します。
            実在するディレクトリの場合は resolve() で正規化して保持し、
            空文字または存在しないパスの場合はそのまま保持しつつツリー一覧を空にします。
            再入防止フラグ保護下でツリーを再構築します。
        Args:
            root_dir: str - 表示対象のルートディレクトリパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.set_root_dir("C:/work")
            # -> None
        """
        self._fws_debouncer_search_obj.cancel()
        # ルート切替時は検索条件をクリアして通常表示に戻す（検索対象コンボの選択は維持する）
        self._suppress_search_trace = True
        try:
            self._var_search_query.set("")
        finally:
            self._suppress_search_trace = False
        self._active_search_tokens = ()
        self._pre_search_open_paths = []
        self._pre_search_selected_path = ""
        self._has_saved_pre_search_state = False

        self._cancel_inline_edit()
        self._is_rebuilding = True
        try:
            # 空文字のまま Path("").is_dir() を呼ぶとカレントディレクトリ扱いで True になるため先に判定する
            if root_dir and Path(root_dir).is_dir():
                self._root_dir = str(Path(root_dir).resolve())
            else:
                self._root_dir = root_dir
            self._context_target_path = ""
            self._rebuild_tree(preserve_state=False)
        finally:
            self._is_rebuilding = False

    def get_root_dir(self) -> str:
        """
        Summary:
            現在設定されているルートディレクトリパスを取得します。
        Description:
            set_root_dir() で保持しているルートディレクトリ文字列を返却します。
        Args:
            なし
        Returns:
            str - ルートディレクトリパス文字列。
        Example:
            root_dir = fws_directory_viewer_obj.get_root_dir()
            # -> 'C:\\work'
        """
        return self._root_dir

    def get_selected_path(self) -> str:
        """
        Summary:
            現在選択されているノードのファイルまたはディレクトリパスを取得します。
        Description:
            未選択、遅延展開用ダミーノード、またはインライン編集用仮ノードが
            選択されている場合は空文字を返却します。
        Args:
            なし
        Returns:
            str - 選択中ノードのパス文字列。未選択時は空文字。
        Example:
            selected_path = fws_directory_viewer_obj.get_selected_path()
            # -> 'C:\\work\\sample.txt'
        """
        selection: tuple[str, ...] = self.trv_directory.selection()
        if not selection:
            return ""
        selected_iid: str = selection[0]
        if self._is_special_iid(selected_iid):
            return ""
        return selected_iid

    def set_row_stripe(self, enabled: bool) -> None:
        """
        Summary:
            可視行の交互背景色（ストライプ表示）の有効・無効を切り替えます。
        Description:
            設定値を更新し、True の場合は現在の可視行へ "odd" / "even" タグを再適用します。
            False の場合は折りたたみ配下を含む全ノードからストライプタグを消去します。
        Args:
            enabled: bool - ストライプ表示を有効にする場合は True、無効にする場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.set_row_stripe(True)
            # -> None
        """
        self._enable_row_stripe = enabled
        if enabled:
            self._apply_row_stripes()
        else:
            self._clear_row_stripes()

    def get_row_stripe(self) -> bool:
        """
        Summary:
            可視行の交互背景色（ストライプ表示）の有効状態を取得します。
        Description:
            現在保持しているストライプ表示フラグを返却します。
        Args:
            なし
        Returns:
            bool - ストライプ表示が有効な場合は True、無効な場合は False。
        Example:
            enabled = fws_directory_viewer_obj.get_row_stripe()
            # -> True
        """
        return self._enable_row_stripe

    def set_file_operations(self, enabled: bool) -> None:
        """
        Summary:
            ファイル操作機能（ツールバー・作成・リネーム・削除）の有効・無効を切り替えます。
        Description:
            実行中のインライン編集をキャンセルした上で、ツールバーの表示状態と
            右クリックコンテキストメニューの構成を即座に更新します。
        Args:
            enabled: bool - ファイル操作を有効にする場合は True、無効にする場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.set_file_operations(True)
            # -> None
        """
        self._enable_file_operations = enabled
        self._cancel_inline_edit()
        self._update_toolbar_visibility()
        self._rebuild_context_menu()

    def get_file_operations(self) -> bool:
        """
        Summary:
            ファイル操作機能（ツールバー・作成・リネーム・削除）の有効状態を取得します。
        Description:
            現在保持しているファイル操作有効フラグを返却します。
        Args:
            なし
        Returns:
            bool - ファイル操作が有効な場合は True、無効な場合は False。
        Example:
            enabled = fws_directory_viewer_obj.get_file_operations()
            # -> False
        """
        return self._enable_file_operations

    def set_search_enabled(self, enabled: bool) -> None:
        """
        Summary:
            検索コントロールの表示・有効状態を切り替えます。
        Description:
            False へ切り替えた際に検索中または検索欄へ入力がある場合は、
            clear_search() で検索を解除して通常ツリーへ戻した上で表示を更新します。
        Args:
            enabled: bool - 検索コントロールを表示する場合は True、非表示にする場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.set_search_enabled(True)
            # -> None
        """
        self._enable_search = enabled
        if not enabled and (self._active_search_tokens or self._var_search_query.get()):
            self.clear_search()
        self._update_toolbar_visibility()

    def get_search_enabled(self) -> bool:
        """
        Summary:
            検索コントロールの有効状態を取得します。
        Description:
            現在保持している検索表示有効フラグを返却します。
        Args:
            なし
        Returns:
            bool - 検索コントロールが有効な場合は True、無効な場合は False。
        Example:
            enabled = fws_directory_viewer_obj.get_search_enabled()
            # -> True
        """
        return self._enable_search

    def set_search_query(self, query: str) -> None:
        """
        Summary:
            検索キーワードを設定し、デバウンスを待たず即座に検索を実行します。
        Description:
            保留中のデバウンス予約を取り消した上で trace_add を抑止して入力欄を更新し、
            即座に _apply_search() でツリー絞り込みまたは解除を実行します。
        Args:
            query: str - 設定する検索キーワード文字列（スペース区切り AND 検索）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.set_search_query("docs readme")
            # -> None
        """
        self._fws_debouncer_search_obj.cancel()
        self._suppress_search_trace = True
        try:
            self._var_search_query.set(query)
        finally:
            self._suppress_search_trace = False
        self._apply_search()

    def get_search_query(self) -> str:
        """
        Summary:
            現在の検索キーワード入力欄の文字列を取得します。
        Description:
            バインド変数 _var_search_query の現在値をそのまま返却します。
        Args:
            なし
        Returns:
            str - 検索キーワード文字列。
        Example:
            query = fws_directory_viewer_obj.get_search_query()
            # -> 'docs readme'
        """
        return self._var_search_query.get()

    def set_search_target(self, target: FwsDirectorySearchTargetEnum) -> None:
        """
        Summary:
            検索対象区分（両方 / フォルダ / ファイル）を設定します。
        Description:
            検索中または入力欄にキーワードがある場合はデバウンスをキャンセルして即時再検索します。
        Args:
            target: FwsDirectorySearchTargetEnum - 設定する検索対象区分。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.set_search_target(FwsDirectorySearchTargetEnum.FILE)
            # -> None
        """
        self._var_search_target.set(_SEARCH_TARGET_LABELS[target])
        if self._active_search_tokens or self._var_search_query.get():
            self._fws_debouncer_search_obj.cancel()
            self._apply_search()

    def get_search_target(self) -> FwsDirectorySearchTargetEnum:
        """
        Summary:
            現在選択されている検索対象区分を取得します。
        Description:
            コンボボックス表示ラベルを FwsDirectorySearchTargetEnum へ変換して返却します。
        Args:
            なし
        Returns:
            FwsDirectorySearchTargetEnum - 現在の検索対象区分。
        Example:
            target = fws_directory_viewer_obj.get_search_target()
            # -> <FwsDirectorySearchTargetEnum.BOTH: 'BOTH'>
        """
        return _SEARCH_LABEL_TO_TARGET[self._var_search_target.get()]
    #endregion

    def clear_search(self) -> None:
        """
        Summary:
            検索キーワードを消去し、検索中の場合は通常ツリーと検索前状態を復元します。
        Description:
            保留中のデバウンス予約を取り消した上で trace_add を抑止して入力欄を空にし、
            即座に _apply_search() を実行して検索解除を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.clear_search()
            # -> None
        """
        self._fws_debouncer_search_obj.cancel()
        self._suppress_search_trace = True
        try:
            self._var_search_query.set("")
        finally:
            self._suppress_search_trace = False
        self._apply_search()

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに合わせてツールバーのアイコン画像を再描画します。
        Description:
            fws_gui_util_style の現在パレット前景色（fg）を用いて 16x16 ビットマップ画像を
            再生成し、各ツールバーボタンの image を更新します。
            本メソッドは fws_gui_util_style.apply_widget_theme() から自動呼び出しされます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.refresh_theme()
            # -> None
        """
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        fg_color: str = palette["fg"]
        self._img_new_file = self._render_icon_photo(_ICON_NEW_FILE_PATTERN, fg_color)
        self._img_new_folder = self._render_icon_photo(
            _ICON_NEW_FOLDER_PATTERN,
            fg_color,
        )
        self._img_refresh = self._render_icon_photo(_ICON_REFRESH_PATTERN, fg_color)
        self.btn_new_file.configure(image=self._img_new_file)
        self.btn_new_folder.configure(image=self._img_new_folder)
        self.btn_refresh.configure(image=self._img_refresh)

    def refresh(self, preserve_state: bool = True) -> None:
        """
        Summary:
            現在のルートディレクトリを再走査してツリー表示を更新します。
        Description:
            インライン編集中であればキャンセルし（確定処理中の再入時はガードにより抑止）、
            再入防止フラグを try ... finally で保護した上で再構築を実行します。
        Args:
            preserve_state: bool - 展開・選択状態を復元する場合は True。既定値は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_viewer_obj.refresh(preserve_state=True)
            # -> None
        """
        self._cancel_inline_edit()
        self._is_rebuilding = True
        try:
            self._rebuild_tree(preserve_state=preserve_state)
        finally:
            self._is_rebuilding = False
    #endregion

    #region Private Methods
    @staticmethod
    def _is_special_iid(iid: str) -> bool:
        """
        Summary:
            遅延展開ダミーノードまたはインライン編集仮ノードかを判定します。
        Args:
            iid: str - 判定対象の Treeview ノード iid。
        Returns:
            bool - 特殊ノードの場合は True。
        """
        return iid.startswith(_DUMMY_NODE_PREFIX) or iid.startswith(
            _INLINE_EDIT_NODE_PREFIX
        )

    @staticmethod
    def _extract_entry_sort_key(entry: os.DirEntry[str]) -> str:
        """
        Summary:
            DirEntry から大文字小文字を無視したソートキーを取得します。
        Args:
            entry: os.DirEntry[str] - ソート対象のディレクトリエントリ。
        Returns:
            str - 小文字化されたエントリ名。
        """
        return entry.name.lower()

    @staticmethod
    def _extract_path_depth(path_str: str) -> int:
        """
        Summary:
            復元順序の整列用にパスの階層深度を返却します。
        Args:
            path_str: str - 対象パス文字列。
        Returns:
            int - パス要素数（浅い階層ほど小さい値）。
        """
        return len(Path(path_str).parts)

    @staticmethod
    def _validate_entry_name(name: str) -> str:
        """
        Summary:
            ファイル・フォルダ名の妥当性を純粋文字列操作で検証します。
        Args:
            name: str - 検証対象の名前文字列。
        Returns:
            str - 妥当な場合は空文字、不正な場合はエラーメッセージ文字列。
        """
        if not name:
            return "名前を入力してください。"
        if name in {".", ".."}:
            return f"「{name}」は使用できない名前です。"
        if any(ord(ch) < 0x20 for ch in name):
            return "名前に制御文字は使用できません。"
        if any(ch in _INVALID_NAME_CHARS for ch in name):
            return '名前に使用できない文字（\\ / : * ? " < > |）が含まれています。'
        if name.endswith("."):
            return "名前の末尾にドット（.）は使用できません。"
        base_name: str = name.split(".", 1)[0].upper()
        if base_name in _WINDOWS_RESERVED_NAMES:
            return f"「{name}」は Windows の予約名のため使用できません。"
        return ""

    def _render_icon_photo(
        self,
        pattern: tuple[str, ...],
        color: str,
    ) -> tk.PhotoImage:
        """
        Summary:
            ビットマップパターン定数から指定色の 16x16 透過 PhotoImage を生成します。
        Args:
            pattern: tuple[str, ...] - 16文字×16行のビットマップパターン（"#" が描画、"." が透過）。
            color: str - 描画ピクセルのカラーコードまたは色名。
        Returns:
            tk.PhotoImage - 生成された 16x16 アイコン画像。
        """
        photo: tk.PhotoImage = tk.PhotoImage(master=self, width=16, height=16)
        for row_idx, row_pattern in enumerate(pattern):
            for col_idx, cell in enumerate(row_pattern):
                if cell == "#":
                    photo.put(color, to=(col_idx, row_idx))
        return photo

    def _rebuild_context_menu(self) -> None:
        """
        Summary:
            file_operations 設定に応じて右クリックコンテキストメニュー項目を再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.mnu_context.delete(0, tk.END)
        if self._enable_file_operations:
            self.mnu_context.add_command(
                label=_MENU_NEW_FILE,
                command=self._on_new_file_click,
            )
            self.mnu_context.add_command(
                label=_MENU_NEW_FOLDER,
                command=self._on_new_folder_click,
            )
            self.mnu_context.add_separator()
            self.mnu_context.add_command(
                label=_MENU_RENAME,
                command=self._on_f2_key_press,
            )
            self.mnu_context.add_command(
                label=_MENU_DELETE,
                command=self._on_delete_key_press,
            )
            self.mnu_context.add_separator()
        self.mnu_context.add_command(
            label=_MENU_OPEN_EXPLORER,
            command=self._on_open_explorer_click,
        )

    def _update_toolbar_visibility(self) -> None:
        """
        Summary:
            検索コントロール・ファイル操作ボタン・ツールバー全体の表示状態を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._enable_search:
            self._frm_search_controls.grid()
        else:
            self._frm_search_controls.grid_remove()
        if self._enable_file_operations:
            self._frm_file_ops_controls.grid()
        else:
            self._frm_file_ops_controls.grid_remove()
        # 両方とも無効なときのみツールバー行全体を畳み、ツリー表示領域を広げる
        if self._enable_search or self._enable_file_operations:
            self._frm_toolbar.grid()
        else:
            self._frm_toolbar.grid_remove()

    def _apply_search(self) -> None:
        """
        Summary:
            現在の検索キーワードと検索対象区分をツリー表示へ反映または解除します。
        Description:
            空トークン遷移時は退避しておいた通常ツリーの展開・選択状態を復元し、
            非空トークン遷移時は初回のみ通常ツリー状態を退避してからフィルタツリーを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        new_tokens: tuple[str, ...] = tuple(self._var_search_query.get().lower().split())
        new_target: FwsDirectorySearchTargetEnum = self.get_search_target()
        if not new_tokens:
            if not self._active_search_tokens:
                return
            # 検索解除時は退避しておいた通常ツリーの展開・選択状態を復元する
            open_paths: list[str] = self._pre_search_open_paths
            selected_path: str = self._pre_search_selected_path
            self._active_search_tokens = ()
            self._pre_search_open_paths = []
            self._pre_search_selected_path = ""
            self._has_saved_pre_search_state = False
            self._cancel_inline_edit()
            self._is_rebuilding = True
            try:
                self._rebuild_tree(
                    preserve_state=False,
                    restore_open_paths=open_paths,
                    restore_selected_path=selected_path,
                )
            finally:
                self._is_rebuilding = False
            return

        if (new_tokens, new_target) == (
            self._active_search_tokens,
            self._active_search_target,
        ):
            return

        # 連続絞り込み中は上書きせず、最初に検索へ入った時点の通常ツリー状態のみ保持する
        if not self._has_saved_pre_search_state:
            self._pre_search_open_paths = self._collect_open_paths("")
            self._pre_search_selected_path = self.get_selected_path()
            self._has_saved_pre_search_state = True
        self._active_search_tokens = new_tokens
        self._active_search_target = new_target
        self._cancel_inline_edit()
        self._is_rebuilding = True
        try:
            self._rebuild_tree(preserve_state=False)
        finally:
            self._is_rebuilding = False

    def _restore_tree_state(
        self,
        root_iid: str,
        open_paths: list[str],
        selected_path: str,
    ) -> None:
        """
        Summary:
            再構築後のツリーへ展開・選択状態を復元します。
        Args:
            root_iid: str - ルートノードの iid。
            open_paths: list[str] - 復元対象の展開済みノード iid 一覧。
            selected_path: str - 復元対象の選択ノード iid。
        Returns:
            None - 戻り値なし。
        """
        # 親階層から順にロード・展開することでネストした展開状態を正しく復元する
        for open_path in sorted(open_paths, key=self._extract_path_depth):
            if open_path == root_iid:
                continue
            if not self.trv_directory.exists(open_path):
                continue
            target_path: Path = Path(open_path)
            if not target_path.is_dir():
                continue
            children: tuple[str, ...] = self.trv_directory.get_children(open_path)
            if len(children) == 1 and children[0].startswith(_DUMMY_NODE_PREFIX):
                self._populate_dir_node(open_path, target_path)
            self.trv_directory.item(open_path, open=True)

        if selected_path and self.trv_directory.exists(selected_path):
            self.trv_directory.selection_set(selected_path)
            self.trv_directory.focus(selected_path)
            self.trv_directory.see(selected_path)

    def _scan_filtered_dir(
        self,
        dir_path: Path,
        rel_prefix: str,
        tokens: tuple[str, ...],
        target: FwsDirectorySearchTargetEnum,
    ) -> list[tuple[Path, str, bool, bool, list[Any]]]:
        """
        Summary:
            検索トークンおよび対象区分に一致するノード一覧を再帰収集します。
        Description:
            相対パス（"/" 区切り・小文字化）に対して全トークンの部分一致 AND 判定を行います。
            フォルダ自身が一致した場合は配下を再帰せず折りたたみノードとして返し、
            未一致フォルダは子孫に一致がある場合のみ展開状態の祖先ノードとして返します。
        Args:
            dir_path: Path - 走査対象のディレクトリパス。
            rel_prefix: str - ルートからの相対パス接頭辞（ルート直下は空文字）。
            tokens: tuple[str, ...] - 小文字化済み検索トークン列。
            target: FwsDirectorySearchTargetEnum - 検索対象区分。
        Returns:
            list[tuple[Path, str, bool, bool, list[Any]]] - (パス, 表示名, is_dir, is_open, 子ノード一覧) のリスト。
        """
        results: list[tuple[Path, str, bool, bool, list[Any]]] = []
        dirs, files = self._list_visible_entries(dir_path)

        for dir_entry in dirs:
            child_path: Path = Path(dir_entry.path)
            child_rel: str = f"{rel_prefix}/{dir_entry.name}" if rel_prefix else dir_entry.name
            child_rel_lower: str = child_rel.lower()
            dir_matches: bool = (
                target != FwsDirectorySearchTargetEnum.FILE
                and all(token in child_rel_lower for token in tokens)
            )
            if dir_matches:
                # 一致フォルダは展開時に中身全件を遅延ロードさせるため配下を再帰走査しない
                results.append((child_path, dir_entry.name, True, False, []))
            else:
                child_nodes: list[tuple[Path, str, bool, bool, list[Any]]] = (
                    self._scan_filtered_dir(child_path, child_rel, tokens, target)
                )
                if child_nodes:
                    results.append((child_path, dir_entry.name, True, True, child_nodes))

        if target != FwsDirectorySearchTargetEnum.FOLDER:
            for file_entry in files:
                child_rel = (
                    f"{rel_prefix}/{file_entry.name}" if rel_prefix else file_entry.name
                )
                child_rel_lower = child_rel.lower()
                if all(token in child_rel_lower for token in tokens):
                    results.append((Path(file_entry.path), file_entry.name, False, False, []))

        return results

    def _insert_filtered_nodes(
        self,
        parent_iid: str,
        nodes: list[tuple[Path, str, bool, bool, list[Any]]],
    ) -> None:
        """
        Summary:
            _scan_filtered_dir() が収集したフィルタ済みノード群を Treeview へ挿入します。
        Args:
            parent_iid: str - 挿入先の親ノード iid。
            nodes: list[tuple[Path, str, bool, bool, list[Any]]] - 挿入対象ノード群。
        Returns:
            None - 戻り値なし。
        """
        for node_path, node_name, is_dir, is_open, child_nodes in nodes:
            node_iid: str = str(node_path)
            self.trv_directory.insert(
                parent_iid,
                tk.END,
                iid=node_iid,
                text=node_name,
                open=is_open,
            )
            if child_nodes:
                self._insert_filtered_nodes(node_iid, child_nodes)
            elif is_dir and self._has_visible_child(node_path):
                # 一致フォルダ（未展開）へダミー子ノードを付与し、展開時に通常ロードさせる
                self.trv_directory.insert(
                    node_iid,
                    tk.END,
                    iid=f"{_DUMMY_NODE_PREFIX}{node_iid}",
                    text="",
                )

    def _rebuild_tree(
        self,
        preserve_state: bool,
        restore_open_paths: list[str] | None = None,
        restore_selected_path: str = "",
    ) -> None:
        """
        Summary:
            Treeview のノードを全消去し、ルートディレクトリから再構築します。
        Args:
            preserve_state: bool - 再構築前の展開・選択状態を退避して復元する場合は True。
            restore_open_paths: list[str] | None - preserve_state=False 時に明示復元する展開ノード iid 一覧。
            restore_selected_path: str - preserve_state=False 時に明示復元する選択ノード iid。
        Returns:
            None - 戻り値なし。
        """
        open_paths: list[str] = []
        selected_path: str = ""
        if preserve_state:
            open_paths = self._collect_open_paths("")
            selected_path = self.get_selected_path()
        elif restore_open_paths is not None:
            open_paths = restore_open_paths
            selected_path = restore_selected_path

        fws_gui_util_widget.clear_treeview(self.trv_directory)
        if not self._root_dir:
            return
        root_path: Path = Path(self._root_dir)
        if not root_path.is_dir():
            return

        root_iid: str = str(root_path)
        self.trv_directory.insert(
            "",
            tk.END,
            iid=root_iid,
            text=root_path.name or root_iid,
            open=True,
        )
        if self._active_search_tokens:
            filtered_nodes: list[tuple[Path, str, bool, bool, list[Any]]] = (
                self._scan_filtered_dir(
                    root_path,
                    "",
                    self._active_search_tokens,
                    self._active_search_target,
                )
            )
            self._insert_filtered_nodes(root_iid, filtered_nodes)
        else:
            self._populate_dir_node(root_iid, root_path)

        if preserve_state or restore_open_paths is not None:
            self._restore_tree_state(root_iid, open_paths, selected_path)

        if self._enable_row_stripe:
            self._apply_row_stripes()

    def _apply_row_stripes(
        self,
        parent_iid: str = "",
        row_index: int = 0,
        opening_iid: str = "",
        closing_iid: str = "",
    ) -> int:
        """
        Summary:
            ルートから可視ノードを表示順（深さ優先）で再帰走査し、交互背景色タグを割り当てます。
        Description:
            fws_gui_util_style が全 ttk.Treeview に設定する "odd" / "even" タグを利用し、
            特殊ノードを除外した可視行へ先頭から交互にタグを適用します。
        Args:
            parent_iid: str - 走査開始する親ノード iid（ルートは空文字）。既定値は空文字。
            row_index: int - 次に割り当てる可視行の 0 始まりインデックス。既定値は 0。
            opening_iid: str - 展開中のため子階層を可視扱いにするノード iid。既定値は空文字。
            closing_iid: str - 折りたたみ中のため子階層を非可視扱いにするノード iid。既定値は空文字。
        Returns:
            int - 走査終了後の次の可視行インデックス。
        """
        for child_iid in self.trv_directory.get_children(parent_iid):
            if self._is_special_iid(child_iid):
                continue
            # 1始まり行番号の奇数行（1, 3, 5...行目）へ stripe_odd_bg、偶数行（2, 4, 6...行目）へ stripe_even_bg を対応付ける
            tag: str = "odd" if row_index % 2 == 0 else "even"
            self.trv_directory.item(child_iid, tags=(tag,))
            row_index += 1
            # Tk 8.6 の OpenItem は <<TreeviewOpen>> 発火後に open=true を設定し、CloseItem は発火前に open=false を設定する（手動イベント発火も含め引数で開閉状態を補う）
            is_open: bool = (child_iid != closing_iid) and (
                bool(self.trv_directory.item(child_iid, "open"))
                or child_iid == opening_iid
            )
            if is_open:
                row_index = self._apply_row_stripes(
                    child_iid,
                    row_index,
                    opening_iid,
                    closing_iid,
                )
        return row_index

    def _clear_row_stripes(self, parent_iid: str = "") -> None:
        """
        Summary:
            折りたたみ配下を含む全実ノードからストライプタグを消去します。
        Args:
            parent_iid: str - 走査開始する親ノード iid（ルートは空文字）。
        Returns:
            None - 戻り値なし。
        """
        for child_iid in self.trv_directory.get_children(parent_iid):
            if self._is_special_iid(child_iid):
                continue
            self.trv_directory.item(child_iid, tags=())
            self._clear_row_stripes(child_iid)

    def _collect_open_paths(self, parent_iid: str) -> list[str]:
        """
        Summary:
            現在展開状態にある実ディレクトリノードの iid 一覧を再帰収集します。
        Args:
            parent_iid: str - 走査開始する親ノード iid（ルートは空文字）。
        Returns:
            list[str] - 展開状態にあるノード iid のリスト。
        """
        open_paths: list[str] = []
        for child_iid in self.trv_directory.get_children(parent_iid):
            if self._is_special_iid(child_iid):
                continue
            if self.trv_directory.item(child_iid, "open"):
                open_paths.append(child_iid)
                open_paths.extend(self._collect_open_paths(child_iid))
        return open_paths

    def _list_visible_entries(
        self,
        dir_path: Path,
    ) -> tuple[list[os.DirEntry[str]], list[os.DirEntry[str]]]:
        """
        Summary:
            指定ディレクトリ直下の可視ディレクトリ・ファイル一覧を名前昇順で取得します。
        Args:
            dir_path: Path - 走査対象ディレクトリパス。
        Returns:
            tuple[list[os.DirEntry[str]], list[os.DirEntry[str]]] - (ディレクトリ群, ファイル群)。
        """
        dirs: list[os.DirEntry[str]] = []
        files: list[os.DirEntry[str]] = []
        try:
            with os.scandir(dir_path) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in self._excluded_dirnames:
                            continue
                        dirs.append(entry)
                    elif entry.is_file(follow_symlinks=False):
                        files.append(entry)
        except OSError:
            return ([], [])

        dirs.sort(key=self._extract_entry_sort_key)
        files.sort(key=self._extract_entry_sort_key)
        return (dirs, files)

    def _has_visible_child(self, dir_path: Path) -> bool:
        """
        Summary:
            指定ディレクトリ直下に可視子要素が1件以上存在するかを早期リターンで判定します。
        Args:
            dir_path: Path - 判定対象ディレクトリパス。
        Returns:
            bool - 可視子要素が1件以上存在する場合は True。
        """
        try:
            with os.scandir(dir_path) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in self._excluded_dirnames:
                            continue
                        return True
                    if entry.is_file(follow_symlinks=False):
                        return True
        except OSError:
            return False
        return False

    def _populate_dir_node(self, parent_iid: str, dir_path: Path) -> None:
        """
        Summary:
            指定ディレクトリノード配下を実エントリで置き換え、子持ちフォルダへダミーを挿入します。
        Args:
            parent_iid: str - 展開対象の親ノード iid。
            dir_path: Path - 対応する実ディレクトリパス。
        Returns:
            None - 戻り値なし。
        """
        existing_children: tuple[str, ...] = self.trv_directory.get_children(parent_iid)
        if existing_children:
            self.trv_directory.delete(*existing_children)

        dirs, files = self._list_visible_entries(dir_path)
        for dir_entry in dirs:
            child_path: Path = Path(dir_entry.path)
            child_iid: str = str(child_path)
            self.trv_directory.insert(
                parent_iid,
                tk.END,
                iid=child_iid,
                text=dir_entry.name,
                open=False,
            )
            # 全階層を先行走査せず、可視子が1件でもあればダミー子ノードのみ挿入して開閉マークを出す
            if self._has_visible_child(child_path):
                self.trv_directory.insert(
                    child_iid,
                    tk.END,
                    iid=f"{_DUMMY_NODE_PREFIX}{child_iid}",
                    text="",
                )

        for file_entry in files:
            child_iid = str(Path(file_entry.path))
            self.trv_directory.insert(
                parent_iid,
                tk.END,
                iid=child_iid,
                text=file_entry.name,
                open=False,
            )

    def _activate_file_path(self, target_path: Path) -> None:
        """
        Summary:
            ファイル起動イベントを送出します。ハンドラ未登録時は OS 既定アプリで開きます。
        Args:
            target_path: Path - 起動対象ファイルパス。
        Returns:
            None - 戻り値なし。
        """
        if fws_gui_wgt_window.has_event_handler(
            self,
            self.EVENT_TRV_DIRECTORY_VIEWER_FILE_DOUBLE_CLICK,
            scope=self._event_scope,
        ):
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_TRV_DIRECTORY_VIEWER_FILE_DOUBLE_CLICK,
                str(target_path),
                scope=self._event_scope,
            )
        else:
            fws_process.open_by_os(target_path)

    def _resolve_target_dir_for_create(self) -> str:
        """
        Summary:
            新規作成先の親ディレクトリを選択状態から解決します。
        Args:
            なし
        Returns:
            str - 作成先ディレクトリパス文字列。解決できない場合は空文字。
        """
        selected_path: str = self.get_selected_path()
        if selected_path:
            target_path: Path = Path(selected_path)
            if target_path.is_dir():
                return str(target_path)
            if target_path.parent.is_dir():
                return str(target_path.parent)
        if self._root_dir and Path(self._root_dir).is_dir():
            return self._root_dir
        return ""

    def _open_inline_editor(
        self,
        target_iid: str,
        mode: str,
        initial_text: str,
        parent_dir: str,
        select_stem_only: bool,
    ) -> None:
        """
        Summary:
            指定ノードの行位置にインライン入力用 ttk.Entry を重ねて配置します。
        Args:
            target_iid: str - 編集対象または仮ノードの iid。
            mode: str - 編集種別（"new_file" / "new_folder" / "rename"）。
            initial_text: str - 入力欄の初期表示文字列。
            parent_dir: str - 作成・変更対象の親ディレクトリパス。
            select_stem_only: bool - True の場合は拡張子を除いたファイル名部分のみ初期選択します。
        Returns:
            None - 戻り値なし。
        """
        self.trv_directory.update_idletasks()
        bbox: tuple[int, int, int, int] | str = self.trv_directory.bbox(target_iid, "#0")
        if isinstance(bbox, tuple):
            x, y, width, height = bbox
        else:
            # 非マップ時など bbox が空になる環境向けのフォールバック矩形
            x, y, width, height = (
                0,
                0,
                max(self.trv_directory.winfo_width(), 160),
                22,
            )

        ent_editor: ttk.Entry = ttk.Entry(self.trv_directory)
        # bbox(iid, "#0") は既にツリー階層のインデント込み座標と幅を返すためそのまま配置する
        ent_editor.place(x=x, y=y, width=width, height=height)
        if initial_text:
            ent_editor.insert(0, initial_text)

        dot_idx: int = initial_text.rfind(".")
        if select_stem_only and dot_idx > 0:
            ent_editor.selection_range(0, dot_idx)
            ent_editor.icursor(dot_idx)
        else:
            ent_editor.selection_range(0, tk.END)
            ent_editor.icursor(tk.END)

        self._ent_active_editor = ent_editor
        self._inline_edit_mode = mode
        self._inline_edit_target_iid = target_iid
        self._inline_edit_parent_dir = parent_dir

        ent_editor.bind("<Return>", self._on_inline_editor_return)
        ent_editor.bind("<KP_Enter>", self._on_inline_editor_return)
        ent_editor.bind("<Escape>", self._on_inline_editor_escape)
        ent_editor.bind("<FocusOut>", self._on_inline_editor_focus_out)
        ent_editor.focus_set()

    def _start_inline_create(self, mode: str) -> None:
        """
        Summary:
            新規ファイルまたは新規フォルダ作成用のインライン入力を開始します。
        Args:
            mode: str - 作成種別（"new_file" または "new_folder"）。
        Returns:
            None - 戻り値なし。
        """
        if not self._enable_file_operations:
            return
        self._cancel_inline_edit()
        parent_dir: str = self._resolve_target_dir_for_create()
        if not parent_dir or not self.trv_directory.exists(parent_dir):
            return

        children: tuple[str, ...] = self.trv_directory.get_children(parent_dir)
        if len(children) == 1 and children[0].startswith(_DUMMY_NODE_PREFIX):
            self._populate_dir_node(parent_dir, Path(parent_dir))
        self.trv_directory.item(parent_dir, open=True)
        # プログラム展開では <<TreeviewOpen>> が発火しないため、展開直後の可視行へストライプタグを付与する
        if self._enable_row_stripe:
            self._apply_row_stripes()

        placeholder_iid: str = f"{_INLINE_EDIT_NODE_PREFIX}{mode}"
        self.trv_directory.insert(
            parent_dir,
            0,
            iid=placeholder_iid,
            text="",
        )
        self.trv_directory.see(placeholder_iid)
        self._open_inline_editor(
            target_iid=placeholder_iid,
            mode=mode,
            initial_text="",
            parent_dir=parent_dir,
            select_stem_only=False,
        )

    def _start_inline_rename(self) -> None:
        """
        Summary:
            選択中ノードの名前変更（F2）用インライン入力を開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self._enable_file_operations:
            return
        self._cancel_inline_edit()
        target_str: str = self.get_selected_path()
        if not target_str or target_str == self._root_dir:
            return
        target_path: Path = Path(target_str)
        if not target_path.exists():
            return

        self.trv_directory.see(target_str)
        self._open_inline_editor(
            target_iid=target_str,
            mode="rename",
            initial_text=target_path.name,
            parent_dir=str(target_path.parent),
            select_stem_only=target_path.is_file(),
        )

    def _cancel_inline_edit(self) -> None:
        """
        Summary:
            実行中のインライン入力を破棄し、仮ノードがあれば削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 確定処理中のエディタ破棄・refresh() 呼び出しから FocusOut 経由で再入させない
        if self._is_committing_edit:
            return

        ent_editor: ttk.Entry | None = self._ent_active_editor
        target_iid: str = self._inline_edit_target_iid
        self._ent_active_editor = None
        self._inline_edit_mode = ""
        self._inline_edit_target_iid = ""
        self._inline_edit_parent_dir = ""

        if ent_editor is not None:
            ent_editor.destroy()
        if target_iid.startswith(_INLINE_EDIT_NODE_PREFIX) and self.trv_directory.exists(
            target_iid
        ):
            self.trv_directory.delete(target_iid)

    def _commit_inline_edit(self) -> None:
        """
        Summary:
            インライン入力内容を検証し、実ファイル・フォルダの作成または名前変更を確定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_committing_edit or self._ent_active_editor is None:
            return

        self._is_committing_edit = True
        try:
            mode: str = self._inline_edit_mode
            target_iid: str = self._inline_edit_target_iid
            parent_dir: str = self._inline_edit_parent_dir
            new_name: str = self._ent_active_editor.get().strip()
            ent_editor: ttk.Entry = self._ent_active_editor

            # 警告ダイアログ表示中のフォーカス喪失で二重確定・再入しないよう先にエディタと仮ノードを破棄する
            self._ent_active_editor = None
            self._inline_edit_mode = ""
            self._inline_edit_target_iid = ""
            self._inline_edit_parent_dir = ""
            ent_editor.destroy()
            if target_iid.startswith(
                _INLINE_EDIT_NODE_PREFIX
            ) and self.trv_directory.exists(target_iid):
                self.trv_directory.delete(target_iid)

            if mode == "rename" and new_name == Path(target_iid).name:
                self.trv_directory.focus_set()
                return

            err_msg: str = self._validate_entry_name(new_name)
            if err_msg:
                fws_gui_util_dialog.show_warning("入力エラー", err_msg, parent=self)
                return

            old_path: Path | None = None
            dest_path: Path
            if mode == "rename":
                old_path = Path(target_iid)
                dest_path = old_path.parent / new_name
                # Windows の大文字・小文字のみの変更は同名重複とみなさない
                if (
                    dest_path.exists()
                    and dest_path.name.lower() != old_path.name.lower()
                ):
                    fws_gui_util_dialog.show_warning(
                        "入力エラー",
                        f"同名のファイルまたはフォルダが既に存在します。\n\n{new_name}",
                        parent=self,
                    )
                    return
            else:
                dest_path = Path(parent_dir) / new_name
                if dest_path.exists():
                    fws_gui_util_dialog.show_warning(
                        "入力エラー",
                        f"同名のファイルまたはフォルダが既に存在します。\n\n{new_name}",
                        parent=self,
                    )
                    return

            try:
                if mode == "new_file":
                    dest_path.touch(exist_ok=False)
                elif mode == "new_folder":
                    dest_path.mkdir(parents=False, exist_ok=False)
                elif mode == "rename" and old_path is not None:
                    old_path.rename(dest_path)
            except OSError as exc:
                fws_gui_util_dialog.show_error(
                    "操作エラー",
                    f"操作に失敗しました。\n{exc}",
                    parent=self,
                )
                return

            # _is_committing_edit=True 保護下のため refresh() 冒頭の _cancel_inline_edit() は安全にスキップされる
            self.refresh(preserve_state=True)
            dest_str: str = str(dest_path.resolve())
            if self.trv_directory.exists(dest_str):
                self.trv_directory.selection_set(dest_str)
                self.trv_directory.focus(dest_str)
                self.trv_directory.see(dest_str)
            self.trv_directory.focus_set()

            if mode == "rename" and old_path is not None:
                fws_gui_wgt_window.emit_event(
                    self,
                    self.EVENT_TRV_DIRECTORY_VIEWER_RENAME,
                    str(old_path),
                    dest_str,
                    scope=self._event_scope,
                )
            else:
                fws_gui_wgt_window.emit_event(
                    self,
                    self.EVENT_TRV_DIRECTORY_VIEWER_CREATE,
                    dest_str,
                    scope=self._event_scope,
                )
        finally:
            self._is_committing_edit = False

    def _delete_selected_item(self) -> None:
        """
        Summary:
            選択中のファイルまたはフォルダを確認ダイアログ後に削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self._enable_file_operations:
            return
        self._cancel_inline_edit()
        target_str: str = self.get_selected_path()
        if not target_str or target_str == self._root_dir:
            return
        target_path: Path = Path(target_str)
        if not target_path.exists():
            return

        is_real_dir: bool = target_path.is_dir() and not target_path.is_symlink()
        if is_real_dir:
            message: str = (
                f"次のフォルダ（配下の全内容を含む）を削除しますか？\n\n{target_path.name}"
            )
        else:
            message = f"次のファイルを削除しますか？\n\n{target_path.name}"

        if not fws_gui_util_dialog.ask_yes_no("削除の確認", message, parent=self):
            return

        parent_str: str = str(target_path.parent)
        try:
            if is_real_dir:
                shutil.rmtree(target_path)
            else:
                target_path.unlink()
        except OSError as exc:
            fws_gui_util_dialog.show_error(
                "削除エラー",
                f"削除に失敗しました。\n{exc}",
                parent=self,
            )
            return

        self.refresh(preserve_state=True)
        if self.trv_directory.exists(parent_str):
            self.trv_directory.selection_set(parent_str)
            self.trv_directory.focus(parent_str)
            self.trv_directory.see(parent_str)
        self.trv_directory.focus_set()

        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_DIRECTORY_VIEWER_DELETE,
            target_str,
            scope=self._event_scope,
        )

    def _on_search_query_change(self, _name: str, _index: str, _mode: str) -> None:
        """
        Summary:
            検索キーワード変更時にデバウンス実行を予約します。
        Args:
            _name: str - Tkinter 変数名（未使用）。
            _index: str - 配列インデックス（未使用）。
            _mode: str - trace モード（未使用）。
        Returns:
            None - 戻り値なし。
        """
        # set_root_dir / set_search_query / clear_search によるプログラム更新時は遅延実行させない
        if self._suppress_search_trace:
            return
        self._fws_debouncer_search_obj.trigger()

    def _on_search_return_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            検索欄での Enter キー押下時にデバウンスを待たず即座に検索を実行します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播抑止用の "break"。
        """
        self._fws_debouncer_search_obj.cancel()
        self._apply_search()
        return "break"

    def _on_search_escape_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            検索欄での Escape キー押下時に検索条件をクリアします。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播抑止用の "break"。
        """
        self.clear_search()
        return "break"

    def _on_clear_search_click(self) -> None:
        """
        Summary:
            検索クリアボタン押下時に検索条件をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.clear_search()

    def _on_search_target_select(self, _event: Any = None) -> None:
        """
        Summary:
            検索対象コンボボックス選択時に選択ハイライトを解除し、必要に応じて即時再検索します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self.cmb_search_target.selection_clear()
        self._fws_debouncer_search_obj.cancel()
        if self._active_search_tokens or self._var_search_query.get():
            self._apply_search()

    def _on_new_file_click(self) -> None:
        """
        Summary:
            新規ファイル作成操作（ツールバー／右クリックメニュー）を受け付けます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._start_inline_create("new_file")

    def _on_new_folder_click(self) -> None:
        """
        Summary:
            新規フォルダ作成操作（ツールバー／右クリックメニュー）を受け付けます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._start_inline_create("new_folder")

    def _on_refresh_click(self) -> None:
        """
        Summary:
            ツールバー更新ボタン押下時に状態保持リフレッシュを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.refresh(preserve_state=True)

    def _on_tree_open(self, _event: Any = None) -> None:
        """
        Summary:
            ディレクトリノード展開時にダミー子ノードを実エントリへ置換します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_rebuilding:
            return
        iid: str = self.trv_directory.focus()
        if not iid or self._is_special_iid(iid):
            return
        children: tuple[str, ...] = self.trv_directory.get_children(iid)
        if len(children) == 1 and children[0].startswith(_DUMMY_NODE_PREFIX):
            dir_path: Path = Path(iid)
            if dir_path.is_dir():
                self._populate_dir_node(iid, dir_path)
        if self._enable_row_stripe:
            self._apply_row_stripes(opening_iid=iid)

    def _on_tree_close(self, _event: Any = None) -> None:
        """
        Summary:
            ディレクトリノード折りたたみ時に可視行の交互背景色を再計算します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_rebuilding or not self._enable_row_stripe:
            return
        iid: str = self.trv_directory.focus()
        if not iid or self._is_special_iid(iid):
            return
        self._apply_row_stripes(closing_iid=iid)

    def _on_tree_select(self, _event: Any = None) -> None:
        """
        Summary:
            ノード選択イベントを上位ハンドラへ中継します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_rebuilding:
            return
        selected_path: str = self.get_selected_path()
        if not selected_path:
            return
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_TRV_DIRECTORY_VIEWER_SELECT,
            selected_path,
            scope=self._event_scope,
        )

    def _on_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            ファイル行ダブルクリック時にハンドラ通知または OS 関連付け起動を行います。
        Description:
            空行および特殊ノードは無視し、ディレクトリ行は Treeview 標準の開閉動作を通すため
            "break" を返さずに終了します。
        Args:
            event: tk.Event - Tkinter ダブルクリックイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        iid: str = self.trv_directory.identify_row(event.y)
        if not iid or self._is_special_iid(iid):
            return
        target_path: Path = Path(iid)
        # ディレクトリ行は標準の開閉動作を妨げないよう "break" を返さずに抜ける
        if not target_path.is_file():
            return
        self._activate_file_path(target_path)

    def _on_right_click(self, event: tk.Event) -> None:
        """
        Summary:
            右クリック位置のノードを選択してコンテキストメニューを表示します。
        Args:
            event: tk.Event - Tkinter 右クリックイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._cancel_inline_edit()
        iid: str = self.trv_directory.identify_row(event.y)
        if not iid or self._is_special_iid(iid):
            return
        self.trv_directory.selection_set(iid)
        self.trv_directory.focus(iid)
        self._context_target_path = iid
        if self._enable_file_operations:
            is_root: bool = iid == self._root_dir
            item_state: str = "disabled" if is_root else "normal"
            self.mnu_context.entryconfigure(_MENU_RENAME, state=item_state)
            self.mnu_context.entryconfigure(_MENU_DELETE, state=item_state)
        try:
            self.mnu_context.tk_popup(event.x_root, event.y_root)
        finally:
            self.mnu_context.grab_release()

    def _on_return_key_press(self, _event: Any = None) -> str | None:
        """
        Summary:
            Enter キー押下時にファイル起動またはフォルダの開閉トグルを行います。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str | None - 処理した場合は "break"、未選択等の場合は None。
        """
        selected_path: str = self.get_selected_path()
        if not selected_path:
            return None
        target_path: Path = Path(selected_path)
        if target_path.is_file():
            self._activate_file_path(target_path)
            return "break"
        if target_path.is_dir():
            is_open: bool = bool(self.trv_directory.item(selected_path, "open"))
            if is_open:
                self.trv_directory.item(selected_path, open=False)
            else:
                children: tuple[str, ...] = self.trv_directory.get_children(selected_path)
                if len(children) == 1 and children[0].startswith(_DUMMY_NODE_PREFIX):
                    self._populate_dir_node(selected_path, target_path)
                self.trv_directory.item(selected_path, open=True)
            if self._enable_row_stripe:
                self._apply_row_stripes()
            return "break"
        return None

    def _on_f2_key_press(self, _event: Any = None) -> str | None:
        """
        Summary:
            F2 キー押下または右クリックメニュー選択時にインライン名前変更を開始します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（メニュー呼び出し時は None）。
        Returns:
            str | None - ファイル操作有効時は "break"、無効時は None。
        """
        if not self._enable_file_operations:
            return None
        self._start_inline_rename()
        return "break"

    def _on_f5_key_press(self, event: tk.Event) -> str | None:
        """
        Summary:
            Control / Alt 非併用の F5 キー押下時にツリーを状態保持リフレッシュします。
        Description:
            閲覧操作のため enable_file_operations の有無に関わらず実行します。
            Control または Alt 修飾キー併用時は親ウィンドウのショートカットへ透過させます。
        Args:
            event: tk.Event - Tkinter キー押下イベントオブジェクト。
        Returns:
            str | None - リフレッシュ実行時は "break"、Control / Alt 併用時は None。
        """
        # Tk では修飾キー未指定の <F5> が <Control-Alt-F5> 等にもマッチするため、
        # Control (0x0004) / Alt (Windows 0x20000) 併用時は親ウィンドウへ透過させる
        if event.state & (0x0004 | 0x20000):
            return None
        self.refresh(preserve_state=True)
        return "break"

    def _on_delete_key_press(self, _event: Any = None) -> str | None:
        """
        Summary:
            Delete キー押下または右クリックメニュー選択時に削除処理を開始します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（メニュー呼び出し時は None）。
        Returns:
            str | None - ファイル操作有効時は "break"、無効時は None。
        """
        if not self._enable_file_operations:
            return None
        self._delete_selected_item()
        return "break"

    def _on_mouse_wheel(self, _event: Any = None) -> None:
        """
        Summary:
            インライン編集中のマウスホイールスクロール時に編集をキャンセルして位置ズレを防ぎます。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if self._ent_active_editor is not None:
            self._cancel_inline_edit()

    def _on_inline_editor_return(self, _event: Any = None) -> str:
        """
        Summary:
            インラインエディタで Enter キー押下時に入力内容を確定します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        self._commit_inline_edit()
        return "break"

    def _on_inline_editor_escape(self, _event: Any = None) -> str:
        """
        Summary:
            インラインエディタで Escape キー押下時に編集をキャンセルしフォーカスを戻します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str - イベント伝播を停止する "break"。
        """
        self._cancel_inline_edit()
        self.trv_directory.focus_set()
        return "break"

    def _on_inline_editor_focus_out(self, _event: Any = None) -> None:
        """
        Summary:
            インラインエディタからフォーカスが外れた際に編集をキャンセルします。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._cancel_inline_edit()

    def _on_open_explorer_click(self) -> None:
        """
        Summary:
            コンテキストメニュー「エクスプローラで開く」押下時の通知または標準起動を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        target_path: str = self._context_target_path
        if not target_path:
            return
        if fws_gui_wgt_window.has_event_handler(
            self,
            self.EVENT_MNU_DIRECTORY_VIEWER_OPEN_EXPLORER_CLICK,
            scope=self._event_scope,
        ):
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_MNU_DIRECTORY_VIEWER_OPEN_EXPLORER_CLICK,
                target_path,
                scope=self._event_scope,
            )
        else:
            fws_process.open_in_explorer(target_path)
    #endregion
#endregion
