"""
Summary:
    チャットテンプレートアプリ メイン画面のイベント制御モジュール。
Description:
    3層構成（Event -> Business -> DAO）でチケット業務ロジック・Description解析比較ロジック・
    時系列タスク業務ロジックおよびメイン画面ビューを統括し、セッション復元・保存、
    Ctrl+Alt+F5／ボタンによるマスタ再読込、フォントサイズ更新、チケット検索・単一PK優先ロック・保存・削除、
    Description取込・差分比較・機器反映、外部リンク・ファイル起動、および時系列タスク管理を制御します。
ScreenName:
    チャットテンプレートメイン画面
Attachment:
    なし
Version:
    1.1.0.0
"""

#region imports
from datetime import datetime
import functools
from pathlib import Path
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_json
from fws_lib.general import fws_process
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_folder_file_list
from fws_lib.gui.widgets import fws_gui_wgt_hyperlink
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_treeview_hierarchy_editable
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_chat_template.businesses.business import (
    fws_business_chat_template_description_import,
)
from fws_apps.tkinter.fws_chat_template.businesses.business import (
    fws_business_chat_template_ticket,
)
from fws_apps.tkinter.fws_chat_template.businesses.business import (
    fws_business_chat_template_timeline,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
from fws_apps.tkinter.fws_chat_template.views.event import (
    fws_event_chat_template_description_import,
)
from fws_apps.tkinter.fws_chat_template.views.event import (
    fws_event_chat_template_folder_select,
)
from fws_apps.tkinter.fws_chat_template.views.view import fws_view_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_description_pane,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_device_pane,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_engineer_pane,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_settings_pane,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_ticket_header,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_timeline_list,
)
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_timeline_workspace,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_base,
)
from fws_apps.tkinter.fws_chat_template.views.view.component.timeline_card import (
    fws_view_timeline_card_chat_template_onsite_prep,
)
#endregion


