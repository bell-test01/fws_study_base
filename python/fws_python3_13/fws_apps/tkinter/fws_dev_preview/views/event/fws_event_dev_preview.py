"""
Summary:
    fws_dev_preview メイン画面 Event モジュール。
Description:
    対象ソースフォルダ選択・再読込・非公開メンバー表示切替・左ペインモジュール選択・
    記述ソースコードコピー・ログクリア・ウィンドウ終了処理のイベント制御を行います。
ScreenName:
    fws_lib 部品カタログ・仕様ビューア画面
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.1
"""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox

from fws_apps.tkinter.fws_dev_preview.views.logic import fws_logic_dev_preview
from fws_apps.tkinter.fws_dev_preview.views.model import fws_model_catalog_tree_node
from fws_apps.tkinter.fws_dev_preview.views.model import fws_model_component_detail
from fws_apps.tkinter.fws_dev_preview.views.view import fws_view_dev_preview


class FwsEventDevPreview:
    """
    Summary:
        部品カタログ・仕様ビューアのメイン画面 Event クラス。
    Description:
        FwsViewDevPreview と FwsLogicDevPreview を保持し、
        ユーザー操作イベントの受付・Logicへの処理委譲・View更新を統括します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            Logic層・View層を初期化し、常設ウィジェットのイベントを接続します。
        Description:
            FwsLogicDevPreview と FwsViewDevPreview を生成し、
            ボタン・チェックボタン・ウィンドウ終了イベントをバインドします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_logic_dev_preview_obj: fws_logic_dev_preview.FwsLogicDevPreview = (
            fws_logic_dev_preview.FwsLogicDevPreview()
        )
        """fws_logic_dev_preview.FwsLogicDevPreview - 画面ロジック層インスタンス"""
        self._fws_view_dev_preview_obj: fws_view_dev_preview.FwsViewDevPreview = (
            fws_view_dev_preview.FwsViewDevPreview()
        )
        """fws_view_dev_preview.FwsViewDevPreview - メイン画面Viewインスタンス"""
        self._current_source_root: Path = Path()
        """Path - 現在表示中の対象ソースルートパス"""
        self._current_module_id: str = ""
        """str - 現在右ペインへ表示中のモジュールID"""
        self._node_module_map: dict[str, str] = {}
        """dict[str, str] - TreeviewアイテムIDからモジュールIDへの対応マップ"""

        self._bind_events()

    def _bind_events(self) -> None:
        """
        Summary:
            常設ウィジェットの操作イベントをバインドします。
        Description:
            ウィンドウクローズ・フォルダ選択・再読込・非公開表示切替・
            コードコピー・ログクリアの各ハンドラを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_dev_preview_obj.protocol("WM_DELETE_WINDOW", self.win_main_close)
        self._fws_view_dev_preview_obj.btn_browse_source.configure(
            command=self.btn_browse_source_click
        )
        self._fws_view_dev_preview_obj.btn_reload.configure(
            command=self.btn_reload_click
        )
        self._fws_view_dev_preview_obj.chk_show_private.configure(
            command=self.chk_show_private_click
        )
        self._fws_view_dev_preview_obj.btn_copy_code.configure(
            command=self.btn_copy_code_click
        )
        self._fws_view_dev_preview_obj.btn_clear_event_log.configure(
            command=self.btn_clear_event_log_click
        )
    #endregion

    #region Public Methods
    def start(self) -> None:
        """
        Summary:
            初期状態を反映してメインイベントループを開始します。
        Description:
            セッション復元と初期カタログ構築を完了してから mainloop を起動します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._initialize_view_state()
        self._fws_view_dev_preview_obj.mainloop()

    def btn_browse_source_click(self) -> None:
        """
        Summary:
            ディレクトリ選択ダイアログを開き対象ソースルートを切り替えます。
        Description:
            選択されたフォルダが存在する場合にカタログを再解析・再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            フォルダ選択ボタンクリック - 選択したPythonソースフォルダをAST解析してカタログを更新する。
        """
        try:
            selected_dir: str = filedialog.askdirectory(
                parent=self._fws_view_dev_preview_obj,
                initialdir=str(self._current_source_root),
                title="解析対象のPythonソースフォルダを選択",
            )
            if not selected_dir:
                return
            self._load_source_root(Path(selected_dir))
        except Exception as err:
            self._handle_event_error("Browse", err)

    def btn_reload_click(self) -> None:
        """
        Summary:
            現在のソースルートおよびデモ定義を再走査・再解析します。
        Description:
            選択中モジュールを維持したままAST解析・デモ抽出・ステージを再実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            再読込ボタンクリック - ソースとデモの最新変更が再解析され画面へ反映される。
        """
        try:
            self._load_source_root(
                self._current_source_root, preferred_module_id=self._current_module_id
            )
        except Exception as err:
            self._handle_event_error("Reload", err)

    def chk_show_private_click(self) -> None:
        """
        Summary:
            非公開メンバー（_始まり）のAPI仕様表示を切り替えます。
        Description:
            選択中モジュールのAPI仕様表示のみを即時再描画し、ステージ状態は維持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            非公開(_)も表示チェックボタン切替 - 選択中モジュールのAPI仕様が即時更新される。
        """
        # モジュール未選択時はガードし、選択中のみデモステージを維持したまま仕様欄を再構築
        if not self._current_module_id:
            return
        try:
            show_private: bool = bool(
                self._fws_view_dev_preview_obj.var_show_private.get()
            )
            fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail = (
                self._fws_logic_dev_preview_obj.build_component_detail(
                    self._current_module_id, show_private
                )
            )
            self._fws_view_dev_preview_obj.set_component_detail(
                fws_model_component_detail_obj
            )
            mode_label: str = "表示" if show_private else "非表示"
            self._append_log("ApiSpec", f"非公開メンバー表示を「{mode_label}」へ切替")
        except Exception as err:
            self._handle_event_error("ApiSpec", err)

    def trv_components_select(self, _event: tk.Event | None = None) -> None:
        """
        Summary:
            左ペインのツリー選択変更に応じて右ペインの表示を切り替えます。
        Description:
            モジュールノード選択時のみ右ペインとデモステージを更新し、カテゴリノードは無視します。
        Args:
            _event: tk.Event | None - Tkinterツリー選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            左ペインのモジュールノードをクリック - 右ペインのコード・API仕様・画面構成ステージが切り替わる。
        """
        selected_items: tuple[str, ...] = (
            self._fws_view_dev_preview_obj.trv_components.selection()
        )
        if not selected_items:
            return

        module_id: str = self._node_module_map.get(selected_items[0], "")
        # カテゴリノード選択(module_id空)および同一モジュールの再選択は無視して再描画を防止
        if not module_id or module_id == self._current_module_id:
            return

        try:
            self._select_module(module_id)
            self._append_log("Catalog", f"表示切替: {module_id}")
        except Exception as err:
            self._handle_event_error("Catalog", err)

    def btn_copy_code_click(self) -> None:
        """
        Summary:
            表示中の記述ソースコードをクリップボードへコピーします。
        Description:
            Viewからコード文字列を取得してクリップボードへ設定しログ通知します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            コードをコピーボタンクリック - 記述ソースコードがクリップボードにコピーされる。
        """
        try:
            code_text: str = self._fws_view_dev_preview_obj.get_source_code_text()
            self._fws_view_dev_preview_obj.clipboard_clear()
            self._fws_view_dev_preview_obj.clipboard_append(code_text)
            self._append_log("SourceCode", "記述ソースコードをクリップボードへコピーしました")
        except Exception as err:
            self._handle_event_error("SourceCode", err)

    def btn_clear_event_log_click(self) -> None:
        """
        Summary:
            画面下部の簡易イベントログ表示欄をクリアします。
        Description:
            Viewの clear_event_log() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            クリアボタンクリック - イベントログ表示欄が空になる。
        """
        self._fws_view_dev_preview_obj.clear_event_log()

    def win_main_close(self) -> None:
        """
        Summary:
            メインウィンドウ終了時のセッション保存および安全破棄を行います。
        Description:
            ウィンドウ幅・高さ・現在ソースルートを session.json へ保存したうえで
            確実にウィンドウを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウの閉じるボタン押下 - ウィンドウサイズと対象パスを保存して終了する。
        """
        try:
            width: int = self._fws_view_dev_preview_obj.winfo_width()
            height: int = self._fws_view_dev_preview_obj.winfo_height()
            # 未描画時の極小サイズ(1x1)や無効ディレクトリでの誤上書きを防止
            if width > 1 and height > 1 and self._current_source_root.is_dir():
                self._fws_logic_dev_preview_obj.save_session(
                    width, height, self._current_source_root
                )
        except Exception as err:
            self._handle_event_error("Close", err)
        finally:
            # セッション保存の成否に関わらずウィンドウ破棄を確実に実行
            self._fws_view_dev_preview_obj.destroy()
    #endregion

    #region Private Methods
    def _initialize_view_state(self) -> None:
        """
        Summary:
            起動時のウィンドウサイズ復元・初回解析・ツリー選択イベント接続を行います。
        Description:
            初回選択完了後に <<TreeviewSelect>> をバインドすることで、
            起動時の二重発火を防止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        width, height, source_root = self._fws_logic_dev_preview_obj.load_session()
        self._fws_view_dev_preview_obj.apply_window_size(width, height)
        self._load_source_root(source_root)
        # 初期選択による二重発火を防ぐため、初回カタログ構築と先頭選択完了後に <<TreeviewSelect>> を接続
        self._fws_view_dev_preview_obj.trv_components.bind(
            "<<TreeviewSelect>>", self.trv_components_select
        )
        self._append_log("System", f"ビューアを起動しました ({width}x{height})")

    def _load_source_root(
        self, source_root: Path, preferred_module_id: str = ""
    ) -> None:
        """
        Summary:
            指定されたソースルートを再解析し左ペインおよび右ペインを更新します。
        Description:
            Logic層でAST解析とデモ解決を行い、カテゴリツリーを構築したうえで
            指定モジュール（未指定または不在時は先頭モジュール）を選択表示します。
            モジュール0件時は右ペイン詳細をクリアしデモ未定義案内を表示します。
        Args:
            source_root: Path - 解析対象のソースルートディレクトリパス。
            preferred_module_id: str - 再読込後に維持したいモジュールID。
        Returns:
            None - 戻り値なし。
        """
        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode]
        demo_root: Path
        total_count: int
        demo_count: int
        nodes, demo_root, total_count, demo_count = (
            self._fws_logic_dev_preview_obj.reload_catalog(source_root)
        )

        self._current_source_root = source_root.resolve()
        # TreeviewノードIDからモジュールIDを引く逆引きマップを構築
        self._node_module_map = {
            fws_model_catalog_tree_node_obj.node_id: fws_model_catalog_tree_node_obj.module_id
            for fws_model_catalog_tree_node_obj in nodes
            if fws_model_catalog_tree_node_obj.module_id
        }
        self._fws_view_dev_preview_obj.set_root_paths(
            self._current_source_root, demo_root
        )
        first_node_id: str = self._fws_view_dev_preview_obj.populate_component_catalog(
            nodes
        )

        # 再読込時は直前選択モジュールを優先復元し、不在時は先頭モジュールを選択
        preferred_node_id: str = f"mod:{preferred_module_id}"
        target_node_id: str = (
            preferred_node_id
            if preferred_node_id in self._node_module_map
            else first_node_id
        )

        # 再読込による強制再描画のため現在選択IDをリセットしてから選択処理を実行
        self._current_module_id = ""
        if target_node_id:
            self._fws_view_dev_preview_obj.trv_components.selection_set(target_node_id)
            self._fws_view_dev_preview_obj.trv_components.focus(target_node_id)
            self._fws_view_dev_preview_obj.trv_components.see(target_node_id)
            self._select_module(self._node_module_map[target_node_id])
        else:
            self._fws_view_dev_preview_obj.clear_component_detail()
            self._fws_view_dev_preview_obj.render_demo_unavailable(
                "対象ディレクトリに解析対象の Python モジュールが見つかりません。"
            )

        self._append_log(
            "System",
            f"対象ディレクトリを解析しました ({total_count}モジュール / デモ{demo_count}件): "
            f"{self._current_source_root}",
        )

    def _select_module(self, module_id: str) -> None:
        """
        Summary:
            指定モジュールIDの詳細仕様と画面構成ステージを右ペインへ描画します。
        Description:
            Logic層からViewModelを取得してヘッダ・コード・API仕様を更新し、
            デモが存在する場合は動的実行、未定義の場合は案内を表示します。
        Args:
            module_id: str - 表示対象のモジュールID。
        Returns:
            None - 戻り値なし。
        """
        show_private: bool = bool(self._fws_view_dev_preview_obj.var_show_private.get())
        fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail = (
            self._fws_logic_dev_preview_obj.build_component_detail(
                module_id, show_private
            )
        )
        self._fws_view_dev_preview_obj.set_component_detail(
            fws_model_component_detail_obj
        )

        # 仕様・コード更新後、デモ有無に応じて動的ステージ実行または未定義案内へ分岐
        if (
            fws_model_component_detail_obj.has_demo
            and fws_model_component_detail_obj.demo_file_path is not None
        ):
            error_message: str = self._fws_view_dev_preview_obj.render_demo_stage(
                fws_model_component_detail_obj.demo_file_path,
                fws_model_component_detail_obj.demo_entry_name,
                self._append_log,
            )
            if error_message:
                self._append_log("DemoError", error_message)
        else:
            self._fws_view_dev_preview_obj.render_demo_unavailable(
                fws_model_component_detail_obj.stage_notice_text
            )

        self._current_module_id = module_id

    def _append_log(self, source: str, detail: str) -> None:
        """
        Summary:
            画面下部の簡易イベントログへ整形済み1行を追記します。
        Description:
            Logic層でタイムスタンプ付与した文字列をViewへ渡します。
        Args:
            source: str - ログ発生元名。
            detail: str - ログ詳細文字列。
        Returns:
            None - 戻り値なし。
        """
        log_line: str = self._fws_logic_dev_preview_obj.format_event_log_line(
            source, detail
        )
        self._fws_view_dev_preview_obj.append_event_log(log_line)

    def _handle_event_error(self, source: str, err: Exception) -> None:
        """
        Summary:
            イベント処理中の例外をログおよびエラーダイアログへ通知します。
        Description:
            下部イベントログへ記録し、ユーザーへエラー内容を通知します。
        Args:
            source: str - エラー発生元の処理名。
            err: Exception - 捕捉した例外インスタンス。
        Returns:
            None - 戻り値なし。
        """
        self._append_log("ERROR", f"[{source}] {err}")
        messagebox.showerror(
            "エラー",
            f"{source} 処理中にエラーが発生しました:\n{err}",
            parent=self._fws_view_dev_preview_obj,
        )
    #endregion
