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
    1.1.0.0
"""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
from typing import Any

from fws_lib.gui.utils import fws_gui_util_window

from fws_tools.tkinter.fws_dev_preview.views.logic import fws_logic_dev_preview
from fws_tools.tkinter.fws_dev_preview.views.model import fws_model_catalog_tree_node
from fws_tools.tkinter.fws_dev_preview.views.model import fws_model_component_detail
from fws_tools.tkinter.fws_dev_preview.views.view import fws_view_dev_preview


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
        """str - 現在中央ペインへ表示中のモジュールID"""
        self._current_node_id: str = ""
        """str - 現在左ペインツリーで選択中のノードID"""
        self._node_info_map: dict[str, tuple[str, str]] = {}
        """dict[str, tuple[str, str]] - TreeviewアイテムIDから(モジュールID, アンカー名)への対応マップ"""
        self._is_updating_tree: bool = False
        """bool - プログラムによるツリー更新・選択復元中のイベント再入防止フラグ"""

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
        self._fws_view_dev_preview_obj.bind(
            "<Control-Alt-F5>", self.win_main_refresh_key_press
        )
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
                self._current_source_root,
                preferred_module_id=self._current_module_id,
                preferred_node_id=self._current_node_id,
            )
        except Exception as err:
            self._handle_event_error("Reload", err)

    def win_main_refresh_key_press(self, _event: Any = None) -> str:
        """
        Summary:
            Ctrl+Alt+F5 キー押下時に現在のソースルートおよびデモ定義を再解析します。
        Description:
            再読込ボタン押下ハンドラを呼び出し、後続イベント伝播を抑止します。
        Args:
            _event: Any - Tkinter キーイベントオブジェクト（未使用）。
        Returns:
            str - 後続イベント伝播を抑止する "break"。
        UserAction:
            Ctrl+Alt+F5 キー押下 - ソースとデモの最新変更が再解析され画面へ反映される。
        """
        self.btn_reload_click()
        return "break"

    def chk_show_private_click(self) -> None:
        """
        Summary:
            非公開メンバー（_始まり）のツリーおよびAPI仕様表示を切り替えます。
        Description:
            キャッシュ済みAST情報からツリーノードとAPI仕様のみを再構築し、
            展開状態と選択メンバーを復元した上でライブデモステージは維持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            非公開(_)も表示チェックボタン切替 - ツリーとAPI仕様が即時更新される。
        """
        try:
            show_private: bool = bool(
                self._fws_view_dev_preview_obj.var_show_private.get()
            )
            preserved_open_ids: frozenset[str] = (
                self._fws_view_dev_preview_obj.get_open_tree_node_ids()
            )
            nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] = (
                self._fws_logic_dev_preview_obj.build_catalog_tree_nodes(show_private)
            )
            self._update_tree_catalog(nodes, preserved_open_ids)

            if self._current_module_id:
                # 選択中メンバーが非公開フィルタで消えた場合は親モジュールノードへフォールバック
                fallback_node_id: str = f"mod:{self._current_module_id}"
                target_node_id: str = (
                    self._current_node_id
                    if self._current_node_id in self._node_info_map
                    else (
                        fallback_node_id
                        if fallback_node_id in self._node_info_map
                        else ""
                    )
                )
                target_anchor: str = ""
                if target_node_id:
                    self._select_tree_node_programmatically(target_node_id)
                    self._current_node_id = target_node_id
                    target_anchor = self._node_info_map[target_node_id][1]

                fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail = (
                    self._fws_logic_dev_preview_obj.build_component_detail(
                        self._current_module_id, show_private
                    )
                )
                self._fws_view_dev_preview_obj.set_component_detail(
                    fws_model_component_detail_obj
                )
                self._fws_view_dev_preview_obj.scroll_to_anchor(target_anchor)

            mode_label: str = "表示" if show_private else "非表示"
            self._append_log("ApiSpec", f"非公開メンバー表示を「{mode_label}」へ切替")
        except Exception as err:
            self._handle_event_error("ApiSpec", err)

    def trv_components_select(self, _event: tk.Event) -> None:
        """
        Summary:
            左ペインのツリー選択変更に応じて中央ペインの仕様・アンカー位置およびデモを切り替えます。
        Description:
            別モジュール選択時はdocとdemoを再構築し、同一モジュール内メンバー選択時は
            docの該当アンカー位置へ高速スクロール＆ハイライトのみ実行します。
        Args:
            _event: tk.Event - Tkinterツリー選択イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        UserAction:
            左ペインのモジュールまたはメンバーを選択 - 対象仕様へジャンプまたは表示切替する。
        """
        # プログラムによるツリー再投入・選択復元中の <<TreeviewSelect>> 再入発火を抑止
        if self._is_updating_tree:
            return
        selected_items: tuple[str, ...] = (
            self._fws_view_dev_preview_obj.trv_components.selection()
        )
        if not selected_items:
            return

        node_id: str = selected_items[0]
        node_info: tuple[str, str] | None = self._node_info_map.get(node_id)
        # カテゴリノード(マップ未登録)は無視
        if node_info is None:
            return

        module_id: str
        anchor_name: str
        module_id, anchor_name = node_info

        try:
            if module_id != self._current_module_id:
                self._select_module(module_id, anchor_name)
                self._current_node_id = node_id
                self._append_log("Catalog", f"表示切替: {module_id}")
                return

            # 同一モジュール内の別メンバー選択時はdoc再描画・demo再構築を行わずアンカージャンプのみ実行
            self._fws_view_dev_preview_obj.scroll_to_anchor(anchor_name)
            self._current_node_id = node_id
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
            window_size: tuple[int, int] | None = (
                fws_gui_util_window.get_normal_window_size(
                    self._fws_view_dev_preview_obj
                )
            )
            _, _, _, existing_session = self._fws_logic_dev_preview_obj.load_session()
            # 最大化・最小化・未描画時は既存セッションの幅・高さを維持する
            if window_size is not None:
                window_width, window_height = window_size
            else:
                window_width = int(existing_session["window_width"])
                window_height = int(existing_session["window_height"])
            # 現在ソースルートが無効な場合も既存 last_source_root を維持して制御バー設定を保存する
            target_source_root: Path = (
                self._current_source_root
                if self._current_source_root.is_dir()
                else Path(str(existing_session["last_source_root"]))
            )
            control_state: dict[str, Any] = (
                self._fws_view_dev_preview_obj.fws_window_control_bar_obj.get_state()
            )
            self._fws_logic_dev_preview_obj.save_session(
                window_width,
                window_height,
                target_source_root,
                control_state["topmost"],
                control_state["alpha"],
                control_state["dark_mode"],
                control_state["font_size"],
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
        width, height, source_root, session_data = (
            self._fws_logic_dev_preview_obj.load_session()
        )
        self._fws_view_dev_preview_obj.apply_window_size(width, height)
        self._fws_view_dev_preview_obj.fws_window_control_bar_obj.set_state(
            dark_mode=session_data["dark_mode"],
            topmost=session_data["topmost"],
            alpha=session_data["alpha"],
            font_size=session_data["font_size"],
        )
        self._load_source_root(source_root)
        # 初期選択による二重発火を防ぐため、初回カタログ構築と先頭選択完了後に <<TreeviewSelect>> を接続
        self._fws_view_dev_preview_obj.trv_components.bind(
            "<<TreeviewSelect>>", self.trv_components_select
        )
        self._append_log("System", f"ビューアを起動しました ({width}x{height})")

    def _load_source_root(
        self,
        source_root: Path,
        preferred_module_id: str = "",
        preferred_node_id: str = "",
    ) -> None:
        """
        Summary:
            指定されたソースルートを再解析しツリー・仕様ペイン・デモペインを更新します。
        Description:
            Logic層でAST解析とデモ解決を行い、カタログツリーを構築したうえで
            指定ノード（不在時は指定モジュールまたは先頭モジュール）を選択表示します。
            モジュール0件時は詳細表示をクリアしデモ未定義案内を表示します。
        Args:
            source_root: Path - 解析対象のソースルートディレクトリパス。
            preferred_module_id: str - 再読込後に維持したいモジュールID。
            preferred_node_id: str - 再読込後に維持したいツリーノードID。
        Returns:
            None - 戻り値なし。
        """
        resolved_root: Path = source_root.resolve()
        show_private: bool = bool(self._fws_view_dev_preview_obj.var_show_private.get())
        preserved_open_ids: frozenset[str] = (
            self._fws_view_dev_preview_obj.get_open_tree_node_ids()
            if resolved_root == self._current_source_root
            else frozenset()
        )

        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode]
        demo_root: Path
        total_count: int
        demo_count: int
        nodes, demo_root, total_count, demo_count = (
            self._fws_logic_dev_preview_obj.reload_catalog(resolved_root, show_private)
        )

        self._current_source_root = resolved_root
        self._fws_view_dev_preview_obj.set_root_paths(
            self._current_source_root, demo_root
        )
        first_node_id: str = self._update_tree_catalog(nodes, preserved_open_ids)

        # 再読込時は直前選択メンバー -> 直前選択モジュール -> 先頭モジュールの優先順で復元
        preferred_mod_node_id: str = f"mod:{preferred_module_id}"
        target_node_id: str = (
            preferred_node_id
            if preferred_node_id in self._node_info_map
            else (
                preferred_mod_node_id
                if preferred_mod_node_id in self._node_info_map
                else first_node_id
            )
        )

        # 再読込による強制再描画のため現在選択状態をリセットしてから選択処理を実行
        self._current_module_id = ""
        self._current_node_id = ""
        if target_node_id:
            self._select_tree_node_programmatically(target_node_id)
            target_module_id: str
            target_anchor_name: str
            target_module_id, target_anchor_name = self._node_info_map[target_node_id]
            self._select_module(target_module_id, target_anchor_name)
            self._current_node_id = target_node_id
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

    def _update_tree_catalog(
        self,
        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode],
        preserved_open_ids: frozenset[str],
    ) -> str:
        """
        Summary:
            逆引きマップを更新し、再入防止ガード付きで左ペインツリーへノードを投入します。
        Description:
            ノードIDから(モジュールID, アンカー名)を引く内部マップを再構築し、
            Treeview更新中の選択イベント抑止フラグを有効化した状態で投入します。
        Args:
            nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] - ツリーノード一覧。
            preserved_open_ids: frozenset[str] - 展開状態を維持するノードID集合。
        Returns:
            str - 先頭モジュールノードの iid（0件時は空文字）。
        """
        self._node_info_map = {
            fws_model_catalog_tree_node_obj.node_id: (
                fws_model_catalog_tree_node_obj.module_id,
                fws_model_catalog_tree_node_obj.anchor_name,
            )
            for fws_model_catalog_tree_node_obj in nodes
            if fws_model_catalog_tree_node_obj.module_id
        }
        self._is_updating_tree = True
        try:
            return self._fws_view_dev_preview_obj.populate_component_catalog(
                nodes, preserved_open_ids
            )
        finally:
            self._is_updating_tree = False

    def _select_tree_node_programmatically(self, node_id: str) -> None:
        """
        Summary:
            再入防止ガード付きで左ペインツリーの指定ノードを選択・表示位置調整します。
        Description:
            _is_updating_tree フラグを有効にした状態で選択状態・フォーカス・表示位置を更新し、
            プログラム操作に伴う選択イベントの多重発火を防ぎます。
        Args:
            node_id: str - 選択する Treeview アイテムID。
        Returns:
            None - 戻り値なし。
        """
        self._is_updating_tree = True
        try:
            self._fws_view_dev_preview_obj.trv_components.selection_set(node_id)
            self._fws_view_dev_preview_obj.trv_components.focus(node_id)
            self._fws_view_dev_preview_obj.trv_components.see(node_id)
            self._fws_view_dev_preview_obj.update_idletasks()
        finally:
            self._is_updating_tree = False

    def _select_module(self, module_id: str, anchor_name: str = "") -> None:
        """
        Summary:
            指定モジュールIDの詳細仕様とライブデモステージを更新し指定アンカーへスクロールします。
        Description:
            Logic層からViewModelを取得してヘッダ・コード・API仕様を更新し、
            デモが存在する場合は動的実行、未定義の場合は案内を表示します。
        Args:
            module_id: str - 表示対象のモジュールID。
            anchor_name: str - API仕様ペインの初期スクロール先アンカー名。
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
        self._fws_view_dev_preview_obj.scroll_to_anchor(anchor_name)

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
