"""
Summary:
    指定フォルダ内ファイル一覧表示コンポーネントモジュール。
Description:
    ttk.Frame を継承し、内部に tk.Listbox と縦・横 ttk.Scrollbar を配置して、
    指定フォルダ直下の通常ファイルのみをファイル名単一列で一覧表示し、
    行のダブルクリックで @on_event ハンドラ通知（未登録時は OS標準アプリケーション起動）を行う
    シンプルな汎用ウィジェットを提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsFolderFileList(ttk.Frame):
    """
    Summary:
        指定フォルダ直下のファイル名一覧表示・ダブルクリック起動ウィジェットクラス。
    Description:
        階層表示や親フォルダ列を持たず、指定されたフォルダ直下のファイルのみをファイル名で一覧表示します。
        縦横スクロールバーを備え、リスト項目のダブルクリック時に親ウィンドウへ
        EVENT_LST_FOLDER_FILE_DOUBLE_CLICK ハンドラが登録されていれば emit_event() で通知し、
        未登録時は OS関連付けアプリケーション（fws_process.open_by_os）を起動します。
    Example:
        fws_folder_file_list_obj = FwsFolderFileList(parent_frame, folder_path="C:/work/docs")
        fws_folder_file_list_obj.get_file_names()
        # -> ['manual.pdf', 'readme.txt']
    """

    EVENT_LST_FOLDER_FILE_DOUBLE_CLICK: str = "lst_folder_file_double_click"
    """str - ファイル行ダブルクリック時に送出するイベント名"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        folder_path: str = "",
        height: int = 3,
        ignore_prefixes: tuple[str, ...] = ("~$",),
        event_scope: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            内部の Listbox および縦・横スクロールバーを構築・交差配置し、
            ダブルクリックイベントバインド、テーマ適用、および初期フォルダ読み込みを行います。
        Args:
            parent: Any - 親ウィジェット。
            folder_path: str - 表示対象のフォルダパス（デフォルト ""）。
            height: int - Listbox の表示行数（デフォルト 3）。
            ignore_prefixes: tuple[str, ...] - 除外するファイル名先頭プレフィックス群（デフォルト ("~$",)）。
            event_scope: str - 同一イベントを役割別に振り分けるスコープ名（デフォルト ""）。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_folder_file_list_obj = FwsFolderFileList(parent_frame, folder_path="C:/work/docs", height=5)
            # -> <FwsFolderFileList object>
        """
        super().__init__(parent, **kwargs)
        self._folder_path: str = ""
        """str - 現在対象としているフォルダパス"""
        self._ignore_prefixes: tuple[str, ...] = tuple(ignore_prefixes)
        """tuple[str, ...] - 一覧から除外するファイル名先頭プレフィックス群"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与するスコープ名"""
        self._file_paths: list[str] = []
        """list[str] - Listbox 各行に対応する実ファイルパスリスト"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""

        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.lst_files: tk.Listbox = tk.Listbox(
            self,
            height=height,
            selectmode=tk.SINGLE,
            # 別ウィジェットへフォーカスが移っても選択状態を保持する
            exportselection=False,
        )
        """tk.Listbox - ファイル名一覧表示用リストボックス"""
        self.lst_files.grid(row=0, column=0, sticky=tk.NSEW)

        self.scb_v: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 垂直スクロールバー"""
        self.scb_h: ttk.Scrollbar | None
        """ttk.Scrollbar | None - 水平スクロールバー"""
        self.scb_v, self.scb_h = fws_gui_util_widget.attach_scrollbars(
            self,
            self.lst_files,
            enable_vertical=True,
            enable_horizontal=True,
        )

        self.lst_files.bind("<Double-1>", self._on_double_click)
        fws_gui_util_style.apply_widget_theme(self)
        self.set_folder_path(folder_path)
    #endregion

    #region Public Methods
    def set_folder_path(self, folder_path: str) -> None:
        """
        Summary:
            表示対象のフォルダパスを設定し、直下のファイル一覧を更新します。
        Description:
            指定フォルダ直下の通常ファイルのみをファイル名昇順で収集し、
            ファイル名のみを Listbox へ反映します。フォルダが存在しない場合は空一覧にします。
        Args:
            folder_path: str - 表示対象のフォルダパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_folder_file_list_obj.set_folder_path("C:/work/docs")
            fws_folder_file_list_obj.get_file_names()
            # -> ['manual.pdf', 'readme.txt']
        """
        self._folder_path = folder_path.strip()
        self.refresh()

    def refresh(self) -> None:
        """
        Summary:
            現在設定されているフォルダパスを再走査してファイル名一覧を更新します。
        Description:
            非活性状態（disabled）中であっても一時的に normal へ戻してリスト内容を更新した後に
            元の state へ復帰します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_folder_file_list_obj.refresh()
            fws_folder_file_list_obj.get_file_names()
            # -> ['manual.pdf', 'readme.txt']
        """
        entries: list[Path] = self._collect_folder_files(self._folder_path)
        self._file_paths = [str(entry) for entry in entries]

        # disabled状態のままでは項目更新を受け付けないため、一時的にnormalへ戻してから再反映する
        self.lst_files.configure(state="normal")
        self.lst_files.delete(0, tk.END)
        for entry in entries:
            self.lst_files.insert(tk.END, entry.name)
        if self._is_disabled:
            self.lst_files.configure(state="disabled")

    def get_file_names(self) -> list[str]:
        """
        Summary:
            現在表示中のファイル名リストを取得します。
        Args:
            なし
        Returns:
            list[str] - 表示中ファイル名文字列のリスト。
        Example:
            file_names = fws_folder_file_list_obj.get_file_names()
            # -> ['manual.pdf', 'readme.txt']
        """
        return [str(item) for item in self.lst_files.get(0, tk.END)]

    def get_file_paths(self) -> list[str]:
        """
        Summary:
            現在一覧に保持している実ファイルパスのリストを取得します。
        Args:
            なし
        Returns:
            list[str] - 実ファイルパス文字列のリスト。
        Example:
            file_paths = fws_folder_file_list_obj.get_file_paths()
            # -> ['C:\\work\\docs\\manual.pdf', 'C:\\work\\docs\\readme.txt']
        """
        return list(self._file_paths)

    def get_selected_file_path(self) -> str | None:
        """
        Summary:
            現在リストボックスで選択されているファイルの実パスを取得します。
        Description:
            Listbox の現在選択インデックスに対応する実ファイルパスを返却します。
            未選択状態またはインデックス範囲外の場合は None を返します。
        Args:
            なし
        Returns:
            str | None - 選択中ファイルの実パス文字列。未選択時は None。
        Example:
            selected_path = fws_folder_file_list_obj.get_selected_file_path()
            # -> 'C:\\work\\docs\\manual.pdf'
        """
        selection: tuple[int, ...] = self.lst_files.curselection()
        if not selection:
            return None
        index: int = selection[0]
        if 0 <= index < len(self._file_paths):
            return self._file_paths[index]
        return None

    def set_disabled(self, is_disabled: bool) -> None:
        """
        Summary:
            ファイル一覧の活性/非活性状態を切り替えます。
        Description:
            内部フラグおよび Listbox の state（disabled / normal）を更新し、
            非活性時はダブルクリックによるファイル起動を抑止します。
        Args:
            is_disabled: bool - 非活性にする場合は True、活性にする場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_folder_file_list_obj.set_disabled(True)
            fws_folder_file_list_obj.lst_files.cget("state")
            # -> 'disabled'
        """
        self._is_disabled = bool(is_disabled)
        self.lst_files.configure(state="disabled" if self._is_disabled else "normal")
    #endregion

    #region Private Methods
    @staticmethod
    def _extract_sort_key(path_obj: Path) -> str:
        """
        Summary:
            ファイルパスから大文字小文字を無視したソートキーを抽出します。
        Description:
            OS間のソート差異を抑えるため、ファイル名文字列を小文字化して返却します。
        Args:
            path_obj: Path - ソート対象のファイルパスオブジェクト。
        Returns:
            str - 小文字化されたファイル名文字列。
        """
        return path_obj.name.lower()

    def _collect_folder_files(self, folder_path: str) -> list[Path]:
        """
        Summary:
            指定フォルダ直下の通常ファイルをファイル名昇順で収集します。
        Description:
            サブディレクトリは走査せず、folder_path 直下に存在する通常ファイルのうち
            ignore_prefixes に一致しないもののみを抽出して大文字小文字無視の名前昇順で返却します。
        Args:
            folder_path: str - 走査対象のフォルダパス。
        Returns:
            list[Path] - 抽出・ソート済みのファイル Path オブジェクトリスト。
        """
        if not folder_path:
            return []
        dir_obj: Path = Path(folder_path)
        if not dir_obj.is_dir():
            return []
        # サブディレクトリは辿らず、対象フォルダ直下の通常ファイル（除外プレフィックス以外）のみ収集する
        entries: list[Path] = [
            entry
            for entry in dir_obj.iterdir()
            if entry.is_file() and not any(entry.name.startswith(prefix) for prefix in self._ignore_prefixes)
        ]

        # OS間のソート差異を抑えるため大文字小文字を無視したファイル名昇順に揃える
        entries.sort(key=self._extract_sort_key)
        return entries

    def _on_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            リスト行ダブルクリック時にイベント通知または OS関連付け起動を行います。
        Description:
            非活性状態、空一覧、およびアイテム領域外の余白ダブルクリックを除外し、
            クリック座標が実際に行の描画矩形（bbox）内に含まれる場合のみ処理します。
            最上位ウィンドウに EVENT_LST_FOLDER_FILE_DOUBLE_CLICK ハンドラが登録済みの場合は
            emit_event() で通知し、未登録時は既定の OS標準アプリケーションで起動します。
        Args:
            event: tk.Event - ダブルクリックイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_disabled or not self._file_paths:
            return
        index: int = self.lst_files.nearest(event.y)
        if index < 0 or index >= len(self._file_paths):
            return
        # nearest()は末尾より下の余白クリックでも最終行を返すため、実際の描画矩形内か検証する
        bbox: tuple[int, int, int, int] | None = self.lst_files.bbox(index)
        if bbox is None or not (bbox[1] <= event.y < bbox[1] + bbox[3]):
            return
        file_path: str = self._file_paths[index]
        # 登録済みハンドラを優先し、未登録時のみOS標準アプリケーションで起動する
        if fws_gui_wgt_window.has_event_handler(
            self,
            self.EVENT_LST_FOLDER_FILE_DOUBLE_CLICK,
            scope=self._event_scope,
        ):
            fws_gui_wgt_window.emit_event(
                self,
                self.EVENT_LST_FOLDER_FILE_DOUBLE_CLICK,
                file_path,
                scope=self._event_scope,
            )
        else:
            fws_process.open_by_os(file_path)
    #endregion
#endregion
