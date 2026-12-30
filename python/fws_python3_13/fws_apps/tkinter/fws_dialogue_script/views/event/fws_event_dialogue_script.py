"""
Summary:
    ダイアログスクリプトツールのメイン画面イベント制御モジュール。
Description:
    メイン画面ビューと台本・実行セッションの業務ロジック（Event -> Business -> DAO の3層構成）を接続し、
    セッションの復元／保存、台本・ステップ・分岐条件の CRUD、台本からのスナップショット開始、
    実行中の流動的行挿入・並び替え・完了前進・スキップ・後続切替／途中差込・アドホック切替、
    テキストコピー、ショートカット操作、および終了処理を制御します。
ScreenName:
    ダイアログスクリプトメイン画面
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_treeview_editable
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_dialogue_script.businesses.business import (
    fws_business_dialogue_script,
)
from fws_apps.tkinter.fws_dialogue_script.businesses.business import (
    fws_business_dialogue_session,
)
from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.views.view import fws_view_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_branch_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_script_catalog_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_sequence_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_session_list_pane,
)
from fws_apps.tkinter.fws_dialogue_script.views.view.component import (
    fws_view_component_dialogue_step_detail_pane,
)
#endregion


#region classes
class FwsEventDialogueScript:
    """
    Summary:
        ダイアログスクリプトツールのメイン画面イベントハンドラクラス。
    Description:
        台本管理・実行セッション管理・ビューを保持し、@on_event デコレータ経由で
        全画面操作を制御します。
    Example:
        controller = FwsEventDialogueScript()
        controller.start()
        # -> None（メイン画面を表示し、イベントループを開始）
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジック・メイン画面ビュー・状態属性を初期化し、イベントハンドラを登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            controller = FwsEventDialogueScript()
            # -> <FwsEventDialogueScript object>
        """
        db_path = fws_const_dialogue_script.FWS_APP_PATHS.path_app_db_file
        self._script_business: fws_business_dialogue_script.FwsBusinessDialogueScript = (
            fws_business_dialogue_script.FwsBusinessDialogueScript(db_path)
        )
        """FwsBusinessDialogueScript - 台本管理業務ロジック"""
        self._session_business: fws_business_dialogue_session.FwsBusinessDialogueSession = (
            fws_business_dialogue_session.FwsBusinessDialogueSession(db_path)
        )
        """FwsBusinessDialogueSession - 実行セッション管理業務ロジック"""
        self._view: fws_view_dialogue_script.FwsViewDialogueScript = (
            fws_view_dialogue_script.FwsViewDialogueScript()
        )
        """FwsViewDialogueScript - メイン画面ビュー"""
        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - セッションJSONの main セクション保持辞書"""
        self._workspace_mode: str = fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE
        """str - 現在のワークスペースモード（template / session）"""
        self._current_script_id: str = ""
        """str - 編集中台本ID（新規台本時は空文字）"""
        self._current_session_id: str = ""
        """str - 表示中実行セッションID"""
        self._current_session_memo: str = ""
        """str - 表示中実行セッションのメモ保持値"""
        self._current_step_id: str = ""
        """str - 選択中ステップID（台本 step_id または実行 session_step_id）"""
        self._current_step_note: str = ""
        """str - 選択中台本ステップの補足メモ保持値"""
        self._current_branch_id: str = ""
        """str - 選択中分岐条件ID"""

        self._view.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッション・候補・一覧を初期読み込みし、イベントループを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            controller.start()
            # -> None
        """
        self._initialize_screen_data()
        self._view.mainloop()

    def _initialize_screen_data(self) -> None:
        """
        Summary:
            セッション復元、候補読込、台本・実行記録一覧の初期表示を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._load_session()
        self._reload_category_candidates()
        self._reload_script_choices()
        scripts: list[fws_types_dialogue_script.FwsScriptRecord] = self._reload_scripts(
            notify_count=False
        )
        self._reload_sessions(notify_count=False)
        if scripts:
            self._open_script(scripts[0]["script_id"])
        else:
            self._reset_to_new_script(focus_title=True)

    #region 台本一覧・台本ヘッダイベント
    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_BTN_SCRIPT_SEARCH_CLICK
    )
    def btn_script_search_click(self) -> None:
        """
        Summary:
            台本検索実行時に一覧を絞り込み件数を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            台本検索ボタン押下・Enter・分類選択 - 条件一致の台本が一覧表示される。
        """
        self._reload_scripts(
            selected_script_id=self._current_script_id if self._is_template_mode() else "",
            notify_count=True,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_ENT_SCRIPT_KEYWORD_CHANGE
    )
    def ent_script_keyword_change(self) -> None:
        """
        Summary:
            台本検索キーワード入力デバウンス確定時に一覧をインクリメンタル絞り込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            台本検索キーワード入力 - 一覧が自動絞り込みされる。
        """
        self._reload_scripts(
            selected_script_id=self._current_script_id if self._is_template_mode() else "",
            notify_count=False,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_BTN_SCRIPT_SEARCH_CLEAR_CLICK
    )
    def btn_script_search_clear_click(self) -> None:
        """
        Summary:
            台本検索条件をクリアして全件再表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            台本検索クリア押下 - 検索条件がクリアされ全件表示される。
        """
        self._view.script_catalog_pane_obj.set_search_criteria("", "")
        self._reload_scripts(
            selected_script_id=self._current_script_id if self._is_template_mode() else "",
            notify_count=True,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_TRV_SCRIPTS_SELECT
    )
    def trv_scripts_select(self, script_id: str) -> None:
        """
        Summary:
            台本一覧の行選択時に対象台本を台本編集モードで開きます。
        Args:
            script_id: str - 選択された台本ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            台本一覧行選択 - 中央・右ペインが台本編集モードになり内容が表示される。
        """
        self._open_script(script_id)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_BTN_SCRIPT_NEW_CLICK
    )
    def btn_script_new_click(self) -> None:
        """
        Summary:
            新規台本ボタン押下時に台本編集の新規作成モードへ切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            新規台本押下 - 空の台本編集画面が開き、台本名へフォーカスが移動する。
        """
        self._reset_to_new_script(focus_title=True)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_BTN_SCRIPT_DUPLICATE_CLICK
    )
    def btn_script_duplicate_click(self) -> None:
        """
        Summary:
            選択中の台本（配下ステップ・分岐含む）を複製します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            複製押下 - 台本が複製され、複製先台本が開かれる。
        """
        target_id: str = self._resolve_target_script_id()
        if not target_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_SCRIPT_SELECTED
                ),
                show_dialog=True,
            )
            return
        try:
            new_script_id: str = self._script_business.duplicate_script(target_id)
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._reload_script_choices()
        self._reload_scripts(selected_script_id=new_script_id, notify_count=False)
        self._open_script(new_script_id)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SCRIPT_DUPLICATED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_BTN_SCRIPT_DELETE_CLICK
    )
    def btn_script_delete_click(self) -> None:
        """
        Summary:
            確認ダイアログ承認後に選択台本を論理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            台本削除押下 - 確認後に台本・配下ステップ・分岐が論理削除される。
        """
        target_id: str = self._resolve_target_script_id()
        if not target_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_SCRIPT_SELECTED
                ),
                show_dialog=True,
            )
            return
        try:
            script: fws_types_dialogue_script.FwsScriptRecord = (
                self._script_business.get_script(target_id)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            self._reload_scripts(notify_count=False)
            return

        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_dialogue_script.WINDOW_TITLE,
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_CONFIRM_DELETE_SCRIPT,
                [script["title"]],
            ),
            parent=self._view,
        ):
            return

        self._script_business.delete_script(target_id)
        self._reload_category_candidates()
        self._reload_script_choices()
        scripts: list[fws_types_dialogue_script.FwsScriptRecord] = self._reload_scripts(
            notify_count=False
        )
        if self._is_template_mode() and self._current_script_id == target_id:
            if scripts:
                self._open_script(scripts[0]["script_id"])
            else:
                self._reset_to_new_script(focus_title=False)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SCRIPT_DELETED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_script_catalog_pane.FwsViewComponentDialogueScriptCatalogPane.EVENT_BTN_SCRIPT_START_SESSION_CLICK
    )
    def btn_script_start_session_click(self) -> None:
        """
        Summary:
            台本一覧で選択中の台本から実行セッションを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行開始押下 - 選択台本をスナップショット複製した実行セッションが開かれる。
        """
        target_id: str = self._resolve_target_script_id()
        if not target_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_SCRIPT_SELECTED
                ),
                show_dialog=True,
            )
            return
        self._start_session_from_script(target_id)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_TEMPLATE_SAVE_CLICK
    )
    def btn_template_save_click(self) -> None:
        """
        Summary:
            台本ヘッダ入力値を検証して保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            台本保存押下 - 台本ヘッダがDBへ登録または更新される。
        """
        form_input: fws_types_dialogue_script.FwsScriptFormInput = (
            self._view.sequence_pane_obj.get_template_header_input()
        )
        try:
            saved_id, is_new = self._script_business.save_script(
                self._current_script_id,
                form_input,
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._current_script_id = saved_id
        self._reload_category_candidates()
        self._reload_script_choices()
        self._reload_scripts(selected_script_id=saved_id, notify_count=False)
        script: fws_types_dialogue_script.FwsScriptRecord = self._script_business.get_script(
            saved_id
        )
        self._view.sequence_pane_obj.set_template_header(
            title=script["title"],
            category=script["category"],
            usage_type=script["usage_type"],
            description=script["description"],
            is_edit_mode=True,
        )
        msg_id: str = (
            fws_const_dialogue_script.MSG_INFO_SCRIPT_CREATED
            if is_new
            else fws_const_dialogue_script.MSG_INFO_SCRIPT_UPDATED
        )
        self._notify_info(fws_const_dialogue_script.get_message(msg_id))

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_TEMPLATE_START_SESSION_CLICK
    )
    def btn_template_start_session_click(self) -> None:
        """
        Summary:
            編集中の台本から実行セッションを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            台本ヘッダの実行開始押下 - 編集中の台本から実行セッションを開始する。
        """
        if not self._current_script_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_SCRIPT_SELECTED
                ),
                show_dialog=True,
            )
            return
        self._start_session_from_script(self._current_script_id)
    #endregion

    #region 実行記録一覧・セッションヘッダイベント
    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane.EVENT_BTN_SESSION_SEARCH_CLICK
    )
    def btn_session_search_click(self) -> None:
        """
        Summary:
            実行記録検索実行時に一覧を絞り込み件数を通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行記録検索押下・Enter・状態選択 - 条件一致の実行記録が表示される。
        """
        self._reload_sessions(
            selected_session_id=self._current_session_id if self._is_session_mode() else "",
            notify_count=True,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane.EVENT_ENT_SESSION_KEYWORD_CHANGE
    )
    def ent_session_keyword_change(self) -> None:
        """
        Summary:
            実行記録検索キーワード入力デバウンス確定時に一覧を自動絞り込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行記録キーワード入力 - 一覧が自動絞り込みされる。
        """
        self._reload_sessions(
            selected_session_id=self._current_session_id if self._is_session_mode() else "",
            notify_count=False,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane.EVENT_BTN_SESSION_SEARCH_CLEAR_CLICK
    )
    def btn_session_search_clear_click(self) -> None:
        """
        Summary:
            実行記録検索条件をクリアして全件再表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行記録検索クリア押下 - 条件がクリアされ全件表示される。
        """
        self._view.session_list_pane_obj.set_search_criteria("", "")
        self._reload_sessions(
            selected_session_id=self._current_session_id if self._is_session_mode() else "",
            notify_count=True,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane.EVENT_TRV_SESSIONS_SELECT
    )
    def trv_sessions_select(self, session_id: str) -> None:
        """
        Summary:
            実行記録一覧の行選択時に対象セッションを実行モードで開きます。
        Args:
            session_id: str - 選択されたセッションID。
        Returns:
            None - 戻り値なし。
        UserAction:
            実行記録行選択 - 中央・右ペインが実行モードになり進行記録が表示される。
        """
        self._open_session(session_id)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane.EVENT_BTN_SESSION_NEW_BLANK_CLICK
    )
    def btn_session_new_blank_click(self) -> None:
        """
        Summary:
            台本を使用せず空の実行セッションを新規開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            空で開始押下 - 初期1行付きの白紙セッションが作成されて開かれる。
        """
        new_session_id: str = self._session_business.start_blank_session()
        self._reload_sessions(selected_session_id=new_session_id, notify_count=False)
        self._open_session(new_session_id)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SESSION_BLANK_STARTED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_session_list_pane.FwsViewComponentDialogueSessionListPane.EVENT_BTN_SESSION_DELETE_CLICK
    )
    def btn_session_delete_click(self) -> None:
        """
        Summary:
            確認ダイアログ承認後に選択実行セッションを論理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行記録削除押下 - 確認後にセッションと配下記録が論理削除される。
        """
        target_id: str = self._resolve_target_session_id()
        if not target_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_SESSION_SELECTED
                ),
                show_dialog=True,
            )
            return
        try:
            session: fws_types_dialogue_script.FwsSessionRecord = (
                self._session_business.get_session(target_id)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            self._reload_sessions(notify_count=False)
            return

        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_dialogue_script.WINDOW_TITLE,
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_CONFIRM_DELETE_SESSION,
                [session["title"]],
            ),
            parent=self._view,
        ):
            return

        self._session_business.delete_session(target_id)
        self._reload_sessions(notify_count=False)
        if self._is_session_mode() and self._current_session_id == target_id:
            self._current_session_id = ""
            scripts: list[fws_types_dialogue_script.FwsScriptRecord] = (
                self._script_business.get_all_scripts()
            )
            if scripts:
                self._open_script(scripts[0]["script_id"])
            else:
                self._reset_to_new_script(focus_title=False)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SESSION_DELETED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_SESSION_SAVE_CLICK
    )
    def btn_session_save_click(self) -> None:
        """
        Summary:
            実行セッションヘッダ入力値を検証して更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            セッション保存押下 - セッション名・分類・状態が更新される。
        """
        form_input: fws_types_dialogue_script.FwsSessionFormInput = (
            self._view.sequence_pane_obj.get_session_header_input(self._current_session_memo)
        )
        try:
            self._session_business.save_session(self._current_session_id, form_input)
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
        self._refresh_session_header()
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SESSION_UPDATED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_SESSION_COPY_TRANSCRIPT_CLICK
    )
    def btn_session_copy_transcript_click(self) -> None:
        """
        Summary:
            現在の実行セッション記録を整形テキストとしてクリップボードへコピーします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            テキストコピー押下 - →/← 往復と実返答・分岐履歴がクリップボードへコピーされる。
        """
        if not self._current_session_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_EMPTY_TRANSCRIPT
                ),
                show_dialog=True,
            )
            return
        try:
            transcript: str = self._session_business.format_session_transcript(
                self._current_session_id
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        fws_gui_util_widget.copy_to_clipboard(self._view, transcript)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_TRANSCRIPT_COPIED
            )
        )
    #endregion

    #region ステップ挿入・並び替え・選択・詳細編集イベント
    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_ADD_OUT_CLICK
    )
    def btn_step_add_out_click(self) -> None:
        """
        Summary:
            → 実行/発話ステップを現在選択行の上下または末尾へ挿入します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            + → 押下 - 実行/発話行が挿入される。
        """
        self._insert_step(fws_const_dialogue_script.DIRECTION_OUT)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_ADD_IN_CLICK
    )
    def btn_step_add_in_click(self) -> None:
        """
        Summary:
            ← 返答/結果ステップを現在選択行の上下または末尾へ挿入します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            + ← 押下 - 返答/結果行が挿入される。
        """
        self._insert_step(fws_const_dialogue_script.DIRECTION_IN)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_ADD_NOTE_CLICK
    )
    def btn_step_add_note_click(self) -> None:
        """
        Summary:
            ◆ メモステップを現在選択行の上下または末尾へ挿入します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            + ◆ メモ押下 - メモ行が挿入される。
        """
        self._insert_step(fws_const_dialogue_script.DIRECTION_NOTE)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_MOVE_UP_CLICK
    )
    def btn_step_move_up_click(self) -> None:
        """
        Summary:
            選択中のステップを1行上へ移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ↑押下 - 選択行が上へ移動する。
        """
        self._move_selected_step(-1)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_MOVE_DOWN_CLICK
    )
    def btn_step_move_down_click(self) -> None:
        """
        Summary:
            選択中のステップを1行下へ移動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ↓押下 - 選択行が下へ移動する。
        """
        self._move_selected_step(1)

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_treeview_editable.FwsTreeviewEditable.EVENT_TRV_EDITABLE_ROW_CHANGE,
        scope=fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_SCOPE_SEQUENCE_STEPS,
    )
    def trv_sequence_steps_row_change(self) -> None:
        """
        Summary:
            シーケンス一覧でのドラッグ並び替え結果を DB へ永続化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            シーケンス行ドラッグ - 並び順が保存され連番が振り直される。
        """
        ordered_ids: list[str] = self._view.sequence_pane_obj.get_ordered_step_ids()
        if not ordered_ids:
            return
        if self._is_session_mode() and self._current_session_id:
            self._session_business.reorder_session_steps(self._current_session_id, ordered_ids)
            self._reload_session_steps(selected_step_id=self._current_step_id)
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SESSION_STEP_REORDERED
                )
            )
        elif self._is_template_mode() and self._current_script_id:
            self._script_business.reorder_script_steps(self._current_script_id, ordered_ids)
            self._reload_script_steps(selected_step_id=self._current_step_id)
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SCRIPT_STEP_REORDERED
                )
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_DELETE_CLICK
    )
    def btn_step_delete_click(self) -> None:
        """
        Summary:
            選択中のステップを削除します（中央ツールバー）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            行削除押下 - 確認後に選択ステップが論理削除される。
        """
        self._delete_selected_step()

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane.EVENT_BTN_STEP_DETAIL_DELETE_CLICK
    )
    def btn_step_detail_delete_click(self) -> None:
        """
        Summary:
            選択中のステップを削除します（右ペイン詳細フォーム）。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            詳細フォームの行削除押下 - 確認後に選択ステップが論理削除される。
        """
        self._delete_selected_step()

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_TRV_STEPS_SELECT
    )
    def trv_steps_select(self, step_id: str) -> None:
        """
        Summary:
            シーケンス一覧行選択時に詳細ペインおよび分岐ペインを更新します。
        Args:
            step_id: str - 選択されたステップID。
        Returns:
            None - 戻り値なし。
        UserAction:
            シーケンス行選択 - 右ペインに選択行の詳細と分岐条件が表示される。
        """
        self._select_step(step_id)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane.EVENT_BTN_STEP_DETAIL_SAVE_CLICK
    )
    def btn_step_detail_save_click(self) -> None:
        """
        Summary:
            右ペインで編集中のステップ詳細を保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            行を保存押下 - 選択ステップの内容が保存され一覧へ反映される。
        """
        if not self._current_step_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return

        if self._is_session_mode():
            form_input: fws_types_dialogue_script.FwsSessionStepFormInput = (
                self._view.step_detail_pane_obj.get_session_step_input()
            )
            try:
                self._session_business.update_session_step(self._current_step_id, form_input)
            except ValueError as err:
                self._notify_warning(str(err), show_dialog=True)
                return
            self._refresh_session_header()
            self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
            self._reload_session_steps(selected_step_id=self._current_step_id)
            self._select_step(self._current_step_id)
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SESSION_STEP_UPDATED
                )
            )
            return

        script_step_input: fws_types_dialogue_script.FwsScriptStepFormInput = (
            self._view.step_detail_pane_obj.get_script_step_input(self._current_step_note)
        )
        try:
            self._script_business.update_script_step(self._current_step_id, script_step_input)
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return
        self._reload_script_steps(selected_step_id=self._current_step_id)
        self._select_step(self._current_step_id)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SCRIPT_STEP_UPDATED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane.EVENT_BTN_STEP_NOW_CLICK
    )
    def btn_step_now_click(self) -> None:
        """
        Summary:
            実施時刻入力欄へ現在時刻（HH:MM）を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            今ボタン押下 - 実施時刻欄に現在時刻が入力される。
        """
        self._view.step_detail_pane_obj.set_executed_time(
            self._session_business.get_current_time_str()
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane.EVENT_TXT_STEP_INSERT_DATE_KEY_PRESS
    )
    def txt_step_insert_date_key_press(self, target_name: str) -> None:
        """
        Summary:
            本文／実返答欄で Ctrl+; が押下された際にカーソル位置へ現在日付を挿入します。
        Args:
            target_name: str - 'content' または 'response'。
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+; 押下 - カーソル位置へ現在日付（YYYY-MM-DD）が挿入される。
        """
        self._view.step_detail_pane_obj.insert_text_at_cursor(
            target_name,
            self._session_business.get_current_date_str(),
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_step_detail_pane.FwsViewComponentDialogueStepDetailPane.EVENT_TXT_STEP_INSERT_TIME_KEY_PRESS
    )
    def txt_step_insert_time_key_press(self, target_name: str) -> None:
        """
        Summary:
            本文／実返答欄で Ctrl+: が押下された際にカーソル位置へ現在時刻を挿入します。
        Args:
            target_name: str - 'content' または 'response'。
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+: 押下 - カーソル位置へ現在時刻（HH:MM）が挿入される。
        """
        self._view.step_detail_pane_obj.insert_text_at_cursor(
            target_name,
            self._session_business.get_current_time_str(),
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_COMPLETE_NEXT_CLICK
    )
    def btn_step_complete_next_click(self) -> None:
        """
        Summary:
            現在ステップの内容を保存して完了し、次の未着手/進行中ステップへ進みます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            完了して次へ押下 - 現在行が完了になり次の行が進行中として選択される。
        """
        self._advance_session_step(is_skip=False)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_sequence_pane.FwsViewComponentDialogueSequencePane.EVENT_BTN_STEP_SKIP_NEXT_CLICK
    )
    def btn_step_skip_next_click(self) -> None:
        """
        Summary:
            現在ステップの内容を保存してスキップし、次の未着手/進行中ステップへ進みます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            スキップ押下 - 現在行がスキップになり次の行が進行中として選択される。
        """
        self._advance_session_step(is_skip=True)
    #endregion

    #region 分岐条件管理・スクリプト切替イベント
    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_TRV_BRANCH_SELECT
    )
    def trv_branch_select(self, branch_id: str) -> None:
        """
        Summary:
            分岐一覧行選択時に、台本編集モードであれば編集フォームへ読み込みます。
        Args:
            branch_id: str - 選択された分岐条件ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            分岐行選択 - 選択した分岐条件が保持・フォーム反映される。
        """
        self._current_branch_id = branch_id
        if self._is_template_mode():
            try:
                branch: fws_types_dialogue_script.FwsScriptBranchRecord = (
                    self._script_business.get_branch(branch_id)
                )
            except ValueError as err:
                self._notify_warning(str(err), show_dialog=False)
                return
            self._view.branch_pane_obj.set_branch_form_data(
                condition_label=branch["condition_label"],
                switch_mode=branch["switch_mode"],
                target_script_id=branch["target_script_id"],
                memo=branch["memo"],
            )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_TRV_BRANCH_DOUBLE_CLICK
    )
    def trv_branch_double_click(self, branch_id: str) -> None:
        """
        Summary:
            実行モード時に分岐一覧をダブルクリックした際、即座にその分岐を適用します。
        Args:
            branch_id: str - ダブルクリックされた分岐スナップショットID。
        Returns:
            None - 戻り値なし。
        UserAction:
            分岐行ダブルクリック（実行モード） - 選択条件で後続切替または途中差込が実行される。
        """
        if self._is_session_mode():
            self._current_branch_id = branch_id
            self._apply_selected_session_branch(branch_id)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_BTN_BRANCH_NEW_CLICK
    )
    def btn_branch_new_click(self) -> None:
        """
        Summary:
            台本編集用分岐フォームを新規追加状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            新規条件押下 - 分岐編集フォームがクリアされ新規追加モードになる。
        """
        self._current_branch_id = ""
        self._view.branch_pane_obj.clear_branch_form()

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_BTN_BRANCH_SAVE_CLICK
    )
    def btn_branch_save_click(self) -> None:
        """
        Summary:
            台本編集モードで分岐条件を検証して登録または更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            条件を追加/更新押下 - 選択ステップに分岐条件が保存される。
        """
        if not self._is_template_mode():
            return
        if not self._current_script_id or not self._current_step_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return

        form_input: fws_types_dialogue_script.FwsScriptBranchFormInput = (
            self._view.branch_pane_obj.get_branch_form_input()
        )
        try:
            saved_id, is_new = self._script_business.save_branch(
                self._current_script_id,
                self._current_step_id,
                self._current_branch_id,
                form_input,
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._current_branch_id = saved_id
        self._reload_script_steps(selected_step_id=self._current_step_id)
        branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._script_business.get_step_branches(self._current_step_id)
        )
        self._view.branch_pane_obj.set_script_branches(branches, saved_id)
        msg_id: str = (
            fws_const_dialogue_script.MSG_INFO_BRANCH_CREATED
            if is_new
            else fws_const_dialogue_script.MSG_INFO_BRANCH_UPDATED
        )
        self._notify_info(fws_const_dialogue_script.get_message(msg_id))

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_BTN_BRANCH_DELETE_CLICK
    )
    def btn_branch_delete_click(self) -> None:
        """
        Summary:
            台本編集モードで確認承認後に選択分岐条件を論理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            条件を削除押下 - 確認後に選択分岐条件が論理削除される。
        """
        if not self._is_template_mode():
            return
        target_id: str = (
            self._current_branch_id or self._view.branch_pane_obj.get_selected_branch_id()
        )
        if not target_id or not self._current_step_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_BRANCH_SELECTED
                ),
                show_dialog=True,
            )
            return
        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_dialogue_script.WINDOW_TITLE,
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_CONFIRM_DELETE_BRANCH
            ),
            parent=self._view,
        ):
            return

        self._script_business.delete_branch(self._current_step_id, target_id)
        self._current_branch_id = ""
        self._view.branch_pane_obj.clear_branch_form()
        self._reload_script_steps(selected_step_id=self._current_step_id)
        branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._script_business.get_step_branches(self._current_step_id)
        )
        self._view.branch_pane_obj.set_script_branches(branches, "")
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_BRANCH_DELETED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_BTN_BRANCH_APPLY_CLICK
    )
    def btn_branch_apply_click(self) -> None:
        """
        Summary:
            実行モードで選択中の定義済み分岐条件を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            選択した条件で切替 / 差込を実行押下 - 後続切替または途中差込が適用される。
        """
        if not self._is_session_mode():
            return
        branch_id: str = (
            self._view.branch_pane_obj.get_selected_branch_id() or self._current_branch_id
        )
        self._apply_selected_session_branch(branch_id)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_BTN_ADHOC_INSERT_CLICK
    )
    def btn_adhoc_insert_click(self) -> None:
        """
        Summary:
            任意台本を現在選択ステップの直下へ途中差し込みします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            任意台本の途中差込押下 - 選択台本が子階層として直下へ挿入展開される。
        """
        self._apply_adhoc_switch(fws_const_dialogue_script.SWITCH_MODE_INSERT)

    @fws_gui_wgt_window.on_event(
        fws_view_component_dialogue_branch_pane.FwsViewComponentDialogueBranchPane.EVENT_BTN_ADHOC_REPLACE_CLICK
    )
    def btn_adhoc_replace_click(self) -> None:
        """
        Summary:
            任意台本へ現在選択ステップ以降の後続ルートを切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            任意台本の後続切替押下 - 以降ステップが選択台本へ置き換わる。
        """
        self._apply_adhoc_switch(fws_const_dialogue_script.SWITCH_MODE_REPLACE)
    #endregion

    #region グローバルショートカット・終了イベント
    @fws_gui_wgt_window.on_event(
        fws_view_dialogue_script.FwsViewDialogueScript.EVENT_WIN_MAIN_SAVE_KEY_PRESS
    )
    def win_main_save_key_press(self) -> str:
        """
        Summary:
            Ctrl+S 押下時にフォーカス中の領域に応じて保存処理を実行します。
        Args:
            なし
        Returns:
            str - イベント伝播抑止用の "break"。
        UserAction:
            Ctrl+S 押下 - フォーカス領域の内容が保存される。
        """
        area: str = self._view.get_focused_pane_area()
        if area == "step_detail" and self._current_step_id:
            self.btn_step_detail_save_click()
        elif area == "branch" and self._is_template_mode() and self._current_step_id:
            self.btn_branch_save_click()
        elif self._is_session_mode():
            self.btn_session_save_click()
        else:
            self.btn_template_save_click()
        return "break"

    @fws_gui_wgt_window.on_event(
        fws_view_dialogue_script.FwsViewDialogueScript.EVENT_WIN_MAIN_NEW_KEY_PRESS
    )
    def win_main_new_key_press(self) -> str:
        """
        Summary:
            Ctrl+Alt+N 押下時にフォーカス領域に応じた新規操作を実行します。
        Args:
            なし
        Returns:
            str - イベント伝播抑止用の "break"。
        UserAction:
            Ctrl+Alt+N 押下 - 新規台本／新規条件／白紙セッション開始が実行される。
        """
        area: str = self._view.get_focused_pane_area()
        if area == "branch" and self._is_template_mode():
            self.btn_branch_new_click()
        elif area == "session_list":
            self.btn_session_new_blank_click()
        else:
            self.btn_script_new_click()
        return "break"

    @fws_gui_wgt_window.on_event(
        fws_view_dialogue_script.FwsViewDialogueScript.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 押下時に共通マスタ・テーマ・フォント・一覧を再読み込みします。
        Description:
            未保存入力を保護するため詳細フォーム内容は上書きしません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 押下 - マスタと一覧が最新化される。
        """
        fws_common_master.initialize(
            fws_const_dialogue_script.FWS_APP_PATHS.path_master_common_db,
            fws_const_dialogue_script.APP_TOOL_ID,
        )
        fws_const_dialogue_script.reload_master_values()
        self._view.refresh_font_and_theme()
        self._reload_category_candidates()
        self._reload_script_choices()
        self._reload_scripts(
            selected_script_id=self._current_script_id if self._is_template_mode() else "",
            notify_count=False,
        )
        self._reload_sessions(
            selected_session_id=self._current_session_id if self._is_session_mode() else "",
            notify_count=False,
        )
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_REFRESHED
            )
        )

    @fws_gui_wgt_window.on_event(
        fws_view_dialogue_script.FwsViewDialogueScript.EVENT_WIN_MAIN_CLOSE
    )
    def win_main_close(self) -> None:
        """
        Summary:
            セッション保存・ロガー解放を保証した上でメインウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウ閉じる操作 - 画面状態が保存されアプリが終了する。
        """
        try:
            self._save_session()
        finally:
            try:
                fws_const_dialogue_script.APP_LOGGER.close()
            finally:
                self._view.destroy()
    #endregion
    #endregion

    #region Private Methods
    def _is_template_mode(self) -> bool:
        """
        Summary:
            現在台本編集モードであるかを判定します。
        Args:
            なし
        Returns:
            bool - 台本編集モード時は True。
        """
        return self._workspace_mode == fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE

    def _is_session_mode(self) -> bool:
        """
        Summary:
            現在実行セッションモードであるかを判定します。
        Args:
            なし
        Returns:
            bool - 実行セッションモード時は True。
        """
        return self._workspace_mode == fws_const_dialogue_script.WORKSPACE_MODE_SESSION

    def _set_workspace_mode(self, mode: str) -> None:
        """
        Summary:
            中央・右上下の3ペインのモードを一括切替します。
        Args:
            mode: str - 'template' または 'session'。
        Returns:
            None - 戻り値なし。
        """
        self._workspace_mode = mode
        self._view.sequence_pane_obj.set_workspace_mode(mode)
        self._view.step_detail_pane_obj.set_workspace_mode(mode)
        self._view.branch_pane_obj.set_workspace_mode(mode)

    def _open_script(self, script_id: str) -> None:
        """
        Summary:
            指定台本を台本編集モードで読み込みます。
        Args:
            script_id: str - 表示対象台本ID。
        Returns:
            None - 戻り値なし。
        """
        try:
            script: fws_types_dialogue_script.FwsScriptRecord = (
                self._script_business.get_script(script_id)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=False)
            self._reload_scripts(notify_count=False)
            return

        self._current_script_id = script["script_id"]
        self._current_session_id = ""
        self._current_session_memo = ""
        self._current_step_id = ""
        self._current_step_note = ""
        self._current_branch_id = ""

        self._view.session_list_pane_obj.clear_selection()
        self._set_workspace_mode(fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE)
        self._view.sequence_pane_obj.set_template_header(
            title=script["title"],
            category=script["category"],
            usage_type=script["usage_type"],
            description=script["description"],
            is_edit_mode=True,
        )
        steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._reload_script_steps(selected_step_id="")
        )
        if steps:
            self._select_step(steps[0]["step_id"])
            self._view.sequence_pane_obj.set_script_steps(steps, steps[0]["step_id"])
        else:
            self._view.step_detail_pane_obj.clear_form(enabled=False)
            self._view.branch_pane_obj.clear_branches()
            self._view.branch_pane_obj.set_controls_enabled(False)

    def _reset_to_new_script(self, focus_title: bool = False) -> None:
        """
        Summary:
            新規台本作成モードへ画面を初期化します。
        Args:
            focus_title: bool - 台本名欄へフォーカス移動する場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._current_script_id = ""
        self._current_session_id = ""
        self._current_session_memo = ""
        self._current_step_id = ""
        self._current_step_note = ""
        self._current_branch_id = ""

        self._view.script_catalog_pane_obj.clear_selection()
        self._view.session_list_pane_obj.clear_selection()
        self._set_workspace_mode(fws_const_dialogue_script.WORKSPACE_MODE_TEMPLATE)
        self._view.sequence_pane_obj.set_template_header(
            title="",
            category="",
            usage_type=fws_const_dialogue_script.USAGE_BOTH,
            description="",
            is_edit_mode=False,
        )
        self._view.sequence_pane_obj.set_script_steps([], "")
        self._view.step_detail_pane_obj.clear_form(enabled=False)
        self._view.branch_pane_obj.clear_branches()
        self._view.branch_pane_obj.set_controls_enabled(False)
        if focus_title:
            self._view.sequence_pane_obj.focus_template_title()

    def _open_session(self, session_id: str, selected_step_id: str = "") -> None:
        """
        Summary:
            指定実行セッションを実行モードで読み込みます。
        Args:
            session_id: str - 表示対象セッションID。
            selected_step_id: str - 優先選択する実行ステップID。
        Returns:
            None - 戻り値なし。
        """
        try:
            session: fws_types_dialogue_script.FwsSessionRecord = (
                self._session_business.get_session(session_id)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=False)
            self._reload_sessions(notify_count=False)
            return

        self._current_session_id = session["session_id"]
        self._current_session_memo = session["memo"]
        self._current_script_id = ""
        self._current_step_id = ""
        self._current_step_note = ""
        self._current_branch_id = ""

        self._view.script_catalog_pane_obj.clear_selection()
        self._set_workspace_mode(fws_const_dialogue_script.WORKSPACE_MODE_SESSION)
        self._view.sequence_pane_obj.set_session_header(
            title=session["title"],
            category=session["category"],
            status=session["status"],
            done_count=session["done_count"],
            step_count=session["step_count"],
            root_script_title=session["root_script_title"],
        )
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_business.get_session_steps(session_id)
        )
        target_step_id: str = selected_step_id
        if not target_step_id and steps:
            for step in steps:
                if step["step_status"] == fws_const_dialogue_script.STEP_STATUS_ACTIVE:
                    target_step_id = step["session_step_id"]
                    break
            if not target_step_id:
                target_step_id = steps[0]["session_step_id"]

        self._view.sequence_pane_obj.set_session_steps(steps, target_step_id)
        if target_step_id:
            self._select_step(target_step_id)
        else:
            self._view.step_detail_pane_obj.clear_form(enabled=False)
            self._view.branch_pane_obj.clear_branches()
            self._view.branch_pane_obj.set_controls_enabled(False)

    def _start_session_from_script(self, script_id: str) -> None:
        """
        Summary:
            台本から実行セッションを作成し、実行モードで開きます。
        Args:
            script_id: str - 開始元台本ID。
        Returns:
            None - 戻り値なし。
        """
        try:
            new_session_id: str = self._session_business.start_session_from_script(script_id)
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._reload_sessions(selected_session_id=new_session_id, notify_count=False)
        self._open_session(new_session_id)
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SESSION_STARTED
            )
        )

    def _insert_step(self, direction: str) -> None:
        """
        Summary:
            現在モードに応じて指定方向のステップを流動的に挿入します。
        Description:
            未保存の新規台本で台本名が入力済みの場合は自動保存してから挿入します。
        Args:
            direction: str - 方向コード（out / in / note）。
        Returns:
            None - 戻り値なし。
        """
        anchor_id: str = self._view.sequence_pane_obj.get_selected_step_id()
        insert_above: bool = self._view.sequence_pane_obj.is_insert_above()

        if self._is_session_mode():
            if not self._current_session_id:
                self._notify_warning(
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_WARN_NO_SESSION_SELECTED
                    ),
                    show_dialog=True,
                )
                return
            try:
                new_step_id: str = self._session_business.insert_session_step(
                    session_id=self._current_session_id,
                    direction=direction,
                    anchor_session_step_id=anchor_id,
                    insert_above=insert_above,
                )
            except ValueError as err:
                self._notify_warning(str(err), show_dialog=True)
                return
            self._refresh_session_header()
            self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
            self._reload_session_steps(selected_step_id=new_step_id)
            self._select_step(new_step_id)
            self._view.step_detail_pane_obj.focus_content()
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SESSION_STEP_ADDED
                )
            )
            return

        # 未保存の新規台本時は台本名が入力されていれば自動保存してからステップ挿入する
        if not self._current_script_id:
            header_input: fws_types_dialogue_script.FwsScriptFormInput = (
                self._view.sequence_pane_obj.get_template_header_input()
            )
            if not header_input["title"].strip():
                self._notify_warning(
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_WARN_SAVE_SCRIPT_FIRST
                    ),
                    show_dialog=True,
                )
                self._view.sequence_pane_obj.focus_template_title()
                return
            try:
                saved_id, _ = self._script_business.save_script("", header_input)
            except ValueError as err:
                self._notify_warning(str(err), show_dialog=True)
                return
            self._current_script_id = saved_id
            self._reload_category_candidates()
            self._reload_script_choices()
            script: fws_types_dialogue_script.FwsScriptRecord = (
                self._script_business.get_script(saved_id)
            )
            self._view.sequence_pane_obj.set_template_header(
                title=script["title"],
                category=script["category"],
                usage_type=script["usage_type"],
                description=script["description"],
                is_edit_mode=True,
            )

        try:
            new_step_id = self._script_business.insert_script_step(
                script_id=self._current_script_id,
                direction=direction,
                anchor_step_id=anchor_id,
                insert_above=insert_above,
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._reload_scripts(selected_script_id=self._current_script_id, notify_count=False)
        self._reload_script_steps(selected_step_id=new_step_id)
        self._select_step(new_step_id)
        self._view.step_detail_pane_obj.focus_content()
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SCRIPT_STEP_ADDED
            )
        )

    def _move_selected_step(self, delta: int) -> None:
        """
        Summary:
            選択中のステップを上下方向へ1行移動します。
        Args:
            delta: int - 移動量（-1 で上、+1 で下）。
        Returns:
            None - 戻り値なし。
        """
        target_id: str = self._current_step_id or self._view.sequence_pane_obj.get_selected_step_id()
        if not target_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return

        if self._is_session_mode():
            if not self._current_session_id:
                return
            if self._session_business.move_session_step(self._current_session_id, target_id, delta):
                self._reload_session_steps(selected_step_id=target_id)
                self._select_step(target_id)
                self._notify_info(
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_INFO_SESSION_STEP_REORDERED
                    )
                )
            return

        if not self._current_script_id:
            return
        if self._script_business.move_script_step(self._current_script_id, target_id, delta):
            self._reload_script_steps(selected_step_id=target_id)
            self._select_step(target_id)
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SCRIPT_STEP_REORDERED
                )
            )

    def _delete_selected_step(self) -> None:
        """
        Summary:
            確認ダイアログ承認後に選択ステップを削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        target_id: str = self._current_step_id or self._view.sequence_pane_obj.get_selected_step_id()
        if not target_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return

        if self._is_session_mode():
            if not fws_gui_util_dialog.ask_yes_no(
                fws_const_dialogue_script.WINDOW_TITLE,
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_CONFIRM_DELETE_SESSION_STEP
                ),
                parent=self._view,
            ):
                return
            self._session_business.delete_session_step(self._current_session_id, target_id)
            self._refresh_session_header()
            self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
            steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
                self._reload_session_steps(selected_step_id="")
            )
            if steps:
                next_id: str = steps[0]["session_step_id"]
                self._view.sequence_pane_obj.set_session_steps(steps, next_id)
                self._select_step(next_id)
            else:
                self._clear_step_selection()
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SESSION_STEP_DELETED
                )
            )
            return

        if not fws_gui_util_dialog.ask_yes_no(
            fws_const_dialogue_script.WINDOW_TITLE,
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_CONFIRM_DELETE_SCRIPT_STEP
            ),
            parent=self._view,
        ):
            return
        self._script_business.delete_script_step(self._current_script_id, target_id)
        self._reload_scripts(selected_script_id=self._current_script_id, notify_count=False)
        script_steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._reload_script_steps(selected_step_id="")
        )
        if script_steps:
            next_script_step_id: str = script_steps[0]["step_id"]
            self._view.sequence_pane_obj.set_script_steps(script_steps, next_script_step_id)
            self._select_step(next_script_step_id)
        else:
            self._clear_step_selection()
        self._notify_info(
            fws_const_dialogue_script.get_message(
                fws_const_dialogue_script.MSG_INFO_SCRIPT_STEP_DELETED
            )
        )

    def _select_step(self, step_id: str) -> None:
        """
        Summary:
            指定ステップの詳細と分岐一覧を右ペインへ読み込みます。
        Args:
            step_id: str - 読み込み対象ステップID。
        Returns:
            None - 戻り値なし。
        """
        self._current_branch_id = ""
        if self._is_session_mode():
            try:
                step: fws_types_dialogue_script.FwsSessionStepRecord = (
                    self._session_business.get_session_step(step_id)
                )
            except ValueError as err:
                self._notify_warning(str(err), show_dialog=False)
                return
            self._current_step_id = step["session_step_id"]
            self._current_step_note = ""
            self._view.step_detail_pane_obj.set_session_step(step)
            branches: list[fws_types_dialogue_script.FwsSessionBranchRecord] = (
                self._session_business.get_session_step_branches(step_id)
            )
            applied_text: str = ""
            if step["applied_switch_mode"]:
                mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
                    step["applied_switch_mode"],
                    step["applied_switch_mode"],
                )
                applied_text = (
                    f"適用済み: [{mode_short}] {step['applied_branch_label']} → "
                    f"{step['applied_target_script_title']}"
                )
            self._view.branch_pane_obj.set_session_branches(
                branches,
                applied_text=applied_text,
            )
            self._view.branch_pane_obj.set_controls_enabled(True)
            return

        try:
            script_step: fws_types_dialogue_script.FwsScriptStepRecord = (
                self._script_business.get_script_step(step_id)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=False)
            return
        self._current_step_id = script_step["step_id"]
        self._current_step_note = script_step["note"]
        self._view.step_detail_pane_obj.set_script_step(script_step)
        script_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._script_business.get_step_branches(step_id)
        )
        self._view.branch_pane_obj.clear_branch_form()
        self._view.branch_pane_obj.set_script_branches(script_branches, "")
        self._view.branch_pane_obj.set_controls_enabled(True)

    def _clear_step_selection(self) -> None:
        """
        Summary:
            ステップ選択状態と右ペイン表示をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._current_step_id = ""
        self._current_step_note = ""
        self._current_branch_id = ""
        self._view.step_detail_pane_obj.clear_form(enabled=False)
        self._view.branch_pane_obj.clear_branches()
        self._view.branch_pane_obj.set_controls_enabled(False)

    def _advance_session_step(self, is_skip: bool) -> None:
        """
        Summary:
            実行ステップを完了またはスキップして次ステップへ進みます。
        Args:
            is_skip: bool - True の場合はスキップ、False の場合は完了。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_session_mode() or not self._current_session_id:
            return
        if not self._current_step_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return

        form_input: fws_types_dialogue_script.FwsSessionStepFormInput = (
            self._view.step_detail_pane_obj.get_session_step_input()
        )
        try:
            if is_skip:
                next_id, all_finished = self._session_business.skip_step_and_advance(
                    self._current_session_id,
                    self._current_step_id,
                    form_input,
                )
            else:
                next_id, all_finished = self._session_business.complete_step_and_advance(
                    self._current_session_id,
                    self._current_step_id,
                    form_input,
                )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        focus_step_id: str = next_id if next_id else self._current_step_id
        self._refresh_session_header()
        self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
        self._reload_session_steps(selected_step_id=focus_step_id)
        self._select_step(focus_step_id)
        msg_id: str = (
            fws_const_dialogue_script.MSG_INFO_SESSION_STEP_SKIPPED
            if is_skip
            else fws_const_dialogue_script.MSG_INFO_SESSION_STEP_COMPLETED
        )
        self._notify_info(fws_const_dialogue_script.get_message(msg_id))

        if all_finished:
            session: fws_types_dialogue_script.FwsSessionRecord = (
                self._session_business.get_session(self._current_session_id)
            )
            if session["status"] != fws_const_dialogue_script.SESSION_STATUS_COMPLETED:
                if fws_gui_util_dialog.ask_yes_no(
                    fws_const_dialogue_script.WINDOW_TITLE,
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_CONFIRM_COMPLETE_SESSION
                    ),
                    parent=self._view,
                ):
                    self._session_business.set_session_status(
                        self._current_session_id,
                        fws_const_dialogue_script.SESSION_STATUS_COMPLETED,
                    )
                    self._refresh_session_header()
                    self._reload_sessions(
                        selected_session_id=self._current_session_id,
                        notify_count=False,
                    )

    def _apply_selected_session_branch(self, session_branch_id: str) -> None:
        """
        Summary:
            選択中の分岐スナップショットを確認の上で実行セッションへ適用します。
        Args:
            session_branch_id: str - 適用する実行分岐ID。
        Returns:
            None - 戻り値なし。
        """
        if not self._current_session_id or not self._current_step_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return
        if not session_branch_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_APPLY_BRANCH_SELECTED
                ),
                show_dialog=True,
            )
            return

        branches: list[fws_types_dialogue_script.FwsSessionBranchRecord] = (
            self._session_business.get_session_step_branches(self._current_step_id)
        )
        matched: fws_types_dialogue_script.FwsSessionBranchRecord | None = None
        for branch in branches:
            if branch["session_branch_id"] == session_branch_id:
                matched = branch
                break
        if matched is None:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_BRANCH_NOT_FOUND,
                    [session_branch_id],
                ),
                show_dialog=True,
            )
            return

        if matched["switch_mode"] == fws_const_dialogue_script.SWITCH_MODE_REPLACE:
            recorded_count: int = self._session_business.count_recorded_steps_after(
                self._current_session_id,
                self._current_step_id,
            )
            if recorded_count > 0:
                if not fws_gui_util_dialog.ask_yes_no(
                    fws_const_dialogue_script.WINDOW_TITLE,
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_CONFIRM_REPLACE_RECORDED_STEPS,
                        [recorded_count, matched["target_script_title"]],
                    ),
                    parent=self._view,
                ):
                    return

        current_input: fws_types_dialogue_script.FwsSessionStepFormInput = (
            self._view.step_detail_pane_obj.get_session_step_input()
        )
        try:
            first_new_id, inserted_count, target_title = (
                self._session_business.apply_session_branch(
                    session_id=self._current_session_id,
                    anchor_session_step_id=self._current_step_id,
                    session_branch_id=session_branch_id,
                    current_step_input=current_input,
                )
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._refresh_session_header()
        self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
        self._reload_session_steps(selected_step_id=first_new_id)
        self._select_step(first_new_id)
        msg_id: str = (
            fws_const_dialogue_script.MSG_INFO_BRANCH_REPLACED
            if matched["switch_mode"] == fws_const_dialogue_script.SWITCH_MODE_REPLACE
            else fws_const_dialogue_script.MSG_INFO_BRANCH_INSERTED
        )
        self._notify_info(
            fws_const_dialogue_script.get_message(msg_id, [target_title, inserted_count])
        )

    def _apply_adhoc_switch(self, switch_mode: str) -> None:
        """
        Summary:
            任意選択した台本でアドホック途中差し込みまたは後続切替を実行します。
        Args:
            switch_mode: str - 'insert' または 'replace'。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_session_mode() or not self._current_session_id:
            return
        if not self._current_step_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_STEP_SELECTED
                ),
                show_dialog=True,
            )
            return

        target_script_id: str = self._view.branch_pane_obj.get_adhoc_target_script_id()
        if not target_script_id:
            self._notify_warning(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_ADHOC_TARGET_REQUIRED
                ),
                show_dialog=True,
            )
            return

        if switch_mode == fws_const_dialogue_script.SWITCH_MODE_REPLACE:
            recorded_count: int = self._session_business.count_recorded_steps_after(
                self._current_session_id,
                self._current_step_id,
            )
            if recorded_count > 0:
                try:
                    target_script: fws_types_dialogue_script.FwsScriptRecord = (
                        self._script_business.get_script(target_script_id)
                    )
                    target_name: str = target_script["title"]
                except ValueError:
                    target_name = target_script_id
                if not fws_gui_util_dialog.ask_yes_no(
                    fws_const_dialogue_script.WINDOW_TITLE,
                    fws_const_dialogue_script.get_message(
                        fws_const_dialogue_script.MSG_CONFIRM_REPLACE_RECORDED_STEPS,
                        [recorded_count, target_name],
                    ),
                    parent=self._view,
                ):
                    return

        condition_label: str = self._view.branch_pane_obj.get_adhoc_condition_label()
        current_input: fws_types_dialogue_script.FwsSessionStepFormInput = (
            self._view.step_detail_pane_obj.get_session_step_input()
        )
        try:
            first_new_id, inserted_count, target_title = (
                self._session_business.apply_adhoc_script_switch(
                    session_id=self._current_session_id,
                    anchor_session_step_id=self._current_step_id,
                    target_script_id=target_script_id,
                    switch_mode=switch_mode,
                    condition_label=condition_label,
                    current_step_input=current_input,
                )
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._view.branch_pane_obj.clear_adhoc_condition_label()
        self._refresh_session_header()
        self._reload_sessions(selected_session_id=self._current_session_id, notify_count=False)
        self._reload_session_steps(selected_step_id=first_new_id)
        self._select_step(first_new_id)
        msg_id: str = (
            fws_const_dialogue_script.MSG_INFO_BRANCH_REPLACED
            if switch_mode == fws_const_dialogue_script.SWITCH_MODE_REPLACE
            else fws_const_dialogue_script.MSG_INFO_BRANCH_INSERTED
        )
        self._notify_info(
            fws_const_dialogue_script.get_message(msg_id, [target_title, inserted_count])
        )

    def _refresh_session_header(self) -> None:
        """
        Summary:
            DB から最新のセッション情報を取得しヘッダ表示と進捗を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self._current_session_id:
            return
        session: fws_types_dialogue_script.FwsSessionRecord = (
            self._session_business.get_session(self._current_session_id)
        )
        self._current_session_memo = session["memo"]
        self._view.sequence_pane_obj.set_session_header(
            title=session["title"],
            category=session["category"],
            status=session["status"],
            done_count=session["done_count"],
            step_count=session["step_count"],
            root_script_title=session["root_script_title"],
        )

    def _reload_category_candidates(self) -> None:
        """
        Summary:
            カテゴリ候補一覧を再取得し台本一覧・中央ヘッダへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        categories: list[str] = self._script_business.get_category_candidates()
        self._view.script_catalog_pane_obj.set_category_candidates(categories)
        self._view.sequence_pane_obj.set_category_candidates(categories)

    def _reload_script_choices(self) -> None:
        """
        Summary:
            分岐先・アドホック切替候補用の全有効台本一覧を右ペインへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        all_scripts: list[fws_types_dialogue_script.FwsScriptRecord] = (
            self._script_business.get_all_scripts()
        )
        self._view.branch_pane_obj.set_script_choices(all_scripts)

    def _reload_scripts(
        self,
        selected_script_id: str = "",
        notify_count: bool = False,
    ) -> list[fws_types_dialogue_script.FwsScriptRecord]:
        """
        Summary:
            現在の検索条件で台本一覧を再描画します。
        Args:
            selected_script_id: str - 再選択する台本ID。
            notify_count: bool - 件数をステータスバーへ表示する場合は True。
        Returns:
            list[fws_types_dialogue_script.FwsScriptRecord] - 取得結果台本一覧。
        """
        criteria: fws_types_dialogue_script.FwsScriptSearchCriteria = (
            self._view.script_catalog_pane_obj.get_search_criteria()
        )
        records: list[fws_types_dialogue_script.FwsScriptRecord] = (
            self._script_business.search_scripts(criteria)
        )
        self._view.script_catalog_pane_obj.set_scripts(records, selected_script_id)
        if notify_count:
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SCRIPT_SEARCH_COUNT,
                    [len(records)],
                )
            )
        return records

    def _reload_sessions(
        self,
        selected_session_id: str = "",
        notify_count: bool = False,
    ) -> list[fws_types_dialogue_script.FwsSessionRecord]:
        """
        Summary:
            現在の検索条件で実行記録一覧を再描画します。
        Args:
            selected_session_id: str - 再選択するセッションID。
            notify_count: bool - 件数をステータスバーへ表示する場合は True。
        Returns:
            list[fws_types_dialogue_script.FwsSessionRecord] - 取得結果セッション一覧。
        """
        criteria: fws_types_dialogue_script.FwsSessionSearchCriteria = (
            self._view.session_list_pane_obj.get_search_criteria()
        )
        records: list[fws_types_dialogue_script.FwsSessionRecord] = (
            self._session_business.search_sessions(criteria)
        )
        self._view.session_list_pane_obj.set_sessions(records, selected_session_id)
        if notify_count:
            self._notify_info(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_INFO_SESSION_SEARCH_COUNT,
                    [len(records)],
                )
            )
        return records

    def _reload_script_steps(
        self,
        selected_step_id: str = "",
    ) -> list[fws_types_dialogue_script.FwsScriptStepRecord]:
        """
        Summary:
            編集中の台本のステップ一覧を再描画します。
        Args:
            selected_step_id: str - 再選択するステップID。
        Returns:
            list[fws_types_dialogue_script.FwsScriptStepRecord] - 台本ステップ一覧。
        """
        steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._script_business.get_script_steps(self._current_script_id)
        )
        self._view.sequence_pane_obj.set_script_steps(steps, selected_step_id)
        return steps

    def _reload_session_steps(
        self,
        selected_step_id: str = "",
    ) -> list[fws_types_dialogue_script.FwsSessionStepRecord]:
        """
        Summary:
            表示中の実行セッションのステップ一覧を再描画します。
        Args:
            selected_step_id: str - 再選択する実行ステップID。
        Returns:
            list[fws_types_dialogue_script.FwsSessionStepRecord] - 実行ステップ一覧。
        """
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_business.get_session_steps(self._current_session_id)
        )
        self._view.sequence_pane_obj.set_session_steps(steps, selected_step_id)
        return steps

    def _resolve_target_script_id(self) -> str:
        """
        Summary:
            台本操作対象となる台本IDを解決します。
        Args:
            なし
        Returns:
            str - 台本ID（未選択時は空文字）。
        """
        selected_id: str = self._view.script_catalog_pane_obj.get_selected_script_id()
        if selected_id:
            return selected_id
        return self._current_script_id if self._is_template_mode() else ""

    def _resolve_target_session_id(self) -> str:
        """
        Summary:
            セッション操作対象となるセッションIDを解決します。
        Args:
            なし
        Returns:
            str - セッションID（未選択時は空文字）。
        """
        selected_id: str = self._view.session_list_pane_obj.get_selected_session_id()
        if selected_id:
            return selected_id
        return self._current_session_id if self._is_session_mode() else ""

    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON の main セクションを読み込み画面状態を一括復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = fws_json.load_json_section(
            fws_const_dialogue_script.FWS_APP_PATHS.path_app_session_file,
            fws_const_dialogue_script.SESSION_SECTION_MAIN,
        )
        self._view.set_window_size(
            self._session_data.get(fws_const_dialogue_script.SESSION_KEY_WINDOW_WIDTH),
            self._session_data.get(fws_const_dialogue_script.SESSION_KEY_WINDOW_HEIGHT),
        )
        self._view.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(fws_const_dialogue_script.SESSION_KEY_DARK_MODE),
            topmost=self._session_data.get(fws_const_dialogue_script.SESSION_KEY_TOPMOST),
            alpha=self._session_data.get(fws_const_dialogue_script.SESSION_KEY_ALPHA),
            font_size=self._session_data.get(fws_const_dialogue_script.SESSION_KEY_FONT_SIZE),
        )
        self._view.fws_paned_window_main_obj.set_sash_positions(
            self._session_data.get(fws_const_dialogue_script.SESSION_KEY_MAIN_SASH_POSITIONS)
        )
        self._view.fws_paned_window_left_obj.set_sash_positions(
            self._session_data.get(fws_const_dialogue_script.SESSION_KEY_LEFT_SASH_POSITIONS)
        )
        self._view.fws_paned_window_right_obj.set_sash_positions(
            self._session_data.get(fws_const_dialogue_script.SESSION_KEY_RIGHT_SASH_POSITIONS)
        )

    def _save_session(self) -> None:
        """
        Summary:
            ウィンドウサイズ・制御バー状態・全分割サッシュ位置をセッション JSON へ保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = self._view.get_normal_window_size()
        if normal_size is not None:
            (
                self._session_data[fws_const_dialogue_script.SESSION_KEY_WINDOW_WIDTH],
                self._session_data[fws_const_dialogue_script.SESSION_KEY_WINDOW_HEIGHT],
            ) = normal_size

        control_state: dict[str, Any] = self._view.fws_window_control_bar_obj.get_state()
        self._session_data[fws_const_dialogue_script.SESSION_KEY_TOPMOST] = control_state["topmost"]
        self._session_data[fws_const_dialogue_script.SESSION_KEY_ALPHA] = control_state["alpha"]
        self._session_data[fws_const_dialogue_script.SESSION_KEY_DARK_MODE] = control_state["dark_mode"]
        self._session_data[fws_const_dialogue_script.SESSION_KEY_FONT_SIZE] = control_state["font_size"]

        sash_entries: list[tuple[str, list[int]]] = [
            (
                fws_const_dialogue_script.SESSION_KEY_MAIN_SASH_POSITIONS,
                self._view.fws_paned_window_main_obj.get_sash_positions(),
            ),
            (
                fws_const_dialogue_script.SESSION_KEY_LEFT_SASH_POSITIONS,
                self._view.fws_paned_window_left_obj.get_sash_positions(),
            ),
            (
                fws_const_dialogue_script.SESSION_KEY_RIGHT_SASH_POSITIONS,
                self._view.fws_paned_window_right_obj.get_sash_positions(),
            ),
        ]
        for session_key, positions in sash_entries:
            if positions and all(pos > 0 for pos in positions):
                self._session_data[session_key] = positions

        fws_json.save_json_section(
            fws_const_dialogue_script.FWS_APP_PATHS.path_app_session_file,
            fws_const_dialogue_script.SESSION_SECTION_MAIN,
            self._session_data,
        )

    def _notify_info(self, message: str) -> None:
        """
        Summary:
            ステータスバーへ通常情報メッセージを表示します。
        Args:
            message: str - 表示文字列。
        Returns:
            None - 戻り値なし。
        """
        self._view.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _notify_warning(self, message: str, show_dialog: bool = False) -> None:
        """
        Summary:
            ステータスバーへ警告メッセージを表示し、必要に応じて警告ダイアログも表示します。
        Args:
            message: str - 警告文字列。
            show_dialog: bool - 警告ダイアログも表示する場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._view.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
        )
        if show_dialog:
            fws_gui_util_dialog.show_warning(
                fws_const_dialogue_script.WINDOW_TITLE,
                message,
                parent=self._view,
            )
    #endregion
#endregion
