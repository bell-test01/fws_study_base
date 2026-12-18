"""
Summary:
    fws_lib Tkinter アプリ用のダイアログユーティリティモジュール。
Description:
    tkinter.messagebox や filedialog のよく使う処理をラップして提供します。
Attachment:
    なし
Version:
    2.4.0.0
"""
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style


def _get_icon_image(dialog_type: str) -> tk.PhotoImage | None:
    """
    Summary:
        ダイアログ種別に応じたアイコン画像を読み込んで返します。
    Description:
        dialog_type に対応するアイコン画像（tk.PhotoImage）を読み込んで返します。
        ファイルが存在しない場合や画像の読み込みに失敗した場合は None を返します。
    Args:
        dialog_type: str - ダイアログ種別（"info", "error", "warning", "question", "yes_no", "ok_cancel" 等）。
    Returns:
        tk.PhotoImage | None - アイコン画像オブジェクト。取得できない場合は None。
    """
    icons_dir: Path = Path(__file__).resolve().parent / "icons"
    icon_map: dict[str, str] = {
        "info": "info.png",
        "error": "error.png",
        "warning": "warning.png",
        "question": "question.png",
        "yes_no": "question.png",
        "ok_cancel": "question.png",
    }
    icon_filename: str = icon_map.get(dialog_type, "info.png")
    icon_path: Path = icons_dir / icon_filename

    if icon_path.exists():
        try:
            return tk.PhotoImage(file=str(icon_path))
        except Exception:
            return None
    return None


