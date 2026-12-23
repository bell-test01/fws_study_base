"""
Summary:
    fws_lib Tkinter アプリ用のダイアログユーティリティモジュール。
Description:
    tkinter.messagebox や filedialog のよく使う処理をラップして提供します。
Attachment:
    なし
Version:
    5.8.0.0
"""
#region Imports
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
import tkinter.simpledialog as simpledialog
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
#endregion


#region Private Functions
def _get_icon_image(dialog_type: str) -> tk.PhotoImage | None:
    """
    Summary:
        ダイアログ種別に応じたアイコン画像を読み込んで返します。
    Description:
        dialog_type に対応するアイコン画像（tk.PhotoImage）を読み込んで返します。
        ファイルが存在しない場合は None を返します。
    Args:
        dialog_type: str - ダイアログ種別（"info", "error", "warning", "question", "yes_no", "ok_cancel" 等）。
    Returns:
        tk.PhotoImage | None - アイコン画像オブジェクト。ファイルが存在しない場合は None。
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
        return tk.PhotoImage(file=str(icon_path))
    return None


def _setup_modal_parent(dialog: tk.Toplevel, parent: tk.Misc) -> None:
    """
    Summary:
        ダイアログを親トップレベルウィンドウへ従属させてモーダル化し、表示属性を継承します。
    Description:
        parent が子ウィジェットであっても winfo_toplevel() で親トップレベルウィンドウを解決し、
        transient / grab_set によるモーダル設定と -topmost / -alpha 属性の継承を行います。
    Args:
        dialog: tk.Toplevel - 設定対象のダイアログウィンドウ。
        parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
    Returns:
        None - 戻り値なし。
    """
    # 子ウィジェット渡し時の TclError を防ぐため親トップレベルウィンドウへ解決してから従属・モーダル化する
    top_parent: tk.Misc = parent.winfo_toplevel()
    dialog.transient(top_parent)
    dialog.grab_set()

    # 親トップレベルの最前面固定(-topmost)と透過度(-alpha)を継承し、操作性と表示一貫性を保つ
    try:
        if bool(top_parent.attributes("-topmost")):
            dialog.attributes("-topmost", True)
        dialog.attributes("-alpha", float(top_parent.attributes("-alpha")))
    except tk.TclError:
        pass


def _center_dialog_on_parent(dialog: tk.Toplevel, parent: tk.Misc) -> None:
    """
    Summary:
        ダイアログの実測サイズを確定した上で親ウィジェット中央へ配置します。
    Description:
        update_idletasks() でレイアウトを確定してから中央座標を算出し、
        負座標にならないよう 0 以上へクランプして geometry() を適用します。
    Args:
        dialog: tk.Toplevel - 配置対象のダイアログウィンドウ。
        parent: tk.Misc - 基準となる親ウィンドウまたは親ウィジェット。
    Returns:
        None - 戻り値なし。
    """
    dialog.update_idletasks()

    w: int = dialog.winfo_width()
    h: int = dialog.winfo_height()
    px: int = parent.winfo_rootx()
    py: int = parent.winfo_rooty()
    pw: int = parent.winfo_width()
    ph: int = parent.winfo_height()

    # 親ウィンドウが画面端付近にある場合の負座標による画面外見切れを防ぐため 0 以上へクランプする
    x: int = max(0, px + (pw - w) // 2)
    y: int = max(0, py + (ph - h) // 2)
    dialog.geometry(f"+{x}+{y}")
#endregion


#region Classes
class FwsCustomDialog(tk.Toplevel):
    """
    Summary:
        親ウィンドウの中央に表示するためのカスタムダイアログクラス。
    Description:
        親ウィンドウの中央にモーダルダイアログを表示し、最前面・透過度属性を継承した上で
        メッセージと確認ボタンを提供します。
    Example:
        fws_custom_dialog_obj = FwsCustomDialog(root, "確認", "処理を続行しますか？", "yes_no")
        print(fws_custom_dialog_obj.result)
        # -> True
    """

    #region Constructor
    def __init__(self, parent: tk.Misc, title: str, message: str, dialog_type: str = "info") -> None:
        """
        Summary:
            カスタムダイアログの初期化を行います。
        Description:
            親ウィンドウの最前面・透過度属性を継承して親ウィンドウ中央にモーダルダイアログを構築・表示し、
            ユーザーの応答を待ち受けます。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            title: str - ダイアログのタイトル。
            message: str - 表示するメッセージ。
            dialog_type: str - ダイアログ種別（"info", "error", "warning", "question", "yes_no", "ok_cancel" 等）。デフォルトは "info"。
        Returns:
            None - 戻り値なし。
        Example:
            fws_custom_dialog_obj = FwsCustomDialog(root, "情報", "処理が完了しました。", "info")
            # -> <FwsCustomDialog modal closed, result=True>
        """
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.result: bool = False
        """bool - ダイアログの押下結果（はい/OKならTrue、いいえ/キャンセルならFalse）"""

        _setup_modal_parent(self, parent)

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
        _center_dialog_on_parent(self, parent)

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


class FwsInputDialog(tk.Toplevel):
    """
    Summary:
        親ウィンドウの中央に表示する1行文字列入力用のモーダルダイアログクラス。
    Description:
        親ウィンドウの最前面・透過度属性を継承し、メッセージ・入力欄・エラー表示・
        OK/キャンセルボタンを提供します。必須入力（allow_empty=False）時は
        空文字・空白のみで確定しようとすると閉じずにエラーメッセージを表示します。
    Example:
        fws_input_dialog_obj = FwsInputDialog(root, "入力", "チケット番号を入力してください。", allow_empty=False)
        print(fws_input_dialog_obj.result)
        # -> TKT-001
    """

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        message: str,
        initial_value: str = "",
        allow_empty: bool = True,
        empty_message: str = "値を入力してください。",
    ) -> None:
        """
        Summary:
            文字列入力ダイアログの初期化とモーダル表示を行います。
        Description:
            親ウィンドウへ従属させたモーダルウィンドウを構築し、テーマ適用および
            親ウィンドウ中央配置を行った上で、Enter/Escape キーバインドと初期フォーカスを設定し、
            ユーザーが確定またはキャンセルするまで待機します。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
            title: str - ダイアログのタイトル。
            message: str - 表示する案内メッセージ。
            initial_value: str - 入力欄の初期値。既定値は空文字。
            allow_empty: bool - 空文字（トリム後）の確定を許可する場合は True。既定値は True。
            empty_message: str - allow_empty=False かつ未入力時に表示する警告メッセージ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_input_dialog_obj = FwsInputDialog(root, "チケット番号入力", "番号を入力してください。")
            # -> <FwsInputDialog modal closed, result='TKT-001'>
        """
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.result: str | None = None
        """str | None - 入力確定時はトリム済み文字列、キャンセル時は None"""
        self._allow_empty: bool = allow_empty
        """bool - トリム後空文字の確定を許可するかどうかのフラグ"""
        self._empty_message: str = empty_message
        """str - 必須入力時の未入力エラーメッセージ"""
        self._var_input: tk.StringVar = tk.StringVar(value=initial_value)
        """tk.StringVar - 入力欄バインド用文字列変数"""

        _setup_modal_parent(self, parent)

        frm: ttk.Frame = ttk.Frame(self, padding=16)
        frm.pack(fill=tk.BOTH, expand=True)

        lbl_message: ttk.Label = ttk.Label(frm, text=message, justify=tk.LEFT)
        lbl_message.pack(anchor=tk.W, pady=(0, 8))

        self._ent_input: ttk.Entry = ttk.Entry(frm, textvariable=self._var_input, width=36)
        """ttk.Entry - 文字列入力エントリー"""
        self._ent_input.pack(fill=tk.X, pady=(0, 4))

        self._lbl_error: ttk.Label = ttk.Label(frm, text="", justify=tk.LEFT)
        """ttk.Label - 未入力警告表示ラベル"""
        self._lbl_error.pack(anchor=tk.W, pady=(0, 12))

        frm_btn: ttk.Frame = ttk.Frame(frm)
        frm_btn.pack(fill=tk.X)

        btn_cancel: ttk.Button = ttk.Button(frm_btn, text="キャンセル", width=10, command=self._on_cancel)
        btn_cancel.pack(side=tk.RIGHT)
        btn_ok: ttk.Button = ttk.Button(frm_btn, text="OK", width=10, command=self._on_ok)
        btn_ok.pack(side=tk.RIGHT, padx=(0, 6))

        # テーマ適用後にエラー文字色を設定し、実測サイズを確定してから親中央へ配置
        fws_gui_util_style.apply_widget_theme(self)
        self._lbl_error.configure(foreground=fws_gui_util_style.get_status_fg_color(is_error=True))
        _center_dialog_on_parent(self, parent)

        # Enter=確定 / Escape・×ボタン=キャンセル へバインドし、初期値を全選択状態で即入力可能にする
        self.bind("<Return>", self._on_ok)
        self.bind("<Escape>", self._on_cancel)
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self._ent_input.focus_set()
        self._ent_input.select_range(0, tk.END)
        self.wait_window(self)
    #endregion

    #region Private Methods
    def _on_ok(self, _event: Any = None) -> None:
        """
        Summary:
            OK押下またはEnterキー押下時の入力確定処理を行います。
        Description:
            入力値を前後トリムし、必須入力モードで空文字の場合はダイアログを閉じずに
            エラーラベルへ警告文を表示して入力欄へフォーカスを戻します。
            有効な値であれば result へ格納してダイアログを破棄します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        value: str = self._var_input.get().strip()
        if not self._allow_empty and not value:
            self._lbl_error.configure(text=self._empty_message)
            self._ent_input.focus_set()
            return
        self.result = value
        self.destroy()

    def _on_cancel(self, _event: Any = None) -> None:
        """
        Summary:
            キャンセル押下・Escapeキー押下・閉じるボタン押下時の処理を行います。
        Description:
            ダイアログ結果を None に設定し、ダイアログウィンドウを破棄します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self.result = None
        self.destroy()
    #endregion
#endregion


#region Public Functions
def ask_string(
    title: str,
    message: str,
    initial_value: str = "",
    allow_empty: bool = True,
    empty_message: str = "値を入力してください。",
    parent: tk.Misc | None = None,
) -> str | None:
    """
    Summary:
        ユーザーに1行の文字列入力を促すダイアログを表示します。
    Description:
        parent 指定時は FwsInputDialog を親ウィンドウ中央にモーダル表示し、
        parent 未指定時は simpledialog.askstring を用いて入力を受け付けます。
        確定時は前後空白をトリムした文字列を返し、キャンセル時は None を返します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示する案内メッセージ。
        initial_value: str - 入力欄の初期値。既定値は空文字。
        allow_empty: bool - 空文字（トリム後）の確定を許可する場合は True。既定値は True。
        empty_message: str - allow_empty=False かつ未入力時に表示する警告メッセージ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央にカスタムダイアログを表示します。
    Returns:
        str | None - 確定時はトリム済み文字列、キャンセル時は None。
    Example:
        ticket_number = ask_string("チケット番号入力", "番号を入力してください。", allow_empty=False, parent=root)
        print(ticket_number)
        # -> TKT-001
    """
    if parent is not None:
        fws_input_dialog_obj: FwsInputDialog = FwsInputDialog(
            parent,
            title,
            message,
            initial_value=initial_value,
            allow_empty=allow_empty,
            empty_message=empty_message,
        )
        return fws_input_dialog_obj.result

    while True:
        raw_value: str | None = simpledialog.askstring(
            title,
            message,
            initialvalue=initial_value,
        )
        if raw_value is None:
            return None
        trimmed_value: str = raw_value.strip()
        if not allow_empty and not trimmed_value:
            messagebox.showwarning(title, empty_message)
            continue
        return trimmed_value


def show_info(title: str, message: str, parent: tk.Misc | None = None) -> None:
    """
    Summary:
        情報ダイアログを表示します。
    Description:
        tkinterのmessageboxを用いて情報メッセージを表示します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        None - 戻り値なし。
    Example:
        show_info("完了", "保存が完了しました。", parent=root)
        # -> None（情報ダイアログを表示）
    """
    # parent 指定時は親ウィンドウ中央に揃えるためカスタムダイアログを使用（未指定時はOS標準messagebox）
    if parent is not None:
        FwsCustomDialog(parent, title, message, "info")
    else:
        messagebox.showinfo(title, message)


def show_error(title: str, message: str, parent: tk.Misc | None = None) -> None:
    """
    Summary:
        エラーダイアログを表示します。
    Description:
        tkinterのmessageboxを用いてエラーメッセージを表示します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        None - 戻り値なし。
    Example:
        show_error("エラー", "ファイルの読み込みに失敗しました。", parent=root)
        # -> None（エラーダイアログを表示）
    """
    if parent is not None:
        FwsCustomDialog(parent, title, message, "error")
    else:
        messagebox.showerror(title, message)


def show_warning(title: str, message: str, parent: tk.Misc | None = None) -> None:
    """
    Summary:
        警告ダイアログを表示します。
    Description:
        tkinterのmessageboxを用いて警告メッセージを表示します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        None - 戻り値なし。
    Example:
        show_warning("警告", "入力内容を確認してください。", parent=root)
        # -> None（警告ダイアログを表示）
    """
    if parent is not None:
        FwsCustomDialog(parent, title, message, "warning")
    else:
        messagebox.showwarning(title, message)


def ask_yes_no(title: str, message: str, parent: tk.Misc | None = None) -> bool:
    """
    Summary:
        「はい/いいえ」を確認するダイアログを表示します。
    Description:
        ユーザーにYes/Noの選択を促します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        bool - 「はい」を選択した場合は True、それ以外は False。
    Example:
        is_confirmed = ask_yes_no("確認", "設定を初期化しますか？", parent=root)
        print(is_confirmed)
        # -> True
    """
    if parent is not None:
        fws_custom_dialog_obj: FwsCustomDialog = FwsCustomDialog(parent, title, message, "yes_no")
        return fws_custom_dialog_obj.result
    else:
        return messagebox.askyesno(title, message)


def ask_open_file(title: str, filetypes: tuple[tuple[str, str], ...], initialdir: str | None = None, parent: tk.Misc | None = None) -> str:
    """
    Summary:
        ファイルを開くダイアログを表示します。
    Description:
        指定された条件でファイル選択ダイアログを表示し、選択されたパスを返します。
    Args:
        title: str - ダイアログのタイトル。
        filetypes: tuple[tuple[str, str], ...] - 選択可能なファイル形式のタプル。
        initialdir: str | None - 初期ディレクトリ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        str - 選択されたファイルのパス。キャンセルされた場合は空文字。
    Example:
        file_path = ask_open_file("ファイルを開く", (("JSONファイル", "*.json"), ("すべて", "*.*")), parent=root)
        print(file_path)
        # -> C:/work/config.json
    """
    options: dict[str, Any] = {"title": title, "filetypes": filetypes}
    if initialdir:
        options["initialdir"] = initialdir
    if parent is not None:
        options["parent"] = parent

    path: str = filedialog.askopenfilename(**options)
    return path if path else ""


def ask_open_dir(title: str, initialdir: str | None = None, parent: tk.Misc | None = None) -> str:
    """
    Summary:
        ディレクトリを選択するダイアログを表示します。
    Description:
        ディレクトリ選択ダイアログを表示し、選択されたパスを返します。
    Args:
        title: str - ダイアログのタイトル。
        initialdir: str | None - 初期ディレクトリ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        str - 選択されたディレクトリのパス。キャンセルされた場合は空文字。
    Example:
        dir_path = ask_open_dir("フォルダを選択", initialdir="C:/work", parent=root)
        print(dir_path)
        # -> C:/work/output
    """
    options: dict[str, Any] = {"title": title}
    if initialdir:
        options["initialdir"] = initialdir
    if parent is not None:
        options["parent"] = parent

    path: str = filedialog.askdirectory(**options)
    return path if path else ""


def ask_save_as_file(title: str, filetypes: tuple[tuple[str, str], ...], initialdir: str | None = None, defaultextension: str = "", parent: tk.Misc | None = None) -> str:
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
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        str - 選択されたファイルのパス。キャンセルされた場合は空文字。
    Example:
        save_path = ask_save_as_file("名前を付けて保存", (("JSONファイル", "*.json"),), defaultextension=".json", parent=root)
        print(save_path)
        # -> C:/work/export.json
    """
    options: dict[str, Any] = {"title": title, "filetypes": filetypes, "defaultextension": defaultextension}
    if initialdir:
        options["initialdir"] = initialdir
    if parent is not None:
        options["parent"] = parent

    path: str = filedialog.asksaveasfilename(**options)
    return path if path else ""


def ask_ok_cancel(title: str, message: str, parent: tk.Misc | None = None) -> bool:
    """
    Summary:
        「OK/キャンセル」を確認するダイアログを表示します。
    Description:
        ユーザーにOK/Cancelの選択を促します。処理を続行してよいかの確認等に使用します。
    Args:
        title: str - ダイアログのタイトル。
        message: str - 表示するメッセージ。
        parent: tk.Misc | None - 親ウィンドウまたは親ウィジェット。指定すると中央に表示されます。
    Returns:
        bool - 「OK」を選択した場合は True、それ以外は False。
    Example:
        is_ok = ask_ok_cancel("続行確認", "処理を開始してもよろしいですか？", parent=root)
        print(is_ok)
        # -> True
    """
    if parent is not None:
        fws_custom_dialog_obj: FwsCustomDialog = FwsCustomDialog(parent, title, message, "ok_cancel")
        return fws_custom_dialog_obj.result
    else:
        return messagebox.askokcancel(title, message)
#endregion
