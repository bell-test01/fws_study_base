"""
Summary:
    fws_dev_preview メイン画面 View モジュール。
Description:
    対象ソース/デモパスバー、左ペインのカテゴリ/モジュール/メンバーツリー、
    中央ペインの「選択中の部品情報」「API仕様 (MSDN風)」、
    右ペインの「ライブデモステージ」「記述ソースコード」、
    および下部簡易イベントログを構築・描画します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.1.0.0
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
from fws_lib.gui.widgets import fws_gui_wgt_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_tools.tkinter.fws_dev_preview.constant import fws_const_dev_preview
from fws_tools.tkinter.fws_dev_preview.views.model import fws_model_catalog_tree_node
from fws_tools.tkinter.fws_dev_preview.views.model import fws_model_component_detail


class FwsViewDevPreview(fws_gui_wgt_window.FwsTk):
    """
    Summary:
        部品カタログ・仕様ビューアのメインウィンドウ View クラス。
    Description:
        fws_gui_wgt_window.FwsTk を継承し、水平3ペイン(tree/doc/demo)の PanedWindow レイアウトと、
        外部デモモジュールの動的ロード実行および安全破棄機能を提供します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウと全常設ウィジェットを構築します。
        Description:
            上部パスバー、水平3ペイン（ツリー・API仕様・デモ/コード）、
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
        self.rowconfigure(2, weight=1)

        self._demo_load_counter: int = 0
        """int - 動的デモモジュールの一意名採番カウンタ"""
        self._anchor_marks: list[str] = []
        """list[str] - API仕様テキストへ登録済みのアンカーマーク名一覧"""
        self._is_main_sash_manual: bool = False
        """bool - 水平3ペインのサッシュがユーザー操作で調整済みかのフラグ"""
        self._is_demo_sash_manual: bool = False
        """bool - 右ペイン縦分割のサッシュがユーザー操作で調整済みかのフラグ"""
        self._is_ui_built: bool = False
        """bool - 全UIウィジェット生成完了フラグ（先行テーマ適用時の refresh_theme 早期ガード用）"""
        self.var_show_private: tk.BooleanVar = tk.BooleanVar(value=False)
        """tk.BooleanVar - 非公開メンバー(_)表示切替フラグ"""

        # 外部または他メソッドから参照されるウィジェット属性を __init__ 内で一括宣言
        self.fws_window_control_bar_obj: (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar
        )
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バーウィジェット"""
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
        self._pnw_main: ttk.PanedWindow
        """ttk.PanedWindow - 水平3ペイン分割コンテナ"""
        self._pnw_demo_vertical: ttk.PanedWindow
        """ttk.PanedWindow - 右ペイン上下分割コンテナ"""
        self.trv_components: ttk.Treeview
        """ttk.Treeview - 左ペインカテゴリ・モジュール・メンバーツリー"""
        self.txt_component_info: tk.Text
        """tk.Text - 選択中部品情報表示テキストエリア"""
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

        # Border.TFrame スタイルを先に定義してから制御バーと各領域を生成する
        fws_gui_util_style.apply_color_mode(self, False)
        self.fws_window_control_bar_obj = (
            fws_gui_wgt_window_control_bar.FwsWindowControlBar(self)
        )
        self.fws_window_control_bar_obj.grid(
            row=0, column=0, sticky=tk.EW, padx=10, pady=(6, 0)
        )
        self._build_header()
        self._build_main_panes()
        self._build_event_log_panel()
        self._attach_static_tooltips()
        self._is_ui_built = True
        fws_gui_util_style.apply_widget_theme(self)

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
        frm_top.grid(row=1, column=0, sticky=tk.EW)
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
            水平3ペイン（ツリー・API仕様・デモ/コード）PanedWindow を構築します。
        Description:
            左ペインにカテゴリ/モジュール/メンバーツリー、中央ペインにヘッダとAPI仕様、
            右ペイン上下にライブデモステージと記述ソースコードを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_main: ttk.Frame = ttk.Frame(self, padding=(10, 0, 10, 6))
        frm_main.grid(row=2, column=0, sticky=tk.NSEW)
        frm_main.columnconfigure(0, weight=1)
        frm_main.rowconfigure(0, weight=1)

        # 水平3ペイン (左: ツリー[weight=0] / 中央: API仕様[weight=1] / 右: デモ&コード[weight=1])
        self._pnw_main = ttk.PanedWindow(frm_main, orient=tk.HORIZONTAL)
        self._pnw_main.grid(row=0, column=0, sticky=tk.NSEW)
        self._pnw_main.bind("<B1-Motion>", self._on_main_pane_manual_drag)
        self._pnw_main.bind("<Configure>", self._on_main_pane_configure)

        # 左ペイン: カテゴリ / モジュール / メンバーツリー
        frm_catalog_box: ttk.LabelFrame = ttk.LabelFrame(
            self._pnw_main, text="カテゴリ / モジュール / メンバー", padding=6
        )
        frm_catalog_box.columnconfigure(0, weight=1)
        frm_catalog_box.rowconfigure(0, weight=1)

        self.trv_components = ttk.Treeview(
            frm_catalog_box, show="tree", selectmode="browse"
        )
        self.trv_components.column("#0", width=250, stretch=True)
        self.trv_components.grid(row=0, column=0, sticky=tk.NSEW)

        scb_components_y: ttk.Scrollbar = ttk.Scrollbar(
            frm_catalog_box,
            orient=tk.VERTICAL,
            command=self.trv_components.yview,
        )
        scb_components_y.grid(row=0, column=1, sticky=tk.NS)

        scb_components_x: ttk.Scrollbar = ttk.Scrollbar(
            frm_catalog_box,
            orient=tk.HORIZONTAL,
            command=self.trv_components.xview,
        )
        scb_components_x.grid(row=1, column=0, sticky=tk.EW)
        self.trv_components.configure(
            yscrollcommand=scb_components_y.set,
            xscrollcommand=scb_components_x.set,
        )
        self._pnw_main.add(frm_catalog_box, weight=0)

        # 中央ペイン: 上下分割 (上: モジュール情報ヘッダ / 下: MSDN風API仕様ドキュメント)
        pnw_doc_vertical: ttk.PanedWindow = ttk.PanedWindow(
            self._pnw_main, orient=tk.VERTICAL
        )
        self._pnw_main.add(pnw_doc_vertical, weight=1)

        frm_detail_header: ttk.LabelFrame = ttk.LabelFrame(
            pnw_doc_vertical, text="選択中の部品情報", padding=6
        )
        frm_detail_header.columnconfigure(0, weight=1)
        frm_detail_header.rowconfigure(0, weight=1)

        self.txt_component_info = tk.Text(
            frm_detail_header,
            height=4,
            width=1,
            wrap=tk.NONE,
            font=("Meiryo UI", 9),
            undo=True,
            state=tk.DISABLED,
        )
        self.txt_component_info.grid(row=0, column=0, sticky=tk.NSEW)

        scb_info_y: ttk.Scrollbar = ttk.Scrollbar(
            frm_detail_header,
            orient=tk.VERTICAL,
            command=self.txt_component_info.yview,
        )
        scb_info_y.grid(row=0, column=1, sticky=tk.NS)

        scb_info_x: ttk.Scrollbar = ttk.Scrollbar(
            frm_detail_header,
            orient=tk.HORIZONTAL,
            command=self.txt_component_info.xview,
        )
        scb_info_x.grid(row=1, column=0, sticky=tk.EW)
        self.txt_component_info.configure(
            yscrollcommand=scb_info_y.set,
            xscrollcommand=scb_info_x.set,
        )
        pnw_doc_vertical.add(frm_detail_header, weight=0)

        frm_api_box: ttk.LabelFrame = ttk.LabelFrame(
            pnw_doc_vertical, text="API仕様 (MSDN風)", padding=6
        )
        frm_api_box.columnconfigure(0, weight=1)
        frm_api_box.rowconfigure(0, weight=1)

        self.txt_api_spec = tk.Text(
            frm_api_box,
            height=12,
            width=1,
            wrap=tk.NONE,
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

        scb_api_x: ttk.Scrollbar = ttk.Scrollbar(
            frm_api_box,
            orient=tk.HORIZONTAL,
            command=self.txt_api_spec.xview,
        )
        scb_api_x.grid(row=1, column=0, sticky=tk.EW)
        self.txt_api_spec.configure(
            yscrollcommand=scb_api_y.set,
            xscrollcommand=scb_api_x.set,
        )
        pnw_doc_vertical.add(frm_api_box, weight=1)

        # 右ペイン: 上下分割 (上: ライブデモステージ / 下: 記述ソースコード)
        self._pnw_demo_vertical = ttk.PanedWindow(
            self._pnw_main, orient=tk.VERTICAL
        )
        self._pnw_demo_vertical.bind("<B1-Motion>", self._on_demo_pane_manual_drag)
        self._pnw_demo_vertical.bind("<Configure>", self._on_demo_pane_configure)
        self._pnw_main.add(self._pnw_demo_vertical, weight=1)

        self.frm_stage_box = ttk.LabelFrame(
            self._pnw_demo_vertical, text="ライブデモステージ", padding=8
        )
        self.frm_stage_box.columnconfigure(0, weight=1)
        self.frm_stage_box.rowconfigure(0, weight=1)

        self.frm_widget_stage = ttk.Frame(self.frm_stage_box)
        self.frm_widget_stage.grid(row=0, column=0, sticky=tk.NSEW)
        self.frm_widget_stage.columnconfigure(0, weight=1)
        self.frm_widget_stage.rowconfigure(0, weight=1)
        self._pnw_demo_vertical.add(self.frm_stage_box, weight=7)

        self.frm_code_box = ttk.LabelFrame(
            self._pnw_demo_vertical, text="記述ソースコード", padding=6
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
            height=6,
            width=1,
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
        self._pnw_demo_vertical.add(self.frm_code_box, weight=3)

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
            row=3, column=0, padx=10, pady=(0, 10), sticky=tk.EW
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
            部品情報およびAPI仕様テキストエリアの装飾タグを現在テーマに合わせて設定します。
        Description:
            ライト／ダーク両モードに応じたパレット配色を使用し、選択中の部品情報見出し・パス・概要タグ、
            およびAPI仕様の見出し・シグネチャ・コードブロック・アクティブ行ハイライトを定義します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_dark: bool = fws_gui_util_style.is_dark_mode()
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if is_dark
            else fws_gui_util_style.LIGHT_PALETTE
        )
        if is_dark:
            title_fg: str = palette["fg"]
            module_fg: str = palette["muted_fg"]
            summary_fg: str = palette["fg"]
            h1_fg: str = "#6cb6ff"
            h2_fg: str = "#57d0a8"
            sig_fg: str = "#d4d4d4"
            label_fg: str = "#e3b341"
            body_fg: str = palette["fg"]
            muted_fg: str = palette["muted_fg"]
            error_fg: str = palette["error_fg"]
            code_fg: str = palette["fg"]
            code_bg: str = palette["panel_bg"]
            active_bg: str = "#4a3f1f"
        else:
            title_fg = "#1f1f1f"
            module_fg = "#2b2b2b"
            summary_fg = "#1f1f1f"
            h1_fg = "#1a3a6b"
            h2_fg = "#0d5c46"
            sig_fg = "#2b2b2b"
            label_fg = "#6b3e1a"
            body_fg = "#1f1f1f"
            muted_fg = "#666666"
            error_fg = "#b00020"
            code_fg = "#1e1e1e"
            code_bg = "#f0f4f8"
            active_bg = "#fff3cd"

        self.txt_component_info.tag_configure(
            "info_title", font=("Meiryo UI", 10, "bold"), foreground=title_fg
        )
        self.txt_component_info.tag_configure(
            "info_module", font=("Consolas", 9), foreground=module_fg
        )
        self.txt_component_info.tag_configure(
            "info_summary", font=("Meiryo UI", 9), foreground=summary_fg
        )

        self.txt_api_spec.tag_configure(
            "h1", font=("Meiryo UI", 10, "bold"), foreground=h1_fg
        )
        self.txt_api_spec.tag_configure(
            "h2", font=("Consolas", 9, "bold"), foreground=h2_fg
        )
        self.txt_api_spec.tag_configure(
            "sig", font=("Consolas", 9), foreground=sig_fg
        )
        self.txt_api_spec.tag_configure(
            "label", font=("Meiryo UI", 9, "bold"), foreground=label_fg
        )
        self.txt_api_spec.tag_configure(
            "body", font=("Meiryo UI", 9), foreground=body_fg
        )
        self.txt_api_spec.tag_configure(
            "muted", font=("Meiryo UI", 8), foreground=muted_fg
        )
        self.txt_api_spec.tag_configure(
            "error", font=("Meiryo UI", 9, "bold"), foreground=error_fg
        )
        self.txt_api_spec.tag_configure(
            "code_block",
            font=("Consolas", 9),
            foreground=code_fg,
            background=code_bg,
            lmargin1=24,
            lmargin2=24,
            rmargin=12,
            spacing1=2,
            spacing3=2,
        )
        # ジャンプ先ハイライトが他タグの背景色に覆われないよう最上位優先度として最後に定義
        self.txt_api_spec.tag_configure("active_section", background=active_bg)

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
            "確認したいモジュールやクラス・メソッド・関数を選択すると、中央にAPI仕様、右側にライブデモとコードが表示されます。",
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
    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じて部品情報・API仕様テキストの装飾タグ配色を再設定します。
        Description:
            apply_widget_theme() の再帰走査から自動連動して呼び出されます。
            無限再帰防止のため内部から apply_widget_theme() / apply_color_mode() は呼び出しません。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # Border.TFrame 先行定義のための apply_color_mode() 呼び出し時は未生成のためスキップする
        if not self._is_ui_built:
            return
        self._configure_api_text_tags()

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
        preserved_open_ids: frozenset[str] = frozenset(),
    ) -> str:
        """
        Summary:
            左ペインのカタログツリーへノード一覧を投入します。
        Description:
            既存ノードをクリアした後、カテゴリ・クラスおよび維持対象ノードを展開状態で挿入し、
            最初に見つかったモジュールノードの iid を返却します。
        Args:
            nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] - ツリーノード一覧。
            preserved_open_ids: frozenset[str] - 再構築後も展開状態を維持するノードID集合。
        Returns:
            str - 先頭モジュールノードの iid（モジュール0件時は空文字）。
        """
        # 既存ツリーを全消去してから、カテゴリ・クラスと維持対象ノードを展開状態で順次登録
        item_id: str
        for item_id in self.trv_components.get_children(""):
            self.trv_components.delete(item_id)

        first_module_node_id: str = ""
        fws_model_catalog_tree_node_obj: fws_model_catalog_tree_node.FwsModelCatalogTreeNode
        for fws_model_catalog_tree_node_obj in nodes:
            is_open: bool = (
                fws_model_catalog_tree_node_obj.node_kind in ("category", "class")
                or fws_model_catalog_tree_node_obj.node_id in preserved_open_ids
            )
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

    def get_open_tree_node_ids(self) -> frozenset[str]:
        """
        Summary:
            左ペインのツリー内で現在展開されている全アイテムIDを収集します。
        Description:
            ルート配下の全ノードを再帰的に走査し、open 状態の iid 集合を返却します。
        Args:
            なし
        Returns:
            frozenset[str] - 展開状態にあるノードIDの不変集合。
        """
        open_ids: set[str] = set()
        pending_ids: list[str] = list(self.trv_components.get_children(""))
        while pending_ids:
            item_id: str = pending_ids.pop()
            if self.trv_components.item(item_id, "open"):
                open_ids.add(item_id)
            pending_ids.extend(self.trv_components.get_children(item_id))
        return frozenset(open_ids)

    def set_component_detail(
        self,
        fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail,
    ) -> None:
        """
        Summary:
            中央ペインのヘッダ・API仕様および右ペイン下段の記述ソースコード表示を更新します。
        Description:
            ViewModel に整形済みのテキスト・タグ・アンカー情報に従って描画とマーク登録を行います。
        Args:
            fws_model_component_detail_obj: fws_model_component_detail.FwsModelComponentDetail - 表示ViewModel。
        Returns:
            None - 戻り値なし。
        """
        self.txt_component_info.configure(state=tk.NORMAL)
        self.txt_component_info.delete("1.0", tk.END)
        self.txt_component_info.insert(
            tk.END, f"{fws_model_component_detail_obj.title_text}\n", "info_title"
        )
        self.txt_component_info.insert(
            tk.END, f"{fws_model_component_detail_obj.module_path_text}\n", "info_module"
        )
        self.txt_component_info.insert(
            tk.END, fws_model_component_detail_obj.summary_text, "info_summary"
        )
        self.txt_component_info.edit_reset()
        self.txt_component_info.configure(state=tk.DISABLED)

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

        # 旧アンカーマークと選択ハイライトを消去してからアンカー付きセグメントを順次挿入
        self._clear_api_anchors()
        self.txt_api_spec.configure(state=tk.NORMAL)
        self.txt_api_spec.delete("1.0", tk.END)
        text_chunk: str
        tag_name: str
        anchor_name: str
        for (
            text_chunk,
            tag_name,
            anchor_name,
        ) in fws_model_component_detail_obj.api_spec_segments:
            if anchor_name:
                start_index: str = self.txt_api_spec.index("end-1c")
                self.txt_api_spec.mark_set(anchor_name, start_index)
                self.txt_api_spec.mark_gravity(anchor_name, tk.LEFT)
                self._anchor_marks.append(anchor_name)
            self.txt_api_spec.insert(tk.END, text_chunk, tag_name)
        self.txt_api_spec.edit_reset()
        self.txt_api_spec.configure(state=tk.DISABLED)

    def clear_component_detail(self) -> None:
        """
        Summary:
            ヘッダ・記述ソースコード・API仕様表示およびアンカー情報を初期状態へクリアします。
        Description:
            解析対象モジュールが0件のフォルダへ切り替えた際などに、
            直前選択モジュールの表示情報が残留しないよう初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.txt_component_info.configure(state=tk.NORMAL)
        self.txt_component_info.delete("1.0", tk.END)
        self.txt_component_info.edit_reset()
        self.txt_component_info.configure(state=tk.DISABLED)

        self.frm_code_box.configure(text="記述ソースコード")

        self.txt_source_code.configure(state=tk.NORMAL)
        self.txt_source_code.delete("1.0", tk.END)
        self.txt_source_code.edit_reset()
        self.txt_source_code.configure(state=tk.DISABLED)

        self._clear_api_anchors()
        self.txt_api_spec.configure(state=tk.NORMAL)
        self.txt_api_spec.delete("1.0", tk.END)
        self.txt_api_spec.edit_reset()
        self.txt_api_spec.configure(state=tk.DISABLED)

    def scroll_to_anchor(self, anchor_name: str) -> None:
        """
        Summary:
            API仕様テキストエリアを指定アンカー位置へスクロールし対象行をハイライトします。
        Description:
            既存の選択ハイライトを解除した上で、登録済みアンカーが存在すれば該当見出し行へ
            スクロールして active_section タグを付与します。未登録時は先頭へ戻します。
        Args:
            anchor_name: str - ジャンプ先のアンカーマーク名。
        Returns:
            None - 戻り値なし。
        """
        self.txt_api_spec.tag_remove("active_section", "1.0", tk.END)
        if anchor_name and anchor_name in self._anchor_marks:
            # テキスト挿入直後でも正確な行位置へ移動できるようレイアウト計算を確定してからスクロール
            self.txt_api_spec.update_idletasks()
            self.txt_api_spec.yview(anchor_name)
            self.txt_api_spec.tag_add(
                "active_section",
                f"{anchor_name} linestart",
                f"{anchor_name} lineend",
            )
            return
        self.txt_api_spec.yview_moveto(0.0)

    def clear_widget_stage(self) -> None:
        """
        Summary:
            右ペインの画面構成ステージ内の既存ウィジェットを破棄します。
        Description:
            登録済みのデモ用イベントハンドラを解除した後、
            ステージ配下の全ウィジェットを解放し、グリッド設定を初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # デモ切替時に旧デモが登録した @on_event ハンドラの残留参照を確実に解除
        self.set_event_handler(None)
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
        self.frm_stage_box.configure(text="ライブデモステージ")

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
            self.frm_stage_box.configure(text="ライブデモステージ（デモ実行エラー）")
            lbl_error: ttk.Label = ttk.Label(
                self.frm_widget_stage,
                text=error_message,
                foreground="#b00020",
                wraplength=420,
                justify=tk.LEFT,
            )
            lbl_error.grid(row=0, column=0, padx=12, pady=12, sticky=tk.NW)
            return error_message

    def render_demo_unavailable(self, notice_text: str) -> None:
        """
        Summary:
            デモ未定義モジュール選択時の案内をライブデモステージへ表示します。
        Description:
            既存ステージを安全破棄し、案内メッセージラベルを中央配置します。
        Args:
            notice_text: str - ステージへ表示する案内メッセージ。
        Returns:
            None - 戻り値なし。
        """
        self.clear_widget_stage()
        self.frm_stage_box.configure(text="ライブデモステージ（デモ未定義）")
        lbl_notice: ttk.Label = ttk.Label(
            self.frm_widget_stage,
            text=notice_text,
            foreground="#555555",
            wraplength=420,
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
    def _on_main_pane_manual_drag(self, _event: tk.Event) -> None:
        """
        Summary:
            水平3ペインのユーザーによるサッシュ手動ドラッグを検知し記録します。
        Description:
            手動調整後はウィンドウリサイズ時に初期均等配分で上書きしないようフラグを立てます。
        Args:
            _event: tk.Event - マウスドラッグイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._is_main_sash_manual = True

    def _on_main_pane_configure(self, event: tk.Event) -> None:
        """
        Summary:
            水平3ペインの初期表示・リサイズ時に中央ペインと右ペインの幅を均等配分します。
        Description:
            手動操作前かつ有効幅がある場合のみ、左ペインを最大260px・残余を2等分する位置へサッシュを設定します。
        Args:
            event: tk.Event - Configure イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_main_sash_manual and event.width > 300:
            left_width: int = min(260, event.width // 3)
            second_sash: int = left_width + (event.width - left_width) // 2
            self._pnw_main.sashpos(0, left_width)
            self._pnw_main.sashpos(1, second_sash)

    def _on_demo_pane_manual_drag(self, _event: tk.Event) -> None:
        """
        Summary:
            右ペイン上下分割のユーザーによるサッシュ手動ドラッグを検知し記録します。
        Description:
            手動調整後はウィンドウリサイズ時に初期7:3比率で上書きしないようフラグを立てます。
        Args:
            _event: tk.Event - マウスドラッグイベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        self._is_demo_sash_manual = True

    def _on_demo_pane_configure(self, event: tk.Event) -> None:
        """
        Summary:
            右ペインの初期表示・リサイズ時にライブデモステージの初期高さを約7割へ設定します。
        Description:
            手動操作前かつ有効高さがある場合のみ、全体高さの70%位置へサッシュを設定します。
        Args:
            event: tk.Event - Configure イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_demo_sash_manual and event.height > 100:
            self._pnw_demo_vertical.sashpos(0, int(event.height * 0.7))

    def _clear_api_anchors(self) -> None:
        """
        Summary:
            API仕様テキストに登録されているアンカーマークおよび選択ハイライトを解除します。
        Description:
            管理中の全マークを mark_unset で解放し、active_section タグ範囲を消去します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.txt_api_spec.tag_remove("active_section", "1.0", tk.END)
        if self._anchor_marks:
            self.txt_api_spec.mark_unset(*self._anchor_marks)
            self._anchor_marks.clear()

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
