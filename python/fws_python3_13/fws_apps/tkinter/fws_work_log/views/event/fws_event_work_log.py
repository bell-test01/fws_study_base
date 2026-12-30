"""
Summary:
    行動記録ツールのメイン画面イベント制御モジュール。
Description:
    メイン画面ビューと行動記録業務ロジック（Event -> Business -> DAO の3層構成）を接続し、
    @on_event デコレータで登録した全イベントハンドラを通じて、
    セッションの復元／保存、行動記録の登録・更新・削除、行動タグおよび日付期間での検索、
    今日／今クイック入力、ショートカット操作、および終了処理を制御します。
ScreenName:
    行動記録メイン画面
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
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_window

from fws_apps.tkinter.fws_work_log.businesses.business import fws_business_work_log
from fws_apps.tkinter.fws_work_log.constant import fws_const_work_log
from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
from fws_apps.tkinter.fws_work_log.views.view import fws_view_work_log
from fws_apps.tkinter.fws_work_log.views.view.component import (
    fws_view_component_work_log_form_pane,
)
from fws_apps.tkinter.fws_work_log.views.view.component import (
    fws_view_component_work_log_list_pane,
)
#endregion


#region classes
class FwsEventWorkLog:
    """
    Summary:
        行動記録ツールのメイン画面イベントハンドラクラス。
    Description:
        メイン画面ビューおよび行動記録業務ロジックのインスタンスを保持し、
        セッション復元・保存、行動記録の CRUD 操作、行動タグ・日付期間検索、
        およびウィンドウ終了処理を制御します。
    Example:
        fws_event_work_log_obj = FwsEventWorkLog()
        fws_event_work_log_obj.start()
        # -> None（メイン画面を表示し、イベントループを開始）
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジック・メイン画面ビュー・状態属性を初期化し、イベントハンドラを登録します。
        Description:
            FwsBusinessWorkLog と FwsViewWorkLog の生成および編集中ID属性の初期化を行い、
            set_event_handler(self) で @on_event デコレータ定義の全イベントハンドラを一括登録します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_work_log_obj = FwsEventWorkLog()
            # -> <FwsEventWorkLog object>
        """
        self._fws_business_work_log_obj: fws_business_work_log.FwsBusinessWorkLog = (
            fws_business_work_log.FwsBusinessWorkLog(
                fws_const_work_log.FWS_APP_PATHS.path_app_db_file
            )
        )
        """fws_business_work_log.FwsBusinessWorkLog - 行動記録業務ロジック"""
        self._fws_view_work_log_obj: fws_view_work_log.FwsViewWorkLog = (
            fws_view_work_log.FwsViewWorkLog()
        )
        """fws_view_work_log.FwsViewWorkLog - メイン画面ビューオブジェクト"""
        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - メイン画面セクションのセッション保持辞書"""
        self._current_log_id: str = ""
        """str - 現在編集中の行動記録ID（新規登録時は空文字）"""

        self._fws_view_work_log_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッション・行動タグ候補・行動記録一覧・新規フォームを初期化し、イベントループを開始します。
        Description:
            前回画面状態を復元した上でタグ候補と一覧を読み込み、
            フォームを現在日時の新規入力モードへ初期化して mainloop() を開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_work_log_obj.start()
            # -> None（セッション復元・初期表示後にイベントループを開始）
        """
        self._load_session()
        self._reload_tag_candidates()
        self._reload_work_logs(notify_count=False)
        self._reset_form_to_new(focus_tag=True)
        self._fws_view_work_log_obj.mainloop()

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane.EVENT_BTN_NEW_CLICK
    )
    def btn_new_click(self) -> None:
        """
        Summary:
            新規ボタン押下時にフォームを現在日時の新規登録モードへ切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            新規ボタンクリック - 一覧選択が解除され、現在日付・現在時刻の新規登録フォームへ切り替わる。
        """
        self._reset_form_to_new(focus_tag=True)

    @fws_gui_wgt_window.on_event(
        fws_view_work_log.FwsViewWorkLog.EVENT_WIN_MAIN_NEW_KEY_PRESS
    )
    def win_main_new_key_press(self) -> str:
        """
        Summary:
            Ctrl+Alt+N キー押下時に新規登録モードへ切り替えます。
        Args:
            なし
        Returns:
            str - イベント伝播停止を示す "break"。
        UserAction:
            Ctrl+Alt+N キー押下 - 現在日時の新規登録モードへ切り替わり行動タグ欄へフォーカスが移る。
        """
        self._reset_form_to_new(focus_tag=True)
        return "break"

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane.EVENT_BTN_TODAY_CLICK
    )
    def btn_today_click(self) -> None:
        """
        Summary:
            フォームの今日ボタン押下時に日付入力欄へ当日日付を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            フォームの今日ボタンクリック - 日付入力欄に当日日付（YYYY-MM-DD）が設定される。
        """
        today_str: str = self._fws_business_work_log_obj.get_current_date_str()
        self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.set_action_date(
            today_str
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane.EVENT_BTN_NOW_CLICK
    )
    def btn_now_click(self) -> None:
        """
        Summary:
            フォームの今ボタン押下時に時間入力欄へ現在時刻を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            フォームの今ボタンクリック - 時間入力欄に現在時刻（HH:MM）が設定される。
        """
        now_time_str: str = self._fws_business_work_log_obj.get_current_time_str()
        self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.set_action_time(
            now_time_str
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane.EVENT_BTN_CLEAR_CLICK
    )
    def btn_clear_click(self) -> None:
        """
        Summary:
            フォームのクリアボタン押下時に現在モードを維持しつつ入力内容をクリアします。
        Description:
            新規登録モード時は現在日時で初期化し、編集モード時は現在日時へ戻さず行動タグとメモを空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            クリアボタンクリック - フォーム入力欄がクリアされる。
        """
        if not self._current_log_id:
            self._reset_form_to_new(focus_tag=True)
            return
        self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.set_form_data(
            action_tag="",
            action_date=self._fws_business_work_log_obj.get_current_date_str(),
            action_time=self._fws_business_work_log_obj.get_current_time_str(),
            memo="",
            is_edit_mode=True,
        )
        self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.focus_action_tag()

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane.EVENT_BTN_SAVE_CLICK
    )
    def btn_save_click(self) -> None:
        """
        Summary:
            登録／更新ボタン押下時にフォーム内容を検証・保存し、候補と一覧を更新します。
        Description:
            入力検証エラー（ValueError）時はステータスバー警告および警告ダイアログを表示します。
            新規登録完了後は連続記録しやすいよう新規入力モードへリセットし、
            更新完了後は編集対象を選択維持したまま一覧を再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            登録／更新ボタンクリック - 入力内容が DB へ保存され、一覧と行動タグ候補が更新される。
        """
        form_input: fws_types_work_log.FwsWorkLogFormInput = (
            self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.get_form_input()
        )
        try:
            saved_id, is_new = self._fws_business_work_log_obj.save_work_log(
                self._current_log_id,
                form_input,
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        self._reload_tag_candidates()
        if is_new:
            self._current_log_id = ""
            self._reload_work_logs(selected_log_id=saved_id, notify_count=False)
            self._reset_form_to_new(clear_list_selection=False, focus_tag=True)
            self._notify_info(
                fws_const_work_log.get_message(fws_const_work_log.MSG_INFO_CREATED)
            )
        else:
            self._current_log_id = saved_id
            self._reload_work_logs(selected_log_id=saved_id, notify_count=False)
            self._notify_info(
                fws_const_work_log.get_message(fws_const_work_log.MSG_INFO_UPDATED)
            )

    @fws_gui_wgt_window.on_event(
        fws_view_work_log.FwsViewWorkLog.EVENT_WIN_MAIN_SAVE_KEY_PRESS
    )
    def win_main_save_key_press(self) -> str:
        """
        Summary:
            Ctrl+S キー押下時の保存ショートカットイベント処理を行います。
        Args:
            なし
        Returns:
            str - イベント伝播停止を示す "break"。
        UserAction:
            Ctrl+S キー押下 - 現在のフォーム内容がデータベースへ保存される。
        """
        self.btn_save_click()
        return "break"

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane.EVENT_BTN_DELETE_CLICK
    )
    def btn_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時に確認ダイアログ承認後、対象行動記録を論理削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            削除ボタンクリック - 確認ダイアログで承認すると選択中の行動記録が論理削除される。
        """
        target_id: str = self._resolve_target_log_id()
        if not target_id:
            self._notify_warning(
                fws_const_work_log.get_message(fws_const_work_log.MSG_WARN_NO_DELETE_TARGET),
                show_dialog=True,
            )
            return

        is_confirmed: bool = fws_gui_util_dialog.ask_yes_no(
            fws_const_work_log.WINDOW_TITLE,
            fws_const_work_log.get_message(fws_const_work_log.MSG_CONFIRM_DELETE_WORK_LOG),
            parent=self._fws_view_work_log_obj,
        )
        if not is_confirmed:
            return

        self._fws_business_work_log_obj.delete_work_log(target_id)
        self._reload_tag_candidates()
        self._reset_form_to_new(focus_tag=False)
        self._reload_work_logs(notify_count=False)
        self._notify_info(
            fws_const_work_log.get_message(fws_const_work_log.MSG_INFO_DELETED)
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane.EVENT_BTN_SEARCH_CLICK
    )
    def btn_search_click(self) -> None:
        """
        Summary:
            検索実行時に現在の行動タグ・日付条件で行動記録一覧を絞り込み表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            検索ボタンクリック・Enter押下・行動タグ選択 - 条件に一致する行動記録が一覧表示される。
        """
        self._reload_work_logs(selected_log_id=self._current_log_id, notify_count=True)

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane.EVENT_BTN_SEARCH_TODAY_CLICK
    )
    def btn_search_today_click(self) -> None:
        """
        Summary:
            検索バーの今日ボタン押下時に開始日・終了日へ当日日付を設定して検索します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            検索バーの今日ボタンクリック - 当日日付の行動記録に絞り込まれる。
        """
        fws_view_component_work_log_list_pane_obj: (
            fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane
        ) = self._fws_view_work_log_obj.fws_view_component_work_log_list_pane_obj
        current_criteria: fws_types_work_log.FwsWorkLogSearchCriteria = (
            fws_view_component_work_log_list_pane_obj.get_search_criteria()
        )
        today_str: str = self._fws_business_work_log_obj.get_current_date_str()
        fws_view_component_work_log_list_pane_obj.set_search_criteria(
            action_tag=current_criteria["action_tag"],
            date_from=today_str,
            date_to=today_str,
        )
        self._reload_work_logs(selected_log_id=self._current_log_id, notify_count=True)

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane.EVENT_BTN_SEARCH_CLEAR_CLICK
    )
    def btn_search_clear_click(self) -> None:
        """
        Summary:
            検索条件クリアボタン押下時に全検索条件を空にして全件を再表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            検索クリアボタンクリック - 行動タグ・日付の検索条件がクリアされ全件表示に戻る。
        """
        self._fws_view_work_log_obj.fws_view_component_work_log_list_pane_obj.set_search_criteria(
            action_tag="",
            date_from="",
            date_to="",
        )
        self._reload_work_logs(selected_log_id=self._current_log_id, notify_count=True)

    @fws_gui_wgt_window.on_event(
        fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane.EVENT_TRV_WORK_LOGS_SELECT
    )
    def trv_work_logs_select(self, log_id: str) -> None:
        """
        Summary:
            一覧テーブルで行が選択された際に該当レコードを左フォームへ読み込みます。
        Args:
            log_id: str - 選択された行動記録ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            行動記録一覧の行選択 - 選択した行動記録の内容が左フォームへ編集モードで読み込まれる。
        """
        try:
            record: fws_types_work_log.FwsWorkLogRecord = (
                self._fws_business_work_log_obj.get_work_log(log_id)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=False)
            self._reload_work_logs(notify_count=False)
            return

        self._current_log_id = record["log_id"]
        self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.set_form_data(
            action_tag=record["action_tag"],
            action_date=record["action_date"],
            action_time=record["action_time"],
            memo=record["memo"],
            is_edit_mode=True,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_work_log.FwsViewWorkLog.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に共通マスタ・フォント・テーマ・タグ候補・一覧を再読み込みします。
        Description:
            フォームの未保存入力を保護するため、左フォーム内容は上書きせず
            タグ候補と右ペイン一覧のみ再取得します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 キー押下 - 共通マスタ・テーマ・フォント・タグ候補・行動記録一覧が再読み込みされる。
        """
        fws_common_master.initialize(
            fws_const_work_log.FWS_APP_PATHS.path_master_common_db,
            fws_const_work_log.APP_TOOL_ID,
        )
        fws_const_work_log.reload_master_values()
        self._fws_view_work_log_obj.refresh_font_and_theme()
        self._reload_tag_candidates()
        self._reload_work_logs(selected_log_id=self._current_log_id, notify_count=False)
        self._notify_info(
            fws_const_work_log.get_message(fws_const_work_log.MSG_INFO_REFRESHED)
        )

    @fws_gui_wgt_window.on_event(fws_view_work_log.FwsViewWorkLog.EVENT_WIN_MAIN_CLOSE)
    def win_main_close(self) -> None:
        """
        Summary:
            セッションを保存し、ロガーを解放した上でメイン画面を破棄して終了します。
        Description:
            保存処理やロガー終了処理で例外が発生した場合でも二重 finally 節により
            確実にビューの destroy() を実行してアプリケーションを終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            メインウィンドウの閉じるボタン押下 - 現在のセッション状態が保存され、アプリケーションが終了する。
        """
        try:
            self._save_session()
        finally:
            try:
                fws_const_work_log.APP_LOGGER.close()
            finally:
                self._fws_view_work_log_obj.destroy()
    #endregion

    #region Private Methods
    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON の main セクションを読み込み、画面状態を一括復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = fws_json.load_json_section(
            fws_const_work_log.FWS_APP_PATHS.path_app_session_file,
            fws_const_work_log.SESSION_SECTION_MAIN,
        )
        self._fws_view_work_log_obj.set_window_size(
            self._session_data.get(fws_const_work_log.SESSION_KEY_WINDOW_WIDTH),
            self._session_data.get(fws_const_work_log.SESSION_KEY_WINDOW_HEIGHT),
        )
        self._fws_view_work_log_obj.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(fws_const_work_log.SESSION_KEY_DARK_MODE),
            topmost=self._session_data.get(fws_const_work_log.SESSION_KEY_TOPMOST),
            alpha=self._session_data.get(fws_const_work_log.SESSION_KEY_ALPHA),
            font_size=self._session_data.get(fws_const_work_log.SESSION_KEY_FONT_SIZE),
        )
        self._fws_view_work_log_obj.fws_paned_window_obj.set_sash_positions(
            self._session_data.get(fws_const_work_log.SESSION_KEY_SASH_POSITIONS),
        )

    def _save_session(self) -> None:
        """
        Summary:
            現在の通常ウィンドウサイズ・制御バー状態・左右サッシュ位置をセッション JSON へ保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = (
            self._fws_view_work_log_obj.get_normal_window_size()
        )
        if normal_size is not None:
            (
                self._session_data[fws_const_work_log.SESSION_KEY_WINDOW_WIDTH],
                self._session_data[fws_const_work_log.SESSION_KEY_WINDOW_HEIGHT],
            ) = normal_size

        control_state: dict[str, Any] = (
            self._fws_view_work_log_obj.fws_window_control_bar_obj.get_state()
        )
        self._session_data[fws_const_work_log.SESSION_KEY_TOPMOST] = control_state["topmost"]
        self._session_data[fws_const_work_log.SESSION_KEY_ALPHA] = control_state["alpha"]
        self._session_data[fws_const_work_log.SESSION_KEY_DARK_MODE] = control_state["dark_mode"]
        self._session_data[fws_const_work_log.SESSION_KEY_FONT_SIZE] = control_state["font_size"]

        # 最小化・未描画時の 0 や空リストで前回保存値を潰さないよう正数のみ保存する
        positions: list[int] = (
            self._fws_view_work_log_obj.fws_paned_window_obj.get_sash_positions()
        )
        if positions and all(pos > 0 for pos in positions):
            self._session_data[fws_const_work_log.SESSION_KEY_SASH_POSITIONS] = positions

        fws_json.save_json_section(
            fws_const_work_log.FWS_APP_PATHS.path_app_session_file,
            fws_const_work_log.SESSION_SECTION_MAIN,
            self._session_data,
        )

    def _reload_tag_candidates(self) -> None:
        """
        Summary:
            行動タグ候補一覧を再取得し、フォームおよび検索バーのコンボボックスへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        tags: list[str] = self._fws_business_work_log_obj.get_action_tag_candidates()
        self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj.set_tag_candidates(
            tags
        )
        self._fws_view_work_log_obj.fws_view_component_work_log_list_pane_obj.set_tag_candidates(
            tags
        )

    def _reload_work_logs(
        self,
        selected_log_id: str = "",
        notify_count: bool = False,
    ) -> None:
        """
        Summary:
            現在の検索条件で行動記録一覧を再取得・再描画します。
        Args:
            selected_log_id: str - 再描画後に再選択する行動記録ID（未選択時は空文字）。
            notify_count: bool - ステータスバーへ検索件数を表示する場合は True。
        Returns:
            None - 戻り値なし。
        """
        fws_view_component_work_log_list_pane_obj: (
            fws_view_component_work_log_list_pane.FwsViewComponentWorkLogListPane
        ) = self._fws_view_work_log_obj.fws_view_component_work_log_list_pane_obj
        criteria: fws_types_work_log.FwsWorkLogSearchCriteria = (
            fws_view_component_work_log_list_pane_obj.get_search_criteria()
        )
        try:
            records: list[fws_types_work_log.FwsWorkLogRecord] = (
                self._fws_business_work_log_obj.search_work_logs(criteria)
            )
        except ValueError as err:
            self._notify_warning(str(err), show_dialog=True)
            return

        fws_view_component_work_log_list_pane_obj.set_work_logs(records, selected_log_id)
        if notify_count:
            self._notify_info(
                fws_const_work_log.get_message(
                    fws_const_work_log.MSG_INFO_SEARCH_COUNT,
                    [len(records)],
                )
            )

    def _reset_form_to_new(
        self,
        clear_list_selection: bool = True,
        focus_tag: bool = False,
    ) -> None:
        """
        Summary:
            編集状態とフォーム表示を現在日時の新規登録モードへリセットします。
        Args:
            clear_list_selection: bool - 一覧の選択状態を解除する場合は True。
            focus_tag: bool - リセット後に行動タグ欄へフォーカスを移動する場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._current_log_id = ""
        if clear_list_selection:
            self._fws_view_work_log_obj.fws_view_component_work_log_list_pane_obj.clear_selection()
        fws_view_component_work_log_form_pane_obj: (
            fws_view_component_work_log_form_pane.FwsViewComponentWorkLogFormPane
        ) = self._fws_view_work_log_obj.fws_view_component_work_log_form_pane_obj
        fws_view_component_work_log_form_pane_obj.set_form_data(
            action_tag="",
            action_date=self._fws_business_work_log_obj.get_current_date_str(),
            action_time=self._fws_business_work_log_obj.get_current_time_str(),
            memo="",
            is_edit_mode=False,
        )
        if focus_tag:
            fws_view_component_work_log_form_pane_obj.focus_action_tag()

    def _resolve_target_log_id(self) -> str:
        """
        Summary:
            削除対象となる行動記録IDを解決します。
        Description:
            現在編集中の行動記録IDを優先し、空の場合は一覧で選択中の行動記録IDを返却します。
        Args:
            なし
        Returns:
            str - 対象の行動記録ID（未選択時は空文字）。
        """
        if self._current_log_id:
            return self._current_log_id
        return (
            self._fws_view_work_log_obj.fws_view_component_work_log_list_pane_obj.get_selected_log_id()
        )

    def _notify_info(self, message: str) -> None:
        """
        Summary:
            ステータスバーへ通常情報メッセージを表示します。
        Args:
            message: str - 表示するメッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_work_log_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
        )

    def _notify_warning(self, message: str, show_dialog: bool = False) -> None:
        """
        Summary:
            ステータスバーへ警告メッセージを表示し、必要に応じて警告ダイアログも表示します。
        Args:
            message: str - 表示する警告メッセージ文字列。
            show_dialog: bool - 警告ダイアログも併せて表示する場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_work_log_obj.fws_status_bar_obj.set_message(
            message,
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
        )
        if show_dialog:
            fws_gui_util_dialog.show_warning(
                fws_const_work_log.WINDOW_TITLE,
                message,
                parent=self._fws_view_work_log_obj,
            )
    #endregion
#endregion
