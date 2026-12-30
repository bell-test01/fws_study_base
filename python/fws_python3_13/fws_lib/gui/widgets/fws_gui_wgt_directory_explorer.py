"""
Summary:
    ルートディレクトリ入力・参照・ツリー表示を一体化した汎用ディレクトリエクスプローラウィジェットモジュール。
Description:
    任意のタイトルラベル、ルートディレクトリ入力欄（ttk.Entry）、参照ボタン（ttk.Button）、
    および遅延展開ロード対応の FwsDirectoryViewer を統合配置します。
    入力確定（Enter / フォーカスアウト）および参照ボタンでのフォルダ選択時に
    パス存在チェック（自動トリムなし）とツリー更新を行い、
    @on_event ハンドラへ結果（root_dir, is_valid）を通知します。
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_directory_viewer
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsDirectoryExplorer(ttk.Frame):
    """
    Summary:
        ルートディレクトリ入力・参照ボタン・ディレクトリツリーを統合した汎用エクスプローラウィジェット。
    Description:
        ルートディレクトリの直接入力（Enter / フォーカスアウト）と参照ダイアログ選択を
        一元管理し、実在フォルダの場合は正規化してツリーを更新、不存在・空文字の場合は
        ツリーを空にした上で EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE イベントを通知します。
        内包する FwsDirectoryViewer は公開属性 fws_directory_viewer_obj 経由で利用できます。
    Example:
        fws_directory_explorer_obj = FwsDirectoryExplorer(
            parent_frame,
            title_text="ルートディレクトリ",
            root_dir="C:/work",
            enable_row_stripe=True,
            enable_file_operations=True,
        )
        # -> <FwsDirectoryExplorer object>
    """

    EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE: str = "ent_directory_explorer_root_change"
    """str - ルートディレクトリ確定・選択時に (root_dir, is_valid) を通知するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title_text: str = "",
        root_dir: str = "",
        dialog_title: str = "フォルダを選択",
        excluded_dirnames: frozenset[str] | set[str] | tuple[str, ...] = frozenset(),
        enable_row_stripe: bool = False,
        enable_file_operations: bool = False,
        enable_search: bool = False,
        enable_sort_header: bool = True,
        confirm_preview_limit: int = 10,
        event_scope: str = "",
        style: str = "TFrame",
        padding: Any = 0,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            ディレクトリエクスプローラを生成し、入力UI・ツリービューア・イベントを初期化します。
        Description:
            title_text 指定時のみ上部にラベルを配置し、ルートディレクトリ入力欄・参照ボタン・
            FwsDirectoryViewer を構築します。初期 root_dir 指定時はイベント通知を発火せずに反映します。
        Args:
            parent: tk.Misc - 配置先の親ウィジェット。
            title_text: str - 上部に表示するタイトルラベル文言。空文字の場合はラベルを配置しない。既定値は空文字。
            root_dir: str - 初期表示するルートディレクトリパス。既定値は空文字。
            dialog_title: str - 参照ダイアログのタイトル。既定値は "フォルダを選択"。
            excluded_dirnames: frozenset[str] | set[str] | tuple[str, ...] - 除外ディレクトリ名集合。既定値は空集合。
            enable_row_stripe: bool - ツリーの交互背景色（ストライプ表示）有効フラグ。既定値は False。
            enable_file_operations: bool - ツリーのファイル操作機能有効フラグ。既定値は False。
            enable_search: bool - ツリーの検索コントロール有効フラグ。既定値は False。
            enable_sort_header: bool - ツリーの列ヘッダ表示・クリックソート有効フラグ。既定値は True。
            confirm_preview_limit: int - ツリーの複数件削除確認ダイアログに表示する項目名の最大件数。既定値は 10。
            event_scope: str - イベント送出時に付与するスコープ名。既定値は空文字。
            style: str - フレームスタイル名。既定値は "TFrame"。
            padding: Any - フレーム内側余白。既定値は 0。
            **kwargs: Any - ttk.Frame へ透過的に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_explorer_obj = FwsDirectoryExplorer(
                parent_frame,
                title_text="ルートディレクトリ",
                root_dir="C:/work",
            )
            # -> <FwsDirectoryExplorer object>
        """
        super().__init__(parent, style=style, padding=padding, **kwargs)
        self._dialog_title: str = dialog_title
        """str - 参照ダイアログのウィンドウタイトル"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与するスコープ名"""
        self._last_applied_root_dir: str = ""
        """str - 最後に適用・通知したルートディレクトリ文字列"""
        self._var_root_dir: tk.StringVar = tk.StringVar(master=self, value="")
        """tk.StringVar - ルートディレクトリ入力欄のバインド変数"""
        self.ent_root_dir: ttk.Entry
        """ttk.Entry - ルートディレクトリ入力エントリー"""
        self.btn_browse_root: ttk.Button
        """ttk.Button - フォルダ参照ダイアログ起動ボタン"""
        self.fws_directory_viewer_obj: fws_gui_wgt_directory_viewer.FwsDirectoryViewer
        """fws_gui_wgt_directory_viewer.FwsDirectoryViewer - 内包する汎用ディレクトリツリービューア"""

        self._create_widgets(
            title_text=title_text,
            excluded_dirnames=frozenset(excluded_dirnames),
            enable_row_stripe=enable_row_stripe,
            enable_file_operations=enable_file_operations,
            enable_search=enable_search,
            enable_sort_header=enable_sort_header,
            confirm_preview_limit=confirm_preview_limit,
        )
        self._bind_events()
        if root_dir:
            self.set_root_dir(root_dir)

    def _create_widgets(
        self,
        title_text: str,
        excluded_dirnames: frozenset[str],
        enable_row_stripe: bool,
        enable_file_operations: bool,
        enable_search: bool,
        enable_sort_header: bool,
        confirm_preview_limit: int,
    ) -> None:
        """
        Summary:
            任意のタイトルラベル・ルート操作行・ディレクトリツリーを生成して配置します。
        Args:
            title_text: str - 上部に表示するタイトルラベル文言。空文字の場合はラベルを配置しない。
            excluded_dirnames: frozenset[str] - ツリー表示から除外するディレクトリ名集合。
            enable_row_stripe: bool - ツリーの交互背景色（ストライプ表示）有効フラグ。
            enable_file_operations: bool - ツリーのファイル操作機能有効フラグ。
            enable_search: bool - ツリーの検索コントロール有効フラグ。
            enable_sort_header: bool - ツリーの列ヘッダ表示・クリックソート有効フラグ。
            confirm_preview_limit: int - ツリーの複数件削除確認ダイアログに表示する項目名の最大件数。
        Returns:
            None - 戻り値なし。
        """
        next_row: int = 0
        if title_text:
            lbl_title: ttk.Label = ttk.Label(self, text=title_text)
            lbl_title.grid(
                row=next_row,
                column=0,
                columnspan=2,
                sticky=tk.W,
                pady=(0, 4),
            )
            next_row += 1

        self.columnconfigure(0, weight=1)
        # sticky=EW で親幅に合わせて伸縮させ、既定幅(20)による最小幅拡張を防ぐ
        self.ent_root_dir = ttk.Entry(
            self,
            textvariable=self._var_root_dir,
            width=1,
        )
        self.ent_root_dir.grid(row=next_row, column=0, sticky=tk.EW, padx=(0, 4))

        self.btn_browse_root = ttk.Button(self, text="参照")
        self.btn_browse_root.grid(row=next_row, column=1)
        next_row += 1

        self.rowconfigure(next_row, weight=1)
        self.fws_directory_viewer_obj = (
            fws_gui_wgt_directory_viewer.FwsDirectoryViewer(
                self,
                excluded_dirnames=excluded_dirnames,
                enable_row_stripe=enable_row_stripe,
                enable_file_operations=enable_file_operations,
                enable_search=enable_search,
                enable_sort_header=enable_sort_header,
                confirm_preview_limit=confirm_preview_limit,
                event_scope=self._event_scope,
            )
        )
        self.fws_directory_viewer_obj.grid(
            row=next_row,
            column=0,
            columnspan=2,
            sticky=tk.NSEW,
            pady=(8, 0),
        )

    def _bind_events(self) -> None:
        """
        Summary:
            ルートディレクトリ入力欄および参照ボタンの操作イベントを中継メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.ent_root_dir.bind("<Return>", self._on_root_dir_key_press)
        self.ent_root_dir.bind("<KP_Enter>", self._on_root_dir_key_press)
        self.ent_root_dir.bind("<FocusOut>", self._on_root_dir_focus_out)
        self.btn_browse_root.configure(command=self._on_browse_root_click)
    #endregion

    #region Public Methods
    #region Getter / Setter
    def get_root_dir(self) -> str:
        """
        Summary:
            入力欄に表示されているルートディレクトリ文字列をそのまま取得します。
        Description:
            自動トリムを行わず、バインド変数の現在値をそのまま返却します。
        Args:
            なし
        Returns:
            str - ルートディレクトリパス文字列。
        Example:
            root_dir = fws_directory_explorer_obj.get_root_dir()
            # -> 'C:\\work'
        """
        return self._var_root_dir.get()

    def set_root_dir(self, root_dir: str) -> None:
        """
        Summary:
            ルートディレクトリ入力欄と内部ツリーをイベント非通知で更新します。
        Description:
            指定文字列を自動トリムせず評価し、実在フォルダの場合は resolve() 後の文字列を
            入力欄・内部保持値・ツリーへ設定します。
            空文字または不存在パスの場合は入力欄・内部保持値へそのまま設定しつつ、
            内部ツリーは空表示にします。EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE は送出しません。
        Args:
            root_dir: str - 設定するルートディレクトリパス文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_directory_explorer_obj.set_root_dir("C:/work")
            # -> None
        """
        # 空文字のまま Path("").is_dir() を呼ぶとカレントディレクトリ扱いで True になるため先に判定する
        if root_dir and Path(root_dir).is_dir():
            resolved_dir: str = str(Path(root_dir).resolve())
            self._var_root_dir.set(resolved_dir)
            self._last_applied_root_dir = resolved_dir
            self.fws_directory_viewer_obj.set_root_dir(resolved_dir)
        else:
            self._var_root_dir.set(root_dir)
            self._last_applied_root_dir = root_dir
            self.fws_directory_viewer_obj.set_root_dir("")
    #endregion

    def refresh(self, preserve_state: bool = True) -> bool:
        """
        Summary:
            現在の入力欄パスを確認し、実在フォルダであればツリーを最新化します。
        Description:
            入力値を自動トリムせず評価し、実在フォルダかつ内部ツリーのルートと同一であれば
            refresh() で状態保持更新し、異なるルートであれば set_root_dir() で切り替えて True を返します。
            空文字または不存在パスの場合は内部ツリーを空にして False を返します。
        Args:
            preserve_state: bool - 同一ルート再走査時に展開・選択状態を保持する場合は True。既定値は True。
        Returns:
            bool - 有効なディレクトリを更新できた場合は True、不存在または空文字の場合は False。
        Example:
            is_ok = fws_directory_explorer_obj.refresh(preserve_state=True)
            # -> True
        """
        raw_root: str = self.get_root_dir()
        if raw_root and Path(raw_root).is_dir():
            resolved_dir: str = str(Path(raw_root).resolve())
            if resolved_dir == self.fws_directory_viewer_obj.get_root_dir():
                self.fws_directory_viewer_obj.refresh(preserve_state=preserve_state)
            else:
                self.set_root_dir(resolved_dir)
            return True
        self._last_applied_root_dir = raw_root
        self.fws_directory_viewer_obj.set_root_dir("")
        return False
    #endregion

    #region Private Methods
    def _apply_root_input(self, raw_root_dir: str, skip_if_unchanged: bool) -> None:
        """
        Summary:
            入力・選択されたルートパスを検証・反映し、イベントを送出します。
        Args:
            raw_root_dir: str - 適用対象のルートディレクトリ文字列。
            skip_if_unchanged: bool - True の場合、前回適用値と同一であれば更新・通知をスキップする。
        Returns:
            None - 戻り値なし。
        """
        # 空文字のまま Path("").is_dir() を呼ぶとカレントディレクトリ扱いで True になるため先に判定する
        is_valid: bool = bool(raw_root_dir) and Path(raw_root_dir).is_dir()
        normalized_dir: str = (
            str(Path(raw_root_dir).resolve()) if is_valid else raw_root_dir
        )
        # FocusOut 時のみ未変更および実在パスの表記揺れ（末尾スラッシュ差等）をスキップする
        if skip_if_unchanged and normalized_dir == self._last_applied_root_dir:
            return
        self._last_applied_root_dir = normalized_dir
        if is_valid:
            self._var_root_dir.set(normalized_dir)
            self.fws_directory_viewer_obj.set_root_dir(normalized_dir)
        else:
            self.fws_directory_viewer_obj.set_root_dir("")
        fws_gui_wgt_window.emit_event(
            self,
            self.EVENT_ENT_DIRECTORY_EXPLORER_ROOT_CHANGE,
            normalized_dir,
            is_valid,
            scope=self._event_scope,
        )

    def _on_root_dir_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            ルートディレクトリ入力欄での Enter キー押下を処理します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            str - デフォルトイベント伝播抑止用の "break"。
        """
        self._apply_root_input(self.get_root_dir(), skip_if_unchanged=False)
        return "break"

    def _on_root_dir_focus_out(self, _event: Any = None) -> None:
        """
        Summary:
            ルートディレクトリ入力欄のフォーカス喪失を処理します。
        Args:
            _event: Any - Tkinter イベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._apply_root_input(self.get_root_dir(), skip_if_unchanged=True)

    def _on_browse_root_click(self) -> None:
        """
        Summary:
            参照ボタン押下時にフォルダ選択ダイアログを開き、選択結果を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        current_root: str = self.get_root_dir()
        initial_dir: str | None = (
            current_root if current_root and Path(current_root).is_dir() else None
        )
        selected_dir: str = fws_gui_util_dialog.ask_open_dir(
            self._dialog_title,
            initialdir=initial_dir,
            parent=self,
        )
        if not selected_dir:
            return
        self._apply_root_input(selected_dir, skip_if_unchanged=False)
    #endregion
#endregion
