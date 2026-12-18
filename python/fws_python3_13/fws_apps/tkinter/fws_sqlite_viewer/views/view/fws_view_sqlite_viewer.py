"""
Summary:
    SQLite Viewer メイン画面ビューモジュール。
Description:
    fws_sqlite_viewer アプリケーションのメイン画面UIウィジェット生成、名前付きフォント設定、
    ウィンドウサイズ復元、および2タブ構成（SQLビューア／設定）のレイアウト配置を行います。
Attachment:
    なし
Version:
    2.1.0.2
"""
#region imports
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled

from fws_apps.tkinter.fws_sqlite_viewer.constant import fws_const_sqlite_viewer
#endregion

#region classes
class FwsViewSqliteViewer(tk.Tk):
    """
    Summary:
        SQLiteビューアーアプリのメイン画面ビュークラス。
    Description:
        tk.Tk を継承し、最前面固定・透過度設定バー、全幅ステータスバー、
        SQLビューアタブ（DB選択・テーブル一覧・スキーマ詳細・SQLエディタ・結果グリッド）
        および設定タブ（フォントサイズ・ダークモード）を含むメインUIを構築します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親クラス（tk.Tk）の初期化、画面属性・フォント・サイズ復元、およびウィジェット配置を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        super().__init__()

        self.app_font: tkfont.Font
        """tkfont.Font - アプリケーション標準名前付きフォント"""
        self.var_topmost: tk.BooleanVar
        """tk.BooleanVar - 最前面固定フラグ変数"""
        self.chk_topmost: ttk.Checkbutton
        """ttk.Checkbutton - 最前面固定チェックボックス"""
        self.scl_alpha: ttk.Scale
        """ttk.Scale - ウィンドウ透過度スライダー"""
        self.lbl_status: ttk.Label
        """ttk.Label - ステータスバーラベル"""
        self.nbk_main: ttk.Notebook
        """ttk.Notebook - メインエリアノートブック"""
        self.frm_tab_viewer: ttk.Frame
        """ttk.Frame - SQLビューアタブフレーム"""
        self.frm_tab_settings: ttk.Frame
        """ttk.Frame - 設定タブフレーム"""
        self.ent_db_path: ttk.Entry
        """ttk.Entry - データベースパス入力欄"""
        self.btn_open_db: ttk.Button
        """ttk.Button - DBファイルを開くボタン"""
        self.btn_new_db: ttk.Button
        """ttk.Button - DBファイル新規作成ボタン"""
        self.pw_main: ttk.PanedWindow
        """ttk.PanedWindow - メイン左右分割ペインウィンドウ"""
        self.pw_left: ttk.PanedWindow
        """ttk.PanedWindow - 左ペイン上下分割ペインウィンドウ"""
        self.frm_tables: ttk.LabelFrame
        """ttk.LabelFrame - テーブル一覧フレーム"""
        self.trv_tables: ttk.Treeview
        """ttk.Treeview - テーブル・ビュー一覧ツリービュー"""
        self.frm_tables_drop_indicator: tk.Frame
        """tk.Frame - テーブル一覧D&Dドロップ位置インジケータ"""
        self.mnu_tables: tk.Menu
        """tk.Menu - テーブル一覧右クリックコンテキストメニュー"""
        self.frm_schema: ttk.LabelFrame
        """ttk.LabelFrame - スキーマ詳細フレーム"""
        self.trv_schema: ttk.Treeview
        """ttk.Treeview - スキーマ詳細ツリービュー"""
        self.pw_right: ttk.PanedWindow
        """ttk.PanedWindow - 右ペイン上下分割ペインウィンドウ"""
        self.frm_sql: ttk.LabelFrame
        """ttk.LabelFrame - SQLクエリエディタフレーム"""
        self.txt_sql: tk.Text
        """tk.Text - SQLクエリ入力テキストエリア"""
        self.btn_run_query: ttk.Button
        """ttk.Button - SQLクエリ実行ボタン"""
        self.frm_results: ttk.LabelFrame
        """ttk.LabelFrame - クエリ実行結果フレーム"""
        self.trv_results: ttk.Treeview
        """ttk.Treeview - クエリ実行結果グリッドツリービュー"""
        self.mnu_results: tk.Menu
        """tk.Menu - クエリ結果右クリックコンテキストメニュー"""
        self.ent_font_size: ttk.Entry
        """ttk.Entry - フォントサイズ入力欄"""
        self.var_dark_mode: tk.BooleanVar
        """tk.BooleanVar - ダークモード有効状態フラグ変数"""
        self.chk_dark_mode: ttk.Checkbutton
        """ttk.Checkbutton - ダークモード有効化チェックボックス"""

        self._init_screen()
        self._create_widgets()

    def _init_screen(self) -> None:
        """
        Summary:
            画面の基本属性を初期化します。
        Description:
            ウィンドウタイトル、最小サイズ、セッションから復元した名前付きフォントおよびウィンドウサイズを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(fws_const_sqlite_viewer.WINDOW_TITLE)
        self.minsize(fws_const_sqlite_viewer.WINDOW_MIN_WIDTH, fws_const_sqlite_viewer.WINDOW_MIN_HEIGHT)

        # 名前付きフォントをTkinter標準オプションとttkルートスタイル双方へ適用しUI全体のフォントを統一
        self.app_font = tkfont.Font(
            family=fws_const_sqlite_viewer.APP_FONT_NAME,
            size=fws_const_sqlite_viewer.load_font_size(),
        )
        self.option_add("*Font", self.app_font)
        style: ttk.Style = ttk.Style()
        style.configure(".", font=self.app_font)

        self.geometry(
            fws_const_sqlite_viewer.load_window_geometry(
                fws_const_sqlite_viewer.VIEW_NAME_FWS_VIEW_SQLITE_VIEWER
            )
        )

    def _create_widgets(self) -> None:
        """
        Summary:
            画面上のウィジェットを生成し配置します。
        Description:
            最前面固定・透過度設定フレームと全幅ステータスバーを上部に配置し、
            中央メイン領域のノートブック内に「SQLビューア」タブと「設定」タブを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 最前面固定・透過度制御フレーム
        frm_window_settings: ttk.Frame = ttk.Frame(self)
        frm_window_settings.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 0))

        self.var_topmost = tk.BooleanVar(value=False)
        self.chk_topmost = ttk.Checkbutton(
            frm_window_settings,
            text="最前面固定",
            variable=self.var_topmost,
        )
        self.chk_topmost.pack(side=tk.LEFT, padx=(0, 10))

        self.scl_alpha = ttk.Scale(
            frm_window_settings,
            from_=0.2,
            to=1.0,
            value=1.0,
            orient=tk.HORIZONTAL,
            length=120,
        )
        self.scl_alpha.pack(side=tk.LEFT, padx=5)

        # 全幅ステータスバー
        frm_status_msg: ttk.Frame = ttk.Frame(self)
        frm_status_msg.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(3, 5))
        self.lbl_status = ttk.Label(
            frm_status_msg,
            text=fws_const_sqlite_viewer.get_message(fws_const_sqlite_viewer.MSG_INFO_READY),
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=(5, 3),
        )
        self.lbl_status.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(3, 5))

        # メインノートブック
        self.nbk_main = ttk.Notebook(self)
        self.nbk_main.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))

        # タブ1: 「SQLビューア」タブ
        self.frm_tab_viewer = ttk.Frame(self.nbk_main, padding=5)
        self.nbk_main.add(self.frm_tab_viewer, text="SQLビューア")
        self._create_viewer_tab_widgets()

        # タブ2: 「設定」タブ
        self.frm_tab_settings = ttk.Frame(self.nbk_main, padding=10)
        self.nbk_main.add(self.frm_tab_settings, text="設定")
        self._create_settings_tab_widgets()

    def _create_viewer_tab_widgets(self) -> None:
        """
        Summary:
            SQLビューアタブ内のウィジェットを生成・配置します。
        Description:
            DBパス入力・接続バー、左ペイン（テーブル一覧・スキーマ詳細）、
            右ペイン（SQLエディタ・結果グリッド）、および右クリックメニューとストライプタグを構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        frm_top: ttk.Frame = ttk.Frame(self.frm_tab_viewer)
        frm_top.pack(fill=tk.X, side=tk.TOP, pady=(0, 5))

        lbl_db_path: ttk.Label = ttk.Label(frm_top, text="DB Path:")
        lbl_db_path.pack(side=tk.LEFT, padx=(0, 5))

        self.ent_db_path = ttk.Entry(frm_top)
        self.ent_db_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.btn_open_db = ttk.Button(frm_top, text="Open DB")
        self.btn_open_db.pack(side=tk.LEFT)

        self.btn_new_db = ttk.Button(frm_top, text="New DB")
        self.btn_new_db.pack(side=tk.LEFT, padx=(5, 0))

        self.pw_main = ttk.PanedWindow(self.frm_tab_viewer, orient=tk.HORIZONTAL)
        self.pw_main.pack(fill=tk.BOTH, expand=True)

        # 左ペイン
        self.pw_left = ttk.PanedWindow(self.pw_main, orient=tk.VERTICAL)
        self.pw_main.add(self.pw_left, weight=1)

        # 左上: テーブル一覧
        self.frm_tables = ttk.LabelFrame(self.pw_left, text="Tables")
        self.pw_left.add(self.frm_tables, weight=1)

        self.trv_tables = ttk.Treeview(self.frm_tables, show="tree", selectmode="browse")
        scr_tables: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_tables,
            orient=tk.VERTICAL,
            command=self.trv_tables.yview,
        )
        self.trv_tables.configure(yscrollcommand=scr_tables.set)
        scr_tables.pack(side=tk.RIGHT, fill=tk.Y)
        self.trv_tables.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # スキーマノードD&D時の挿入境界線（ドラッグ中のみ place 配置して表示）
        self.frm_tables_drop_indicator = tk.Frame(self.trv_tables, height=3)

        self.mnu_tables = tk.Menu(self.trv_tables, tearoff=0)
        self.mnu_tables.add_command(label="Refresh")
        self.mnu_tables.add_command(label="Detach Database")
        self.mnu_tables.add_command(label="Create New Table")
        self.mnu_tables.add_separator()
        self.mnu_tables.add_command(label="Select Top 500 Rows")
        self.mnu_tables.add_command(label="Generate Recreate Script")
        self.mnu_tables.add_command(label="Bulk Insert (Import)")

        # 左下: テーブルスキーマ詳細
        self.frm_schema = ttk.LabelFrame(self.pw_left, text="Schema Details")
        self.pw_left.add(self.frm_schema, weight=1)

        self.trv_schema = ttk.Treeview(
            self.frm_schema,
            columns=("Name", "Type", "PK", "Not Null"),
            show="headings",
            selectmode="extended",
        )
        self.trv_schema.heading("Name", text="Column Name")
        self.trv_schema.heading("Type", text="Type")
        self.trv_schema.heading("PK", text="PK")
        self.trv_schema.heading("Not Null", text="Not Null")
        self.trv_schema.column("Name", width=100)
        self.trv_schema.column("Type", width=80)
        self.trv_schema.column("PK", width=30)
        self.trv_schema.column("Not Null", width=60)

        scr_schema: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_schema,
            orient=tk.VERTICAL,
            command=self.trv_schema.yview,
        )
        self.trv_schema.configure(yscrollcommand=scr_schema.set)
        scr_schema.pack(side=tk.RIGHT, fill=tk.Y)
        self.trv_schema.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 右ペイン
        self.pw_right = ttk.PanedWindow(self.pw_main, orient=tk.VERTICAL)
        self.pw_main.add(self.pw_right, weight=3)

        # 右上: SQLエディタ
        self.frm_sql = ttk.LabelFrame(self.pw_right, text="SQL Query Editor")
        self.pw_right.add(self.frm_sql, weight=1)

        self.txt_sql = tk.Text(self.frm_sql, wrap=tk.NONE, height=10, undo=True)
        scr_sql_y: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_sql,
            orient=tk.VERTICAL,
            command=self.txt_sql.yview,
        )
        scr_sql_x: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_sql,
            orient=tk.HORIZONTAL,
            command=self.txt_sql.xview,
        )
        self.txt_sql.configure(yscrollcommand=scr_sql_y.set, xscrollcommand=scr_sql_x.set)

        # 下部ボタン・スクロールバーを先に pack して領域を確保し、残余領域へテキストエリアを拡張配置
        self.btn_run_query = ttk.Button(self.frm_sql, text="Run Query")
        self.btn_run_query.pack(side=tk.BOTTOM, anchor=tk.E, pady=5, padx=5)
        scr_sql_x.pack(side=tk.BOTTOM, fill=tk.X)
        scr_sql_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_sql.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 右下: 結果データグリッド
        self.frm_results = ttk.LabelFrame(self.pw_right, text="Query Results")
        self.pw_right.add(self.frm_results, weight=3)

        self.trv_results = ttk.Treeview(self.frm_results, show="headings", selectmode="extended")
        scr_results_y: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_results,
            orient=tk.VERTICAL,
            command=self.trv_results.yview,
        )
        scr_results_x: ttk.Scrollbar = ttk.Scrollbar(
            self.frm_results,
            orient=tk.HORIZONTAL,
            command=self.trv_results.xview,
        )
        self.trv_results.configure(yscrollcommand=scr_results_y.set, xscrollcommand=scr_results_x.set)

        scr_results_x.pack(side=tk.BOTTOM, fill=tk.X)
        scr_results_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.trv_results.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.mnu_results = tk.Menu(self.trv_results, tearoff=0)
        self.mnu_results.add_command(label="Insert New Row")

        # スキーマ・結果グリッド双方へ現在のカラーモードに応じた偶数/奇数行ストライプ配色タグを設定
        even_bg, odd_bg = fws_gui_util_style.get_treeview_stripe_colors()
        fg_color: str = fws_gui_util_style.get_status_fg_color()
        self.trv_schema.tag_configure("even", background=even_bg, foreground=fg_color)
        self.trv_schema.tag_configure("odd", background=odd_bg, foreground=fg_color)
        self.trv_results.tag_configure("even", background=even_bg, foreground=fg_color)
        self.trv_results.tag_configure("odd", background=odd_bg, foreground=fg_color)

    def _create_settings_tab_widgets(self) -> None:
        """
        Summary:
            設定タブ内のウィジェットを生成・配置します。
        Description:
            フォントサイズ入力欄およびダークモード有効化チェックボックスを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        lbl_font_size: ttk.Label = ttk.Label(self.frm_tab_settings, text="フォントサイズ:")
        lbl_font_size.pack(anchor=tk.W, pady=(0, 2))
        self.ent_font_size = ttk.Entry(self.frm_tab_settings)
        self.ent_font_size.pack(fill=tk.X, pady=(0, 10))

        self.var_dark_mode = tk.BooleanVar(value=False)
        self.chk_dark_mode = ttk.Checkbutton(
            self.frm_tab_settings,
            text="ダークモードを有効にする",
            variable=self.var_dark_mode,
        )
        self.chk_dark_mode.pack(anchor=tk.W, pady=(0, 10))
    #endregion

    #region Public Methods
    def create_inline_edit_popup(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        initial_text: str,
    ) -> tuple[ttk.Frame, fws_gui_wgt_text_scrolled.FwsTextScrolled]:
        """
        Summary:
            クエリ結果セル用のインライン編集ポップアップを生成・配置します。
        Description:
            trv_results 上の指定座標・サイズへ枠付きフレームとスクロール付きテキストエリアを配置し、
            初期テキスト設定・フォーカス付与・テーマ配色適用を行って返却します。
        Args:
            x: int - 配置先X座標。
            y: int - 配置先Y座標。
            width: int - ポップアップ幅。
            height: int - ポップアップ高さ。
            initial_text: str - 編集開始時に設定する初期文字列。
        Returns:
            tuple[ttk.Frame, fws_gui_wgt_text_scrolled.FwsTextScrolled] - 編集フレームとスクロールテキストのタプル。
        """
        frm_edit: ttk.Frame = ttk.Frame(self.trv_results, relief=tk.SOLID, borderwidth=1)
        frm_edit.place(x=x, y=y, width=width, height=height)

        # 複数行・インデントの視認性確保のため編集ポップアップは等幅フォント（Consolas）を使用
        font_size: int = int(self.app_font.cget("size"))
        txt_edit: fws_gui_wgt_text_scrolled.FwsTextScrolled = (
            fws_gui_wgt_text_scrolled.FwsTextScrolled(
                frm_edit,
                wrap=tk.NONE,
                font=("Consolas", font_size),
                undo=True,
            )
        )
        txt_edit.pack(fill=tk.BOTH, expand=True)

        # テーマ配色を適用してから初期値を挿入し、即座にキー入力できるようフォーカスを移す
        fws_gui_util_style.apply_widget_theme(frm_edit)

        txt_edit.insert("1.0", initial_text)
        txt_edit.focus_set()
        return (frm_edit, txt_edit)

    def show_tables_drop_indicator(self, y: int) -> None:
        """
        Summary:
            テーブル一覧ツリー上にD&Dドロップ位置インジケータを表示します。
        Description:
            現在のカラーモードに応じたアクセント色を背景色へ設定し、
            trv_tables 上の指定された Y 座標へ水平ラインを最前面配置します。
        Args:
            y: int - インジケータを表示する trv_tables 内の Y 座標。
        Returns:
            None - 戻り値なし。
        """
        accent_bg: str = (
            fws_gui_util_style.DARK_PALETTE["accent_bg"]
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE["accent_bg"]
        )
        self.frm_tables_drop_indicator.configure(background=accent_bg)
        self.frm_tables_drop_indicator.place(x=0, y=y, relwidth=1.0, height=3)
        self.frm_tables_drop_indicator.lift()

    def hide_tables_drop_indicator(self) -> None:
        """
        Summary:
            テーブル一覧ツリー上のD&Dドロップ位置インジケータを非表示にします。
        Description:
            place_forget によりドロップ位置インジケータの配置を解除します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_tables_drop_indicator.place_forget()
    #endregion
#endregion
