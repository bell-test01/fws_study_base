"""
Summary:
    作業フォルダ選択ダイアログ用ビューモジュール。
Description:
    複数ヒットした作業フォルダ候補一覧から開く対象を選択するモーダルダイアログUIを構築します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
import tkinter as tk
from tkinter import ttk
#endregion

#region classes
class FwsViewChatTemplateWorkFolderSelect(tk.Toplevel):
    """
    Summary:
        作業フォルダ選択ダイアログのビュークラス。
    Description:
        案内メッセージ、縦横スクロールバー付きの候補リストボックス、および開く・キャンセルボタンを備えます。
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Widget,
        folder_paths: list[str],
        title: str = "作業フォルダの選択",
        message: str = "該当する作業フォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親ウィンドウ、候補パスリスト、タイトルおよび案内メッセージを保持し、ウィンドウインスタンスを初期化します。
            画面ウィジェットの生成・配置は build_ui() で行います。
        Args:
            parent: tk.Widget - 親ウィンドウ。
            folder_paths: list[str] - 選択候補となる作業フォルダパスの文字列リスト。
            title: str - ダイアログタイトル文字列。
            message: str - 案内メッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent)
        self._parent: tk.Widget = parent
        """tk.Widget - 親ウィンドウ"""
        self._folder_paths: list[str] = folder_paths
        """list[str] - 選択候補となる作業フォルダパスの文字列リスト"""
        self._title: str = title
        """str - ダイアログタイトル文字列"""
        self._message: str = message
        """str - 案内メッセージ文字列"""

        self.lst_folders: tk.Listbox
        """tk.Listbox - 作業フォルダ候補表示用リストボックス"""
        self.btn_open: ttk.Button
        """ttk.Button - 選択フォルダを開く実行ボタン"""
        self.btn_cancel: ttk.Button
        """ttk.Button - キャンセルボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            ダイアログのUIを構築・配置します。
        Description:
            モーダル設定・タイトル設定を行った上で、ウィジェットを生成・配置し、レイアウト計算を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 親画面追従・モーダル化後にレイアウト計算を確定し、呼出元の中央配置計算を可能にする
        self.transient(self._parent)
        self.grab_set()
        self.title(self._title)

        self._create_widgets(self._folder_paths, self._message)
        self.update_idletasks()
    #endregion

    #region Private Methods
    def _create_widgets(self, folder_paths: list[str], message: str) -> None:
        """
        Summary:
            ウィジェットの生成と配置を行います。
        Description:
            案内メッセージ、縦横スクロールバー付き Listbox、および開く・キャンセルボタンを生成・配置し、
            候補の先頭項目を初期選択状態にします。
        Args:
            folder_paths: list[str] - 選択候補となる作業フォルダパスの文字列リスト。
            message: str - 案内メッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        frm_main: ttk.Frame = ttk.Frame(self, padding=12)
        frm_main.pack(fill=tk.BOTH, expand=True)

        lbl_message: ttk.Label = ttk.Label(
            frm_main,
            text=message,
            justify=tk.LEFT,
        )
        lbl_message.pack(anchor=tk.W, pady=(0, 8))

        frm_list: ttk.Frame = ttk.Frame(frm_main)
        frm_list.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        frm_list.rowconfigure(0, weight=1)
        frm_list.columnconfigure(0, weight=1)

        scb_v: ttk.Scrollbar = ttk.Scrollbar(frm_list, orient=tk.VERTICAL)
        scb_h: ttk.Scrollbar = ttk.Scrollbar(frm_list, orient=tk.HORIZONTAL)
        self.lst_folders = tk.Listbox(
            frm_list,
            selectmode=tk.SINGLE,
            exportselection=False,  # 他ウィジェット操作で選択状態が解除されるのを防止
            yscrollcommand=scb_v.set,
            xscrollcommand=scb_h.set,
        )
        scb_v.configure(command=self.lst_folders.yview)
        scb_h.configure(command=self.lst_folders.xview)

        self.lst_folders.grid(row=0, column=0, sticky=tk.NSEW)
        scb_v.grid(row=0, column=1, sticky=tk.NS)
        scb_h.grid(row=1, column=0, sticky=tk.EW)

        for folder_path in folder_paths:
            self.lst_folders.insert(tk.END, folder_path)
        if folder_paths:
            self.lst_folders.selection_set(0)
            self.lst_folders.activate(0)

        frm_btn: ttk.Frame = ttk.Frame(frm_main)
        frm_btn.pack(fill=tk.X)

        self.btn_cancel = ttk.Button(frm_btn, text="キャンセル", width=10)
        self.btn_cancel.pack(side=tk.RIGHT, padx=(5, 0))

        self.btn_open = ttk.Button(frm_btn, text="開く", width=10)
        self.btn_open.pack(side=tk.RIGHT)
    #endregion
#endregion