class FwsCustomDialog(tk.Toplevel):
    """
    Summary:
        親ウィンドウの中央に表示するためのカスタムダイアログクラス。
    Description:
        親ウィンドウの中央にモーダルダイアログを表示し、メッセージと確認ボタンを提供します。
    """

    #region Constructor
    def __init__(self, parent: tk.Widget, title: str, message: str, dialog_type: str = "info") -> None:
        """
        Summary:
            カスタムダイアログの初期化を行います。
        Description:
            親ウィンドウの中央にモーダルダイアログを構築・表示し、ユーザーの応答を待ち受けます。
        Args:
            parent: tk.Widget - 親ウィンドウ。
            title: str - ダイアログのタイトル。
            message: str - 表示するメッセージ。
            dialog_type: str - ダイアログ種別（"info", "error", "warning", "question", "yes_no", "ok_cancel" 等）。デフォルトは "info"。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent)
        self.title(title)
        self.result: bool = False
        """bool - ダイアログの押下結果（はい/OKならTrue、いいえ/キャンセルならFalse）"""

        # 親ウィンドウへ従属させ、モーダル状態（操作ロック）にする
        self.transient(parent)
        self.grab_set()

        # 親トップレベルが最前面固定(-topmost)の場合、ダイアログが背面に隠れないよう最前面属性を継承
        try:
            top_parent: tk.Misc = parent.winfo_toplevel()
            if bool(top_parent.attributes("-topmost")):
                self.attributes("-topmost", True)
        except tk.TclError:
            pass

        # UI構築
        frm: ttk.Frame = ttk.Frame(self, padding=20)
        frm.pack(fill=tk.BOTH, expand=True)

        frm_top: ttk.Frame = ttk.Frame(frm)
        frm_top.pack(fill=tk.BOTH, expand=True, pady=(0, 20))

        # 画像ファイルが存在すれば読み込んで表示
        self.icon_image: tk.PhotoImage | None = _get_icon_image(dialog_type)
        """tk.PhotoImage | None - ダイアログアイコン画像オブジェクト"""
        lbl_icon: ttk.Label
        if self.icon_image is not None:
            lbl_icon = ttk.Label(frm_top, image=self.icon_image)
        else:
            lbl_icon = ttk.Label(frm_top)

        lbl_icon.pack(side=tk.LEFT, padx=(0, 15))

        lbl_text: ttk.Label = ttk.Label(frm_top, text=message, justify=tk.LEFT)
        lbl_text.pack(side=tk.LEFT)

        frm_btn: ttk.Frame = ttk.Frame(frm)
        frm_btn.pack()

        if dialog_type == "yes_no":
            btn_yes: ttk.Button = ttk.Button(frm_btn, text="はい", width=10, command=self._on_yes)
            btn_yes.pack(side=tk.LEFT, padx=5)
            btn_no: ttk.Button = ttk.Button(frm_btn, text="いいえ", width=10, command=self._on_no)
            btn_no.pack(side=tk.LEFT, padx=5)
        elif dialog_type == "ok_cancel":
            btn_ok: ttk.Button = ttk.Button(frm_btn, text="OK", width=10, command=self._on_yes)
            btn_ok.pack(side=tk.LEFT, padx=5)
            btn_cancel: ttk.Button = ttk.Button(frm_btn, text="キャンセル", width=10, command=self._on_no)
            btn_cancel.pack(side=tk.LEFT, padx=5)
        else:
            btn_ok: ttk.Button = ttk.Button(frm_btn, text="OK", width=10, command=self._on_yes)
            btn_ok.pack()

        # テーマ適用後にレイアウトを確定させてから実測サイズを取得し、親ウィンドウ中央へ配置
        fws_gui_util_style.apply_widget_theme(self)
        self.update_idletasks()

        w: int = self.winfo_width()
        h: int = self.winfo_height()
        px: int = parent.winfo_rootx()
        py: int = parent.winfo_rooty()
        pw: int = parent.winfo_width()
        ph: int = parent.winfo_height()

        x: int = px + (pw - w) // 2
        y: int = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")

        # Enter=肯定 / Escape・×ボタン=否定 へバインドし、初期フォーカスを与えてキーボード操作を即時有効化
        self.bind("<Return>", self._on_yes)
        self.bind("<Escape>", self._on_no)
        self.protocol("WM_DELETE_WINDOW", self._on_no)
        self.focus_set()
        self.wait_window(self)
    #endregion

    #region Private Methods
    def _on_yes(self, _event: Any = None) -> None:
        """
        Summary:
            肯定応答（はい / OK）時の内部処理を行います。
        Description:
            ダイアログ結果を True に設定し、ダイアログウィンドウを破棄します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.result = True
        self.destroy()

    def _on_no(self, _event: Any = None) -> None:
        """
        Summary:
            否定応答（いいえ / キャンセル / 閉じる）時の内部処理を行います。
        Description:
            ダイアログ結果を False に設定し、ダイアログウィンドウを破棄します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.result = False
        self.destroy()
    #endregion


def show_info(title: str, message: str, parent: tk.Widget | None = None) -> None:
    """
    Summary:
        情報ダイアログを表示します。
    Description:
        tkinterのmessageboxを用いて情報メッセージを表示します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        None - 戻り値なし。
    """
    # parent 指定時は親ウィンドウ中央に揃えるためカスタムダイアログを使用（未指定時はOS標準messagebox）
    if parent:
        FwsCustomDialog(parent, title, message, "info")
    else:
        messagebox.showinfo(title, message)


def show_error(title: str, message: str, parent: tk.Widget | None = None) -> None:
    """
    Summary:
        エラーダイアログを表示します。
    Description:
        tkinterのmessageboxを用いてエラーメッセージを表示します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        None - 戻り値なし。
    """
    if parent:
        FwsCustomDialog(parent, title, message, "error")
    else:
        messagebox.showerror(title, message)


def show_warning(title: str, message: str, parent: tk.Widget | None = None) -> None:
    """
    Summary:
        警告ダイアログを表示します。
    Description:
        tkinterのmessageboxを用いて警告メッセージを表示します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        None - 戻り値なし。
    """
    if parent:
        FwsCustomDialog(parent, title, message, "warning")
    else:
        messagebox.showwarning(title, message)


def ask_yes_no(title: str, message: str, parent: tk.Widget | None = None) -> bool:
    """
    Summary:
        「はい/いいえ」を確認するダイアログを表示します。
    Description:
        ユーザーにYes/Noの選択を促します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        bool - 「はい」を選択した場合は True、それ以外は False。
    """
    if parent:
        fws_custom_dialog_obj: FwsCustomDialog = FwsCustomDialog(parent, title, message, "yes_no")
        return fws_custom_dialog_obj.result
    else:
        return messagebox.askyesno(title, message)


def ask_open_file(title: str, filetypes: tuple[tuple[str, str], ...], initialdir: str | None = None, parent: tk.Widget | None = None) -> str:
    """
    Summary:
        ファイルを開くダイアログを表示します。
    Description:
        指定された条件でファイル選択ダイアログを表示し、選択されたパスを返します。
    Args:
        title: str - ダイアログのタイトル。
        filetypes: tuple[tuple[str, str], ...] - 選択可能なファイル形式のタプル。
        initialdir: str | None - 初期ディレクトリ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        str - 選択されたファイルのパス。キャンセルされた場合は空文字。
    """
    options: dict[str, Any] = {"title": title, "filetypes": filetypes}
    if initialdir:
        options["initialdir"] = initialdir
    if parent:
        options["parent"] = parent

    path: str = filedialog.askopenfilename(**options)
    return path if path else ""


def ask_open_dir(title: str, initialdir: str | None = None, parent: tk.Widget | None = None) -> str:
    """
    Summary:
        ディレクトリを選択するダイアログを表示します。
    Description:
        ディレクトリ選択ダイアログを表示し、選択されたパスを返します。
    Args:
        title: str - ダイアログのタイトル。
        initialdir: str | None - 初期ディレクトリ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        str - 選択されたディレクトリのパス。キャンセルされた場合は空文字。
    """
    options: dict[str, Any] = {"title": title}
    if initialdir:
        options["initialdir"] = initialdir
    if parent:
        options["parent"] = parent

    path: str = filedialog.askdirectory(**options)
    return path if path else ""


def ask_save_as_file(title: str, filetypes: tuple[tuple[str, str], ...], initialdir: str | None = None, defaultextension: str = "", parent: tk.Widget | None = None) -> str:
    """
    Summary:
        名前を付けて保存するファイルダイアログを表示します。
    Description:
        保存先ファイルのパスを選択するダイアログを表示し、選択されたパスを返します。
    Args:
        title: str - ダイアログのタイトル。
        filetypes: tuple[tuple[str, str], ...] - 選択可能なファイル形式のタプル。
        initialdir: str | None - 初期ディレクトリ。
        defaultextension: str - デフォルトの拡張子（例: ".json"）。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        str - 選択されたファイルのパス。キャンセルされた場合は空文字。
    """
    options: dict[str, Any] = {"title": title, "filetypes": filetypes, "defaultextension": defaultextension}
    if initialdir:
        options["initialdir"] = initialdir
    if parent:
        options["parent"] = parent

    path: str = filedialog.asksaveasfilename(**options)
    return path if path else ""


def ask_ok_cancel(title: str, message: str, parent: tk.Widget | None = None) -> bool:
    """
    Summary:
        「OK/キャンセル」を確認するダイアログを表示します。
    Description:
        ユーザーにOK/Cancelの選択を促します。処理を続行してよいかの確認等に使用します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Widget | None - 親ウィンドウ。指定すると中央に表示されます。
    Returns:
        bool - 「OK」を選択した場合は True、それ以外は False。
    """
    if parent:
        fws_custom_dialog_obj: FwsCustomDialog = FwsCustomDialog(parent, title, message, "ok_cancel")
        return fws_custom_dialog_obj.result
    else:
        return messagebox.askokcancel(title, message)
