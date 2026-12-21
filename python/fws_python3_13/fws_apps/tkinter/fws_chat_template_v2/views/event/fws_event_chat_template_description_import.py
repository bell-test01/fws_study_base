"""
Summary:
    チャットテンプレートアプリのDescription取込子画面イベント制御モジュール。
Description:
    1ペイン構成のDescription取込子画面Viewの生成・イベントバインド・モーダル待機、
    取込ボタン押下時のテキスト解析・チケット番号必須入力補完・メイン画面へのコールバック連携、
    およびウィンドウ終了イベントを管理します。
ScreenName:
    Description取込画面
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from collections.abc import Callable
import tkinter as tk

from fws_lib.general import fws_exception
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_status_bar

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
from fws_apps.tkinter.fws_chat_template_v2.views.logic import fws_logic_chat_template_description_import
from fws_apps.tkinter.fws_chat_template_v2.views.view import fws_view_chat_template_description_import
#endregion

#region classes
class FwsEventChatTemplateDescriptionImport:
    """
    Summary:
        Description取込子画面のイベント制御クラス。
    Description:
        FwsViewChatTemplateDescriptionImport をモーダル子画面として起動し、
        取込ボタン押下時に生テキストを解析して DB 書込を一切行わず
        解析結果をコールバック経由でメイン画面へ渡し子画面を閉じます。
    Example:
        fws_event_chat_template_description_import_obj = FwsEventChatTemplateDescriptionImport(
            root,
            on_imported_callback,
        )
        # -> <FwsEventChatTemplateDescriptionImport object>
    """

    #region Constructor
    def __init__(
        self,
        parent_view: tk.Misc,
        on_imported: Callable[[fws_types_chat_template.FwsDescriptionImportData], None],
    ) -> None:
        """
        Summary:
            Description取込子画面ViewとLogicを生成し、UI構築・イベント登録・初期フォーカスを行います。
        Description:
            モーダル待機（wait_window）は open_dialog へ分離し、コンストラクタでは
            必須コールバックの保持と子画面の準備のみを完了させます。
        Args:
            parent_view: tk.Misc - 親ウィンドウオブジェクト。
            on_imported: Callable[[fws_types_chat_template.FwsDescriptionImportData], None] - 取込確定時に解析結果を渡すコールバック。
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_description_import_obj = FwsEventChatTemplateDescriptionImport(
                root,
                on_imported_callback,
            )
            # -> <FwsEventChatTemplateDescriptionImport object>
        """
        self._on_imported: Callable[[fws_types_chat_template.FwsDescriptionImportData], None] = (
            on_imported
        )
        """Callable[[fws_types_chat_template.FwsDescriptionImportData], None] - 取込確定時のメイン画面連携コールバック"""
        self._fws_view_chat_template_description_import_obj: (
            fws_view_chat_template_description_import.FwsViewChatTemplateDescriptionImport
        ) = fws_view_chat_template_description_import.FwsViewChatTemplateDescriptionImport(parent_view)
        """fws_view_chat_template_description_import.FwsViewChatTemplateDescriptionImport - Description取込子画面View"""
        self._fws_logic_chat_template_description_import_obj: (
            fws_logic_chat_template_description_import.FwsLogicChatTemplateDescriptionImport
        ) = fws_logic_chat_template_description_import.FwsLogicChatTemplateDescriptionImport()
        """fws_logic_chat_template_description_import.FwsLogicChatTemplateDescriptionImport - Description取込Logic"""
        self._fws_view_chat_template_description_import_obj.build_ui()
        self._bind_events()
        self._fws_view_chat_template_description_import_obj.txt_description.focus_set()

    def _bind_events(self) -> None:
        """
        Summary:
            Description取込子画面のイベントをバインドします。
        Description:
            取込ボタン押下およびウィンドウ閉じるボタン押下のイベントハンドラを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_description_import_obj.btn_import.configure(
            command=self.btn_import_click,
        )
        self._fws_view_chat_template_description_import_obj.protocol(
            "WM_DELETE_WINDOW",
            self.win_description_import_close,
        )
    #endregion

    #region Public Methods
    def open_dialog(self) -> None:
        """
        Summary:
            子画面が閉じられるまでモーダル待機します。
        Description:
            wait_window でユーザー操作完了まで待機します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_description_import_obj.open_dialog()
            # -> None（子画面が閉じられるまでモーダル待機）
        """
        self._fws_view_chat_template_description_import_obj.wait_window(
            self._fws_view_chat_template_description_import_obj,
        )

    def btn_import_click(self) -> None:
        """
        Summary:
            取込ボタン押下時のテキスト解析およびメイン画面連携処理を行います。
        Description:
            生テキストを解析し、チケット番号が空の場合は必須入力ダイアログで補完します。
            DBへの書込は一切行わず、解析結果をコールバックへ渡して子画面を閉じます。
            入力キャンセル時は子画面を閉じずINFOステータスを表示して中断します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            取込ボタンクリック - 生テキストが解析されてメイン画面へ連携され、子画面が閉じる。
        """
        raw_text: str = self._fws_view_chat_template_description_import_obj.get_description_text()
        try:
            parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
                self._fws_logic_chat_template_description_import_obj.import_description(raw_text)
            )
            ticket_number: str = parsed_data["ticket_number"].strip()
            if not ticket_number:
                entered_ticket_number: str | None = fws_gui_util_dialog.ask_string(
                    "チケット番号入力",
                    "Descriptionからチケット番号を取得できませんでした。\nチケット番号を入力してください。",
                    allow_empty=False,
                    empty_message="チケット番号を入力してください。",
                    parent=self._fws_view_chat_template_description_import_obj,
                )
                # 入力ダイアログ側の grab_set 解除で失われる親モーダルロックとフォーカスを復帰する
                self._fws_view_chat_template_description_import_obj.grab_set()
                self._fws_view_chat_template_description_import_obj.focus_force()
                if entered_ticket_number is None:
                    self._fws_view_chat_template_description_import_obj.set_status_message(
                        "チケット番号の入力をキャンセルしました。",
                        fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
                    )
                    return
                parsed_data["ticket_number"] = entered_ticket_number

            self._on_imported(parsed_data)
            self._fws_view_chat_template_description_import_obj.destroy()
        except fws_exception.FwsValidationError as err:
            self._fws_view_chat_template_description_import_obj.set_status_message(
                str(err),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
            )
        except Exception as err:
            self._fws_view_chat_template_description_import_obj.set_status_message(
                str(err),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            fws_gui_util_dialog.show_error(
                "取込エラー",
                str(err),
                parent=self._fws_view_chat_template_description_import_obj,
            )

    def win_description_import_close(self) -> None:
        """
        Summary:
            Description取込子画面を閉じて操作を終了します。
        Description:
            子画面ウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウの閉じるボタンクリック - 子画面が閉じる。
        """
        self._fws_view_chat_template_description_import_obj.destroy()
    #endregion
#endregion
