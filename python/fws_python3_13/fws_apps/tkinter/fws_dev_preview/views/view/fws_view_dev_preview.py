"""
Summary:
    fws_dev_preview メイン画面 View モジュール。
Description:
    対象ソース/デモパスバー、左ペインのカテゴリ階層ツリー、右ペインの
    「記述ソースコード」「API仕様 (JSDoc形式)」「画面構成（動的デモステージ）」、
    および下部簡易イベントログを構築・描画します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.1
"""

from collections.abc import Callable
import importlib.machinery
import importlib.util
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from types import ModuleType

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_tooltip

from fws_apps.tkinter.fws_dev_preview.constant import fws_const_dev_preview
from fws_apps.tkinter.fws_dev_preview.views.model import fws_model_catalog_tree_node
from fws_apps.tkinter.fws_dev_preview.views.model import fws_model_component_detail


class FwsViewDevPreview(tk.Tk):
    """
    Summary:
        部品カタログ・仕様ビューアのメインウィンドウ View クラス。
    Description:
        tk.Tk を継承し、左右および上下の PanedWindow レイアウトと、
        外部デモモジュールの動的ロード実行および安全破棄機能を提供します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウと全常設ウィジェットを構築します。
        Description:
            上部パスバー、左右2ペイン、右ペインの3領域（コード・API仕様・ステージ）、
            下部イベントログおよび静的タグ設定・ツールチップを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        super().__init__()
        self.title(
            f"{fws_const_dev_preview.APP_NAME_JP} v{fws_const_dev_preview.APP_VERSION}"
        )
        self.geometry(
            f"{fws_const_dev_preview.DEFAULT_WINDOW_WIDTH}x"
            f"{fws_const_dev_preview.DEFAULT_WINDOW_HEIGHT}"
        )
        self.minsize(
            fws_const_dev_preview.MIN_WINDOW_WIDTH,
            fws_const_dev_preview.MIN_WINDOW_HEIGHT,
        )
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._demo_load_counter: int = 0
        """int - 動的デモモジュールの一意名採番カウンタ"""
        self.var_show_private: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 非公開メンバー(_)表示切替フラグ"""

        # 外部または他メソッドから参照されるウィジェット属性を __init__ 内で一括宣言
        self.ent_source_root: ttk.Entry
        """ttk.Entry - 対象ソースルート表示欄"""
        self.btn_browse_source: ttk.Button
        """ttk.Button - 対象ソースフォルダ選択ボタン"""
        self.btn_reload: ttk.Button
        """ttk.Button - ソースおよびデモ再解析ボタン"""
        self.ent_demo_root: ttk.Entry
        """ttk.Entry - 自動検出デモルート表示欄"""
        self.chk_show_private: ttk.Checkbutton
        """ttk.Checkbutton - 非公開メンバー表示切替チェックボタン"""
        self.trv_components: ttk.Treeview
        """ttk.Treeview - 左ペインカテゴリ・モジュールツリー"""
        self.lbl_component_title: ttk.Label
        """ttk.Label - 選択中部品の見出しラベル"""
        self.lbl_component_module: ttk.Label
        """ttk.Label - 選択中部品のモジュールパス・バージョンラベル"""
        self.lbl_component_summary: ttk.Label
        """ttk.Label - 選択中部品の概要ラベル"""
        self.frm_code_box: ttk.LabelFrame
        """ttk.LabelFrame - 記述ソースコード表示枠"""
        self.btn_copy_code: ttk.Button
        """ttk.Button - 記述ソースコードコピーボタン"""
        self.txt_source_code: tk.Text
        """tk.Text - 記述ソースコード表示テキストエリア"""
        self.txt_api_spec: tk.Text
        """tk.Text - API仕様表示テキストエリア"""
        self.frm_stage_box: ttk.LabelFrame
        """ttk.LabelFrame - 単体デモウィジェット配置外枠"""
        self.frm_widget_stage: ttk.Frame
        """ttk.Frame - 動的デモ構築ステージフレーム"""
        self.txt_event_log: tk.Text
        """tk.Text - 操作・イベント簡易ログ表示テキストエリア"""
        self.btn_clear_event_log: ttk.Button
        """ttk.Button - イベントログクリアボタン"""

        self._build_header()
        self._build_main_panes()
        self._build_event_log_panel()
        fws_gui_util_style.apply_color_mode(self, False)
        self._configure_api_text_tags()
        self._attach_static_tooltips()

    def _build_header(self) -> None:
        """
        Summary:
            画面上部のタイトル・対象ソース/デモルート操作バーを構築します。
        Description:
            対象ソース選択ボタン、再読込ボタン、デモルート表示、非公開表示切替を配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_top: ttk.Frame = ttk.Frame(self, padding=(10, 6))
        frm_top.grid(row=0, column=0, sticky=tk.EW)
        frm_top.columnconfigure(1, weight=1)

        lbl_header_title: ttk.Label = ttk.Label(
            frm_top,
            text=(
                f"{fws_const_dev_preview.APP_NAME_JP} "
                f"(v{fws_const_dev_preview.APP_VERSION})"
            ),
            font=("Meiryo UI", 11, "bold"),
        )
        lbl_header_title.grid(
            row=0, column=0, columnspan=4, pady=(0, 4), sticky=tk.W
        )

        lbl_source_root: ttk.Label = ttk.Label(frm_top, text="対象ソース:")
        lbl_source_root.grid(row=1, column=0, padx=(0, 6), pady=2, sticky=tk.W)

        self.ent_source_root = ttk.Entry(frm_top, state="readonly")
        self.ent_source_root.grid(row=1, column=1, pady=2, sticky=tk.EW)

        self.btn_browse_source = ttk.Button(frm_top, text="フォルダ選択")
        self.btn_browse_source.grid(row=1, column=2, padx=(6, 4), pady=2)

        self.btn_reload = ttk.Button(frm_top, text="再読込")
        self.btn_reload.grid(row=1, column=3, pady=2)

        lbl_demo_root: ttk.Label = ttk.Label(frm_top, text="デモ定義:")
        lbl_demo_root.grid(row=2, column=0, padx=(0, 6), pady=2, sticky=tk.W)

        self.ent_demo_root = ttk.Entry(frm_top, state="readonly")
        self.ent_demo_root.grid(row=2, column=1, pady=2, sticky=tk.EW)

        self.chk_show_private = ttk.Checkbutton(
            frm_top,
            text="非公開(_)も表示",
            variable=self.var_show_private,
        )
        self.chk_show_private.grid(
            row=2, column=2, columnspan=2, padx=(8, 0), pady=2, sticky=tk.W
        )

    def _build_main_panes(self) -> None:
        """
        Summary:
            左右2ペインおよび右ペイン内の3分割 PanedWindow を構築します。
        Description:
            左ペインにカテゴリ/モジュールツリー、右ペインにヘッダ・記述ソースコード・
            API仕様・画面構成ステージを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_main: ttk.Frame = ttk.Frame(self, padding=(10, 0, 10, 6))
        frm_main.grid(row=1, column=0, sticky=tk.NSEW)
        frm_main.columnconfigure(0, weight=1)
        frm_main.rowconfigure(0, weight=1)

        # 左ペイン(固定幅寄り: weight=0)と右ペイン(伸縮: weight=1)でメイン領域を分割
        pnw_main: ttk.PanedWindow = ttk.PanedWindow(frm_main, orient=tk.HORIZONTAL)
        pnw_main.grid(row=0, column=0, sticky=tk.NSEW)

        # 左ペイン: カテゴリ / モジュールツリー
        frm_catalog_box: ttk.LabelFrame = ttk.LabelFrame(
            pnw_main, text="カテゴリ / モジュール", padding=6
        )
        frm_catalog_box.columnconfigure(0, weight=1)
        frm_catalog_box.rowconfigure(0, weight=1)

        self.trv_components = ttk.Treeview(
            frm_catalog_box, show="tree", selectmode="browse"
        )
        self.trv_components.column("#0", width=260, stretch=True)
        self.trv_components.grid(row=0, column=0, sticky=tk.NSEW)

        scb_components: ttk.Scrollbar = ttk.Scrollbar(
            frm_catalog_box,
            orient=tk.VERTICAL,
            command=self.trv_components.yview,
        )
        scb_components.grid(row=0, column=1, sticky=tk.NS)
        self.trv_components.configure(yscrollcommand=scb_components.set)
        pnw_main.add(frm_catalog_box, weight=0)

        # 右ペイン: 選択中1部品の詳細表示
        frm_detail_pane: ttk.Frame = ttk.Frame(pnw_main)
        frm_detail_pane.columnconfigure(0, weight=1)
        frm_detail_pane.rowconfigure(1, weight=1)
        pnw_main.add(frm_detail_pane, weight=1)

        # 右ペイン上部ヘッダ
        frm_detail_header: ttk.LabelFrame = ttk.LabelFrame(
            frm_detail_pane, text="選択中の部品情報", padding=8
        )
        frm_detail_header.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)
        frm_detail_header.columnconfigure(0, weight=1)

        self.lbl_component_title = ttk.Label(
            frm_detail_header, text="", font=("Meiryo UI", 10, "bold")
        )
        self.lbl_component_title.grid(row=0, column=0, sticky=tk.W)

        self.lbl_component_module = ttk.Label(
            frm_detail_header, text="", font=("Consolas", 9)
        )
        self.lbl_component_module.grid(row=1, column=0, pady=(2, 2), sticky=tk.W)

        self.lbl_component_summary = ttk.Label(
            frm_detail_header, text="", wraplength=860, justify=tk.LEFT
        )
        self.lbl_component_summary.grid(row=2, column=0, sticky=tk.W)

        # 垂直 PanedWindow（上: コード＋API仕様 / 下: 画面構成ステージ）
        pnw_detail_vertical: ttk.PanedWindow = ttk.PanedWindow(
            frm_detail_pane, orient=tk.VERTICAL
        )
        pnw_detail_vertical.grid(row=1, column=0, sticky=tk.NSEW)

        # 水平 PanedWindow（左: 記述ソースコード / 右: API仕様）
        pnw_docs_horizontal: ttk.PanedWindow = ttk.PanedWindow(
            pnw_detail_vertical, orient=tk.HORIZONTAL
        )
        pnw_detail_vertical.add(pnw_docs_horizontal, weight=1)

        # 記述ソースコード枠
        self.frm_code_box = ttk.LabelFrame(
            pnw_docs_horizontal, text="記述ソースコード", padding=6
        )
        self.frm_code_box.columnconfigure(0, weight=1)
        self.frm_code_box.rowconfigure(1, weight=1)

        frm_code_toolbar: ttk.Frame = ttk.Frame(self.frm_code_box)
        frm_code_toolbar.grid(
            row=0, column=0, columnspan=2, pady=(0, 4), sticky=tk.EW
        )

        self.btn_copy_code = ttk.Button(frm_code_toolbar, text="コードをコピー")
        self.btn_copy_code.pack(side=tk.RIGHT)

        self.txt_source_code = tk.Text(
            self.frm_code_box,
            height=12,
            width=52,
            wrap=tk.NONE,
            font=("Consolas", 9),
            undo=True,
            state=tk.DISABLED,
        )
        self.txt_source_code.grid(row=1, column=0, sticky=tk.NSEW)

        scb_code_y: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_code_box,
            orient=tk.VERTICAL,
            command=self.txt_source_code.yview,
        )
        scb_code_y.grid(row=1, column=1, sticky=tk.NS)

        scb_code_x: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_code_box,
            orient=tk.HORIZONTAL,
            command=self.txt_source_code.xview,
        )
        scb_code_x.grid(row=2, column=0, sticky=tk.EW)
        self.txt_source_code.configure(
            yscrollcommand=scb_code_y.set,
            xscrollcommand=scb_code_x.set,
        )
        pnw_docs_horizontal.add(self.frm_code_box, weight=1)

        # API仕様 (JSDoc形式) 枠
        frm_api_box: ttk.LabelFrame = ttk.LabelFrame(
            pnw_docs_horizontal, text="API仕様 (JSDoc形式)", padding=6
        )
        frm_api_box.columnconfigure(0, weight=1)
        frm_api_box.rowconfigure(0, weight=1)

        self.txt_api_spec = tk.Text(
            frm_api_box,
            height=12,
            width=52,
            wrap=tk.WORD,
            font=("Meiryo UI", 9),
            undo=True,
            state=tk.DISABLED,
        )
        self.txt_api_spec.grid(row=0, column=0, sticky=tk.NSEW)

        scb_api_y: ttk.Scrollbar = ttk.Scrollbar(
            frm_api_box,
            orient=tk.VERTICAL,
            command=self.txt_api_spec.yview,
        )
        scb_api_y.grid(row=0, column=1, sticky=tk.NS)
        self.txt_api_spec.configure(yscrollcommand=scb_api_y.set)
        pnw_docs_horizontal.add(frm_api_box, weight=1)

        # 下部: 画面構成（ウィジェット）ステージ枠
        self.frm_stage_box = ttk.LabelFrame(
            pnw_detail_vertical, text="画面構成（ウィジェット）", padding=8
        )
        self.frm_stage_box.columnconfigure(0, weight=1)
        self.frm_stage_box.rowconfigure(0, weight=1)

        self.frm_widget_stage = ttk.Frame(self.frm_stage_box)
        self.frm_widget_stage.grid(row=0, column=0, sticky=tk.NSEW)
        self.frm_widget_stage.columnconfigure(0, weight=1)
        self.frm_widget_stage.rowconfigure(0, weight=1)
        pnw_detail_vertical.add(self.frm_stage_box, weight=1)

    def _build_event_log_panel(self) -> None:
        """
        Summary:
            画面下部の操作・イベント簡易ログ表示領域を構築します。
        Description:
            デモ操作やカタログ再解析のログ出力欄およびクリアボタンを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_event_log_box: ttk.LabelFrame = ttk.LabelFrame(
            self, text="操作・イベント簡易ログ", padding=6
        )
        frm_event_log_box.grid(
            row=2, column=0, padx=10, pady=(0, 10), sticky=tk.EW
        )
        frm_event_log_box.columnconfigure(0, weight=1)

        self.txt_event_log = tk.Text(
            frm_event_log_box, height=4, font=("Consolas", 9), undo=True
        )
        self.txt_event_log.grid(row=0, column=0, sticky=tk.NSEW)

        scb_event_log: ttk.Scrollbar = ttk.Scrollbar(
            frm_event_log_box,
            orient=tk.VERTICAL,
            command=self.txt_event_log.yview,
        )
        scb_event_log.grid(row=0, column=1, sticky=tk.NS)
        self.txt_event_log.configure(yscrollcommand=scb_event_log.set)

        self.btn_clear_event_log = ttk.Button(frm_event_log_box, text="クリア")
        self.btn_clear_event_log.grid(row=0, column=2, padx=(6, 0), sticky=tk.N)

    def _configure_api_text_tags(self) -> None:
        """
        Summary:
            API仕様テキストエリアの装飾タグを静的設定します。
        Description:
            見出し・シグネチャ・ラベル・本文・補足・エラーのフォントと色を定義します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.txt_api_spec.tag_configure(
            "h1", font=("Meiryo UI", 10, "bold"), foreground="#1a3a6b"
        )
        self.txt_api_spec.tag_configure(
            "h2", font=("Consolas", 9, "bold"), foreground="#0d5c46"
        )
        self.txt_api_spec.tag_configure(
            "sig", font=("Consolas", 9), foreground="#2b2b2b"
        )
        self.txt_api_spec.tag_configure(
            "label", font=("Meiryo UI", 9, "bold"), foreground="#6b3e1a"
        )
        self.txt_api_spec.tag_configure(
            "body", font=("Meiryo UI", 9), foreground="#1f1f1f"
        )
        self.txt_api_spec.tag_configure(
            "muted", font=("Meiryo UI", 8), foreground="#666666"
        )
        self.txt_api_spec.tag_configure(
            "error", font=("Meiryo UI", 9, "bold"), foreground="#b00020"
        )

    def _attach_static_tooltips(self) -> None:
        """
        Summary:
            常設ウィジェットへツールチップを付与します。
        Description:
            フォルダ選択・再読込・非公開切替・ツリー・コードコピー・ログクリアへ説明を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_tooltip.attach_tooltip(
            self.btn_browse_source,
            "AST解析対象のPythonソースフォルダを切り替えます。",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.btn_reload,
            "現在のソースフォルダとデモ定義を再走査・再解析します。",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.chk_show_private,
            "アンダースコア(_)始まりの非公開クラス・メソッド・属性もAPI仕様へ表示します。",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.trv_components,
            "確認したいモジュールを選択すると右側にコード・API仕様・デモUIが表示されます。",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.btn_copy_code,
            "表示中の記述ソースコードをクリップボードへコピーします。",
        )
        fws_gui_util_tooltip.attach_tooltip(
            self.btn_clear_event_log,
            "画面下部の操作・イベント簡易ログをクリアします。",
        )
    #endregion

    #region Public Methods
    def apply_window_size(self, width: int, height: int) -> None:
        """
        Summary:
            ウィンドウの幅と高さを反映します。
        Description:
            表示位置（X/Y座標）は変更せずサイズのみを設定します。
        Args:
            width: int - ウィンドウ幅（ピクセル）。
            height: int - ウィンドウ高さ（ピクセル）。
        Returns:
            None - 戻り値なし。
        """
        self.geometry(f"{width}x{height}")

    def set_root_paths(self, source_root: Path, demo_root: Path) -> None:
        """
        Summary:
            ヘッダ部の対象ソースルートおよびデモルート表示欄を更新します。
        Description:
            読み取り専用Entryを一時的に更新可能にしてパス文字列を設定します。
        Args:
            source_root: Path - 現在の対象ソースルートパス。
            demo_root: Path - 自動検出されたデモルートパス。
        Returns:
            None - 戻り値なし。
        """
        self._set_readonly_entry_text(self.ent_source_root, str(source_root))
        demo_status: str = (
            str(demo_root)
            if demo_root.is_dir()
            else f"{demo_root} (フォルダ未検出)"
        )
        self._set_readonly_entry_text(self.ent_demo_root, demo_status)

    def populate_component_catalog(
        self,
        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode],
    ) -> str:
        """
        Summary:
            左ペインのカテゴリ・モジュールツリーへノード一覧を投入します。
        Description:
            既存ノードをクリアした後、カテゴリを展開状態で挿入し、
            最初に見つかったモジュールノードの iid を返却します。
        Args:
            nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] - ツリーノード一覧。
        Returns:
            str - 先頭モジュールノードの iid（モジュール0件時は空文字）。
        """
        # 既存ツリーを全消去してから、カテゴリを展開済み状態で順次登録
        item_id: str
        for item_id in self.trv_components.get_children(""):
            self.trv_components.delete(item_id)

        first_module_node_id: str = ""
        fws_model_catalog_tree_node_obj: fws_model_catalog_tree_node.FwsModelCatalogTreeNode
        for fws_model_catalog_tree_node_obj in nodes:
            is_open: bool = fws_model_catalog_tree_node_obj.node_kind == "category"
            self.trv_components.insert(
                fws_model_catalog_tree_node_obj.parent_id,
                tk.END,
                iid=fws_model_catalog_tree_node_obj.node_id,
                text=fws_model_catalog_tree_node_obj.display_text,
                open=is_open,
            )
            if (
                fws_model_catalog_tree_node_obj.node_kind == "module"
                and not first_module_node_id
            ):
                first_module_node_id = fws_model_catalog_tree_node_obj.node_id
        return first_module_node_id

    def set_component_detail(
        self,
        fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail,
    ) -> None:
        """
        Summary:
            右ペインのヘッダ・記述ソースコード・API仕様表示を更新します。
        Description:
            ViewModel に整形済みのテキストおよびタグ付きセグメントをそのまま描画します。
        Args:
            fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail - 右ペイン表示ViewModel。
        Returns:
            None - 戻り値なし。
        """
        self.lbl_component_title.configure(
            text=fws_model_component_detail_obj.title_text
        )
        self.lbl_component_module.configure(
            text=fws_model_component_detail_obj.module_path_text
        )
        self.lbl_component_summary.configure(
            text=fws_model_component_detail_obj.summary_text
        )
        self.frm_code_box.configure(
            text=fws_model_component_detail_obj.code_frame_title
        )

        # 読み取り専用Textを一時解除して差し替え、undo履歴をリセットしてから再ロック
        self.txt_source_code.configure(state=tk.NORMAL)
        self.txt_source_code.delete("1.0", tk.END)
        self.txt_source_code.insert(
            "1.0", fws_model_component_detail_obj.source_code_text
        )
        self.txt_source_code.edit_reset()
        self.txt_source_code.configure(state=tk.DISABLED)

        # タグ付きAPI仕様セグメントを順次挿入し、編集履歴を初期化
        self.txt_api_spec.configure(state=tk.NORMAL)
        self.txt_api_spec.delete("1.0", tk.END)
        text_chunk: str
        tag_name: str
        for text_chunk, tag_name in fws_model_component_detail_obj.api_spec_segments:
            self.txt_api_spec.insert(tk.END, text_chunk, tag_name)
        self.txt_api_spec.edit_reset()
        self.txt_api_spec.configure(state=tk.DISABLED)

    def clear_component_detail(self) -> None:
        """
        Summary:
            右ペインのヘッダ・記述ソースコード・API仕様表示を初期状態へクリアします。
        Description:
            解析対象モジュールが0件のフォルダへ切り替えた際などに、
            直前選択モジュールの表示情報が残留しないよう初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.lbl_component_title.configure(text="")
        self.lbl_component_module.configure(text="")
        self.lbl_component_summary.configure(text="")
        self.frm_code_box.configure(text="記述ソースコード")

        self.txt_source_code.configure(state=tk.NORMAL)
        self.txt_source_code.delete("1.0", tk.END)
        self.txt_source_code.edit_reset()
        self.txt_source_code.configure(state=tk.DISABLED)

        self.txt_api_spec.configure(state=tk.NORMAL)
        self.txt_api_spec.delete("1.0", tk.END)
        self.txt_api_spec.edit_reset()
        self.txt_api_spec.configure(state=tk.DISABLED)

    def clear_widget_stage(self) -> None:
        """
        Summary:
            右ペインの画面構成ステージ内の既存ウィジェットを破棄します。
        Description:
            ステージ配下の全ウィジェットを解放し、グリッド設定を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # イテレーション中の破棄によるリスト変化を防ぐためスナップショット化して全子ウィジェットを破棄
        child: tk.Misc
        for child in list(self.frm_widget_stage.winfo_children()):
            child.destroy()
        self.frm_widget_stage.columnconfigure(0, weight=1)
        self.frm_widget_stage.rowconfigure(0, weight=1)

    def render_demo_stage(
        self,
        demo_file_path: Path,
        entry_function_name: str,
        log_callback: Callable[[str, str], None],
    ) -> str:
        """
        Summary:
            外部デモモジュールを動的インポートし画面構成ステージへ構築します。
        Description:
            importlib.util.spec_from_file_location でデモモジュールを読み込み、
            契約関数 build_demo(parent, log_callback) を実行します。
            例外発生時はステージ上にエラー表示を行いエラー文字列を返却します。
        Args:
            demo_file_path: Path - 実行するデモモジュールのファイルパス。
            entry_function_name: str - 呼び出す契約関数名。
            log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        Returns:
            str - 正常時は空文字、エラー発生時はエラーメッセージ文字列。
        """
        self.clear_widget_stage()
        self.frm_stage_box.configure(text="画面構成（ウィジェット）")

        # 再読込時に旧モジュールキャッシュと衝突しないよう連番で一意なモジュール名を採番
        self._demo_load_counter += 1
        dynamic_module_name: str = f"_fws_demo_stage_module_{self._demo_load_counter}"

        try:
            spec: importlib.machinery.ModuleSpec | None = (
                importlib.util.spec_from_file_location(
                    dynamic_module_name, demo_file_path
                )
            )
            if spec is None or spec.loader is None:
                raise ImportError(
                    f"モジュールの読込仕様を作成できません: {demo_file_path}"
                )

            # 外部デモを動的ロードして契約関数を実行し、生成されたUIへ統一テーマを後適用
            module_obj: ModuleType = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module_obj)
            entry_func: Callable[[ttk.Frame, Callable[[str, str], None]], None] = (
                getattr(module_obj, entry_function_name)
            )
            entry_func(self.frm_widget_stage, log_callback)
            fws_gui_util_style.apply_widget_theme(self.frm_widget_stage)
            return ""
        except Exception as err:
            # デモ側エラーでプレビュー本体が落ちないようステージをクリアしてエラー表示へ切替
            error_message: str = f"デモの実行に失敗しました ({demo_file_path.name}): {err}"
            self.clear_widget_stage()
            self.frm_stage_box.configure(text="画面構成（デモ実行エラー）")
            lbl_error: ttk.Label = ttk.Label(
                self.frm_widget_stage,
                text=error_message,
                foreground="#b00020",
                wraplength=760,
                justify=tk.LEFT,
            )
            lbl_error.grid(row=0, column=0, padx=12, pady=12, sticky=tk.NW)
            return error_message

    def render_demo_unavailable(self, notice_text: str) -> None:
        """
        Summary:
            デモ未定義モジュール選択時の案内を画面構成ステージへ表示します。
        Description:
            既存ステージを安全破棄し、案内メッセージラベルを中央配置します。
        Args:
            notice_text: str - ステージへ表示する案内メッセージ。
        Returns:
            None - 戻り値なし。
        """
        self.clear_widget_stage()
        self.frm_stage_box.configure(text="画面構成（デモ未定義）")
        lbl_notice: ttk.Label = ttk.Label(
            self.frm_widget_stage,
            text=notice_text,
            foreground="#555555",
            justify=tk.CENTER,
        )
        lbl_notice.grid(row=0, column=0, padx=16, pady=24)

    def get_source_code_text(self) -> str:
        """
        Summary:
            現在表示中の記述ソースコード全文を取得します。
        Description:
            txt_source_code の先頭から末尾改行直前までの文字列を返却します。
        Args:
            なし
        Returns:
            str - 表示中の記述ソースコード文字列。
        """
        return self.txt_source_code.get("1.0", "end-1c")

    def append_event_log(self, log_line: str) -> None:
        """
        Summary:
            画面下部の簡易イベントログ表示欄へ1行追記します。
        Description:
            末尾へ追記して最新行まで自動スクロールします。
        Args:
            log_line: str - 追記するログ文字列。
        Returns:
            None - 戻り値なし。
        """
        self.txt_event_log.insert(tk.END, f"{log_line}\n")
        self.txt_event_log.see(tk.END)

    def clear_event_log(self) -> None:
        """
        Summary:
            画面下部の簡易イベントログ表示欄をクリアします。
        Description:
            txt_event_log の全テキストを削除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.txt_event_log.delete("1.0", tk.END)
    #endregion

    #region Private Methods
    def _set_readonly_entry_text(self, entry_widget: ttk.Entry, text: str) -> None:
        """
        Summary:
            読み取り専用 ttk.Entry の表示文字列を更新します。
        Description:
            一時的に normal へ切り替えて差し替えた後、readonly へ戻します。
        Args:
            entry_widget: ttk.Entry - 対象の読み取り専用エントリ。
            text: str - 設定する表示文字列。
        Returns:
            None - 戻り値なし。
        """
        entry_widget.configure(state="normal")
        entry_widget.delete(0, tk.END)
        entry_widget.insert(0, text)
        entry_widget.configure(state="readonly")
    #endregion
