"""
Summary:
    チャットテンプレートアプリのメイン画面イベント制御モジュール。
Description:
    メイン画面Viewの生成・UI構築・イベントバインド、メインループの起動、
    基本情報4項目コンボボックスの相互絞り込み・自動読込・チケット番号ロック制御、
    Description取込子画面の呼び出しと反映、解析・比較、保存、ロック解除、
    およびウィンドウ終了イベントを管理します。
ScreenName:
    メイン画面
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_exception
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_status_bar

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
from fws_apps.tkinter.fws_chat_template_v2.views.event import fws_event_chat_template_description_import
from fws_apps.tkinter.fws_chat_template_v2.views.logic import fws_logic_chat_template
from fws_apps.tkinter.fws_chat_template_v2.views.logic import fws_logic_chat_template_description_import
from fws_apps.tkinter.fws_chat_template_v2.views.view import fws_view_chat_template
#endregion

#region classes
class FwsEventChatTemplate:
    """
    Summary:
        チャットテンプレートアプリのメイン画面イベントクラス。
    Description:
        FwsViewChatTemplate のライフサイクル、基本情報4項目コンボの相互絞り込みと自動読込、
        Description取込結果の反映・比較表示、チケット保存、およびロック解除を制御します。
    Example:
        fws_event_chat_template_obj = FwsEventChatTemplate()
        # -> <FwsEventChatTemplate object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メイン画面ViewとLogicを生成し、UI構築・イベントバインド・初期候補読込を行います。
        Description:
            FwsViewChatTemplate、FwsLogicChatTemplate、および
            FwsLogicChatTemplateDescriptionImport を引数なしで生成し、
            build_ui 呼び出し後にイベントハンドラ登録と全候補取得を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_obj = FwsEventChatTemplate()
            # -> <FwsEventChatTemplate object>
        """
        self._fws_view_chat_template_obj: fws_view_chat_template.FwsViewChatTemplate = (
            fws_view_chat_template.FwsViewChatTemplate()
        )
        """fws_view_chat_template.FwsViewChatTemplate - メイン画面Viewインスタンス"""
        self._fws_logic_chat_template_obj: fws_logic_chat_template.FwsLogicChatTemplate = (
            fws_logic_chat_template.FwsLogicChatTemplate()
        )
        """fws_logic_chat_template.FwsLogicChatTemplate - メイン画面Logicインスタンス"""
        self._fws_logic_chat_template_description_import_obj: (
            fws_logic_chat_template_description_import.FwsLogicChatTemplateDescriptionImport
        ) = fws_logic_chat_template_description_import.FwsLogicChatTemplateDescriptionImport()
        """fws_logic_chat_template_description_import.FwsLogicChatTemplateDescriptionImport - Description解析・差分比較Logic"""
        self._is_key_locked: bool = False
        """bool - チケット番号ロック状態フラグ"""
        self._candidate_urgencies: list[str] = []
        """list[str] - 現在の緊急度候補一覧"""
        self._candidate_ticket_numbers: list[str] = []
        """list[str] - 現在のチケット番号候補一覧"""
        self._candidate_prefectures: list[str] = []
        """list[str] - 現在の県域候補一覧"""
        self._candidate_building_names: list[str] = []
        """list[str] - 現在のビル名候補一覧"""
        self._current_parsed_data: fws_types_chat_template.FwsDescriptionImportData | None = None
        """fws_types_chat_template.FwsDescriptionImportData | None - 現在の解析構造データ（将来の右ペイン時系列連携向け保持）"""
        self._db_ticket_record: fws_types_chat_template.FwsTicketRecord | None = None
        """fws_types_chat_template.FwsTicketRecord | None - 現在比較・編集基準としているDB保存済みチケットレコード"""
        self._fws_view_chat_template_obj.build_ui()
        self._bind_events()
        self._update_all_candidates()

    def _bind_events(self) -> None:
        """
        Summary:
            メイン画面のウィンドウ・ボタン・4項目コンボボックスのイベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_obj.protocol("WM_DELETE_WINDOW", self.win_main_close)
        self._fws_view_chat_template_obj.btn_description_import.configure(
            command=self.btn_description_import_click,
        )
        self._fws_view_chat_template_obj.btn_unlock.configure(command=self.btn_unlock_click)
        self._fws_view_chat_template_obj.btn_toggle_description_diff.configure(
            command=self.btn_toggle_description_diff_click,
        )
        self._fws_view_chat_template_obj.btn_analyze_compare.configure(
            command=self.btn_analyze_compare_click,
        )
        self._fws_view_chat_template_obj.btn_save.configure(command=self.btn_save_click)

        combo_bindings: tuple[tuple[ttk.Combobox, Any, Any], ...] = (
            (
                self._fws_view_chat_template_obj.cmb_urgency,
                self.cmb_urgency_key_release,
                self.cmb_urgency_confirm,
            ),
            (
                self._fws_view_chat_template_obj.cmb_ticket_number,
                self.cmb_ticket_number_key_release,
                self.cmb_ticket_number_confirm,
            ),
            (
                self._fws_view_chat_template_obj.cmb_prefecture,
                self.cmb_prefecture_key_release,
                self.cmb_prefecture_confirm,
            ),
            (
                self._fws_view_chat_template_obj.cmb_building_name,
                self.cmb_building_name_key_release,
                self.cmb_building_name_confirm,
            ),
        )
        for combobox, key_handler, confirm_handler in combo_bindings:
            combobox.bind("<KeyRelease>", key_handler)
            combobox.bind("<<ComboboxSelected>>", confirm_handler)
            combobox.bind("<Return>", confirm_handler)
            combobox.bind("<FocusOut>", confirm_handler)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            メインウィンドウのイベントループを開始します。
        Description:
            保持するViewインスタンスの mainloop を実行し、画面を表示して待機します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_chat_template_obj.start()
            # -> None（メインウィンドウ表示・イベントループ開始）
        """
        self._fws_view_chat_template_obj.mainloop()

    def win_main_close(self) -> None:
        """
        Summary:
            メインウィンドウを破棄してアプリケーションを終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウの閉じるボタンクリック - メインウィンドウが破棄され、アプリが終了する。
        """
        self._fws_view_chat_template_obj.destroy()

    def btn_description_import_click(self) -> None:
        """
        Summary:
            Description取込ボタン押下時の処理を行います。
        Description:
            メイン画面反映コールバックを渡してDescription取込子画面をモーダル起動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Description取込ボタンクリック - Description取込子画面が親画面中央へモーダル表示される。
        """
        fws_event_chat_template_description_import_obj: (
            fws_event_chat_template_description_import.FwsEventChatTemplateDescriptionImport
        ) = fws_event_chat_template_description_import.FwsEventChatTemplateDescriptionImport(
            self._fws_view_chat_template_obj,
            self._apply_imported_description,
        )
        fws_event_chat_template_description_import_obj.open_dialog()

    def btn_unlock_click(self) -> None:
        """
        Summary:
            ロック解除ボタン押下時のリセット処理を行います。
        Description:
            チケット番号ロックを解除し、内部状態・入力欄・解析結果ツリーをクリアして
            DBの全候補一覧を再読み込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ロック解除ボタンクリック - ロックが解除され、全入力欄と解析結果がクリアされる。
        """
        self._db_ticket_record = None
        self._current_parsed_data = None
        self._set_key_lock_state(False)
        self._fws_view_chat_template_obj.clear_all_inputs()
        self._update_all_candidates()
        self._fws_view_chat_template_obj.set_status_message(
            "ロックを解除し、入力内容をクリアしました。",
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def btn_toggle_description_diff_click(self) -> None:
        """
        Summary:
            Description欄の差分比較表示／編集表示切替ボタン押下時の処理を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            編集へ切替 / 差分へ切替ボタンクリック - Description欄の差分比較ビューと編集テキスト欄が相互に切り替わる。
        """
        self._fws_view_chat_template_obj.toggle_description_diff_view()

    def btn_analyze_compare_click(self) -> None:
        """
        Summary:
            解析・比較ボタン押下時のDescription再解析およびDB比較表示処理を行います。
        Description:
            現在のDescription欄を解析し、県域・ビル名が抽出できた場合は上部コンボへ同期します。
            確定したチケット番号がDBに存在する場合は差分比較結果（強調および4列/2列切替）を更新し、
            未登録または空の場合は通常2列ツリーで表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            解析・比較ボタンクリック - Descriptionが再解析され、基本項目同期および解析結果ツリー／差分表示が更新される。
        """
        form_data: fws_types_chat_template.FwsTicketFormData = (
            self._fws_view_chat_template_obj.get_ticket_form_data()
        )
        try:
            parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
                self._fws_logic_chat_template_description_import_obj.import_description(
                    form_data["description"],
                )
            )
            # 抽出できた県域・ビル名は上部コンボへ同期し、空なら画面現在値を解析データ側へ引き継ぐ
            if parsed_data["prefecture"]:
                self._fws_view_chat_template_obj.set_prefecture(parsed_data["prefecture"])
            else:
                parsed_data["prefecture"] = form_data["prefecture"]

            if parsed_data["building_name"]:
                self._fws_view_chat_template_obj.set_building_name(parsed_data["building_name"])
            else:
                parsed_data["building_name"] = form_data["building_name"]

            # ロック中は画面のチケット番号（主キー）を絶対優先し、未ロックかつ画面が空なら抽出値を同期する
            if self._is_key_locked:
                parsed_data["ticket_number"] = form_data["ticket_number"]
            elif form_data["ticket_number"]:
                parsed_data["ticket_number"] = form_data["ticket_number"]
            elif parsed_data["ticket_number"]:
                self._fws_view_chat_template_obj.set_ticket_number(parsed_data["ticket_number"])

            if form_data["urgency"]:
                parsed_data["urgency"] = form_data["urgency"]
            elif parsed_data["urgency"]:
                self._fws_view_chat_template_obj.set_urgency(parsed_data["urgency"])
            self._current_parsed_data = parsed_data

            target_ticket_number: str = parsed_data["ticket_number"].strip()
            existing_record: fws_types_chat_template.FwsTicketRecord | None = (
                self._fws_logic_chat_template_obj.load_ticket(target_ticket_number)
                if target_ticket_number
                else None
            )
            if existing_record is None:
                self._db_ticket_record = None
                self._fws_view_chat_template_obj.set_description_diff_mode(None)
                self._fws_view_chat_template_obj.set_basic_field_highlights(set())
                self._fws_view_chat_template_obj.wgt_parsed_tree.set_normal_data(parsed_data)
                self._fws_view_chat_template_obj.set_status_message(
                    f"解析しました。（DB未登録 / 機器: {len(parsed_data['devices'])}台 / "
                    f"親工程: {len(parsed_data['steps'])}件）",
                    fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
                )
                return

            self._db_ticket_record = existing_record
            self._compare_and_render_with_db(existing_record, parsed_data, prefix="解析・比較しました。")
        except fws_exception.FwsValidationError as err:
            self._fws_view_chat_template_obj.set_status_message(
                str(err),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
            )
        except Exception as err:
            self._fws_view_chat_template_obj.set_status_message(
                str(err),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            fws_gui_util_dialog.show_error(
                "解析・比較エラー",
                str(err),
                parent=self._fws_view_chat_template_obj,
            )

    def btn_save_click(self) -> None:
        """
        Summary:
            保存ボタン押下時のチケット保存処理を行います。
        Description:
            メイン画面左ペインの5項目をDBへUPSERT保存し、チケット番号をロック状態にした上で
            候補一覧・強調解除・通常2列ツリー表示へ復帰させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保存ボタンクリック - 入力中のチケット情報がDBへ保存され、ロック状態かつ通常2列ツリーへ復帰する。
        """
        form_data: fws_types_chat_template.FwsTicketFormData = (
            self._fws_view_chat_template_obj.get_ticket_form_data()
        )
        try:
            saved_record: fws_types_chat_template.FwsTicketRecord = (
                self._fws_logic_chat_template_obj.save_ticket(form_data)
            )
            self._db_ticket_record = saved_record
            self._update_all_candidates()
            # 候補再読込後にロック状態を適用し、緊急度コンボに正規4段階を含める
            self._set_key_lock_state(True)
            db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
                self._fws_logic_chat_template_description_import_obj.build_db_parsed_data(
                    saved_record,
                )
            )
            self._current_parsed_data = db_parsed_data
            self._fws_view_chat_template_obj.set_description_diff_mode(None)
            self._fws_view_chat_template_obj.set_basic_field_highlights(set())
            self._fws_view_chat_template_obj.wgt_parsed_tree.set_normal_data(db_parsed_data)
            self._fws_view_chat_template_obj.set_status_message(
                f"保存しました。（チケット番号: {saved_record['ticket_number']}）",
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
        except fws_exception.FwsValidationError as err:
            self._fws_view_chat_template_obj.set_status_message(
                str(err),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
            )
        except Exception as err:
            self._fws_view_chat_template_obj.set_status_message(
                str(err),
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            )
            fws_gui_util_dialog.show_error(
                "保存エラー",
                str(err),
                parent=self._fws_view_chat_template_obj,
            )

    def cmb_urgency_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            緊急度コンボボックスのキー入力時に候補を部分一致で絞り込みます。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            緊急度欄でキー入力 - 入力文字列に部分一致する候補のみが表示される。
        """
        self._filter_combobox_values(
            self._fws_view_chat_template_obj.cmb_urgency,
            self._candidate_urgencies,
        )

    def cmb_urgency_confirm(self, _event: Any = None) -> None:
        """
        Summary:
            緊急度コンボボックスの確定操作を処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            緊急度欄の選択・Enter・フォーカス喪失 - 相互絞り込みまたは差分強調更新を実行する。
        """
        self._confirm_ticket_keys(is_ticket_number_trigger=False)

    def cmb_ticket_number_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            チケット番号コンボボックスのキー入力時に候補を部分一致で絞り込みます。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            チケット番号欄でキー入力 - 入力文字列に部分一致する候補のみが表示される。
        """
        self._filter_combobox_values(
            self._fws_view_chat_template_obj.cmb_ticket_number,
            self._candidate_ticket_numbers,
        )

    def cmb_ticket_number_confirm(self, _event: Any = None) -> None:
        """
        Summary:
            チケット番号コンボボックスの確定操作を処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            チケット番号欄の選択・Enter・フォーカス喪失 - 登録済みチケット番号ならDB読込・ロックを実行し、未登録なら候補を絞り込む。
        """
        self._confirm_ticket_keys(is_ticket_number_trigger=True)

    def cmb_prefecture_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            県域コンボボックスのキー入力時に候補を部分一致で絞り込みます。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            県域欄でキー入力 - 入力文字列に部分一致する候補のみが表示される。
        """
        self._filter_combobox_values(
            self._fws_view_chat_template_obj.cmb_prefecture,
            self._candidate_prefectures,
        )

    def cmb_prefecture_confirm(self, _event: Any = None) -> None:
        """
        Summary:
            県域コンボボックスの確定操作を処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            県域欄の選択・Enter・フォーカス喪失 - 相互絞り込みまたは差分強調更新を実行する。
        """
        self._confirm_ticket_keys(is_ticket_number_trigger=False)

    def cmb_building_name_key_release(self, _event: Any = None) -> None:
        """
        Summary:
            ビル名コンボボックスのキー入力時に候補を部分一致で絞り込みます。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ビル名欄でキー入力 - 入力文字列に部分一致する候補のみが表示される。
        """
        self._filter_combobox_values(
            self._fws_view_chat_template_obj.cmb_building_name,
            self._candidate_building_names,
        )

    def cmb_building_name_confirm(self, _event: Any = None) -> None:
        """
        Summary:
            ビル名コンボボックスの確定操作を処理します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ビル名欄の選択・Enter・フォーカス喪失 - 相互絞り込みまたは差分強調更新を実行する。
        """
        self._confirm_ticket_keys(is_ticket_number_trigger=False)
    #endregion

    #region Private Methods
    def _merge_urgency_candidates(self, db_urgencies: list[str]) -> list[str]:
        """
        Summary:
            DB取得済み緊急度候補と正規4段階（URGENCY_LEVELS）を重複なしで統合します。
        Args:
            db_urgencies: list[str] - DBから取得した緊急度候補リスト。
        Returns:
            list[str] - 重複排除済みの緊急度候補リスト。
        """
        merged: list[str] = list(db_urgencies)
        for level in fws_const_chat_template.URGENCY_LEVELS:
            if level not in merged:
                merged.append(level)
        return merged

    def _filter_combobox_values(self, combobox: ttk.Combobox, source_values: list[str]) -> None:
        """
        Summary:
            コンボボックス入力文字列に大文字小文字無視で部分一致する候補のみを設定します。
        Args:
            combobox: ttk.Combobox - 対象のコンボボックス。
            source_values: list[str] - 絞り込み元の全候補リスト。
        Returns:
            None - 戻り値なし。
        """
        query: str = combobox.get().strip().lower()
        filtered: list[str] = [value for value in source_values if query in value.lower()]
        combobox["values"] = filtered

    def _set_key_lock_state(self, is_locked: bool) -> None:
        """
        Summary:
            チケット番号ロック状態を更新し、View表示および緊急度候補を同期します。
        Args:
            is_locked: bool - ロック状態にする場合は True、解除状態は False。
        Returns:
            None - 戻り値なし。
        """
        self._is_key_locked = is_locked
        self._fws_view_chat_template_obj.set_ticket_lock_display(is_locked)
        if is_locked:
            merged_urgencies: list[str] = self._merge_urgency_candidates(self._candidate_urgencies)
            self._candidate_urgencies = merged_urgencies
            self._fws_view_chat_template_obj.cmb_urgency["values"] = merged_urgencies

    def _update_all_candidates(self) -> None:
        """
        Summary:
            DBから全チケットの候補一覧を取得して各コンボボックスへ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: fws_types_chat_template.FwsTicketCandidates = (
            self._fws_logic_chat_template_obj.get_ticket_candidates()
        )
        # 未ロック時はDB候補が空のときのみ正規4段階を補完し、候補があるときは絞り込みUXのためDB候補を優先
        urgencies: list[str] = (
            candidates["urgencies"]
            if candidates["urgencies"]
            else self._merge_urgency_candidates([])
        )
        self._candidate_urgencies = urgencies
        self._candidate_ticket_numbers = candidates["ticket_numbers"]
        self._candidate_prefectures = candidates["prefectures"]
        self._candidate_building_names = candidates["building_names"]
        self._fws_view_chat_template_obj.set_candidates(
            urgencies,
            self._candidate_ticket_numbers,
            self._candidate_prefectures,
            self._candidate_building_names,
        )

    def _confirm_ticket_keys(self, is_ticket_number_trigger: bool = False) -> None:
        """
        Summary:
            基本情報4項目の確定時に、ロック中差分更新、チケット番号確定読込、または未ロック時相互絞り込みを行います。
        Args:
            is_ticket_number_trigger: bool - チケット番号コンボボックスの確定操作による呼び出しなら True。
        Returns:
            None - 戻り値なし。
        """
        form_data: fws_types_chat_template.FwsTicketFormData = (
            self._fws_view_chat_template_obj.get_ticket_form_data()
        )

        if self._is_key_locked:
            # ロック中は再検索・再読込せず、基本3項目の実変更時のみ差分強調と解析結果を更新する
            if self._db_ticket_record is not None and self._current_parsed_data is not None:
                is_changed: bool = (
                    form_data["urgency"] != self._current_parsed_data["urgency"]
                    or form_data["prefecture"] != self._current_parsed_data["prefecture"]
                    or form_data["building_name"] != self._current_parsed_data["building_name"]
                )
                if is_changed:
                    self._current_parsed_data["ticket_number"] = form_data["ticket_number"]
                    self._current_parsed_data["urgency"] = form_data["urgency"]
                    self._current_parsed_data["prefecture"] = form_data["prefecture"]
                    self._current_parsed_data["building_name"] = form_data["building_name"]
                    # 基本項目の編集だけでDescriptionアコーディオンが勝手に展開されないよう自動展開を抑止する
                    self._compare_and_render_with_db(
                        self._db_ticket_record,
                        self._current_parsed_data,
                        prefix="入力変更を反映しました。",
                        auto_expand_desc_diff=False,
                    )
            return

        # 他項目に別チケットの値等が残っていても、チケット番号確定時は単一PKで直接照会して優先読込する
        if is_ticket_number_trigger and form_data["ticket_number"]:
            record: fws_types_chat_template.FwsTicketRecord | None = (
                self._fws_logic_chat_template_obj.load_ticket(form_data["ticket_number"])
            )
            if record is not None:
                self._apply_loaded_ticket_record(record)
                return

        if not (
            form_data["urgency"]
            or form_data["ticket_number"]
            or form_data["prefecture"]
            or form_data["building_name"]
        ):
            self._update_all_candidates()
            return

        candidates: fws_types_chat_template.FwsTicketCandidates = (
            self._fws_logic_chat_template_obj.get_ticket_candidates(
                ticket_number=form_data["ticket_number"],
                urgency=form_data["urgency"],
                prefecture=form_data["prefecture"],
                building_name=form_data["building_name"],
            )
        )
        if not (
            candidates["urgencies"]
            or candidates["ticket_numbers"]
            or candidates["prefectures"]
            or candidates["building_names"]
        ):
            self._fws_view_chat_template_obj.set_status_message(
                "指定条件に一致する登録済みチケットがありません。",
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
            )
            return

        urgencies: list[str] = (
            candidates["urgencies"]
            if candidates["urgencies"]
            else self._merge_urgency_candidates([])
        )
        self._candidate_urgencies = urgencies
        self._candidate_ticket_numbers = candidates["ticket_numbers"]
        self._candidate_prefectures = candidates["prefectures"]
        self._candidate_building_names = candidates["building_names"]
        self._fws_view_chat_template_obj.set_candidates(
            urgencies,
            self._candidate_ticket_numbers,
            self._candidate_prefectures,
            self._candidate_building_names,
        )
        self._fws_view_chat_template_obj.set_status_message(
            f"候補を絞り込みました。（該当チケット: {len(candidates['ticket_numbers'])}件）",
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _apply_loaded_ticket_record(
        self,
        record: fws_types_chat_template.FwsTicketRecord,
    ) -> None:
        """
        Summary:
            DBから取得済みのチケットレコードをフォーム・通常2列ツリー・ロック状態へ反映します。
        Args:
            record: fws_types_chat_template.FwsTicketRecord - 反映対象のチケットレコード。
        Returns:
            None - 戻り値なし。
        """
        self._db_ticket_record = record
        self._fws_view_chat_template_obj.set_ticket_form_data(
            self._fws_logic_chat_template_obj.record_to_form_data(record),
        )
        db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
            self._fws_logic_chat_template_description_import_obj.build_db_parsed_data(record)
        )
        self._current_parsed_data = db_parsed_data
        self._fws_view_chat_template_obj.set_description_diff_mode(None)
        self._fws_view_chat_template_obj.wgt_parsed_tree.set_normal_data(db_parsed_data)
        self._fws_view_chat_template_obj.set_basic_field_highlights(set())
        self._set_key_lock_state(True)
        self._fws_view_chat_template_obj.set_status_message(
            f"読み込みました。（チケット番号: {record['ticket_number']}）",
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _apply_imported_description(
        self,
        parsed_data: fws_types_chat_template.FwsDescriptionImportData,
    ) -> None:
        """
        Summary:
            Description取込子画面から受け取った解析結果をメイン画面へ反映します。
        Description:
            フォーム5項目を更新した上でDB照会し、未登録時は未ロック通常2列ツリー表示、
            既存時はFocusOut上書き防止のためチケット番号をロックして差分比較表示を行います。
        Args:
            parsed_data: fws_types_chat_template.FwsDescriptionImportData - 取込子画面で確定した解析結果。
        Returns:
            None - 戻り値なし。
        """
        self._current_parsed_data = parsed_data
        form_data: fws_types_chat_template.FwsTicketFormData = (
            self._fws_logic_chat_template_obj.extract_ticket_form_data(parsed_data)
        )
        self._fws_view_chat_template_obj.set_ticket_form_data(form_data)
        ticket_number: str = parsed_data["ticket_number"].strip()
        existing_record: fws_types_chat_template.FwsTicketRecord | None = (
            self._fws_logic_chat_template_obj.load_ticket(ticket_number)
            if ticket_number
            else None
        )
        if existing_record is None:
            self._db_ticket_record = None
            self._set_key_lock_state(False)
            self._fws_view_chat_template_obj.set_description_diff_mode(None)
            self._fws_view_chat_template_obj.set_basic_field_highlights(set())
            self._fws_view_chat_template_obj.wgt_parsed_tree.set_normal_data(parsed_data)
            self._fws_view_chat_template_obj.set_status_message(
                f"Descriptionを取り込みました。（新規 / DB未保存 / チケット番号: {ticket_number}）",
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
            return

        self._db_ticket_record = existing_record
        # 既存チケットの取込直後に FocusOut 等でDB読込が走って未保存内容を上書きするのを防ぐ
        self._set_key_lock_state(True)
        self._compare_and_render_with_db(
            existing_record,
            parsed_data,
            prefix="Descriptionを取り込みました。",
        )

    def _compare_and_render_with_db(
        self,
        existing_record: fws_types_chat_template.FwsTicketRecord,
        parsed_data: fws_types_chat_template.FwsDescriptionImportData,
        prefix: str,
        auto_expand_desc_diff: bool = True,
    ) -> None:
        """
        Summary:
            DB保存済みレコードと解析データを比較し、基本項目強調・Description差分ビュー・解析結果ツリー・ステータスバーを更新します。
        Args:
            existing_record: fws_types_chat_template.FwsTicketRecord - 比較基準のDBレコード。
            parsed_data: fws_types_chat_template.FwsDescriptionImportData - 比較対象の解析データ。
            prefix: str - ステータスメッセージ先頭に付与する操作説明文字列。
            auto_expand_desc_diff: bool - Description本文に差分がある場合アコーディオンを自動展開するなら True。
        Returns:
            None - 戻り値なし。
        """
        db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
            self._fws_logic_chat_template_description_import_obj.build_db_parsed_data(
                existing_record,
            )
        )
        diff_result: fws_types_chat_template.FwsDescriptionDiffResult = (
            self._fws_logic_chat_template_description_import_obj.build_diff_result(
                db_parsed_data,
                parsed_data,
            )
        )
        has_desc_diff: bool = self._fws_logic_chat_template_obj.has_description_differences(
            existing_record["description"],
            parsed_data["description"],
        )
        diff_fields: set[str] = {
            item["field_key"]
            for item in diff_result["basic_items"]
            if item["field_key"] and item["status"] != "一致"
        }
        self._fws_view_chat_template_obj.set_basic_field_highlights(diff_fields)

        if has_desc_diff:
            self._fws_view_chat_template_obj.set_description_diff_mode(
                existing_record["description"],
                parsed_data["description"],
                auto_expand=auto_expand_desc_diff,
            )
        else:
            self._fws_view_chat_template_obj.set_description_diff_mode(None)

        if diff_result["has_differences"]:
            self._fws_view_chat_template_obj.wgt_parsed_tree.set_diff_data(diff_result)
        else:
            self._fws_view_chat_template_obj.wgt_parsed_tree.set_normal_data(parsed_data)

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
        self._fws_view_chat_template_obj.set_status_message(
            status_message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )
    #endregion
#endregion