#region classes
class FwsEventChatTemplate:
    """
    Summary:
        チャットテンプレートアプリ メイン画面のイベント制御クラス。
    Description:
        Business 3種とメイン画面 View を内部で生成・保持し、@on_event デコレータで
        全画面・全コンポーネントのイベントを受信して業務処理および UI 更新を実行します。
    Example:
        fws_event_chat_template_obj = FwsEventChatTemplate()
        # -> <FwsEventChatTemplate object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジック3種とメイン画面ビューを生成し、イベントハンドラを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_obj = FwsEventChatTemplate()
            # -> <FwsEventChatTemplate object>
        """
        self._fws_business_chat_template_ticket_obj: (
            fws_business_chat_template_ticket.FwsBusinessChatTemplateTicket
        ) = fws_business_chat_template_ticket.FwsBusinessChatTemplateTicket()
        """FwsBusinessChatTemplateTicket - チケット・マスタ・フォルダ連携業務ロジック"""
        self._fws_business_chat_template_description_import_obj: (
            fws_business_chat_template_description_import.FwsBusinessChatTemplateDescriptionImport
        ) = fws_business_chat_template_description_import.FwsBusinessChatTemplateDescriptionImport()
        """FwsBusinessChatTemplateDescriptionImport - Description解析・差分比較業務ロジック"""
        self._fws_business_chat_template_timeline_obj: (
            fws_business_chat_template_timeline.FwsBusinessChatTemplateTimeline
        ) = fws_business_chat_template_timeline.FwsBusinessChatTemplateTimeline()
        """FwsBusinessChatTemplateTimeline - 時系列タスク業務ロジック"""
        self._fws_view_chat_template_obj: fws_view_chat_template.FwsViewChatTemplate = (
            fws_view_chat_template.FwsViewChatTemplate()
        )
        """FwsViewChatTemplate - メイン画面ビューインスタンス"""

        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - セッションJSONの main セクション保持辞書"""
        self._is_key_locked: bool = False
        """bool - チケット番号ロック状態フラグ"""
        self._db_ticket_record: fws_types_chat_template.FwsTicketFullData | None = None
        """FwsTicketFullData | None - 比較・編集基準のDB保存済みチケット完全データ"""
        self._current_parsed_data: fws_types_chat_template.FwsDescriptionImportData | None = None
        """FwsDescriptionImportData | None - 現在のDescription解析構造データ"""
        self._current_tasks: list[fws_types_chat_template.FwsTimelineTaskRecord] = []
        """list[FwsTimelineTaskRecord] - 表示中チケットの時系列タスク一覧"""
        self._work_folder_candidates: list[str] = []
        """list[str] - 現在の作業フォルダ候補パスリスト"""
        self._manual_folder_candidates: list[str] = []
        """list[str] - 選択中機器の手順書フォルダ候補パスリスト"""
        self._r_spare_records: list[fws_types_chat_template.FwsRSpareMasterRecord] = []
        """list[FwsRSpareMasterRecord] - R指定予備品マスタキャッシュ"""

        self._candidate_urgencies: list[str] = []
        """list[str] - 緊急度コンボボックス候補キャッシュ"""
        self._candidate_ticket_numbers: list[str] = []
        """list[str] - チケット番号コンボボックス候補キャッシュ"""
        self._candidate_prefectures: list[str] = []
        """list[str] - 県域コンボボックス候補キャッシュ"""
        self._candidate_building_names: list[str] = []
        """list[str] - ビル名コンボボックス候補キャッシュ"""

        self._fws_view_chat_template_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッション復元とマスタ・候補・設定画面の初期読込を行い、イベントループを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_obj.start()
            # -> セッション復元・初期データ読込後にメイン画面を表示
        """
        self._load_session()
        self._load_masters_and_candidates()
        self._fws_view_chat_template_obj.mainloop()

    @fws_gui_wgt_window.on_event(
        fws_view_chat_template.FwsViewChatTemplate.EVENT_WIN_MAIN_CLOSE
    )
    def win_main_close(self) -> None:
        """
        Summary:
            セッション保存およびロガー解放を行った上でメイン画面を破棄して終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メインウィンドウの閉じるボタン押下 - ウィンドウサイズと設定を保存してアプリを終了する。
        """
        try:
            self._save_session()
        except Exception as err:
            error_message: str = f"セッション保存に失敗しました: {err}"
            fws_const_chat_template.APP_LOGGER.output_error(error_message)
            fws_gui_util_dialog.show_error(
                fws_const_chat_template.WINDOW_TITLE,
                error_message,
                parent=self._fws_view_chat_template_obj,
            )
        finally:
            try:
                fws_const_chat_template.APP_LOGGER.close()
            finally:
                self._fws_view_chat_template_obj.destroy()

    @fws_gui_wgt_window.on_event(
        fws_view_chat_template.FwsViewChatTemplate.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に共通マスタ・フォント・テーマ・候補・選択中カードを再読込します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 キー押下 - 共通マスタ・フォント・テーマ・マスタ候補・選択中カード動的要素が再読込される。
        """
        self._refresh_master_and_view()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_settings_pane.FwsViewComponentChatTemplateSettingsPane.EVENT_BTN_REFRESH_MASTER_CLICK
    )
    def btn_refresh_master_click(self) -> None:
        """
        Summary:
            マスタ・設定再読込ボタン押下時に共通マスタ・テーマ・候補を再読込します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            マスタ・設定を再読込ボタンクリック - 共通マスタと画面全体が最新化される。
        """
        self._refresh_master_and_view()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_settings_pane.FwsViewComponentChatTemplateSettingsPane.EVENT_BTN_APPLY_FONT_CLICK
    )
    def btn_apply_font_click(self) -> None:
        """
        Summary:
            フォントサイズ適用ボタン押下時の入力検証およびフォント再適用を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            適用ボタンクリック - 許容範囲内の整数であれば全画面フォントが更新されセッションへ保持される。
        """
        raw_text: str = (
            self._fws_view_chat_template_obj.fws_settings_pane_obj.get_font_size_text()
        )
        parsed_size: int | None = self._parse_valid_font_size(raw_text)
        if parsed_size is None:
            warning_message: str = fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_ERR_INVALID_FONT_SIZE,
                [
                    str(fws_const_chat_template.MIN_FONT_SIZE),
                    str(fws_const_chat_template.MAX_FONT_SIZE),
                ],
            )
            self._notify_warning_text(warning_message)
            fws_gui_util_dialog.show_warning(
                fws_const_chat_template.WINDOW_TITLE,
                warning_message,
                parent=self._fws_view_chat_template_obj,
            )
            return

        self._fws_view_chat_template_obj.fws_window_control_bar_obj.set_font_size(parsed_size)
        self._fws_view_chat_template_obj.refresh_font_and_theme(font_size=parsed_size)
        self._session_data[fws_const_chat_template.SESSION_KEY_FONT_SIZE] = parsed_size
        self._notify_info(fws_const_chat_template.MSG_INFO_UPDATED, ["フォントサイズ"])

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.EVENT_CMB_TICKET_FIELD_KEY_RELEASE
    )
    def cmb_ticket_field_key_release(self, field_key: str) -> None:
        """
        Summary:
            基本情報コンボのキー離上時に入力文字列で候補を部分一致絞り込みします。
        Args:
            field_key: str - 対象フィールドキー（urgency / ticket_number / prefecture / building_name）。
        Returns:
            None - 戻り値なし。
        UserAction:
            基本情報コンボ入力 - キャッシュ済み候補リストが部分一致で絞り込まれる。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        field_map: dict[str, tuple[ttk.Combobox, list[str]]] = {
            "urgency": (header_obj.cmb_urgency, self._candidate_urgencies),
            "ticket_number": (header_obj.cmb_ticket_number, self._candidate_ticket_numbers),
            "prefecture": (header_obj.cmb_prefecture, self._candidate_prefectures),
            "building_name": (header_obj.cmb_building_name, self._candidate_building_names),
        }
        entry: tuple[ttk.Combobox, list[str]] | None = field_map.get(field_key)
        if entry is None:
            return
        combobox, source_values = entry
        query: str = combobox.get().strip().lower()
        filtered: list[str] = [val for val in source_values if query in val.lower()]
        header_obj.set_combobox_values(field_key, filtered)

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.EVENT_CMB_TICKET_FIELD_CONFIRM
    )
    def cmb_ticket_field_confirm(self, field_key: str) -> None:
        """
        Summary:
            基本情報コンボ確定時のロック中差分更新・単一PK優先読込・相互絞り込みを実行します。
        Args:
            field_key: str - 確定されたフィールドキー。
        Returns:
            None - 戻り値なし。
        UserAction:
            基本情報コンボ選択／Enter／フォーカス離脱 - PK確定時は優先読込＆ロック、非PK時は候補のみ絞り込む。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        basic: dict[str, str] = header_obj.get_basic_data()

        if self._is_key_locked:
            # ロック中は再検索せず、基本3項目の実変化時のみ差分比較と作業フォルダリンクを更新する（同値FocusOut時は抑止）
            if self._db_ticket_record is not None and self._current_parsed_data is not None:
                is_changed: bool = (
                    basic["urgency"] != self._current_parsed_data["urgency"]
                    or basic["prefecture"] != self._current_parsed_data["prefecture"]
                    or basic["building_name"] != self._current_parsed_data["building_name"]
                )
                if is_changed:
                    self._current_parsed_data["ticket_number"] = basic["ticket_number"]
                    self._current_parsed_data["urgency"] = basic["urgency"]
                    self._current_parsed_data["prefecture"] = basic["prefecture"]
                    self._current_parsed_data["building_name"] = basic["building_name"]
                    self._compare_and_render_with_db(
                        self._db_ticket_record,
                        self._current_parsed_data,
                        prefix="入力変更を反映しました。",
                        auto_expand_desc_diff=False,
                    )
                    self._refresh_ticket_links(basic["ticket_number"], basic["prefecture"])
            return

        # 単一PK（ticket_number）確定時のみ他項目状態に関わらず DB 照会して優先読込する
        if field_key == "ticket_number" and basic["ticket_number"]:
            loaded_record: fws_types_chat_template.FwsTicketFullData | None = (
                self._fws_business_chat_template_ticket_obj.load_ticket_full(
                    basic["ticket_number"]
                )
            )
            if loaded_record is not None:
                self._apply_loaded_ticket_record(loaded_record)
                return

        if not (
            basic["urgency"]
            or basic["ticket_number"]
            or basic["prefecture"]
            or basic["building_name"]
        ):
            self._update_ticket_candidates()
            return

        candidates: fws_types_chat_template.FwsTicketCandidates = (
            self._fws_business_chat_template_ticket_obj.get_ticket_candidates(
                ticket_number=basic["ticket_number"],
                urgency=basic["urgency"],
                prefecture=basic["prefecture"],
                building_name=basic["building_name"],
            )
        )
        if not (
            candidates["urgencies"]
            or candidates["ticket_numbers"]
            or candidates["prefectures"]
            or candidates["building_names"]
        ):
            self._notify_warning(fws_const_chat_template.MSG_WARN_NO_MATCHING_TICKET)
            return

        self._apply_ticket_candidates_to_header(candidates)
        self._notify_info(fws_const_chat_template.MSG_INFO_CANDIDATES_FILTERED)

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.EVENT_BTN_SAVE_CLICK
    )
    def btn_save_click(self) -> None:
        """
        Summary:
            ヘッダー・Description・機器3階層・オンサイト予備品・保守員を集約して DB へ保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保存ボタンクリック - 入力データが保存され、チケット番号がロック状態へ遷移する。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        desc_pane_obj: (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane
        ) = self._fws_view_chat_template_obj.fws_description_pane_obj
        device_pane_obj: (
            fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane
        ) = self._fws_view_chat_template_obj.fws_device_pane_obj
        engineer_pane_obj: (
            fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane
        ) = self._fws_view_chat_template_obj.fws_engineer_pane_obj

        basic: dict[str, str] = header_obj.get_basic_data()
        payload: fws_types_chat_template.FwsTicketFullData = {
            "ticket_number": basic["ticket_number"],
            "urgency": basic["urgency"],
            "prefecture": basic["prefecture"],
            "building_name": basic["building_name"],
            "description": desc_pane_obj.get_description_text(),
            "created_at": "",
            "updated_at": "",
            "devices": device_pane_obj.get_devices_data(),
            "onsite_spares": device_pane_obj.get_onsite_spares_data(),
            "onsite_engineer": engineer_pane_obj.get_data(),
        }

        try:
            saved_full: fws_types_chat_template.FwsTicketFullData = (
                self._fws_business_chat_template_ticket_obj.save_ticket_full(payload)
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return
        except Exception as err:
            self._notify_error_text(f"保存に失敗しました: {err}")
            return

        self._db_ticket_record = saved_full
        header_obj.set_basic_data(
            saved_full["ticket_number"],
            saved_full["urgency"],
            saved_full["prefecture"],
            saved_full["building_name"],
        )
        device_pane_obj.set_devices_data(saved_full["devices"])
        device_pane_obj.set_onsite_spares_data(saved_full["onsite_spares"])
        engineer_pane_obj.set_data(saved_full["onsite_engineer"])

        self._update_ticket_candidates()
        self._refresh_engineer_history_candidates()
        self._set_key_lock_state(True)

        db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
            self._fws_business_chat_template_description_import_obj.build_db_parsed_data(
                self._to_ticket_record(saved_full)
            )
        )
        self._current_parsed_data = db_parsed_data
        desc_pane_obj.set_diff_mode(None)
        header_obj.set_basic_field_highlights(set())
        desc_pane_obj.wgt_parsed_tree.set_normal_data(db_parsed_data)

        self._refresh_ticket_links(saved_full["ticket_number"], saved_full["prefecture"])
        self._load_timeline_tasks(saved_full["ticket_number"], preserve_selection=True)
        self._notify_timeline_dynamic_parts()
        self._notify_info(
            fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
            [
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TICKET),
                saved_full["ticket_number"],
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_SAVE),
            ],
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.EVENT_BTN_DELETE_CLICK
    )
    def btn_delete_click(self) -> None:
        """
        Summary:
            確認ダイアログ承認後に現在チケットの全12テーブルを論理削除し画面をリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            削除ボタンクリック - 確認後に該当チケットが論理削除され、全画面がクリアされる。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        basic: dict[str, str] = header_obj.get_basic_data()
        ticket_number: str = basic["ticket_number"]
        if not self._is_key_locked or self._db_ticket_record is None or not ticket_number:
            self._notify_warning(
                fws_const_chat_template.MSG_WARN_NOT_LOCKED,
                [fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TICKET)],
            )
            return

        confirm_message: str = fws_const_chat_template.get_message(
            fws_const_chat_template.MSG_WARN_CONFIRM_DELETE_TICKET,
            [
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TICKET),
                ticket_number,
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_DELETE),
                basic["prefecture"],
                basic["building_name"],
            ],
        )
        confirm_title: str = fws_const_chat_template.get_message(
            fws_const_chat_template.MSG_PARAM_CONFIRM_DELETE_TITLE
        )
        if not fws_gui_util_dialog.ask_yes_no(
            confirm_title,
            confirm_message,
            parent=self._fws_view_chat_template_obj,
        ):
            return

        try:
            self._fws_business_chat_template_ticket_obj.delete_ticket(ticket_number)
        except Exception as err:
            self._notify_error_text(f"削除に失敗しました: {err}")
            return

        self._reset_all_ticket_state_and_ui()
        self._notify_info(
            fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
            [
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TICKET),
                ticket_number,
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_DELETE),
            ],
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.EVENT_BTN_UNLOCK_CLICK
    )
    def btn_unlock_click(self) -> None:
        """
        Summary:
            ロックを解除して全入力・解析・機器・保守員・時系列・内部状態を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ロック解除ボタンクリック - ロック解除とともに全画面がクリアされ、全候補が再読込される。
        """
        self._reset_all_ticket_state_and_ui()
        self._notify_info(fws_const_chat_template.MSG_INFO_UNLOCKED_AND_CLEARED)

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.EVENT_BTN_DESCRIPTION_IMPORT_CLICK
    )
    def btn_description_import_click(self) -> None:
        """
        Summary:
            Description取込モーダル子画面を起動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Description取込ボタンクリック - 取込子画面が親画面中央へモーダル表示される。
        """
        fws_event_chat_template_description_import_obj: (
            fws_event_chat_template_description_import.FwsEventChatTemplateDescriptionImport
        ) = fws_event_chat_template_description_import.FwsEventChatTemplateDescriptionImport(
            self._fws_view_chat_template_obj,
            self._apply_imported_description,
        )
        fws_event_chat_template_description_import_obj.open_dialog()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane.EVENT_BTN_TOGGLE_DESC_DIFF_CLICK
    )
    def btn_toggle_desc_diff_click(self) -> None:
        """
        Summary:
            Description欄の編集表示と差分表示を相互に切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            編集へ切替 / 差分へ切替ボタンクリック - 編集欄と差分比較欄が切り替わる。
        """
        self._fws_view_chat_template_obj.fws_description_pane_obj.toggle_diff_view()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane.EVENT_BTN_ANALYZE_COMPARE_CLICK
    )
    def btn_analyze_compare_click(self) -> None:
        """
        Summary:
            現在入力中のDescriptionを再解析し、DB保存値との比較・通常表示を切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            解析・比較ボタンクリック - Descriptionが再解析され、登録済みなら差分比較が表示される。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        desc_pane_obj: (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane
        ) = self._fws_view_chat_template_obj.fws_description_pane_obj
        basic: dict[str, str] = header_obj.get_basic_data()

        try:
            parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
                self._fws_business_chat_template_description_import_obj.parse_description(
                    desc_pane_obj.get_description_text()
                )
            )
        except ValueError as err:
            self._notify_warning_text(str(err))
            return

        # 抽出できた県域・ビル名は上部へ同期し、未抽出時は画面現在値を解析結果側へ引き継ぐ
        if parsed_data["prefecture"]:
            header_obj.set_prefecture(parsed_data["prefecture"])
        else:
            parsed_data["prefecture"] = basic["prefecture"]

        if parsed_data["building_name"]:
            header_obj.set_building_name(parsed_data["building_name"])
        else:
            parsed_data["building_name"] = basic["building_name"]

        # ロック中は主キーを保護し、未ロックかつ画面空時のみ抽出値を同期する
        if self._is_key_locked or basic["ticket_number"]:
            parsed_data["ticket_number"] = basic["ticket_number"]
        elif parsed_data["ticket_number"]:
            header_obj.set_ticket_number(parsed_data["ticket_number"])

        if basic["urgency"]:
            parsed_data["urgency"] = basic["urgency"]
        elif parsed_data["urgency"]:
            header_obj.set_urgency(parsed_data["urgency"])

        self._current_parsed_data = parsed_data
        target_ticket_number: str = parsed_data["ticket_number"].strip()
        existing_record: fws_types_chat_template.FwsTicketFullData | None = (
            self._fws_business_chat_template_ticket_obj.load_ticket_full(target_ticket_number)
            if target_ticket_number
            else None
        )
        if existing_record is None:
            self._db_ticket_record = None
            desc_pane_obj.set_diff_mode(None)
            header_obj.set_basic_field_highlights(set())
            desc_pane_obj.wgt_parsed_tree.set_normal_data(parsed_data)
            self._notify_info_text(
                f"解析しました。（DB未登録 / 機器: {len(parsed_data['devices'])}台 / "
                f"親工程: {len(parsed_data['steps'])}件）"
            )
            return

        self._db_ticket_record = existing_record
        self._compare_and_render_with_db(
            existing_record,
            parsed_data,
            prefix="解析・比較しました。",
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane.EVENT_BTN_APPLY_PARSED_DEVICES_CLICK
    )
    def btn_apply_parsed_devices_click(self) -> None:
        """
        Summary:
            解析済み機器情報を左ペイン「機器・予備品」タブへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            機器・予備品へ反映ボタンクリック - 既存機器有無の確認後に機器・予備品タブへ反映される。
        """
        if self._current_parsed_data is None or not self._current_parsed_data["devices"]:
            self._notify_warning_text(
                "反映対象の解析済み機器情報がありません。先にDescription取込または解析・比較を実行してください。"
            )
            return

        converted_devices: list[fws_types_chat_template.FwsTicketDeviceData] = (
            self._fws_business_chat_template_description_import_obj.convert_parsed_devices_to_ticket_devices(
                self._current_parsed_data["devices"]
            )
        )
        device_pane_obj: (
            fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane
        ) = self._fws_view_chat_template_obj.fws_device_pane_obj
        existing_devices: list[fws_types_chat_template.FwsTicketDeviceData] = (
            device_pane_obj.get_devices_data()
        )

        if existing_devices:
            # 実在APIの ask_yes_no ＋ ask_ok_cancel の2段階で 上書き / 末尾追記 / 中断 を選択させる
            should_overwrite: bool = fws_gui_util_dialog.ask_yes_no(
                fws_const_chat_template.WINDOW_TITLE,
                "既に作業対象機器が登録されています。\n解析結果で上書きしますか？\n"
                "（「いいえ」を選択すると末尾追記または中断を選べます）",
                parent=self._fws_view_chat_template_obj,
            )
            if should_overwrite:
                target_devices = converted_devices
            else:
                should_append: bool = fws_gui_util_dialog.ask_ok_cancel(
                    fws_const_chat_template.WINDOW_TITLE,
                    "既存の作業対象機器を保持したまま、末尾へ追記しますか？\n"
                    "（キャンセルで反映を中断します）",
                    parent=self._fws_view_chat_template_obj,
                )
                if not should_append:
                    return
                target_devices = existing_devices + converted_devices
        else:
            target_devices = converted_devices

        device_pane_obj.set_devices_data(target_devices)
        self._fws_view_chat_template_obj.nbk_left.select(device_pane_obj)
        self._notify_timeline_dynamic_parts()
        self._notify_info(fws_const_chat_template.MSG_INFO_UPDATED, ["作業対象機器"])

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_hyperlink.FwsHyperlink.EVENT_TXT_HYPERLINK_CLICK,
        scope=fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.SCOPE_TICKET_URL,
    )
    def lnk_ticket_url_click(self, url: str) -> None:
        """
        Summary:
            チケットURLリンククリック時に既定ブラウザで対象URLを開きます。
        Args:
            url: str - クリックされたURL文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            チケットURLクリック - 既定ブラウザでチケットURLが開かれる。
        """
        if url:
            fws_process.open_url(url)

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_hyperlink.FwsHyperlink.EVENT_TXT_HYPERLINK_CLICK,
        scope=fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader.SCOPE_WORK_FOLDER,
    )
    def lnk_work_folder_click(self, url: str) -> None:
        """
        Summary:
            作業フォルダリンククリック時に候補選択またはエクスプローラー起動を行います。
        Args:
            url: str - リンクに設定されているパス文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            作業フォルダクリック - 複数候補時は選択ダイアログ表示後、単一候補時は直接エクスプローラーが開く。
        """
        candidates: list[str] = (
            self._work_folder_candidates
            if self._work_folder_candidates
            else ([url] if url else [])
        )
        self._open_folder_candidates(
            candidates,
            "作業フォルダの選択",
            "開く作業フォルダを選択してください。",
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_hyperlink.FwsHyperlink.EVENT_TXT_HYPERLINK_CLICK,
        scope=fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane.SCOPE_DEVICE_MANUAL,
    )
    def lnk_device_manual_click(self, url: str) -> None:
        """
        Summary:
            手順書フォルダリンククリック時に候補選択またはエクスプローラー起動を行います。
        Args:
            url: str - リンクに設定されているパス文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            手順書フォルダクリック - 複数候補時は選択ダイアログ表示後、単一候補時は直接エクスプローラーが開く。
        """
        candidates: list[str] = (
            self._manual_folder_candidates
            if self._manual_folder_candidates
            else ([url] if url else [])
        )
        self._open_folder_candidates(
            candidates,
            "手順書フォルダの選択",
            "開く手順書フォルダを選択してください。",
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane.EVENT_TRV_DEVICE_SELECT
    )
    def trv_device_select(self, model_name: str) -> None:
        """
        Summary:
            作業対象機器選択変更時に手順書フォルダを検索してリンク表示を更新します。
        Args:
            model_name: str - 選択機器の機種名。
        Returns:
            None - 戻り値なし。
        UserAction:
            機器ツリー行選択／機種名編集 - 対応する手順書フォルダリンクが更新される。
        """
        docs: list[str] = self._fws_business_chat_template_ticket_obj.get_device_docs(
            model_name
        )
        self._manual_folder_candidates = docs
        self._fws_view_chat_template_obj.fws_device_pane_obj.set_manual_folder_link(
            docs[0] if docs else ""
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_folder_file_list.FwsFolderFileList.EVENT_LST_FOLDER_FILE_DOUBLE_CLICK,
        scope=fws_view_timeline_card_chat_template_onsite_prep.FwsViewTimelineCardChatTemplateOnsitePrep.SCOPE_CHECKSHEET_FILES,
    )
    def lst_checksheet_file_double_click(self, file_path: str) -> None:
        """
        Summary:
            LEDチェックシート一覧ダブルクリック時に一時コピーを作成して OS 起動します。
        Args:
            file_path: str - ダブルクリックされたファイルパス。
        Returns:
            None - 戻り値なし。
        UserAction:
            チェックシートファイルダブルクリック - 一時フォルダへコピーされて OS 既定アプリで開かれる。
        """
        try:
            copied_path: str = (
                self._fws_business_chat_template_ticket_obj.open_checksheet_file(
                    file_path
                )
            )
        except FileNotFoundError as err:
            self._notify_warning_text(str(err))
            return
        except Exception as err:
            self._notify_error_text(f"チェックシート起動に失敗しました: {err}")
            return

        self._notify_info(
            fws_const_chat_template.MSG_INFO_LAUNCHED,
            [Path(copied_path).name],
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_CELL_CHANGE,
        scope=fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane.SCOPE_TARGET_DEVICES,
    )
    def trv_target_devices_cell_change(self, info: dict[str, str]) -> None:
        """
        Summary:
            作業対象機器3階層ツリーのセル編集確定時に自動補完と通知を行います。
        Args:
            info: dict[str, str] - FwsTreeviewHierarchyEditable 編集結果辞書。
        Returns:
            None - 戻り値なし。
        UserAction:
            作業対象機器ツリーのセル編集確定 - R指定予備品補完・手順書更新・カード連動が行われる。
        """
        self._fws_view_chat_template_obj.fws_device_pane_obj.handle_target_cell_change(
            info
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_CELL_CHANGE,
        scope=fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane.SCOPE_ONSITE_SPARES,
    )
    def trv_onsite_spares_cell_change(self, info: dict[str, str]) -> None:
        """
        Summary:
            オンサイト予備品ツリーのセル編集確定時に自動補完と通知を行います。
        Args:
            info: dict[str, str] - FwsTreeviewHierarchyEditable 編集結果辞書。
        Returns:
            None - 戻り値なし。
        UserAction:
            オンサイト予備品ツリーのセル編集確定 - 背番号補完およびカード連動が行われる。
        """
        self._fws_view_chat_template_obj.fws_device_pane_obj.handle_onsite_spare_cell_change(
            info
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_CELL_CHANGE,
        scope=fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane.SCOPE_ENGINEER_PHONES,
    )
    def trv_engineer_phones_cell_change(self, _info: dict[str, str]) -> None:
        """
        Summary:
            連絡先電話番号ツリーのセル編集確定時に表示中カードへ変更を通知します。
        Args:
            _info: dict[str, str] - 編集結果辞書（未使用）。
        Returns:
            None - 戻り値なし。
        UserAction:
            電話番号ツリーのセル編集確定 - 表示中タスクカードの動的要素が同期される。
        """
        self._notify_timeline_dynamic_parts()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_hierarchy_editable.FwsTreeviewHierarchyEditable.EVENT_TRV_HIERARCHY_CELL_CHANGE,
        scope=fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane.SCOPE_ENGINEER_AFFILIATIONS,
    )
    def trv_engineer_affiliations_cell_change(self, _info: dict[str, str]) -> None:
        """
        Summary:
            所属・保守員ツリーのセル編集確定時に表示中カードへ変更を通知します。
        Args:
            _info: dict[str, str] - 編集結果辞書（未使用）。
        Returns:
            None - 戻り値なし。
        UserAction:
            所属・保守員ツリーのセル編集確定 - 表示中タスクカードの動的要素が同期される。
        """
        self._notify_timeline_dynamic_parts()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane.EVENT_DEVICE_DATA_CHANGE
    )
    def device_data_change(self) -> None:
        """
        Summary:
            機器・予備品データ変更時に表示中タスクカードの動的要素を再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            機器・パーツ・予備品の追加／削除／編集 - 表示中タスクカードの動的要素が最新化される。
        """
        self._notify_timeline_dynamic_parts()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane.EVENT_ENGINEER_DATA_CHANGE
    )
    def engineer_data_change(self) -> None:
        """
        Summary:
            保守員データ変更時に表示中タスクカードの動的要素を再同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保守員情報の変更 - 表示中タスクカードの動的要素が最新化される。
        """
        self._notify_timeline_dynamic_parts()

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList.EVENT_CMB_TIMELINE_CATEGORY_SELECT
    )
    def cmb_timeline_category_select(self, category_name: str) -> None:
        """
        Summary:
            時系列の作業分類選択変更時に追加対象タスクコンボの候補を更新します。
        Args:
            category_name: str - 選択された作業分類名。
        Returns:
            None - 戻り値なし。
        UserAction:
            時系列分類コンボ選択 - 選択分類に属するタスクテンプレート候補が表示される。
        """
        templates: list[fws_types_chat_template.FwsTaskTemplateRecord] = (
            self._fws_business_chat_template_ticket_obj.get_task_templates_by_category(
                category_name
            )
        )
        self._fws_view_chat_template_obj.fws_timeline_list_obj.set_task_templates(
            [
                {
                    "task_template_id": tmpl["task_template_id"],
                    "category_name": tmpl["category_name"],
                    "task_name": tmpl["task_name"],
                }
                for tmpl in templates
            ]
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList.EVENT_BTN_TIMELINE_ADD_CLICK
    )
    def btn_timeline_add_click(self) -> None:
        """
        Summary:
            現在時刻で選択テンプレートのタスクを時系列へ追加し自動選択します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            時系列「＋追加」ボタンクリック - タスクが登録・一覧表示・自動選択される。
        """
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if not self._is_key_locked or not ticket_number:
            self._notify_warning(
                fws_const_chat_template.MSG_WARN_NOT_LOCKED_SAVE_FIRST,
                [
                    fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TICKET),
                    fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_SAVE),
                ],
            )
            return

        timeline_list_obj: (
            fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList
        ) = self._fws_view_chat_template_obj.fws_timeline_list_obj
        selected_tmpl: dict[str, str] | None = timeline_list_obj.get_selected_template()
        if selected_tmpl is None:
            return

        task_time: str = datetime.now().strftime("%H:%M")
        created_task: fws_types_chat_template.FwsTimelineTaskRecord = (
            self._fws_business_chat_template_timeline_obj.add_task(
                ticket_number=ticket_number,
                task_template_id=selected_tmpl["task_template_id"],
                category_name=selected_tmpl["category_name"],
                task_name=selected_tmpl["task_name"],
                task_time=task_time,
            )
        )
        self._load_timeline_tasks(
            ticket_number,
            select_item_number=created_task["item_number"],
        )
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.show_task(
            created_task,
            self._build_card_context(created_task["item_number"]),
        )
        self._notify_info(
            fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
            [
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TASK),
                created_task["task_name"],
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_PARAM_ADD_TO_TIMELINE
                ),
            ],
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList.EVENT_TRV_TIMELINE_SELECT
    )
    def trv_timeline_select(self, item_number: int | None) -> None:
        """
        Summary:
            時系列一覧の行選択に応じてワークスペース表示を切り替えます。
        Args:
            item_number: int | None - 選択されたタスク連番。未選択時は None。
        Returns:
            None - 戻り値なし。
        UserAction:
            時系列一覧の行選択 - 対応するタスクカードとメモがワークスペースへ表示される。
        """
        workspace_obj: (
            fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace
        ) = self._fws_view_chat_template_obj.fws_timeline_workspace_obj
        if item_number is None:
            workspace_obj.clear()
            return
        task: fws_types_chat_template.FwsTimelineTaskRecord | None = (
            self._find_current_task(item_number)
        )
        if task is None:
            workspace_obj.clear()
            return
        if workspace_obj.get_current_item_number() == item_number:
            return
        workspace_obj.show_task(task, self._build_card_context(item_number))

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList.EVENT_TRV_TIMELINE_REORDER
    )
    def trv_timeline_reorder(self, ordered_item_numbers: list[int]) -> None:
        """
        Summary:
            D&D 並べ替え確定時に DB の表示順と内部キャッシュを同期します。
        Args:
            ordered_item_numbers: list[int] - 並べ替え後の item_number リスト。
        Returns:
            None - 戻り値なし。
        UserAction:
            時系列タスクのドラッグ並べ替え - DB 表示順が更新され、ステータスバーへ通知される。
        """
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if not self._is_key_locked or not ticket_number:
            return

        self._fws_business_chat_template_timeline_obj.reorder_tasks(
            ticket_number,
            ordered_item_numbers,
        )
        task_map: dict[int, fws_types_chat_template.FwsTimelineTaskRecord] = {
            task["item_number"]: task for task in self._current_tasks
        }
        reordered: list[fws_types_chat_template.FwsTimelineTaskRecord] = []
        for idx, item_no in enumerate(ordered_item_numbers):
            task: fws_types_chat_template.FwsTimelineTaskRecord | None = task_map.get(item_no)
            if task is not None:
                task["display_order"] = idx
                reordered.append(task)
        self._current_tasks = reordered
        self._notify_info(
            fws_const_chat_template.MSG_INFO_UPDATED,
            [
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_PARAM_TIMELINE_CARD_ORDER
                )
            ],
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList.EVENT_BTN_TIMELINE_DELETE_CLICK
    )
    def btn_timeline_delete_click(self) -> None:
        """
        Summary:
            選択中の時系列タスクを確認ダイアログ後に論理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            時系列「削除」ボタンクリック - 確認後に該当タスクが論理削除されワークスペースがクリアされる。
        """
        timeline_list_obj: (
            fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList
        ) = self._fws_view_chat_template_obj.fws_timeline_list_obj
        item_number: int | None = timeline_list_obj.get_selected_item_number()
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if item_number is None or not self._is_key_locked or not ticket_number:
            return

        target_task: fws_types_chat_template.FwsTimelineTaskRecord | None = (
            self._find_current_task(item_number)
        )
        task_name: str = target_task["task_name"] if target_task is not None else str(item_number)
        confirm_title: str = fws_const_chat_template.get_message(
            fws_const_chat_template.MSG_PARAM_CONFIRM_DELETE_TITLE
        )
        if not fws_gui_util_dialog.ask_yes_no(
            confirm_title,
            f"タスク [{task_name}] を削除しますか？",
            parent=self._fws_view_chat_template_obj,
        ):
            return

        self._fws_business_chat_template_timeline_obj.delete_task(
            ticket_number,
            item_number,
        )
        self._load_timeline_tasks(ticket_number)
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.clear()
        self._notify_info(
            fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
            [
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TASK),
                task_name,
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_DELETE),
            ],
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace.EVENT_ENT_TIMELINE_TIME_CHANGE
    )
    def ent_timeline_time_change(self, item_number: int, task_time: str) -> None:
        """
        Summary:
            選択中タスクの時刻変更を永続化し、時系列一覧表示を更新します。
        Args:
            item_number: int - 対象タスク連番。
            task_time: str - 更新後の時刻文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            ワークスペース時刻確定 - DB と一覧行の時刻表示が更新される。
        """
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if not self._is_key_locked or not ticket_number:
            return

        self._fws_business_chat_template_timeline_obj.update_task_time(
            ticket_number,
            item_number,
            task_time,
        )
        task: fws_types_chat_template.FwsTimelineTaskRecord | None = (
            self._find_current_task(item_number)
        )
        is_completed: bool = False
        if task is not None:
            task["task_time"] = task_time
            is_completed = task["is_completed"]
        self._fws_view_chat_template_obj.fws_timeline_list_obj.update_task_row(
            item_number,
            task_time,
            is_completed,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace.EVENT_CHK_TIMELINE_COMPLETE_CLICK
    )
    def chk_timeline_complete_click(self, item_number: int, is_completed: bool) -> None:
        """
        Summary:
            選択中タスクの作業完了状態を永続化し、一覧行表示とカードロックを切り替えます。
        Args:
            item_number: int - 対象タスク連番。
            is_completed: bool - 作業完了フラグ。
        Returns:
            None - 戻り値なし。
        UserAction:
            ワークスペース「作業完了」チェック切替 - 一覧状態とカードロックが同期される。
        """
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if not self._is_key_locked or not ticket_number:
            return

        self._fws_business_chat_template_timeline_obj.update_task_completed(
            ticket_number,
            item_number,
            is_completed,
        )
        task: fws_types_chat_template.FwsTimelineTaskRecord | None = (
            self._find_current_task(item_number)
        )
        task_time: str = ""
        task_name: str = str(item_number)
        if task is not None:
            task["is_completed"] = is_completed
            task_time = task["task_time"]
            task_name = task["task_name"]

        self._fws_view_chat_template_obj.fws_timeline_list_obj.update_task_row(
            item_number,
            task_time,
            is_completed,
        )
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.set_card_disabled(
            is_completed
        )

        if is_completed:
            self._notify_info(
                fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
                [
                    fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TASK),
                    task_name,
                    fws_const_chat_template.get_message(
                        fws_const_chat_template.MSG_PARAM_COMPLETE_WORK
                    ),
                ],
            )
        else:
            self._notify_info(
                fws_const_chat_template.MSG_INFO_TASK_UNCOMPLETED,
                [
                    fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TASK),
                    task_name,
                ],
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace.EVENT_TXT_TIMELINE_MEMO_CHANGE
    )
    def txt_timeline_memo_change(self, item_number: int, memo: str) -> None:
        """
        Summary:
            選択中タスクのメモ本文変更を永続化し、内部キャッシュを同期します。
        Args:
            item_number: int - 対象タスク連番。
            memo: str - 更新後のメモ本文。
        Returns:
            None - 戻り値なし。
        UserAction:
            ワークスペースメモ欄のフォーカス離脱 - メモ本文が DB へ保存される。
        """
        self._save_task_memo_sync(item_number, memo)
    #endregion

    #region Private Methods
    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON から画面サイズ・制御バー・フォントサイズ・全サッシュ位置を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = fws_json.load_json_section(
            fws_const_chat_template.FWS_APP_PATHS.path_app_session_file,
            fws_const_chat_template.SESSION_SECTION_MAIN,
        )
        self._fws_view_chat_template_obj.set_window_size(
            self._session_data.get(fws_const_chat_template.SESSION_KEY_WINDOW_WIDTH),
            self._session_data.get(fws_const_chat_template.SESSION_KEY_WINDOW_HEIGHT),
        )
        saved_font_size: Any = self._session_data.get(
            fws_const_chat_template.SESSION_KEY_FONT_SIZE
        )
        parsed_font_size: int | None = self._parse_valid_font_size(saved_font_size)
        self._fws_view_chat_template_obj.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(fws_const_chat_template.SESSION_KEY_DARK_MODE),
            topmost=self._session_data.get(fws_const_chat_template.SESSION_KEY_TOPMOST),
            alpha=self._session_data.get(fws_const_chat_template.SESSION_KEY_ALPHA),
            font_size=parsed_font_size,
        )
        self._fws_view_chat_template_obj.fws_settings_pane_obj.set_font_size(
            self._fws_view_chat_template_obj.fws_window_control_bar_obj.get_font_size()
        )

        self._fws_view_chat_template_obj.fws_paned_window_main_obj.set_sash_positions(
            self._session_data.get(fws_const_chat_template.SESSION_KEY_MAIN_SASH_POSITIONS)
        )
        self._fws_view_chat_template_obj.fws_paned_window_timeline_obj.set_sash_positions(
            self._session_data.get(
                fws_const_chat_template.SESSION_KEY_TIMELINE_SASH_POSITIONS
            )
        )
        self._fws_view_chat_template_obj.fws_description_pane_obj.set_sash_positions(
            self._session_data.get(fws_const_chat_template.SESSION_KEY_DESC_SASH_POSITIONS)
        )
        self._fws_view_chat_template_obj.fws_device_pane_obj.set_sash_positions(
            self._session_data.get(fws_const_chat_template.SESSION_KEY_DEVICE_SASH_POSITIONS)
        )
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.set_sash_positions(
            self._session_data.get(
                fws_const_chat_template.SESSION_KEY_WORKSPACE_SASH_POSITIONS
            )
        )

    def _save_session(self) -> None:
        """
        Summary:
            通常表示時ウィンドウサイズ・制御バー状態・有効サッシュ位置をセッション JSON へ保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = (
            self._fws_view_chat_template_obj.get_normal_window_size()
        )
        if normal_size is not None:
            (
                self._session_data[fws_const_chat_template.SESSION_KEY_WINDOW_WIDTH],
                self._session_data[fws_const_chat_template.SESSION_KEY_WINDOW_HEIGHT],
            ) = normal_size

        control_state: dict[str, Any] = (
            self._fws_view_chat_template_obj.fws_window_control_bar_obj.get_state()
        )
        self._session_data[fws_const_chat_template.SESSION_KEY_TOPMOST] = control_state[
            "topmost"
        ]
        self._session_data[fws_const_chat_template.SESSION_KEY_ALPHA] = control_state[
            "alpha"
        ]
        self._session_data[fws_const_chat_template.SESSION_KEY_DARK_MODE] = control_state[
            "dark_mode"
        ]
        self._session_data[fws_const_chat_template.SESSION_KEY_FONT_SIZE] = control_state[
            "font_size"
        ]

        # 未描画・非表示時の 0 や負値で前回有効なサッシュ位置を上書きしないよう全正数時のみ保存する
        sash_targets: tuple[tuple[str, list[int]], ...] = (
            (
                fws_const_chat_template.SESSION_KEY_MAIN_SASH_POSITIONS,
                self._fws_view_chat_template_obj.fws_paned_window_main_obj.get_sash_positions(),
            ),
            (
                fws_const_chat_template.SESSION_KEY_TIMELINE_SASH_POSITIONS,
                self._fws_view_chat_template_obj.fws_paned_window_timeline_obj.get_sash_positions(),
            ),
            (
                fws_const_chat_template.SESSION_KEY_DESC_SASH_POSITIONS,
                self._fws_view_chat_template_obj.fws_description_pane_obj.get_sash_positions(),
            ),
            (
                fws_const_chat_template.SESSION_KEY_DEVICE_SASH_POSITIONS,
                self._fws_view_chat_template_obj.fws_device_pane_obj.get_sash_positions(),
            ),
            (
                fws_const_chat_template.SESSION_KEY_WORKSPACE_SASH_POSITIONS,
                self._fws_view_chat_template_obj.fws_timeline_workspace_obj.get_sash_positions(),
            ),
        )
        for session_key, positions in sash_targets:
            if positions and all(pos > 0 for pos in positions):
                self._session_data[session_key] = positions

        fws_json.save_json_section(
            fws_const_chat_template.FWS_APP_PATHS.path_app_session_file,
            fws_const_chat_template.SESSION_SECTION_MAIN,
            self._session_data,
        )

    def _refresh_master_and_view(self) -> None:
        """
        Summary:
            共通マスタを再初期化し、フォント・テーマ・各マスタ候補・表示中カードを再読込します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        try:
            fws_common_master.initialize(
                fws_const_chat_template.FWS_APP_PATHS.path_master_common_db,
                fws_const_chat_template.APP_TOOL_ID,
            )
            fws_const_chat_template.reload_master_values()

            # リフレッシュ時は制御バーで設定中の現在フォントサイズを維持する
            current_font_size: int = (
                self._fws_view_chat_template_obj.fws_window_control_bar_obj.get_font_size()
            )
            self._fws_view_chat_template_obj.refresh_font_and_theme(
                font_size=current_font_size
            )
            self._load_masters_and_candidates()
            self._fws_view_chat_template_obj.fws_timeline_workspace_obj.refresh_dynamic_parts()
            self._notify_info(
                fws_const_chat_template.MSG_INFO_UPDATED,
                ["マスタ・設定"],
            )
        except Exception as err:
            self._notify_error_text(f"マスタ再読込に失敗しました: {err}")

    def _load_masters_and_candidates(self) -> None:
        """
        Summary:
            チケット候補・機器／パーツ／予備品マスタ・保守員履歴・時系列テンプレート・設定一覧を読み込みます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._update_ticket_candidates()

        device_pane_obj: (
            fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane
        ) = self._fws_view_chat_template_obj.fws_device_pane_obj
        device_pane_obj.set_model_candidates(
            self._fws_business_chat_template_ticket_obj.get_device_model_names()
        )
        device_pane_obj.set_part_candidates(
            self._fws_business_chat_template_ticket_obj.get_part_names()
        )
        self._r_spare_records = (
            self._fws_business_chat_template_ticket_obj.get_r_spare_masters()
        )
        device_pane_obj.set_r_spare_records(self._r_spare_records)

        self._refresh_engineer_history_candidates()

        timeline_list_obj: (
            fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList
        ) = self._fws_view_chat_template_obj.fws_timeline_list_obj
        current_category: str = timeline_list_obj.get_selected_category() or "ALL"
        categories: list[str] = (
            self._fws_business_chat_template_ticket_obj.get_work_categories()
        )
        timeline_list_obj.set_categories(categories, selected=current_category)
        self.cmb_timeline_category_select(timeline_list_obj.get_selected_category())

        settings_pane_obj: (
            fws_view_component_chat_template_settings_pane.FwsViewComponentChatTemplateSettingsPane
        ) = self._fws_view_chat_template_obj.fws_settings_pane_obj
        display_font_size: int = (
            self._fws_view_chat_template_obj.fws_window_control_bar_obj.get_font_size()
        )
        settings_pane_obj.set_font_size(display_font_size)
        settings_pane_obj.set_master_settings(
            [
                ("APP_FONT_NAME", fws_const_chat_template.APP_FONT_NAME),
                ("APP_FONT_SIZE", str(fws_const_chat_template.APP_FONT_SIZE)),
                ("MIN_FONT_SIZE", str(fws_const_chat_template.MIN_FONT_SIZE)),
                ("MAX_FONT_SIZE", str(fws_const_chat_template.MAX_FONT_SIZE)),
                ("TICKET_URL_TEMPLATE", fws_const_chat_template.TICKET_URL_TEMPLATE),
                (
                    "ONSITE_BEHAVIOR_NOTICE_URL",
                    fws_const_chat_template.ONSITE_BEHAVIOR_NOTICE_URL,
                ),
                ("WORK_FOLDER_ROOT_PATH", fws_const_chat_template.WORK_FOLDER_ROOT_PATH),
                (
                    "MANUAL_FOLDER_ROOT_PATH",
                    fws_const_chat_template.MANUAL_FOLDER_ROOT_PATH,
                ),
                (
                    "CHECKSHEET_FOLDER_ROOT_PATH",
                    fws_const_chat_template.CHECKSHEET_FOLDER_ROOT_PATH,
                ),
                (
                    "DEVICE_NOTES_FOLDER_ROOT_PATH",
                    fws_const_chat_template.DEVICE_NOTES_FOLDER_ROOT_PATH,
                ),
                (
                    "DEVICE_NOTE_IMAGE_EXTENSIONS",
                    ", ".join(fws_const_chat_template.DEVICE_NOTE_IMAGE_EXTENSIONS),
                ),
            ]
        )

    def _refresh_engineer_history_candidates(self) -> None:
        """
        Summary:
            過去チケットから集約した保守員履歴候補を保守員ペインへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        history_candidates: fws_types_chat_template.FwsEngineerHistoryCandidates = (
            self._fws_business_chat_template_ticket_obj.get_engineer_history_candidates()
        )
        self._fws_view_chat_template_obj.fws_engineer_pane_obj.set_history_candidates(
            history_candidates
        )

    def _update_ticket_candidates(self) -> None:
        """
        Summary:
            DBから全登録チケットの基本4項目候補を取得してヘッダーへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: fws_types_chat_template.FwsTicketCandidates = (
            self._fws_business_chat_template_ticket_obj.get_ticket_candidates()
        )
        self._apply_ticket_candidates_to_header(candidates)

    def _apply_ticket_candidates_to_header(
        self,
        candidates: fws_types_chat_template.FwsTicketCandidates,
    ) -> None:
        """
        Summary:
            候補辞書をキャッシュへ保存し、ヘッダーコンボボックスへ反映します。
        Args:
            candidates: fws_types_chat_template.FwsTicketCandidates - 候補辞書。
        Returns:
            None - 戻り値なし。
        """
        urgencies: list[str] = (
            candidates["urgencies"]
            if candidates["urgencies"]
            else self._merge_urgency_candidates([])
        )
        if self._is_key_locked:
            urgencies = self._merge_urgency_candidates(urgencies)

        self._candidate_urgencies = urgencies
        self._candidate_ticket_numbers = list(candidates["ticket_numbers"])
        self._candidate_prefectures = list(candidates["prefectures"])
        self._candidate_building_names = list(candidates["building_names"])
        self._fws_view_chat_template_obj.fws_ticket_header_obj.set_candidates(
            self._candidate_urgencies,
            self._candidate_ticket_numbers,
            self._candidate_prefectures,
            self._candidate_building_names,
        )

    def _merge_urgency_candidates(self, db_urgencies: list[str]) -> list[str]:
        """
        Summary:
            DB候補と正規4段階緊急度（URGENCY_LEVELS）を重複なしで統合します。
        Args:
            db_urgencies: list[str] - DB取得済み緊急度リスト。
        Returns:
            list[str] - 重複排除済み緊急度リスト。
        """
        merged: list[str] = list(db_urgencies)
        for level in fws_const_chat_template.URGENCY_LEVELS:
            if level not in merged:
                merged.append(level)
        return merged

    def _set_key_lock_state(self, is_locked: bool) -> None:
        """
        Summary:
            チケット番号ロック状態を更新し、ヘッダー表示および緊急度候補を同期します。
        Args:
            is_locked: bool - ロックする場合は True、解除する場合は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_key_locked = is_locked
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        header_obj.set_key_locked(is_locked)
        if is_locked:
            merged_urgencies: list[str] = self._merge_urgency_candidates(
                self._candidate_urgencies
            )
            self._candidate_urgencies = merged_urgencies
            header_obj.set_combobox_values("urgency", merged_urgencies)

    def _apply_loaded_ticket_record(
        self,
        record: fws_types_chat_template.FwsTicketFullData,
    ) -> None:
        """
        Summary:
            DBから取得した完全チケットデータを全画面ペイン・時系列・リンクへ反映してロックします。
        Args:
            record: fws_types_chat_template.FwsTicketFullData - 読込済みチケット完全データ。
        Returns:
            None - 戻り値なし。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        desc_pane_obj: (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane
        ) = self._fws_view_chat_template_obj.fws_description_pane_obj
        device_pane_obj: (
            fws_view_component_chat_template_device_pane.FwsViewComponentChatTemplateDevicePane
        ) = self._fws_view_chat_template_obj.fws_device_pane_obj
        engineer_pane_obj: (
            fws_view_component_chat_template_engineer_pane.FwsViewComponentChatTemplateEngineerPane
        ) = self._fws_view_chat_template_obj.fws_engineer_pane_obj

        self._db_ticket_record = record
        header_obj.set_basic_data(
            record["ticket_number"],
            record["urgency"],
            record["prefecture"],
            record["building_name"],
        )
        header_obj.set_basic_field_highlights(set())

        desc_pane_obj.set_description_text(record["description"])
        desc_pane_obj.set_diff_mode(None)
        db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
            self._fws_business_chat_template_description_import_obj.build_db_parsed_data(
                self._to_ticket_record(record)
            )
        )
        self._current_parsed_data = db_parsed_data
        desc_pane_obj.wgt_parsed_tree.set_normal_data(db_parsed_data)

        device_pane_obj.set_devices_data(record["devices"])
        device_pane_obj.set_onsite_spares_data(record["onsite_spares"])
        engineer_pane_obj.set_data(record["onsite_engineer"])
        self._manual_folder_candidates = []

        self._set_key_lock_state(True)
        self._refresh_ticket_links(record["ticket_number"], record["prefecture"])
        self._load_timeline_tasks(record["ticket_number"])
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.clear()
        self._notify_info(
            fws_const_chat_template.MSG_INFO_TARGET_LOADED,
            [
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_TICKET),
                record["ticket_number"],
            ],
        )

    def _apply_imported_description(
        self,
        parsed_data: fws_types_chat_template.FwsDescriptionImportData,
    ) -> None:
        """
        Summary:
            Description取込子画面から受け取った解析結果をメイン画面へ反映します。
        Description:
            未ロック時のみチケット番号を含めた基本項目を反映し、ロック中は主キーを保護します。
            DB照会を行い、未登録なら通常2列ツリー、登録済みならDBとの差分比較を表示します（DB書込なし）。
        Args:
            parsed_data: fws_types_chat_template.FwsDescriptionImportData - 取込子画面で解析されたデータ。
        Returns:
            None - 戻り値なし。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        desc_pane_obj: (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane
        ) = self._fws_view_chat_template_obj.fws_description_pane_obj

        was_locked: bool = self._is_key_locked
        if was_locked:
            locked_ticket_number: str = header_obj.get_ticket_number()
            parsed_data["ticket_number"] = locked_ticket_number
            header_obj.set_urgency(parsed_data["urgency"])
            header_obj.set_prefecture(parsed_data["prefecture"])
            header_obj.set_building_name(parsed_data["building_name"])
            target_ticket_number: str = locked_ticket_number
        else:
            header_obj.set_basic_data(
                parsed_data["ticket_number"],
                parsed_data["urgency"],
                parsed_data["prefecture"],
                parsed_data["building_name"],
            )
            target_ticket_number = parsed_data["ticket_number"].strip()

        desc_pane_obj.set_description_text(parsed_data["description"])
        self._current_parsed_data = parsed_data

        existing_record: fws_types_chat_template.FwsTicketFullData | None = (
            self._fws_business_chat_template_ticket_obj.load_ticket_full(target_ticket_number)
            if target_ticket_number
            else None
        )
        if existing_record is None:
            self._db_ticket_record = None
            self._set_key_lock_state(False)
            desc_pane_obj.set_diff_mode(None)
            header_obj.set_basic_field_highlights(set())
            desc_pane_obj.wgt_parsed_tree.set_normal_data(parsed_data)
            self._refresh_ticket_links(target_ticket_number, parsed_data["prefecture"])
            self._fws_view_chat_template_obj.nbk_left.select(desc_pane_obj)
            self._notify_info_text(
                f"Descriptionを取り込みました。（新規 / DB未保存 / チケット番号: {target_ticket_number}）"
            )
            return

        # 未ロック状態から既存チケットを取り込んだ場合、他ペインと時系列をDB状態へ同期して保存時の消失を防ぐ
        if not was_locked:
            self._fws_view_chat_template_obj.fws_device_pane_obj.set_devices_data(
                existing_record["devices"]
            )
            self._fws_view_chat_template_obj.fws_device_pane_obj.set_onsite_spares_data(
                existing_record["onsite_spares"]
            )
            self._fws_view_chat_template_obj.fws_engineer_pane_obj.set_data(
                existing_record["onsite_engineer"]
            )
            self._load_timeline_tasks(existing_record["ticket_number"])
            self._fws_view_chat_template_obj.fws_timeline_workspace_obj.clear()

        self._db_ticket_record = existing_record
        self._set_key_lock_state(True)
        self._refresh_ticket_links(target_ticket_number, parsed_data["prefecture"])
        self._compare_and_render_with_db(
            existing_record,
            parsed_data,
            prefix="Descriptionを取り込みました。",
        )
        self._fws_view_chat_template_obj.nbk_left.select(desc_pane_obj)

    def _compare_and_render_with_db(
        self,
        existing_record: fws_types_chat_template.FwsTicketFullData,
        parsed_data: fws_types_chat_template.FwsDescriptionImportData,
        prefix: str,
        auto_expand_desc_diff: bool = True,
    ) -> None:
        """
        Summary:
            DB保存済みレコードと解析データを比較し、基本強調・Description差分・ツリー・ステータスを更新します。
        Args:
            existing_record: fws_types_chat_template.FwsTicketFullData - DB保存済みレコード。
            parsed_data: fws_types_chat_template.FwsDescriptionImportData - 比較対象解析データ。
            prefix: str - ステータス先頭に付与する操作説明。
            auto_expand_desc_diff: bool - Description本文差分時に差分ビューを自動表示する場合は True。
        Returns:
            None - 戻り値なし。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        desc_pane_obj: (
            fws_view_component_chat_template_description_pane.FwsViewComponentChatTemplateDescriptionPane
        ) = self._fws_view_chat_template_obj.fws_description_pane_obj

        db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
            self._fws_business_chat_template_description_import_obj.build_db_parsed_data(
                self._to_ticket_record(existing_record)
            )
        )
        diff_result: fws_types_chat_template.FwsDescriptionDiffResult = (
            self._fws_business_chat_template_description_import_obj.build_diff_result(
                db_parsed_data,
                parsed_data,
            )
        )
        has_desc_diff: bool = (
            self._fws_business_chat_template_description_import_obj.has_description_differences(
                existing_record["description"],
                parsed_data["description"],
            )
        )
        diff_fields: set[str] = {
            item["field_key"]
            for item in diff_result["basic_items"]
            if item["field_key"] and item["status"] != "一致"
        }
        header_obj.set_basic_field_highlights(diff_fields)

        if has_desc_diff:
            if auto_expand_desc_diff:
                desc_pane_obj.set_diff_mode(existing_record["description"])
        else:
            desc_pane_obj.set_diff_mode(None)

        if diff_result["has_differences"]:
            desc_pane_obj.wgt_parsed_tree.set_diff_data(diff_result)
        else:
            desc_pane_obj.wgt_parsed_tree.set_normal_data(parsed_data)

        ticket_no: str = existing_record["ticket_number"]
        if diff_result["has_differences"] and has_desc_diff:
            status_message: str = (
                f"{prefix}（DBと解析項目・Descriptionに差分あり / 未保存 / チケット番号: {ticket_no}）"
            )
        elif diff_result["has_differences"]:
            status_message = (
                f"{prefix}（DBと解析項目に差分あり / 未保存 / チケット番号: {ticket_no}）"
            )
        elif has_desc_diff:
            status_message = (
                f"{prefix}（DBとDescriptionに差分あり / 未保存 / チケット番号: {ticket_no}）"
            )
        else:
            status_message = f"{prefix}（DBと一致 / チケット番号: {ticket_no}）"
        self._notify_info_text(status_message)

    def _reset_all_ticket_state_and_ui(self) -> None:
        """
        Summary:
            ロック解除・全ペインクリア・内部状態リセット・全候補再読込を一括実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._db_ticket_record = None
        self._current_parsed_data = None
        self._current_tasks = []
        self._work_folder_candidates = []
        self._manual_folder_candidates = []
        self._set_key_lock_state(False)

        self._fws_view_chat_template_obj.fws_ticket_header_obj.clear_inputs()
        self._fws_view_chat_template_obj.fws_description_pane_obj.clear()
        self._fws_view_chat_template_obj.fws_device_pane_obj.clear()
        self._fws_view_chat_template_obj.fws_engineer_pane_obj.clear()
        self._fws_view_chat_template_obj.fws_timeline_list_obj.set_tasks([])
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.clear()
        self._update_ticket_candidates()

    def _refresh_ticket_links(self, ticket_number: str, prefecture: str) -> None:
        """
        Summary:
            チケット番号と県域からチケットURLと作業フォルダリンクを更新します。
        Args:
            ticket_number: str - チケット番号。
            prefecture: str - 県域。
        Returns:
            None - 戻り値なし。
        """
        header_obj: (
            fws_view_component_chat_template_ticket_header.FwsViewComponentChatTemplateTicketHeader
        ) = self._fws_view_chat_template_obj.fws_ticket_header_obj
        trimmed_ticket: str = ticket_number.strip()
        ticket_url: str = (
            fws_const_chat_template.TICKET_URL_TEMPLATE.format(
                ticket_number=trimmed_ticket
            )
            if trimmed_ticket
            else ""
        )
        header_obj.set_ticket_url(ticket_url)

        work_folders: list[str] = (
            self._fws_business_chat_template_ticket_obj.search_work_folders(
                trimmed_ticket,
                prefecture,
            )
            if trimmed_ticket
            else []
        )
        self._work_folder_candidates = work_folders
        header_obj.set_work_folder_link(work_folders[0] if work_folders else "")

    def _open_folder_candidates(
        self,
        candidates: list[str],
        dialog_title: str,
        dialog_message: str,
    ) -> None:
        """
        Summary:
            フォルダ候補が複数なら選択ダイアログ、1件なら直接エクスプローラーで開きます。
        Args:
            candidates: list[str] - 候補フォルダパスリスト。
            dialog_title: str - 複数候補時のダイアログタイトル。
            dialog_message: str - 複数候補時の案内メッセージ。
        Returns:
            None - 戻り値なし。
        """
        if not candidates:
            return
        if len(candidates) == 1:
            selected_path: str | None = candidates[0]
        else:
            fws_event_folder_select_obj: (
                fws_event_chat_template_folder_select.FwsEventChatTemplateFolderSelect
            ) = fws_event_chat_template_folder_select.FwsEventChatTemplateFolderSelect(
                self._fws_view_chat_template_obj,
                candidates,
                dialog_title,
                dialog_message,
            )
            selected_path = fws_event_folder_select_obj.open_dialog()

        if not selected_path:
            return
        try:
            self._fws_business_chat_template_ticket_obj.open_folder_in_explorer(
                selected_path
            )
        except FileNotFoundError as err:
            self._notify_warning_text(str(err))
        except Exception as err:
            self._notify_error_text(f"フォルダ起動に失敗しました: {err}")

    def _load_timeline_tasks(
        self,
        ticket_number: str,
        select_item_number: int | None = None,
        preserve_selection: bool = False,
    ) -> None:
        """
        Summary:
            指定チケットの時系列タスク一覧を DB から再読込してリスト表示を更新します。
        Args:
            ticket_number: str - 対象チケット番号。
            select_item_number: int | None - 明示的に選択する item_number。
            preserve_selection: bool - 現在のリスト選択状態を維持する場合は True。
        Returns:
            None - 戻り値なし。
        """
        timeline_list_obj: (
            fws_view_component_chat_template_timeline_list.FwsViewComponentChatTemplateTimelineList
        ) = self._fws_view_chat_template_obj.fws_timeline_list_obj
        workspace_obj: (
            fws_view_component_chat_template_timeline_workspace.FwsViewComponentChatTemplateTimelineWorkspace
        ) = self._fws_view_chat_template_obj.fws_timeline_workspace_obj
        current_workspace_item: int | None = workspace_obj.get_current_item_number()

        target_select: int | None = select_item_number
        if target_select is None and preserve_selection:
            target_select = timeline_list_obj.get_selected_item_number()
            if target_select is None:
                target_select = current_workspace_item

        self._current_tasks = self._fws_business_chat_template_timeline_obj.get_tasks(
            ticket_number
        )
        timeline_list_obj.set_tasks(
            [dict(task) for task in self._current_tasks],
            select_item_number=target_select,
        )

        # 保存後の再読込等で表示中タスクが引き続き存在する場合はカードを破棄・再生成せず維持し、消失時のみクリアする
        if (
            preserve_selection
            and current_workspace_item is not None
            and self._find_current_task(current_workspace_item) is None
        ):
            workspace_obj.clear()

    def _find_current_task(
        self,
        item_number: int,
    ) -> fws_types_chat_template.FwsTimelineTaskRecord | None:
        """
        Summary:
            現在保持中の時系列タスクリストから指定 item_number のレコードを検索します。
        Args:
            item_number: int - 検索対象の item_number。
        Returns:
            FwsTimelineTaskRecord | None - 一致したタスクレコード。未存在時は None。
        """
        for task in self._current_tasks:
            if task["item_number"] == item_number:
                return task
        return None

    def _notify_timeline_dynamic_parts(self) -> None:
        """
        Summary:
            現在表示中のタスクカードへ左ペイン情報変更による動的要素再同期を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_obj.fws_timeline_workspace_obj.refresh_dynamic_parts()

    def _build_card_context(
        self,
        item_number: int,
    ) -> fws_view_timeline_card_chat_template_base.FwsTimelineCardContext:
        """
        Summary:
            タスクカードへ注入する外部プロバイダ束・コールバック束コンテキストを生成します。
        Args:
            item_number: int - 対象タスクの item_number。
        Returns:
            FwsTimelineCardContext - カードコンテキスト。
        """
        providers = fws_view_timeline_card_chat_template_base.FwsTimelineCardProviders(
            device_provider=self._provide_devices,
            onsite_spare_provider=self._provide_onsite_spares,
            onsite_engineer_provider=self._provide_onsite_engineer,
            building_name_provider=self._provide_building_name,
            ticket_keys_provider=self._provide_ticket_keys,
            parsed_steps_provider=self._provide_parsed_steps,
            checksheet_path_resolver=(
                self._fws_business_chat_template_ticket_obj.resolve_checksheet_folder_path
            ),
            device_note_images_provider=(
                self._fws_business_chat_template_ticket_obj.get_device_note_images
            ),
            r_spare_records_provider=self._provide_r_spare_records,
        )
        callbacks = fws_view_timeline_card_chat_template_base.FwsTimelineCardCallbacks(
            on_state_change=functools.partial(self._on_card_state_change, item_number),
            on_append_memo=functools.partial(self._on_card_append_memo, item_number),
            on_prepend_memo=functools.partial(self._on_card_prepend_memo, item_number),
        )
        return fws_view_timeline_card_chat_template_base.FwsTimelineCardContext(
            providers=providers,
            callbacks=callbacks,
        )

    def _provide_devices(self) -> list[fws_types_chat_template.FwsTicketDeviceData]:
        """
        Summary:
            左ペイン機器・予備品タブの最新機器明細リストをカードへ供給します。
        Args:
            なし
        Returns:
            list[FwsTicketDeviceData] - 機器明細リスト。
        """
        return self._fws_view_chat_template_obj.fws_device_pane_obj.get_devices_data()

    def _provide_onsite_spares(
        self,
    ) -> list[fws_types_chat_template.FwsTicketOnsiteSpareData]:
        """
        Summary:
            左ペインの最新オンサイト報告予備品リストをカードへ供給します。
        Args:
            なし
        Returns:
            list[FwsTicketOnsiteSpareData] - オンサイト報告予備品リスト。
        """
        return (
            self._fws_view_chat_template_obj.fws_device_pane_obj.get_onsite_spares_data()
        )

    def _provide_onsite_engineer(
        self,
    ) -> fws_types_chat_template.FwsTicketOnsiteEngineerData:
        """
        Summary:
            左ペイン保守員タブの最新保守員情報をカードへ供給します。
        Args:
            なし
        Returns:
            FwsTicketOnsiteEngineerData - 保守員情報辞書。
        """
        return self._fws_view_chat_template_obj.fws_engineer_pane_obj.get_data()

    def _provide_building_name(self) -> str:
        """
        Summary:
            現在チケットのビル名をカードへ供給します。
        Args:
            なし
        Returns:
            str - ビル名文字列。
        """
        return (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_basic_data()[
                "building_name"
            ]
        )

    def _provide_ticket_keys(self) -> dict[str, str]:
        """
        Summary:
            現在チケットの基本キー辞書（ticket_number / prefecture / building_name）を供給します。
        Args:
            なし
        Returns:
            dict[str, str] - 基本キー辞書。
        """
        return self._fws_view_chat_template_obj.fws_ticket_header_obj.get_basic_data()

    def _provide_parsed_steps(self) -> list[fws_types_chat_template.FwsDescriptionStep]:
        """
        Summary:
            現在のDescription解析済み親子工程一覧をカードへ供給します。
        Args:
            なし
        Returns:
            list[FwsDescriptionStep] - 親子工程リスト。
        """
        if self._current_parsed_data is None:
            return []
        return list(self._current_parsed_data["steps"])

    def _provide_r_spare_records(
        self,
    ) -> list[fws_types_chat_template.FwsRSpareMasterRecord]:
        """
        Summary:
            キャッシュ済み R指定予備品マスタ一覧をカードへ供給します。
        Args:
            なし
        Returns:
            list[FwsRSpareMasterRecord] - R指定予備品マスタリスト。
        """
        return list(self._r_spare_records)

    def _on_card_state_change(self, item_number: int, state_data: dict[str, Any]) -> None:
        """
        Summary:
            タスクカード内部状態変更時に DB 明細保存とメモリキャッシュ同期を行います。
        Args:
            item_number: int - 対象タスク連番。
            state_data: dict[str, Any] - カード全体の最新状態辞書。
        Returns:
            None - 戻り値なし。
        """
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if not self._is_key_locked or not ticket_number:
            return

        self._fws_business_chat_template_timeline_obj.update_task_state(
            ticket_number,
            item_number,
            state_data,
        )
        task: fws_types_chat_template.FwsTimelineTaskRecord | None = (
            self._find_current_task(item_number)
        )
        if task is not None:
            task["state_data"] = state_data

    def _on_card_append_memo(self, item_number: int, text: str) -> None:
        """
        Summary:
            完了チェック等による末尾メモ追記をワークスペースへ反映し DB へ永続化します。
        Args:
            item_number: int - 対象タスク連番。
            text: str - 末尾追記する文字列。
        Returns:
            None - 戻り値なし。
        """
        updated_memo: str = (
            self._fws_view_chat_template_obj.fws_timeline_workspace_obj.append_memo_text(
                text
            )
        )
        self._save_task_memo_sync(item_number, updated_memo)

    def _on_card_prepend_memo(self, item_number: int, text: str) -> None:
        """
        Summary:
            作業完了等による先頭メモ追記をワークスペースへ反映し DB へ永続化します。
        Args:
            item_number: int - 対象タスク連番。
            text: str - 先頭追記する文字列。
        Returns:
            None - 戻り値なし。
        """
        updated_memo: str = (
            self._fws_view_chat_template_obj.fws_timeline_workspace_obj.prepend_memo_text(
                text
            )
        )
        self._save_task_memo_sync(item_number, updated_memo)

    def _save_task_memo_sync(self, item_number: int, memo: str) -> None:
        """
        Summary:
            指定タスクのメモを DB 保存し、内部キャッシュへ同期します。
        Args:
            item_number: int - 対象タスク連番。
            memo: str - 保存するメモ本文。
        Returns:
            None - 戻り値なし。
        """
        ticket_number: str = (
            self._fws_view_chat_template_obj.fws_ticket_header_obj.get_ticket_number()
        )
        if not self._is_key_locked or not ticket_number:
            return

        self._fws_business_chat_template_timeline_obj.update_task_memo(
            ticket_number,
            item_number,
            memo,
        )
        task: fws_types_chat_template.FwsTimelineTaskRecord | None = (
            self._find_current_task(item_number)
        )
        if task is not None:
            task["memo"] = memo

    def _to_ticket_record(
        self,
        full_data: fws_types_chat_template.FwsTicketFullData,
    ) -> fws_types_chat_template.FwsTicketRecord:
        """
        Summary:
            FwsTicketFullData から Description 差分比較用の FwsTicketRecord を抽出します。
        Args:
            full_data: fws_types_chat_template.FwsTicketFullData - チケット完全データ。
        Returns:
            FwsTicketRecord - 基本情報・Description レコード。
        """
        return {
            "ticket_number": full_data["ticket_number"],
            "urgency": full_data["urgency"],
            "prefecture": full_data["prefecture"],
            "building_name": full_data["building_name"],
            "description": full_data["description"],
            "created_at": full_data["created_at"],
            "updated_at": full_data["updated_at"],
        }

    def _parse_valid_font_size(self, raw_value: Any) -> int | None:
        """
        Summary:
            入力値が共通マスタ許容範囲内の正整数フォントサイズか検証して返却します。
        Args:
            raw_value: Any - 検証対象のフォントサイズ値。
        Returns:
            int | None - 有効なフォントサイズ整数。無効・範囲外時は None。
        """
        if isinstance(raw_value, bool):
            return None
        try:
            parsed: int = int(str(raw_value).strip())
        except ValueError:
            return None
        if (
            parsed < fws_const_chat_template.MIN_FONT_SIZE
            or parsed > fws_const_chat_template.MAX_FONT_SIZE
        ):
            return None
        return parsed

    def _notify_info(
        self,
        message_id: str,
        params: list[str] | None = None,
    ) -> None:
        """
        Summary:
            メッセージIDを解決して INFO ログとステータスバー表示を行います。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[str] | None - 置換パラメータリスト。
        Returns:
            None - 戻り値なし。
        """
        self._notify_info_text(fws_const_chat_template.get_message(message_id, params))

    def _notify_info_text(self, message: str) -> None:
        """
        Summary:
            INFO メッセージをログおよびステータスバーへ出力します。
        Args:
            message: str - 出力メッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_const_chat_template.APP_LOGGER.output_info(message)
        self._fws_view_chat_template_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _notify_warning(
        self,
        message_id: str,
        params: list[str] | None = None,
    ) -> None:
        """
        Summary:
            メッセージIDを解決して WARNING ログとステータスバー表示を行います。
        Args:
            message_id: str - 共通マスタ上のメッセージID。
            params: list[str] | None - 置換パラメータリスト。
        Returns:
            None - 戻り値なし。
        """
        self._notify_warning_text(
            fws_const_chat_template.get_message(message_id, params)
        )

    def _notify_warning_text(self, message: str) -> None:
        """
        Summary:
            WARNING メッセージをログおよびステータスバーへ出力します。
        Args:
            message: str - 出力警告メッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_const_chat_template.APP_LOGGER.output_warning(message)
        self._fws_view_chat_template_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
        )

    def _notify_error_text(self, message: str) -> None:
        """
        Summary:
            ERROR メッセージをログ出力・ステータスバー更新・エラーダイアログ表示します。
        Args:
            message: str - 出力エラーメッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        fws_const_chat_template.APP_LOGGER.output_error(message)
        self._fws_view_chat_template_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
        )
        fws_gui_util_dialog.show_error(
            fws_const_chat_template.WINDOW_TITLE,
            message,
            parent=self._fws_view_chat_template_obj,
        )
    #endregion
#endregion
