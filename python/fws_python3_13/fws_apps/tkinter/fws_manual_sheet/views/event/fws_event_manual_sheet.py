"""
Summary:
    手順書シート管理アプリケーションのメイン画面イベントハンドラモジュール。
Description:
    ダークモード切替・検索・原本/実行記録一覧選択・新規原本作成・実行コピー作成・保存（Ctrl+S含む）・削除・
    セッション復元保存および例外ハンドリングを含む画面全体のイベント制御を提供します。
ScreenName:
    手順書シート管理画面
Attachment:
    なし
Version:
    0.11.0.0
"""
#region imports
from pathlib import Path
import tkinter as tk
from typing import Any

from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_dialog
from fws_lib.gui.utils import fws_gui_util_window

from fws_apps.tkinter.fws_manual_sheet.businesses.business import fws_business_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view import fws_view_manual_sheet
#endregion


#region classes
class FwsEventManualSheet:
    """
    Summary:
        手順書シート管理画面のイベント制御クラス。
    Description:
        View 層からのユーザー操作イベントを受け付け、Business 層への処理委譲と
        画面状態・一覧表示の更新を行います。
    Example:
        fws_event_manual_sheet_obj = FwsEventManualSheet()
        # -> <FwsEventManualSheet instance>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            Business層およびメイン画面ビューを初期化してイベントを接続します。
        Description:
            下位層インスタンスおよび編集状態管理属性をすべて初期化し、
            UI構築と各ウィジェットへのイベントバインドを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_manual_sheet_obj = FwsEventManualSheet()
            # -> <FwsEventManualSheet instance>
        """
        init_sql_path: Path = (
            fws_const_manual_sheet.APP_PATHS.dir_app_data
            / fws_const_manual_sheet.FILE_NAME_INIT_DB_SQL
        )
        self._fws_business_manual_sheet_obj: fws_business_manual_sheet.FwsBusinessManualSheet = (
            fws_business_manual_sheet.FwsBusinessManualSheet(
                fws_const_manual_sheet.APP_PATHS.path_app_db_file,
                init_sql_path,
            )
        )
        """fws_business_manual_sheet.FwsBusinessManualSheet - 手順書業務ロジックインスタンス"""
        self._fws_view_manual_sheet_obj: fws_view_manual_sheet.FwsViewManualSheet = (
            fws_view_manual_sheet.FwsViewManualSheet()
        )
        """fws_view_manual_sheet.FwsViewManualSheet - メイン画面ビューインスタンス"""
        self._template_list: list[dict[str, Any]] = []
        """list[dict[str, Any]] - 原本一覧表示中の手順書サマリリスト"""
        self._execution_list: list[dict[str, Any]] = []
        """list[dict[str, Any]] - 実行記録一覧表示中の手順書サマリリスト"""
        self._current_manual_id: str = ""
        """str - 現在編集中の手順書ID（新規作成時は空文字）"""
        self._current_sheet_type: str = fws_const_manual_sheet.SHEET_TYPE_TEMPLATE
        """str - 現在編集中のシート種別コード"""
        self._current_source_manual_id: str = ""
        """str - 現在編集中の実行記録に対応する複製元原本ID"""

        self._fws_view_manual_sheet_obj.build_ui()
        self._bind_events()

    def _bind_events(self) -> None:
        """
        Summary:
            画面ウィジェットおよびウィンドウイベントにハンドラを接続します。
        Description:
            ウィンドウ閉じる操作、保存ショートカット、検索欄、原本・実行記録一覧選択、
            および各ボタンへイベントハンドラメソッドをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_manual_sheet_obj.protocol("WM_DELETE_WINDOW", self.win_main_close)
        self._fws_view_manual_sheet_obj.bind("<Control-s>", self.win_main_save_key_press)
        self._fws_view_manual_sheet_obj.bind("<Control-S>", self.win_main_save_key_press)
        self._fws_view_manual_sheet_obj.chk_dark_mode.configure(command=self.chk_dark_mode_click)
        self._fws_view_manual_sheet_obj.ent_search.bind("<KeyRelease>", self.ent_search_change)
        self._fws_view_manual_sheet_obj.lst_templates.bind(
            "<<ListboxSelect>>",
            self.lst_templates_select,
        )
        self._fws_view_manual_sheet_obj.lst_executions.bind(
            "<<ListboxSelect>>",
            self.lst_executions_select,
        )
        self._fws_view_manual_sheet_obj.btn_new_template.configure(
            command=self.btn_new_template_click,
        )
        self._fws_view_manual_sheet_obj.btn_copy_execution.configure(
            command=self.btn_copy_execution_click,
        )
        self._fws_view_manual_sheet_obj.btn_save.configure(command=self.btn_save_click)
        self._fws_view_manual_sheet_obj.btn_delete.configure(command=self.btn_delete_click)
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            保存済みウィンドウサイズを復元し、初期データを読み込んでGUIメインループを開始します。
        Description:
            セッションファイルから幅・高さを読み込んで画面へ適用し、
            手順書一覧と新規原本状態のシートを初期表示した上でメインループを開始します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_event_manual_sheet_obj.start()
            # -> セッション復元後にメインループが開始される
        """
        session: dict[str, Any] = fws_json.load_json(
            fws_const_manual_sheet.APP_PATHS.path_app_session_file,
            fws_const_manual_sheet.DEFAULT_SESSION,
        )
        self._fws_view_manual_sheet_obj.geometry(
            f"{int(session['window_width'])}x{int(session['window_height'])}"
        )
        self._fws_view_manual_sheet_obj.apply_color_mode(bool(session["dark_mode"]))
        self._refresh_manual_list()
        self._reset_to_new_template()
        self._fws_view_manual_sheet_obj.mainloop()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def chk_dark_mode_click(self) -> None:
        """
        Summary:
            ダークモードチェックボックス切替時に画面全体の配色を切り替えます。
        Description:
            現在のチェック状態を取得し、メイン画面および全コンポーネントへカラーモードを即時適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ダークモードチェックボックスクリック - 画面全体がダークモードまたはライトモードに切り替わる。
        """
        is_dark: bool = self._fws_view_manual_sheet_obj.get_dark_mode()
        self._fws_view_manual_sheet_obj.apply_color_mode(is_dark)

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def ent_search_change(self, _event: tk.Event) -> None:
        """
        Summary:
            検索キーワード変更時に手順書一覧を再検索します。
        Description:
            入力されたキーワードで原本・実行記録の両一覧を更新します。
        Args:
            _event: tk.Event - キー解放イベント。
        Returns:
            None - 戻り値なし。
        UserAction:
            検索欄キー入力 - 入力文字列に一致する手順書へ両一覧が絞り込まれる。
        """
        self._refresh_manual_list()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def lst_templates_select(self, _event: tk.Event) -> None:
        """
        Summary:
            原本一覧で選択された手順書を読み込んで表示します。
        Description:
            実行記録一覧の選択を解除し、選択中インデックスに対応する原本手順書を取得して右ペインへ反映します。
        Args:
            _event: tk.Event - リストボックス選択イベント。
        Returns:
            None - 戻り値なし。
        UserAction:
            原本リスト項目選択 - 選択した原本手順書が右ペインに表示される。
        """
        selected_index: int | None = self._fws_view_manual_sheet_obj.get_selected_template_index()
        if selected_index is None or selected_index >= len(self._template_list):
            return
        self._fws_view_manual_sheet_obj.clear_execution_selection()
        target_manual_id: str = str(self._template_list[selected_index]["manual_id"])
        self._load_manual_by_id(target_manual_id)

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def lst_executions_select(self, _event: tk.Event) -> None:
        """
        Summary:
            実行記録一覧で選択された手順書を読み込んで表示します。
        Description:
            原本一覧の選択を解除し、選択中インデックスに対応する実行記録を取得して右ペインへ反映します。
        Args:
            _event: tk.Event - リストボックス選択イベント。
        Returns:
            None - 戻り値なし。
        UserAction:
            実行記録リスト項目選択 - 選択した実行記録が右ペインに表示される。
        """
        selected_index: int | None = self._fws_view_manual_sheet_obj.get_selected_execution_index()
        if selected_index is None or selected_index >= len(self._execution_list):
            return
        self._fws_view_manual_sheet_obj.clear_template_selection()
        target_manual_id: str = str(self._execution_list[selected_index]["manual_id"])
        self._load_manual_by_id(target_manual_id)

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def btn_new_template_click(self) -> None:
        """
        Summary:
            新規原本編集状態へ画面をリセットします。
        Description:
            現在編集中の手順書IDをクリアし、空の新規原本シートを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            新規原本ボタンクリック - 右ペインが空の新規原本入力状態になる。
        """
        self._reset_to_new_template()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def btn_copy_execution_click(self) -> None:
        """
        Summary:
            選択中の原本手順書から独立した実行記録コピーを作成して表示します。
        Description:
            現在選択中または表示中の手順書IDから実行記録を生成し、
            バリデーションエラー時は警告ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            実行コピーボタンクリック - 原本から独立した実行記録シートが作成されて一覧および右ペインに表示される。
        """
        target_manual_id: str = self._resolve_target_manual_id()
        if not target_manual_id:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_JP,
                "複製元の原本手順書を選択してください。",
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        # 業務バリデーション違反（ValueError）は警告ダイアログに留め、想定外のシステム例外のみ catch_exception へ委ねる
        try:
            new_manual_id: str = self._fws_business_manual_sheet_obj.create_execution_copy(
                target_manual_id
            )
        except ValueError as err:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_JP,
                str(err),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        self._load_manual_by_id(new_manual_id)
        self._refresh_manual_list()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def btn_save_click(self) -> None:
        """
        Summary:
            現在編集中の手順書を保存します。
        Description:
            共通保存処理を呼び出して登録・上書き更新を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保存ボタンクリック - 編集内容が保存され、一覧および表示内容が更新される。
        """
        self._save_current_manual()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def win_main_save_key_press(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+S キー押下時に現在編集中の手順書を保存します。
        Description:
            共通保存処理を呼び出して登録・上書き更新を実行し、標準イベント伝播を抑止します。
        Args:
            _event: tk.Event - Ctrl+S キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        UserAction:
            Ctrl+S キー押下 - 編集内容が保存され、一覧および表示内容が更新される。
        """
        self._save_current_manual()
        return "break"

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def btn_delete_click(self) -> None:
        """
        Summary:
            選択中または表示中の手順書を確認後に論理削除します。
        Description:
            対象が未保存の場合は警告を表示し、保存済みの場合は確認ダイアログ承認後に
            論理削除を実行して一覧を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            削除ボタンクリック - 確認ダイアログで「はい」を選択すると手順書が削除され一覧から除外される。
        """
        target_manual_id: str = self._resolve_target_manual_id()
        if not target_manual_id:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_JP,
                "削除対象の手順書が選択されていません。",
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        confirmed: bool = fws_gui_util_dialog.ask_yes_no(
            fws_const_manual_sheet.APP_NAME_JP,
            "選択中の手順書を削除しますか？",
            parent=self._fws_view_manual_sheet_obj,
        )
        if not confirmed:
            return

        self._fws_business_manual_sheet_obj.delete_manual(target_manual_id)
        if target_manual_id == self._current_manual_id:
            self._reset_to_new_template()
        self._refresh_manual_list()

    def win_main_close(self) -> None:
        """
        Summary:
            メインウィンドウ終了時のセッション保存およびリソース解放を行います。
        Description:
            通常状態時のウィンドウ幅・高さをセッションファイルへ保存し、
            ロガーのファイルハンドラをクローズした上でウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウ閉じるボタン押下 - ウィンドウサイズが保存され、アプリケーションが終了する。
        """
        try:
            self._save_session()
        finally:
            # 保存失敗時でもファイルハンドラ解放とウィンドウ破棄を確実に実行する
            try:
                fws_const_manual_sheet.APP_LOGGER.close()
            finally:
                self._fws_view_manual_sheet_obj.destroy()
    #endregion

    #region Private Methods
    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def _save_session(self) -> None:
        """
        Summary:
            通常表示時のウィンドウサイズおよびダークモード状態をセッションファイルへ保存します。
        Description:
            既存のセッション設定を読み込んだ上で、最大化・最小化・未描画状態でない場合のみ幅・高さを更新し、
            ダークモード状態を常に最新値で保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        session_data: dict[str, Any] = fws_json.load_json(
            fws_const_manual_sheet.APP_PATHS.path_app_session_file,
            fws_const_manual_sheet.DEFAULT_SESSION,
        )
        # 画面表示規約に従い表示位置（X/Y座標）は保存せず、通常状態時の幅・高さのみ更新する
        window_size: tuple[int, int] | None = fws_gui_util_window.get_normal_window_size(
            self._fws_view_manual_sheet_obj
        )
        if window_size is not None:
            window_width, window_height = window_size
            session_data["window_width"] = window_width
            session_data["window_height"] = window_height
        session_data["dark_mode"] = self._fws_view_manual_sheet_obj.get_dark_mode()
        fws_json.save_json(
            fws_const_manual_sheet.APP_PATHS.path_app_session_file,
            session_data,
        )
    def _save_current_manual(self) -> None:
        """
        Summary:
            現在編集中の手順書を検証・保存し、表示および一覧を最新化します。
        Description:
            タイトル・セルデータ・列幅マップ・罫線マップ・メモ・ワークフロー情報を取得して業務ロジックで保存し、
            バリデーションエラー時は警告ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        title: str = self._fws_view_manual_sheet_obj.get_title()
        cells: dict[str, str] = self._fws_view_manual_sheet_obj.get_cells()
        col_widths: dict[int, int] = self._fws_view_manual_sheet_obj.get_col_widths()
        borders: dict[str, str] = self._fws_view_manual_sheet_obj.get_borders()
        memo: str = self._fws_view_manual_sheet_obj.get_memo()
        workflow: dict[str, Any] | None = self._fws_view_manual_sheet_obj.get_workflow()
        # 業務バリデーション違反（ValueError）は警告ダイアログとして扱い、想定外例外のみ上位ラッパーで捕捉する
        try:
            saved_manual_id: str = self._fws_business_manual_sheet_obj.save_manual(
                self._current_manual_id,
                title,
                self._current_sheet_type,
                self._current_source_manual_id,
                cells,
                col_widths,
                borders,
                memo,
                workflow,
            )
        except ValueError as err:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_JP,
                str(err),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        # 同一シート保存後は Undo/Redo 履歴および選択セルを維持したまま最新状態へ同期する
        self._load_manual_by_id(saved_manual_id, clear_history=False)
        self._refresh_manual_list()

    def _refresh_manual_list(self) -> None:
        """
        Summary:
            現在の検索キーワードで原本・実行記録の両一覧を再取得し、画面リストを更新します。
        Description:
            検索キーワードを View から取得し、種別ごとに Business 層から取得した結果を両リストへ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        keyword: str = self._fws_view_manual_sheet_obj.get_search_keyword()
        self._template_list = self._fws_business_manual_sheet_obj.search_manuals(
            keyword,
            fws_const_manual_sheet.SHEET_TYPE_TEMPLATE,
        )
        self._execution_list = self._fws_business_manual_sheet_obj.search_manuals(
            keyword,
            fws_const_manual_sheet.SHEET_TYPE_EXECUTION,
        )
        self._fws_view_manual_sheet_obj.set_manual_lists(
            self._template_list,
            self._execution_list,
            self._current_manual_id,
        )

    def _load_manual_by_id(self, manual_id: str, clear_history: bool = True) -> None:
        """
        Summary:
            指定IDの手順書を取得して編集状態および View 表示を更新します。
        Description:
            Business 層から手順書詳細を取得し、編集中状態変数と右ペイン表示内容を同期します。
        Args:
            manual_id: str - 読み込む手順書ID。
            clear_history: bool - Undo/Redo履歴・選択状態・行列数をリセットする場合は True。
        Returns:
            None - 戻り値なし。
        """
        record: dict[str, Any] = self._fws_business_manual_sheet_obj.get_manual(manual_id)
        self._current_manual_id = str(record["manual_id"])
        self._current_sheet_type = str(record["sheet_type"])
        self._current_source_manual_id = str(record["source_manual_id"])
        workflow: dict[str, Any] | None = record.get("workflow")
        self._fws_view_manual_sheet_obj.load_sheet(
            str(record["title"]),
            dict(record["cells"]),
            dict(record["col_widths"]),
            dict(record["borders"]),
            str(record["memo"]),
            workflow,
            clear_history,
        )

    def _reset_to_new_template(self) -> None:
        """
        Summary:
            編集状態を新規原本作成用に初期化し、シート表示をクリアします。
        Description:
            現在手順書IDと複製元IDを空にし、種別を TEMPLATE に設定して履歴初期化付きで空シートを読み込みます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._current_manual_id = ""
        self._current_sheet_type = fws_const_manual_sheet.SHEET_TYPE_TEMPLATE
        self._current_source_manual_id = ""
        self._fws_view_manual_sheet_obj.load_sheet("", {}, {}, {}, "", None, True)
        self._fws_view_manual_sheet_obj.set_manual_lists(
            self._template_list,
            self._execution_list,
            "",
        )

    def _resolve_target_manual_id(self) -> str:
        """
        Summary:
            一覧選択または表示状態から操作対象の手順書IDを特定します。
        Description:
            原本リスト選択 -> 実行記録リスト選択 -> 現在表示中ID の優先順でIDを返却します。
        Args:
            なし
        Returns:
            str - 特定された手順書ID（未保存新規状態時は空文字）。
        """
        template_index: int | None = self._fws_view_manual_sheet_obj.get_selected_template_index()
        if template_index is not None and template_index < len(self._template_list):
            return str(self._template_list[template_index]["manual_id"])
        execution_index: int | None = (
            self._fws_view_manual_sheet_obj.get_selected_execution_index()
        )
        if execution_index is not None and execution_index < len(self._execution_list):
            return str(self._execution_list[execution_index]["manual_id"])
        return self._current_manual_id
    #endregion
#endregion
