"""
Summary:
    チャットテンプレートアプリのDescription取込子画面Viewモジュール。
Description:
    tk.Toplevel を継承した1ペインのモーダル子画面を定義します。
    上部にステータスバー、中央に生テキスト入力欄、下部に取込ボタンを配置します。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_const_chat_template
#endregion

#region classes
class FwsViewChatTemplateDescriptionImport(tk.Toplevel):
    """
    Summary:
        Description取込子画面のViewクラス。
    Description:
        tk.Toplevel を継承し、親画面中央へモーダル表示する1ペインUI
        （上部ステータスバー、中央生テキスト入力欄、下部取込ボタン）を提供します。
    Example:
        fws_view_chat_template_description_import_obj = FwsViewChatTemplateDescriptionImport(root)
        # -> <FwsViewChatTemplateDescriptionImport object>
    """

    #region Constructor
    def __init__(self, parent: tk.Misc) -> None:
        """
        Summary:
            Description取込子画面の基底クラスと参照変数を初期化します。
        Description:
            UI構築は build_ui へ分離し、コンストラクタでは親ウィンドウ参照と
            ウィジェット属性の型宣言のみを行います。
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
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            Description取込子画面のUI構築・テーマ適用・親中央配置を行います。
        Description:
            ウィンドウ基本設定と1ペインのウィジェット配置を完了させた後、
            現在テーマを子孫ウィジェットおよびステータスバーへ適用し、
            親ウィンドウ中央へ配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_description_import_obj.build_ui()
            # -> None（子画面UIを構築し、親ウィンドウ中央へ配置）
        """
        self._init_screen()
        self._create_widgets()
        fws_gui_util_style.apply_widget_theme(self)
        self.frm_status_bar.refresh_theme()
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
        self.transient(self._parent)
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
    #endregion
#endregion
