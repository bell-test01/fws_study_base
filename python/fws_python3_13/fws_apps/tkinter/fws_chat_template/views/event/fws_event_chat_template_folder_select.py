"""
Summary:
    複数候補フォルダ選択ダイアログのイベント制御モジュール。
Description:
    FwsViewChatTemplateFolderSelect をモーダル子画面として起動し、
    開く決定・キャンセル・閉じる操作をデコレータ駆動イベントで制御して
    選択されたフォルダパス（または None）を呼び出し元へ返却します。
ScreenName:
    フォルダ選択画面
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
import tkinter as tk

from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.views.view import fws_view_chat_template_folder_select
#endregion

#region classes
class FwsEventChatTemplateFolderSelect:
    """
    Summary:
        汎用フォルダ選択モーダルダイアログのイベント制御クラス。
    Description:
        View を生成してイベントハンドラを登録し、open_dialog() でモーダル待機して
        確定されたフォルダパス文字列（キャンセル時は None）を返却します。
    Example:
        fws_event_chat_template_folder_select_obj = FwsEventChatTemplateFolderSelect(
            root,
            ["C:/work/A", "C:/work/B"],
            "フォルダ選択",
            "開くフォルダを選択してください。",
        )
        selected = fws_event_chat_template_folder_select_obj.open_dialog()
        # -> 'C:/work/A'
    """

    #region Constructor
    def __init__(
        self,
        parent_view: tk.Misc,
        candidates: list[str],
        title: str,
        message: str,
    ) -> None:
        """
        Summary:
            フォルダ選択子画面Viewを生成し、イベントハンドラを登録します。
        Args:
            parent_view: tk.Misc - 親ウィンドウオブジェクト。
            candidates: list[str] - 選択候補フォルダパスのリスト。
            title: str - ダイアログタイトル文字列。
            message: str - 案内メッセージ文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_folder_select_obj = FwsEventChatTemplateFolderSelect(
                root,
                ["C:/work/A", "C:/work/B"],
                "フォルダ選択",
                "開くフォルダを選択してください。",
            )
            # -> <FwsEventChatTemplateFolderSelect object>
        """
        self._selected_path: str | None = None
        """str | None - 決定されたフォルダパス（キャンセル時は None）"""
        self._fws_view_chat_template_folder_select_obj: (
            fws_view_chat_template_folder_select.FwsViewChatTemplateFolderSelect
        ) = fws_view_chat_template_folder_select.FwsViewChatTemplateFolderSelect(
            parent_view,
            candidates,
            title,
            message,
        )
        """fws_view_chat_template_folder_select.FwsViewChatTemplateFolderSelect - フォルダ選択子画面View"""
        self._fws_view_chat_template_folder_select_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def open_dialog(self) -> str | None:
        """
        Summary:
            フォルダ選択ダイアログをモーダル待機し、決定結果を返却します。
        Args:
            なし
        Returns:
            str | None - 選択確定パス。キャンセルまたは未選択で閉じた場合は None。
        Example:
            selected = fws_event_chat_template_folder_select_obj.open_dialog()
            # -> 'C:/work/A'
        """
        self._fws_view_chat_template_folder_select_obj.lst_folders.lst_items.focus_set()
        self._fws_view_chat_template_folder_select_obj.wait_window(
            self._fws_view_chat_template_folder_select_obj,
        )
        return self._selected_path

    @fws_gui_wgt_window.on_event(
        fws_view_chat_template_folder_select.FwsViewChatTemplateFolderSelect.EVENT_BTN_OPEN_CLICK
    )
    def btn_open_click(self) -> None:
        """
        Summary:
            選択中のフォルダパスを確定してダイアログを閉じます。
        Description:
            未選択時はダイアログを閉じず操作を継続させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            開くボタンクリック・候補ダブルクリック・Enter押下 - 選択パスを確定してダイアログが閉じる。
        """
        selected_path: str = self._fws_view_chat_template_folder_select_obj.get_selected_path()
        if not selected_path:
            return
        self._selected_path = selected_path
        self._fws_view_chat_template_folder_select_obj.destroy()

    @fws_gui_wgt_window.on_event(
        fws_view_chat_template_folder_select.FwsViewChatTemplateFolderSelect.EVENT_BTN_CANCEL_CLICK
    )
    def btn_cancel_click(self) -> None:
        """
        Summary:
            選択をキャンセルしてダイアログを閉じます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            キャンセルボタンクリック・Escape押下 - None を返してダイアログが閉じる。
        """
        self._selected_path = None
        self._fws_view_chat_template_folder_select_obj.destroy()

    @fws_gui_wgt_window.on_event(
        fws_view_chat_template_folder_select.FwsViewChatTemplateFolderSelect.EVENT_WIN_FOLDER_SELECT_CLOSE
    )
    def win_folder_select_close(self) -> None:
        """
        Summary:
            ウィンドウを閉じてキャンセル扱いとします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウの閉じるボタンクリック - None を返してダイアログが閉じる。
        """
        self._selected_path = None
        self._fws_view_chat_template_folder_select_obj.destroy()
    #endregion
#endregion
