"""
Summary:
    手順書シート管理アプリケーションのメイン画面イベントハンドラモジュール。
Description:
    検索・フィルタ・一覧選択・新規原本作成・実行コピー作成・保存・削除・
    セッション保存および例外ハンドリングを含む画面全体のイベント制御を提供します。
ScreenName:
    手順書シート管理画面
Attachment:
    なし
Version:
    0.2.0.0
"""
#region imports
from pathlib import Path
import tkinter as tk
from typing import Any

from fws_lib.general import fws_json
from fws_lib.gui.utils import fws_gui_util_dialog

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
        self._manual_list: list[dict[str, Any]] = []
        """list[dict[str, Any]] - 一覧表示中の手順書サマリリスト"""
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
            ウィンドウ閉じる操作、検索欄、種別選択、一覧選択、および各ボタンへ
            イベントハンドラメソッドをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_manual_sheet_obj.protocol("WM_DELETE_WINDOW", self.win_main_close)
        self._fws_view_manual_sheet_obj.ent_search.bind("<KeyRelease>", self.ent_search_change)
        self._fws_view_manual_sheet_obj.cmb_sheet_type.bind(
            "<<ComboboxSelected>>",
            self.cmb_sheet_type_select,
        )
        self._fws_view_manual_sheet_obj.lst_manuals.bind(
            "<<ListboxSelect>>",
            self.lst_manuals_select,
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
        """
        session: dict[str, Any] = fws_json.load_json(
            fws_const_manual_sheet.APP_PATHS.path_app_session_file,
            fws_const_manual_sheet.DEFAULT_SESSION,
        )
        self._fws_view_manual_sheet_obj.geometry(
            f"{int(session['window_width'])}x{int(session['window_height'])}"
        )
        self._refresh_manual_list()
        self._reset_to_new_template()
        self._fws_view_manual_sheet_obj.mainloop()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def ent_search_change(self, _event: tk.Event) -> None:
        """
        Summary:
            検索キーワード変更時に手順書一覧を再検索します。
        Description:
            入力されたキーワードと現在の種別フィルタで一覧を更新します。
        Args:
            _event: tk.Event - キー解放イベント。
        Returns:
            None - 戻り値なし。
        UserAction:
            検索欄キー入力 - 入力文字列に一致する手順書へ一覧が絞り込まれる。
        """
        self._refresh_manual_list()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def cmb_sheet_type_select(self, _event: tk.Event) -> None:
        """
        Summary:
            種別フィルタ変更時に手順書一覧を再検索します。
        Description:
            選択されたシート種別と現在のキーワードで一覧を更新します。
        Args:
            _event: tk.Event - コンボボックス選択イベント。
        Returns:
            None - 戻り値なし。
        UserAction:
            種別コンボボックス選択 - 選択した種別の手順書へ一覧が絞り込まれる。
        """
        self._refresh_manual_list()

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def lst_manuals_select(self, _event: tk.Event) -> None:
        """
        Summary:
            一覧で選択された手順書を読み込んで表示します。
        Description:
            選択中インデックスに対応する手順書をデータベースから取得し、
            右ペインのヘッダおよび方眼紙シートへ反映します。
        Args:
            _event: tk.Event - リストボックス選択イベント。
        Returns:
            None - 戻り値なし。
        UserAction:
            一覧リスト項目選択 - 選択した手順書の最新リビジョンが右ペインに表示される。
        """
        selected_index: int | None = self._fws_view_manual_sheet_obj.get_selected_manual_index()
        if selected_index is None or selected_index >= len(self._manual_list):
            return
        target_manual_id: str = str(self._manual_list[selected_index]["manual_id"])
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
            現在編集中の手順書を新しいリビジョンとして保存します。
        Description:
            タイトルおよびセルデータを取得して業務ロジックで保存し、
            バリデーションエラー時は警告ダイアログを表示します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保存ボタンクリック - 編集内容が新リビジョンとして保存され、一覧およびリビジョン表示が更新される。
        """
        title: str = self._fws_view_manual_sheet_obj.get_title()
        cells: dict[str, str] = self._fws_view_manual_sheet_obj.get_cells()
        # 業務バリデーション違反（ValueError）は警告ダイアログとして扱い、想定外例外のみ上位ラッパーで捕捉する
        try:
            saved_manual_id: str = self._fws_business_manual_sheet_obj.save_manual(
                self._current_manual_id,
                title,
                self._current_sheet_type,
                self._current_source_manual_id,
                cells,
            )
        except ValueError as err:
            fws_gui_util_dialog.show_warning(
                fws_const_manual_sheet.APP_NAME_JP,
                str(err),
                parent=self._fws_view_manual_sheet_obj,
            )
            return

        # 同一シート保存後は Undo/Redo 履歴および選択セルを維持したまま最新リビジョン表示へ同期する
        self._load_manual_by_id(saved_manual_id, clear_history=False)
        self._refresh_manual_list()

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

    @fws_const_manual_sheet.APP_EVENT_EXCEPTION.catch_exception
    def win_main_close(self) -> None:
        """
        Summary:
            メインウィンドウ終了時のセッション保存およびリソース解放を行います。
        Description:
            現在のウィンドウ幅・高さをセッションファイルへ保存し、
            ロガーのファイルハンドラをクローズした上でウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウ閉じるボタン押下 - ウィンドウサイズが保存され、アプリケーションが終了する。
        """
        # 画面表示規約に従い表示位置（X/Y座標）は保存せず、幅・高さのみセッションへ記録する
        window_width: int = self._fws_view_manual_sheet_obj.winfo_width()
        window_height: int = self._fws_view_manual_sheet_obj.winfo_height()
        fws_json.save_json(
            fws_const_manual_sheet.APP_PATHS.path_app_session_file,
            {
                "window_width": window_width,
                "window_height": window_height,
            },
        )
        # destroy() によるメインループ終了前にファイルハンドラを確実に解放する
        fws_const_manual_sheet.APP_LOGGER.close()
        self._fws_view_manual_sheet_obj.destroy()
    #endregion

    #region Private Methods
    def _refresh_manual_list(self) -> None:
        """
        Summary:
            現在の検索条件で手順書一覧を再取得し、画面リストを更新します。
        Description:
            検索キーワードと種別フィルタを View から取得し、Business 層の結果を一覧へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        keyword: str = self._fws_view_manual_sheet_obj.get_search_keyword()
        sheet_type: str = self._fws_view_manual_sheet_obj.get_selected_sheet_type()
        self._manual_list = self._fws_business_manual_sheet_obj.search_manuals(
            keyword,
            sheet_type,
        )
        self._fws_view_manual_sheet_obj.set_manual_list(
            self._manual_list,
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
        self._fws_view_manual_sheet_obj.load_sheet(
            str(record["title"]),
            self._current_sheet_type,
            int(record["revision"]),
            dict(record["cells"]),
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
        self._fws_view_manual_sheet_obj.load_sheet("", self._current_sheet_type, 0, {}, True)
        self._fws_view_manual_sheet_obj.set_manual_list(self._manual_list, "")

    def _resolve_target_manual_id(self) -> str:
        """
        Summary:
            一覧選択または表示状態から操作対象の手順書IDを特定します。
        Description:
            リストボックスで項目が選択されている場合はそのIDを、未選択時は現在表示中IDを返却します。
        Args:
            なし
        Returns:
            str - 特定された手順書ID（未保存新規状態時は空文字）。
        """
        selected_index: int | None = self._fws_view_manual_sheet_obj.get_selected_manual_index()
        if selected_index is not None and selected_index < len(self._manual_list):
            return str(self._manual_list[selected_index]["manual_id"])
        return self._current_manual_id
    #endregion
#endregion
