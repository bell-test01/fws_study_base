"""
Summary:
    チャットテンプレートアプリのDescription取込子画面Viewモジュール。
Description:
    FwsToplevel を継承した1ペインのモーダル子画面を定義します。
    上部にステータスバー、中央に生テキスト入力欄、下部に取込ボタンを配置し、
    コンストラクタ内で UI 構築・イベント中継接続・テーマ適用・親中央配置を完結させます。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

#region classes
class FwsViewChatTemplateDescriptionImport(fws_gui_wgt_window.FwsToplevel):
    """
    Summary:
        Description取込子画面のViewクラス。
    Description:
        FwsToplevel を継承し、親画面中央へモーダル表示する1ペインUI
        （上部ステータスバー、中央生テキスト入力欄、下部取込ボタン）を提供します。
        各操作イベントは中継専用メソッド経由で Event 層へ送出します。
    Example:
        fws_view_chat_template_description_import_obj = FwsViewChatTemplateDescriptionImport(root)
        # -> <FwsViewChatTemplateDescriptionImport object>
    """

    EVENT_BTN_IMPORT_CLICK: str = "btn_import_click"
    """str - 取込ボタン押下時に送出するイベント名"""

    EVENT_WIN_DESC_IMPORT_CLOSE: str = "win_desc_import_close"
    """str - 子画面クローズ操作時に送出するイベント名"""

    #region Constructor
    def __init__(self, parent: tk.Misc) -> None:
        """
        Summary:
            Description取込子画面の初期化・UI構築・イベント接続・テーマ適用・親中央配置を行います。
        Description:
            インスタンス生成時点で全ウィジェット構築およびモーダル配置が完了した状態にします。
        Args:
            parent: tk.Misc - 親ウィンドウまたは親ウィジェット。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_description_import_obj = FwsViewChatTemplateDescriptionImport(root)
            # -> <FwsViewChatTemplateDescriptionImport object>
        """
        super().__init__(parent)
        self._parent: tk.Misc = parent
        """tk.Misc - 親ウィンドウ参照"""
        self.frm_status_bar: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 子画面ステータスバー"""
        self.txt_description: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - 生テキスト入力欄"""
        self.btn_import: ttk.Button
        """ttk.Button - メイン画面取込実行ボタン"""

        self._init_screen()
        self._create_widgets()
        self._bind_events()

        fws_gui_util_style.apply_widget_theme(self)
        self.update_idletasks()
        default_geometry: str = (
            f"{fws_const_chat_template.DEFAULT_DESC_IMPORT_WIDTH}"
            f"x{fws_const_chat_template.DEFAULT_DESC_IMPORT_HEIGHT}"
        )
        fws_gui_util_window.setup_child_window(
            self,
            self._parent,
            default_geometry,
            fws_const_chat_template.DEFAULT_DESC_IMPORT_WIDTH,
            fws_const_chat_template.DEFAULT_DESC_IMPORT_HEIGHT,
        )

    def _init_screen(self) -> None:
        """
        Summary:
            子画面の基本ウィンドウ属性を設定します。
        Description:
            モーダル動作（transient / grab_set）、タイトル、および最小サイズを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.transient(self._parent.winfo_toplevel())
        self.grab_set()
        self.title("Description取込")
        self.minsize(
            fws_const_chat_template.MIN_DESC_IMPORT_WIDTH,
            fws_const_chat_template.MIN_DESC_IMPORT_HEIGHT,
        )

    def _create_widgets(self) -> None:
        """
        Summary:
            上部ステータスバー・下部アクション行・中央生テキスト入力欄を生成して配置します。
        Description:
            縮小時のボタン見切れを防ぐため、下部アクション行を中央テキスト欄より先に BOTTOM 配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_status_bar = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text="生テキストを貼り付けて「取込」を押下してください。",
        )
        self.frm_status_bar.pack(side=tk.TOP, fill=tk.X, padx=8, pady=(8, 4))

        # 縮小時の見切れ防止のため、伸縮するテキスト欄より先に下部アクション行を BOTTOM 配置する
        frm_actions: ttk.Frame = ttk.Frame(self)
        frm_actions.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=(4, 8))

        self.btn_import = ttk.Button(frm_actions, text="取込")
        self.btn_import.pack(side=tk.RIGHT)

        frm_content: ttk.Frame = ttk.Frame(self, padding=6, style="Border.TFrame")
        frm_content.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=(0, 4))

        lbl_input_title: ttk.Label = ttk.Label(frm_content, text="生テキスト入力")
        lbl_input_title.pack(side=tk.TOP, anchor=tk.W, pady=(0, 4))

        self.txt_description = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_content,
            undo=True,
            wrap=tk.NONE,
        )
        self.txt_description.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    def _bind_events(self) -> None:
        """
        Summary:
            取込ボタン押下およびウィンドウ閉じる操作を中継専用メソッドへ接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.btn_import.configure(command=self._on_import_click)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
    #endregion

    #region Public Methods
    def get_description_text(self) -> str:
        """
        Summary:
            入力欄の生テキストを非トリムで取得します。
        Description:
            先頭から末尾改行手前（end-1c）までの文字列を空白・改行を削らずに返却します。
        Args:
            なし
        Returns:
            str - 入力された生テキスト。
        Example:
            text = fws_view_chat_template_description_import_obj.get_description_text()
            print(text)
            # -> sample description
        """
        return str(self.txt_description.get("1.0", "end-1c"))

    def set_status_message(
        self,
        message: str,
        level: fws_gui_wgt_status_bar.FwsStatusLevelEnum = fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
    ) -> None:
        """
        Summary:
            子画面ステータスバーの表示メッセージと重要度レベルを更新します。
        Description:
            内部の FwsStatusBar.set_message へ委譲します。
        Args:
            message: str - 表示するメッセージ文字列。
            level: fws_gui_wgt_status_bar.FwsStatusLevelEnum - 表示重要度レベル。既定値は INFO。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_description_import_obj.set_status_message("取り込みました。")
            # -> None（子画面ステータスバーの文言と配色を更新）
        """
        self.frm_status_bar.set_message(message, level)
    #endregion

    #region Private Methods
    def _on_import_click(self) -> None:
        """
        Summary:
            取込ボタン押下イベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_BTN_IMPORT_CLICK)

    def _on_close(self) -> None:
        """
        Summary:
            子画面クローズイベントを Event 層へ中継します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.emit_event(self.EVENT_WIN_DESC_IMPORT_CLOSE)
    #endregion
#endregion
