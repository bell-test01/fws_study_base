"""
Summary:
    マニュアルシートアプリのメイン画面イベント制御モジュール。
Description:
    メイン画面ビューと手順書業務ロジック（Event -> Business -> DAO の3層構成）を接続し、
    @on_event デコレータで登録した全イベントハンドラを通じて、
    セッションの復元／保存、手順書ツリーの検索・選択、原本新規作成・実行コピー・保存・削除、
    Ctrl+S 保存ショートカット、Ctrl+Alt+F5 リフレッシュ、メインループ開始および終了処理を制御します。
ScreenName:
    メイン画面
Attachment:
    なし
Version:
    1.2.0.0
"""
#region imports
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.widgets import fws_gui_wgt_sheet_grid
from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_workflow_canvas

from fws_apps.tkinter.fws_manual_sheet.businesses.business import (
    fws_business_manual_sheet,
)
from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.constant import fws_types_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view import fws_view_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_editor_pane,
)
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_list_pane,
)
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_memo_pane,
)
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_workflow_pane,
)
#endregion


#region classes
class FwsEventManualSheet:
    """
    Summary:
        マニュアルシートアプリのメイン画面イベントハンドラクラス。
    Description:
        メイン画面ビューおよび手順書業務ロジックのインスタンスを保持し、
        セッション復元・保存、手順書一覧・編集・ワークフロー連動・メモ管理・CRUD 操作およびウィンドウ終了処理を制御します。
    Example:
        fws_event_manual_sheet_obj = FwsEventManualSheet()
        fws_event_manual_sheet_obj.start()
        # -> None（メイン画面を表示し、イベントループを開始）
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            業務ロジック・メイン画面ビュー・状態属性を初期化し、イベントハンドラを登録します。
        Description:
            FwsBusinessManualSheet と FwsViewManualSheet の生成および編集状態属性の初期化を行い、
            set_event_handler(self) で @on_event デコレータ定義の全イベントハンドラを一括登録します。
            UI 状態の初期読込（ツリー表示・新規原本初期化）は start() で実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_manual_sheet_obj = FwsEventManualSheet()
            # -> <FwsEventManualSheet object>
        """
        self._fws_business_manual_sheet_obj: fws_business_manual_sheet.FwsBusinessManualSheet = (
            fws_business_manual_sheet.FwsBusinessManualSheet(
                fws_const_manual_sheet.FWS_APP_PATHS.path_app_db_file
            )
        )
        """fws_business_manual_sheet.FwsBusinessManualSheet - 手順書業務ロジック"""
        self._fws_view_manual_sheet_obj: fws_view_manual_sheet.FwsViewManualSheet = (
            fws_view_manual_sheet.FwsViewManualSheet()
        )
        """fws_view_manual_sheet.FwsViewManualSheet - メイン画面ビューオブジェクト"""
        self._session_data: dict[str, Any] = {}
        """dict[str, Any] - メイン画面セクションのセッション保持辞書"""
        self._current_manual_id: str = ""
        """str - 現在編集中の手順書ID（新規原本時は空文字）"""
        self._current_sheet_type: str = fws_const_manual_sheet.SHEET_TYPE_TEMPLATE
        """str - 現在編集中の手順書種別"""
        self._current_source_manual_id: str = ""
        """str - 現在編集中の手順書の複製元原本ID"""

        self._fws_view_manual_sheet_obj.set_event_handler(self)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            セッション・初期手順書一覧・新規原本画面を初期化し、イベントループを開始します。
        Description:
            _load_session() で前回画面状態を復元した後にツリー読込と新規原本リセットを行い、
            mainloop() を呼び出してアプリケーションを実行状態にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_manual_sheet_obj.start()
            # -> None（セッション復元・初期表示後にイベントループを開始）
        """
        self._load_session()
        self._refresh_manual_tree()
        self._reset_to_new_template()
        self._fws_view_manual_sheet_obj.mainloop()

    @fws_gui_wgt_window.on_event(
        fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane.EVENT_ENT_SEARCH_CHANGE
    )
    def ent_search_change(self, keyword: str) -> None:
        """
        Summary:
            検索入力変更時のイベント処理を行います。
        Description:
            デバウンス確定後の検索キーワードで手順書階層ツリーを再取得・再表示します。
        Args:
            keyword: str - 検索キーワード文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            検索欄への文字入力 - 入力キーワードに一致する原本・実行シートのみ階層ツリーへ絞り込み表示される。
        """
        nodes: list[fws_types_manual_sheet.FwsManualSheetTreeNode] = (
            self._fws_business_manual_sheet_obj.search_manual_tree(keyword)
        )
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_list_pane_obj.set_manual_tree(
            nodes,
            self._current_manual_id,
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane.EVENT_TRV_MANUALS_SELECT
    )
    def trv_manuals_select(self, manual_id: str) -> None:
        """
        Summary:
            階層ツリーで手順書が選択された時のイベント処理を行います。
        Description:
            選択された手順書IDの詳細を DB から取得し、履歴を初期化して右ペインへ読み込みます。
        Args:
            manual_id: str - 選択された手順書ID。
        Returns:
            None - 戻り値なし。
        UserAction:
            手順書一覧ツリーの項目選択 - 選択した手順書のタイトルとシート内容が右ペインへ表示される。
        """
        self._load_manual_by_id(manual_id, clear_history=True)

    @fws_gui_wgt_window.on_event(
        fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane.EVENT_BTN_NEW_TEMPLATE_CLICK
    )
    def btn_new_template_click(self) -> None:
        """
        Summary:
            新規原本ボタン押下時のイベント処理を行います。
        Description:
            編集状態を新規原本モードへ初期化し、ツリー選択を解除して空シートを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            新規原本ボタンクリック - 入力欄とシートがクリアされ、新規原本作成状態へ切り替わる。
        """
        self._reset_to_new_template()

    @fws_gui_wgt_window.on_event(
        fws_view_component_manual_sheet_list_pane.FwsViewComponentManualSheetListPane.EVENT_BTN_COPY_EXECUTION_CLICK
    )
    def btn_copy_execution_click(self) -> None:
        """
        Summary:
            実行コピーボタン押下時のイベント処理を行います。
        Description:
            選択中または編集中の原本手順書から実行シートを複製作成し、
            新規作成された実行シートを読み込んでツリーを更新・自動展開・選択します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行コピーボタンクリック - 原本から実行シートが複製され、ツリーに追加・選択されて右ペインへ表示される。
        """
        target_id: str = self._resolve_target_manual_id()
        if not target_id:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_ENGLISH,
                fws_common_master.get_message(
                    fws_const_manual_sheet.MSG_WARN_SELECT_SOURCE_TEMPLATE
                ),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        try:
            new_execution_id: str = (
                self._fws_business_manual_sheet_obj.create_execution_copy(target_id)
            )
        except ValueError as err:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_ENGLISH,
                str(err),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        self._load_manual_by_id(new_execution_id, clear_history=True)
        self._refresh_manual_tree()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_CELLS_CHANGE
    )
    def cvs_sheet_cells_change(self) -> None:
        """
        Summary:
            方眼紙シートのセル値変更時にワークフロー図を同期します。
        Description:
            連動ペインの sync_workflow_from_cells() へ処理を委譲します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            セル値の編集・消去・貼付・Undo/Redo - ワークフロー図のノード構成・ラベルがシートと同期される。
        """
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.sync_workflow_from_cells()

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_ROW_CHANGE
    )
    def cvs_sheet_row_change(self, shift: tuple[str, int] | None) -> None:
        """
        Summary:
            方眼紙シートの行挿入・削除時にワークフロー図を追従更新します。
        Description:
            連動ペインの sync_workflow_on_row_shift() へ処理を委譲します。
        Args:
            shift: tuple[str, int] | None - ("insert" | "delete", 基準論理行)。未発生時は None。
        Returns:
            None - 戻り値なし。
        UserAction:
            シート行の挿入・削除 - ワークフローのノードID・エッジ・選択状態が行シフトに追従する。
        """
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.sync_workflow_on_row_shift(
            shift
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_sheet_grid.FwsSheetGrid.EVENT_CVS_SHEET_SELECT
    )
    def cvs_sheet_select(self, selected: tuple[int, int] | None) -> None:
        """
        Summary:
            方眼紙シートの選択セル変更時にワークフロー選択・行範囲強調を同期します。
        Description:
            連動ペインの sync_workflow_on_sheet_select() へ処理を委譲します。
        Args:
            selected: tuple[int, int] | None - 選択中セル座標（row, col）。未選択時は None。
        Returns:
            None - 戻り値なし。
        UserAction:
            シートセルの選択・移動 - 対応するワークフローノードとシート行範囲が強調表示される。
        """
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.sync_workflow_on_sheet_select(
            selected
        )

    @fws_gui_wgt_window.on_event(
        fws_gui_wgt_workflow_canvas.FwsWorkflowCanvas.EVENT_CVS_WORKFLOW_NODE_SELECT
    )
    def cvs_workflow_node_select(self, node_id: str | None) -> None:
        """
        Summary:
            ワークフローノード選択時に対応するシート行範囲を強調表示・スクロールします。
        Description:
            連動ペインの sync_sheet_on_workflow_select() へ処理を委譲します。
        Args:
            node_id: str | None - 選択されたノードID（未選択時は None）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ワークフローノードまたは余白のクリック - 対応するシート行範囲が強調表示・スクロールされる（余白時は解除）。
        """
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.sync_sheet_on_workflow_select(
            node_id
        )

    @fws_gui_wgt_window.on_event(
        fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane.EVENT_BTN_SAVE_CLICK
    )
    def btn_save_click(self) -> None:
        """
        Summary:
            保存ボタン押下時のイベント処理を行います。
        Description:
            現在のタイトル・シート内容・ワークフロー情報・メモを取得して保存し、
            編集履歴を維持したまま再読込・ツリー更新します。
            入力検証エラー（ValueError）時のみ警告ダイアログを表示し、正常終了時の完了ダイアログは表示しません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保存ボタンクリック - 現在の手順書内容がデータベースへ保存され、一覧ツリーが更新される。
        """
        fws_view_component_manual_sheet_editor_pane_obj: (
            fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane
        ) = self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj
        fws_view_component_manual_sheet_workflow_pane_obj: (
            fws_view_component_manual_sheet_workflow_pane.FwsViewComponentManualSheetWorkflowPane
        ) = fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj
        fws_view_component_manual_sheet_memo_pane_obj: (
            fws_view_component_manual_sheet_memo_pane.FwsViewComponentManualSheetMemoPane
        ) = fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_memo_pane_obj

        # 未確定セル編集の確定とワークフロー同期を先に完了させるため、必ず get_cells() を最初に呼ぶ
        cells: dict[str, str] = (
            fws_view_component_manual_sheet_workflow_pane_obj.fws_sheet_grid_obj.get_cells()
        )
        col_widths: dict[int, int] = (
            fws_view_component_manual_sheet_workflow_pane_obj.fws_sheet_grid_obj.get_col_widths()
        )
        borders: dict[str, str] = (
            fws_view_component_manual_sheet_workflow_pane_obj.fws_sheet_grid_obj.get_borders()
        )
        workflow: dict[str, Any] | None = (
            fws_view_component_manual_sheet_workflow_pane_obj.get_workflow()
        )
        memo: str = fws_view_component_manual_sheet_memo_pane_obj.get_text()

        try:
            saved_id: str = self._fws_business_manual_sheet_obj.save_manual(
                manual_id=self._current_manual_id,
                title=fws_view_component_manual_sheet_editor_pane_obj.get_title(),
                sheet_type=self._current_sheet_type,
                source_manual_id=self._current_source_manual_id,
                cells=cells,
                col_widths=col_widths,
                borders=borders,
                memo=memo,
                workflow=workflow,
            )
        except ValueError as err:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_ENGLISH,
                str(err),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        # 保存直後も Undo/Redo 履歴を維持して連続編集を妨げない
        self._load_manual_by_id(saved_id, clear_history=False)
        self._refresh_manual_tree()

    @fws_gui_wgt_window.on_event(
        fws_view_manual_sheet.FwsViewManualSheet.EVENT_WIN_MAIN_SAVE_KEY_PRESS
    )
    def win_main_save_key_press(self) -> str:
        """
        Summary:
            Ctrl+S キー押下時の保存ショートカットイベント処理を行います。
        Description:
            btn_save_click() を呼び出し、イベント伝播停止のため "break" を返却します。
        Args:
            なし
        Returns:
            str - イベント伝播停止を示す "break"。
        UserAction:
            Ctrl+S キー押下 - 現在の手順書内容がデータベースへ保存される。
        """
        self.btn_save_click()
        return "break"

    @fws_gui_wgt_window.on_event(
        fws_view_manual_sheet.FwsViewManualSheet.EVENT_WIN_MAIN_REFRESH_KEY_PRESS
    )
    def win_main_refresh_key_press(self) -> None:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に共通マスタ・テーマ・フォント・手順書一覧ツリーを再読み込みします。
        Description:
            右ペインの未保存編集内容を保護するため、左ペインの手順書一覧ツリーのみ更新し、
            右ペインの編集内容は上書きしません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Ctrl+Alt+F5 キー押下 - 共通マスタ・テーマ・フォント・手順書一覧ツリーが再読み込みされる。
        """
        fws_common_master.initialize(
            fws_const_manual_sheet.FWS_APP_PATHS.path_master_common_db,
            fws_const_manual_sheet.APP_TOOL_ID,
        )
        fws_const_manual_sheet.reload_master_values()
        self._fws_view_manual_sheet_obj.refresh_font_and_theme()
        # 右ペインの編集内容は未保存保護のため上書きせず、左ペインツリーのみ再取得する
        self._refresh_manual_tree()

    @fws_gui_wgt_window.on_event(
        fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane.EVENT_BTN_DELETE_CLICK
    )
    def btn_delete_click(self) -> None:
        """
        Summary:
            削除ボタン押下時のイベント処理を行います。
        Description:
            対象手順書IDを解決し、配下実行シート件数に応じた確認ダイアログ承認後に論理削除します。
            削除対象が現在編集中またはその親原本だった場合は新規原本状態へリセットし、ツリーを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            削除ボタンクリック - 確認ダイアログで承認すると対象手順書が論理削除され、一覧ツリーが更新される。
        """
        target_id: str = self._resolve_target_manual_id()
        if not target_id:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_ENGLISH,
                fws_common_master.get_message(fws_const_manual_sheet.MSG_WARN_NO_DELETE_TARGET),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        child_count: int = self._fws_business_manual_sheet_obj.count_child_executions(target_id)
        if child_count > 0:
            confirm_message: str = fws_common_master.get_message(
                fws_const_manual_sheet.MSG_CONFIRM_DELETE_TEMPLATE_WITH_EXECUTIONS,
                params=[child_count],
            )
        else:
            confirm_message = fws_common_master.get_message(
                fws_const_manual_sheet.MSG_CONFIRM_DELETE_MANUAL
            )

        is_confirmed: bool = fws_gui_util_dialog.ask_yes_no(
            fws_const_manual_sheet.APP_NAME_ENGLISH,
            confirm_message,
            parent=self._fws_view_manual_sheet_obj,
        )
        if not is_confirmed:
            return

        self._fws_business_manual_sheet_obj.delete_manual(target_id)
        if target_id == self._current_manual_id or self._current_source_manual_id == target_id:
            self._reset_to_new_template()
        self._refresh_manual_tree()

    @fws_gui_wgt_window.on_event(fws_view_manual_sheet.FwsViewManualSheet.EVENT_WIN_MAIN_CLOSE)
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
                fws_const_manual_sheet.APP_LOGGER.close()
            finally:
                self._fws_view_manual_sheet_obj.destroy()
    #endregion

    #region Private Methods
    def _load_session(self) -> None:
        """
        Summary:
            セッション JSON の main セクションを読み込み、画面状態を一括復元します。
        Description:
            fws_json.load_json_section で main セクションを読み込み、
            有効な保存値のみ各オブジェクトへ上書きし、未設定・不正値の項目は
            View の初期状態を維持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._session_data = fws_json.load_json_section(
            fws_const_manual_sheet.FWS_APP_PATHS.path_app_session_file,
            fws_const_manual_sheet.SESSION_SECTION_MAIN,
        )
        self._fws_view_manual_sheet_obj.set_window_size(
            self._session_data.get(fws_const_manual_sheet.SESSION_KEY_WINDOW_WIDTH),
            self._session_data.get(fws_const_manual_sheet.SESSION_KEY_WINDOW_HEIGHT),
        )
        self._fws_view_manual_sheet_obj.fws_window_control_bar_obj.set_state(
            dark_mode=self._session_data.get(fws_const_manual_sheet.SESSION_KEY_DARK_MODE),
            topmost=self._session_data.get(fws_const_manual_sheet.SESSION_KEY_TOPMOST),
            alpha=self._session_data.get(fws_const_manual_sheet.SESSION_KEY_ALPHA),
            font_size=self._session_data.get(fws_const_manual_sheet.SESSION_KEY_FONT_SIZE),
        )
        fws_view_component_manual_sheet_editor_pane_obj: (
            fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane
        ) = self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj
        self._fws_view_manual_sheet_obj.fws_paned_window_obj.set_sash_positions(
            self._session_data.get(fws_const_manual_sheet.SESSION_KEY_SASH_POSITIONS),
        )
        fws_view_component_manual_sheet_editor_pane_obj.fws_paned_window_body_obj.set_sash_positions(
            self._session_data.get(fws_const_manual_sheet.SESSION_KEY_RIGHT_BODY_SASH_POSITIONS),
        )
        fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.fws_paned_window_obj.set_sash_positions(
            self._session_data.get(fws_const_manual_sheet.SESSION_KEY_EDITOR_SASH_POSITIONS),
        )

    def _save_session(self) -> None:
        """
        Summary:
            現在の通常ウィンドウサイズ・制御バー状態・各分割サッシュ位置をセッション JSON へ保存します。
        Description:
            通常状態（normal）時のみサイズを更新し、制御バー状態を get_state() で反映、
            メイン左右・右ペイン上下・シート/ワークフロー左右の正数非空サッシュ位置のみ更新した上で
            fws_json.save_json_section によりアトミック保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        normal_size: tuple[int, int] | None = (
            self._fws_view_manual_sheet_obj.get_normal_window_size()
        )
        if normal_size is not None:
            (
                self._session_data[fws_const_manual_sheet.SESSION_KEY_WINDOW_WIDTH],
                self._session_data[fws_const_manual_sheet.SESSION_KEY_WINDOW_HEIGHT],
            ) = normal_size

        control_state: dict[str, Any] = (
            self._fws_view_manual_sheet_obj.fws_window_control_bar_obj.get_state()
        )
        self._session_data[fws_const_manual_sheet.SESSION_KEY_TOPMOST] = control_state["topmost"]
        self._session_data[fws_const_manual_sheet.SESSION_KEY_ALPHA] = control_state["alpha"]
        self._session_data[fws_const_manual_sheet.SESSION_KEY_DARK_MODE] = control_state["dark_mode"]
        self._session_data[fws_const_manual_sheet.SESSION_KEY_FONT_SIZE] = control_state["font_size"]

        fws_view_component_manual_sheet_editor_pane_obj: (
            fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane
        ) = self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj
        sash_entries: list[tuple[str, list[int]]] = [
            (
                fws_const_manual_sheet.SESSION_KEY_SASH_POSITIONS,
                self._fws_view_manual_sheet_obj.fws_paned_window_obj.get_sash_positions(),
            ),
            (
                fws_const_manual_sheet.SESSION_KEY_RIGHT_BODY_SASH_POSITIONS,
                fws_view_component_manual_sheet_editor_pane_obj.fws_paned_window_body_obj.get_sash_positions(),
            ),
            (
                fws_const_manual_sheet.SESSION_KEY_EDITOR_SASH_POSITIONS,
                fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.fws_paned_window_obj.get_sash_positions(),
            ),
        ]
        # 最小化・未描画時の 0 や空リストで前回保存値を潰さないよう正数のみ保存する
        for session_key, positions in sash_entries:
            if positions and all(pos > 0 for pos in positions):
                self._session_data[session_key] = positions

        fws_json.save_json_section(
            fws_const_manual_sheet.FWS_APP_PATHS.path_app_session_file,
            fws_const_manual_sheet.SESSION_SECTION_MAIN,
            self._session_data,
        )

    def _refresh_manual_tree(self) -> None:
        """
        Summary:
            現在の検索キーワードで階層ツリーを再取得・再描画します。
        Description:
            検索入力欄の現在値を取得して Business 層へ問い合わせ、
            現在の編集対象IDを再選択対象としてビューへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        keyword: str = (
            self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_list_pane_obj.get_search_keyword()
        )
        nodes: list[fws_types_manual_sheet.FwsManualSheetTreeNode] = (
            self._fws_business_manual_sheet_obj.search_manual_tree(keyword)
        )
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_list_pane_obj.set_manual_tree(
            nodes,
            self._current_manual_id,
        )

    def _load_manual_by_id(self, manual_id: str, clear_history: bool) -> None:
        """
        Summary:
            指定IDの手順書を読み込んで編集状態と右ペイン表示を更新します。
        Description:
            Business 層から詳細データを取得し、内部編集状態と右ペインのヘッダ・
            シート/ワークフロー連動ペイン・メモ入力ペインを更新します。
        Args:
            manual_id: str - 読込対象の手順書ID。
            clear_history: bool - グリッド・メモの履歴・選択状態・スクロール位置を初期化する場合は True。
        Returns:
            None - 戻り値なし。
        """
        detail: fws_types_manual_sheet.FwsManualSheetDetail = (
            self._fws_business_manual_sheet_obj.get_manual(manual_id)
        )
        self._current_manual_id = detail["manual_id"]
        self._current_sheet_type = detail["sheet_type"]
        self._current_source_manual_id = detail["source_manual_id"]

        mode_label: str = self._format_mode_label(self._current_sheet_type, self._current_manual_id)
        fws_view_component_manual_sheet_editor_pane_obj: (
            fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane
        ) = self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj
        fws_view_component_manual_sheet_editor_pane_obj.set_header(
            mode_label=mode_label,
            title=detail["title"],
        )
        fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.set_sheet_data(
            cells=detail["cells"],
            col_widths=detail["col_widths"],
            borders=detail["borders"],
            workflow=detail["workflow"],
            clear_history=clear_history,
        )
        fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_memo_pane_obj.set_text(
            detail["memo"],
            clear_history=clear_history,
        )

    def _reset_to_new_template(self) -> None:
        """
        Summary:
            編集状態と画面表示を新規原本モードへリセットします。
        Description:
            編集対象IDを空にし、ツリー選択を解除してヘッダ・連動シート・メモ欄を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._current_manual_id = ""
        self._current_sheet_type = fws_const_manual_sheet.SHEET_TYPE_TEMPLATE
        self._current_source_manual_id = ""
        self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_list_pane_obj.clear_selection()
        fws_view_component_manual_sheet_editor_pane_obj: (
            fws_view_component_manual_sheet_editor_pane.FwsViewComponentManualSheetEditorPane
        ) = self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_editor_pane_obj
        fws_view_component_manual_sheet_editor_pane_obj.set_header(
            mode_label="[新規原本]",
            title="",
        )
        fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_workflow_pane_obj.set_sheet_data(
            cells={},
            col_widths={},
            borders={},
            workflow=None,
            clear_history=True,
        )
        fws_view_component_manual_sheet_editor_pane_obj.fws_view_component_manual_sheet_memo_pane_obj.set_text(
            "",
            clear_history=True,
        )

    def _resolve_target_manual_id(self) -> str:
        """
        Summary:
            操作対象の手順書IDを解決します。
        Description:
            ツリーで選択中の手順書IDを優先し、未選択の場合は現在編集中の手順書IDを返却します。
        Args:
            なし
        Returns:
            str - 対象手順書ID（いずれも空の場合は空文字）。
        """
        selected_id: str = (
            self._fws_view_manual_sheet_obj.fws_view_component_manual_sheet_list_pane_obj.get_selected_manual_id()
        )
        if selected_id:
            return selected_id
        return self._current_manual_id

    def _format_mode_label(self, sheet_type: str, manual_id: str) -> str:
        """
        Summary:
            手順書種別とIDからヘッダ表示用モードラベルを生成します。
        Description:
            原本かつ未保存なら「[新規原本]」、原本かつ保存済みなら「[原本]」、
            実行シートなら「[実行]」を返却します。
        Args:
            sheet_type: str - 手順書種別（TEMPLATE / EXECUTION）。
            manual_id: str - 手順書ID（新規時は空文字）。
        Returns:
            str - モード表示用ラベル文字列。
        """
        if sheet_type == fws_const_manual_sheet.SHEET_TYPE_TEMPLATE:
            return "[原本]" if manual_id else "[新規原本]"
        return "[実行]"
    #endregion
#endregion
