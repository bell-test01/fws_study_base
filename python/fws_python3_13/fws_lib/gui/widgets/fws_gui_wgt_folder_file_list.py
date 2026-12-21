"""
Summary:
    指定フォルダ内ファイル一覧表示コンポーネントモジュール。
Description:
    ttk.Frame を継承し、内部に tk.Listbox と縦・横 ttk.Scrollbar を配置して、
    指定フォルダ直下の通常ファイルのみをファイル名単一列で一覧表示し、
    行のダブルクリックでOS標準アプリケーション（または指定コールバック）を起動する
    シンプルな汎用ウィジェットを提供します。
Attachment:
    なし
Version:
    2.6.0.0
"""
#region imports
from collections.abc import Callable
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_style
#endregion


#region classes
class FwsFolderFileList(ttk.Frame):
    """
    Summary:
        指定フォルダ直下のファイル名一覧表示・ダブルクリック起動ウィジェットクラス。
    Description:
        階層表示や親フォルダ列を持たず、指定されたフォルダ直下のファイルのみをファイル名で一覧表示します。
        縦横スクロールバーを備え、リスト項目のダブルクリック時にOS関連付けアプリケーション
        （fws_process.open_by_os）または差し替えられたコールバックへ実ファイルパスを通知します。
    Example:
        fws_folder_file_list_obj = FwsFolderFileList(parent_frame, folder_path="C:/work/docs")
        fws_folder_file_list_obj.get_file_names()
        # -> ['manual.pdf', 'readme.txt']
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        folder_path: str = "",
        height: int = 3,
        ignore_prefixes: tuple[str, ...] = ("~$",),
        on_file_double_click: Callable[[str], None] | None = None,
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
            on_file_double_click: Callable[[str], None] | None - ダブルクリック時コールバック（省略時は OS標準アプリで起動）。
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
        self._file_paths: list[str] = []
        """list[str] - Listbox 各行に対応する実ファイルパスリスト"""
        self._is_disabled: bool = False
        """bool - 非活性状態フラグ"""
        self._on_file_double_click: Callable[[str], None] | None = on_file_double_click
        """Callable[[str], None] | None - ファイルダブルクリック時起動コールバック（None時はOS標準アプリで起動）"""

        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.scb_v: ttk.Scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL)
        """ttk.Scrollbar - 垂直スクロールバー"""
        self.scb_h: ttk.Scrollbar = ttk.Scrollbar(self, orient=tk.HORIZONTAL)
        """ttk.Scrollbar - 水平スクロールバー"""
        self.lst_files: tk.Listbox = tk.Listbox(
            self,
            height=height,
            selectmode=tk.SINGLE,
            # 別ウィジェットへフォーカスが移っても選択状態を保持する
            exportselection=False,
            yscrollcommand=self.scb_v.set,
            xscrollcommand=self.scb_h.set,
        )
        """tk.Listbox - ファイル名一覧表示用リストボックス"""
        self.scb_v.configure(command=self.lst_files.yview)
        self.scb_h.configure(command=self.lst_files.xview)

        self.lst_files.grid(row=0, column=0, sticky=tk.NSEW)
        self.scb_v.grid(row=0, column=1, sticky=tk.NS)
        self.scb_h.grid(row=1, column=0, sticky=tk.EW)

        self.lst_files.bind("<Double-1>", self._on_double_click)
        fws_gui_util_style.apply_widget_theme(self)
        self.set_folder_path(folder_path)
    #endregion

    #region Public Methods
    def set_callbacks(self, on_file_double_click: Callable[[str], None] | None) -> None:
        """
        Summary:
            ファイルダブルクリック時の起動コールバックを設定します。
        Description:
            コールバックが指定された場合はその関数を、None が指定された場合は
            既定の OS関連付け起動（fws_process.open_by_os）を使用します。
        Args:
            on_file_double_click: Callable[[str], None] | None - 実ファイルパスを受け取るコールバック関数。
        Returns:
            None - 戻り値なし。
        Example:
            fws_folder_file_list_obj.set_callbacks(on_open_file)
            # -> None (ダブルクリック時の起動先をカスタムコールバックへ設定)
        """
        self._on_file_double_click = on_file_double_click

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
        try:
            if not dir_obj.is_dir():
                return []
            # サブディレクトリは辿らず、対象フォルダ直下の通常ファイル（除外プレフィックス以外）のみ収集する
            entries: list[Path] = [
                entry
                for entry in dir_obj.iterdir()
                if entry.is_file() and not any(entry.name.startswith(prefix) for prefix in self._ignore_prefixes)
            ]
        except OSError:
            return []

        # OS間のソート差異を抑えるため大文字小文字を無視したファイル名昇順に揃える
        entries.sort(key=self._extract_sort_key)
        return entries

    def _on_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            リスト行ダブルクリック時に該当ファイルの起動コールバックを呼び出します。
        Description:
            非活性状態、空一覧、およびアイテム領域外の余白ダブルクリックを除外し、
            クリック座標が実際に行の描画矩形（bbox）内に含まれる場合のみ対象ファイルパスを通知します。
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
        # 外部コールバック優先、未指定時はOS標準アプリケーションで起動する
        if self._on_file_double_click is not None:
            self._on_file_double_click(file_path)
        else:
            fws_process.open_by_os(file_path)
    #endregion
#endregion
