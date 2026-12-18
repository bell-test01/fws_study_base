"""
Summary:
    手順書シート管理アプリケーションのメイン画面ビューモジュール。
Description:
    Tkinter ルートウィンドウを継承し、手順書一覧ペイン、ヘッダ操作部、
    および方眼紙グリッドコンポーネントを統合したメイン画面 UI を提供します。
Attachment:
    なし
Version:
    0.3.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style

from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_grid,
)
#endregion


#region classes
class FwsViewManualSheet(tk.Tk):
    """
    Summary:
        手順書シート管理画面のルートウィンドウビュークラス。
    Description:
        左右分割レイアウト、手順書検索・一覧表示、タイトル編集ヘッダ、
        および方眼紙グリッドコンポーネントの配置とデータ入出力を管理します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウおよび保持するウィジェット属性・コンポーネント属性を初期化します。
        Description:
            ウィンドウタイトル、既定サイズ、最小サイズ、グリッド伸縮設定を構成し、
            すべてのウィジェット属性および方眼紙グリッドコンポーネント属性を宣言します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        super().__init__()
        self.title(f"{fws_const_manual_sheet.APP_NAME_JP} v{fws_const_manual_sheet.APP_VERSION}")
        self.geometry(
            f"{fws_const_manual_sheet.DEFAULT_WINDOW_WIDTH}x{fws_const_manual_sheet.DEFAULT_WINDOW_HEIGHT}"
        )
        self.minsize(fws_const_manual_sheet.MIN_WINDOW_WIDTH, fws_const_manual_sheet.MIN_WINDOW_HEIGHT)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.pwd_main: ttk.PanedWindow
        """ttk.PanedWindow - 左右ペイン分割コンテナ"""
        self.frm_left: ttk.Frame
        """ttk.Frame - 左側検索・一覧ペインフレーム"""
        self.ent_search: ttk.Entry
        """ttk.Entry - 検索キーワード入力欄"""
        self.cmb_sheet_type: ttk.Combobox
        """ttk.Combobox - シート種別フィルタ選択コンボボックス"""
        self.lst_manuals: tk.Listbox
        """tk.Listbox - 手順書一覧リストボックス"""
        self.scr_manuals_y: ttk.Scrollbar
        """ttk.Scrollbar - 手順書一覧用縦スクロールバー"""
        self.btn_new_template: ttk.Button
        """ttk.Button - 新規原本作成ボタン"""
        self.btn_copy_execution: ttk.Button
        """ttk.Button - 実行コピー作成ボタン"""
        self.frm_right: ttk.Frame
        """ttk.Frame - 右側シート編集ペインフレーム"""
        self.frm_header: ttk.Frame
        """ttk.Frame - シートヘッダ操作フレーム"""
        self.lbl_sheet_meta: ttk.Label
        """ttk.Label - シート種別・リビジョン表示ラベル"""
        self.ent_title: ttk.Entry
        """ttk.Entry - 手順書タイトル入力欄"""
        self.btn_save: ttk.Button
        """ttk.Button - 手順書保存ボタン"""
        self.btn_delete: ttk.Button
        """ttk.Button - 手順書削除ボタン"""
        self._fws_view_component_manual_sheet_grid_obj: (
            fws_view_component_manual_sheet_grid.FwsViewComponentManualSheetGrid
        )
        """fws_view_component_manual_sheet_grid.FwsViewComponentManualSheetGrid - 方眼紙シートグリッドコンポーネント"""
        self._cell_font: tuple[str, int] = ("Meiryo UI", 9)
        """tuple[str, int] - シート表示およびアプリ標準フォント"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            メイン画面の全ウィジェット配置、コンポーネント構築、およびスタイル適用を行います。
        Description:
            左右ペイン（検索・一覧とヘッダ・方眼紙グリッドコンポーネント）を構築し、
            ライトモードテーマ適用後に方眼紙グリッドを再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.pwd_main = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.pwd_main.grid(row=0, column=0, sticky=tk.NSEW, padx=8, pady=8)

        self.frm_left = ttk.Frame(self.pwd_main, padding=8, style="Border.TFrame")
        self.frm_left.columnconfigure(0, weight=1)
        self.frm_left.rowconfigure(4, weight=1)

        lbl_search: ttk.Label = ttk.Label(self.frm_left, text="検索")
        lbl_search.grid(row=0, column=0, sticky=tk.W)
        self.ent_search = ttk.Entry(self.frm_left)
        self.ent_search.grid(row=1, column=0, sticky=tk.EW, pady=(2, 8))

        lbl_type: ttk.Label = ttk.Label(self.frm_left, text="種別")
        lbl_type.grid(row=2, column=0, sticky=tk.W)
        self.cmb_sheet_type = ttk.Combobox(
            self.frm_left,
            state="readonly",
            values=list(fws_const_manual_sheet.SHEET_TYPE_LABELS.values()),
        )
        self.cmb_sheet_type.set(
            fws_const_manual_sheet.SHEET_TYPE_LABELS[fws_const_manual_sheet.SHEET_TYPE_ALL]
        )
        self.cmb_sheet_type.grid(row=3, column=0, sticky=tk.EW, pady=(2, 8))

        frm_list: ttk.Frame = ttk.Frame(self.frm_left)
        frm_list.grid(row=4, column=0, sticky=tk.NSEW, pady=(0, 8))
        frm_list.columnconfigure(0, weight=1)
        frm_list.rowconfigure(0, weight=1)

        # 右ペイン入力やセル編集中に左ペインの選択表示が解除されないよう exportselection=False を指定
        self.lst_manuals = tk.Listbox(frm_list, exportselection=False, width=30)
        self.lst_manuals.grid(row=0, column=0, sticky=tk.NSEW)
        self.scr_manuals_y = ttk.Scrollbar(
            frm_list,
            orient=tk.VERTICAL,
            command=self.lst_manuals.yview,
        )
        self.scr_manuals_y.grid(row=0, column=1, sticky=tk.NS)
        self.lst_manuals.configure(yscrollcommand=self.scr_manuals_y.set)

        frm_left_buttons: ttk.Frame = ttk.Frame(self.frm_left)
        frm_left_buttons.grid(row=5, column=0, sticky=tk.EW)
        frm_left_buttons.columnconfigure(0, weight=1)
        frm_left_buttons.columnconfigure(1, weight=1)

        self.btn_new_template = ttk.Button(frm_left_buttons, text="新規原本")
        self.btn_new_template.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))
        self.btn_copy_execution = ttk.Button(frm_left_buttons, text="実行コピー")
        self.btn_copy_execution.grid(row=0, column=1, sticky=tk.EW, padx=(4, 0))

        self.frm_right = ttk.Frame(self.pwd_main, padding=8, style="Border.TFrame")
        self.frm_right.columnconfigure(0, weight=1)
        self.frm_right.rowconfigure(1, weight=1)

        self.frm_header = ttk.Frame(self.frm_right)
        self.frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 8))
        self.frm_header.columnconfigure(2, weight=1)

        self.lbl_sheet_meta = ttk.Label(self.frm_header, text="[原本] 新規")
        self.lbl_sheet_meta.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        lbl_title: ttk.Label = ttk.Label(self.frm_header, text="タイトル")
        lbl_title.grid(row=0, column=1, sticky=tk.W)
        self.ent_title = ttk.Entry(self.frm_header, width=1)
        self.ent_title.grid(row=0, column=2, sticky=tk.EW, padx=(6, 8))
        self.btn_save = ttk.Button(self.frm_header, text="保存")
        self.btn_save.grid(row=0, column=3, sticky=tk.E, padx=(0, 4))
        self.btn_delete = ttk.Button(self.frm_header, text="削除")
        self.btn_delete.grid(row=0, column=4, sticky=tk.E)

        self._fws_view_component_manual_sheet_grid_obj = (
            fws_view_component_manual_sheet_grid.FwsViewComponentManualSheetGrid(
                self.frm_right,
                default_row_count=fws_const_manual_sheet.DEFAULT_ROW_COUNT,
                default_col_count=fws_const_manual_sheet.DEFAULT_COL_COUNT,
                row_header_width=fws_const_manual_sheet.ROW_HEADER_WIDTH,
                col_header_height=fws_const_manual_sheet.COL_HEADER_HEIGHT,
                cell_width=fws_const_manual_sheet.DEFAULT_CELL_WIDTH,
                min_cell_width=fws_const_manual_sheet.MIN_CELL_WIDTH,
                cell_height=fws_const_manual_sheet.DEFAULT_CELL_HEIGHT,
                max_undo_history=fws_const_manual_sheet.MAX_UNDO_HISTORY,
                enable_indent_lock=True,
                cell_font=self._cell_font,
            )
        )
        self._fws_view_component_manual_sheet_grid_obj.grid(row=1, column=0, sticky=tk.NSEW)
        self._fws_view_component_manual_sheet_grid_obj.build_ui()

        # 左ペインは一覧幅基準（weight=0）、右ペインのシート編集領域をウィンドウ伸縮の主体（weight=1）にする
        self.pwd_main.add(self.frm_left, weight=0)
        self.pwd_main.add(self.frm_right, weight=1)

        # clam テーマ・標準フォントを先に確定させ、その配色パレットで初期方眼紙を描画する
        fws_gui_util_style.apply_color_mode(self, is_dark=False, app_font=self._cell_font)
        self._fws_view_component_manual_sheet_grid_obj.redraw_sheet()

    def set_manual_list(self, manuals: list[dict[str, Any]], selected_manual_id: str) -> None:
        """
        Summary:
            手順書一覧リストボックスの内容を更新し、対象項目を選択状態にします。
        Description:
            渡された手順書サマリリストをフォーマットしてリストボックスへ反映し、
            selected_manual_id に一致する行があれば選択して表示範囲へスクロールします。
        Args:
            manuals: list[dict[str, Any]] - 手順書サマリ辞書のリスト。
            selected_manual_id: str - 選択状態にする手順書ID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        """
        self.lst_manuals.delete(0, tk.END)
        for index, manual in enumerate(manuals):
            type_label: str = fws_const_manual_sheet.SHEET_TYPE_LABELS.get(
                str(manual["sheet_type"]),
                str(manual["sheet_type"]),
            )
            display_text: str = f"[{type_label}] {manual['title']} (rev.{manual['revision']})"
            self.lst_manuals.insert(tk.END, display_text)
            if str(manual["manual_id"]) == selected_manual_id:
                self.lst_manuals.selection_set(index)
                self.lst_manuals.see(index)

    def load_sheet(
        self,
        title: str,
        sheet_type: str,
        revision: int,
        cells: dict[str, str],
        clear_history: bool,
    ) -> None:
        """
        Summary:
            手順書の内容をヘッダおよび方眼紙グリッドコンポーネントへ読み込みます。
        Description:
            タイトル、種別・リビジョン表示を更新し、方眼紙グリッドコンポーネントへ
            セルデータおよび履歴クリア有無を渡して表示を更新します。
        Args:
            title: str - 手順書タイトル。
            sheet_type: str - シート種別コード（TEMPLATE / EXECUTION）。
            revision: int - リビジョン番号（新規時は 0）。
            cells: dict[str, str] - セル座標キーと値の辞書。
            clear_history: bool - Undo/Redo履歴・選択状態・行列数・列幅をリセットする場合は True。
        Returns:
            None - 戻り値なし。
        """
        self.ent_title.delete(0, tk.END)
        self.ent_title.insert(0, title)

        type_label: str = fws_const_manual_sheet.SHEET_TYPE_LABELS.get(sheet_type, sheet_type)
        meta_text: str = f"[{type_label}] rev.{revision}" if revision > 0 else f"[{type_label}] 新規"
        self.lbl_sheet_meta.configure(text=meta_text)

        self._fws_view_component_manual_sheet_grid_obj.set_cells(cells, clear_history)

    def get_title(self) -> str:
        """
        Summary:
            タイトル入力欄の現在値を取得します。
        Description:
            右ペインヘッダの手順書タイトル入力文字列を返却します。
        Args:
            なし
        Returns:
            str - 入力されているタイトル文字列。
        """
        return self.ent_title.get()

    def get_cells(self) -> dict[str, str]:
        """
        Summary:
            方眼紙グリッドコンポーネントから確定済みのセル辞書コピーを取得します。
        Description:
            コンポーネント側の未確定セル編集を確定させた上で、保持中のセルデータ辞書を取得します。
        Args:
            なし
        Returns:
            dict[str, str] - セル座標キーと文字列値の辞書。
        """
        return self._fws_view_component_manual_sheet_grid_obj.get_cells()

    def get_search_keyword(self) -> str:
        """
        Summary:
            検索キーワード入力欄の現在値を取得します。
        Description:
            左ペインの検索入力欄に入力された文字列を返却します。
        Args:
            なし
        Returns:
            str - 検索キーワード文字列。
        """
        return self.ent_search.get()

    def get_selected_sheet_type(self) -> str:
        """
        Summary:
            種別フィルタコンボボックスの選択値を種別コードで取得します。
        Description:
            表示用ラベルを定数定義の種別コード（ALL / TEMPLATE / EXECUTION）へ逆引きして返却します。
        Args:
            なし
        Returns:
            str - 選択されているシート種別コード。
        """
        selected_label: str = self.cmb_sheet_type.get()
        for code, label in fws_const_manual_sheet.SHEET_TYPE_LABELS.items():
            if label == selected_label:
                return code
        return fws_const_manual_sheet.SHEET_TYPE_ALL

    def get_selected_manual_index(self) -> int | None:
        """
        Summary:
            手順書一覧リストボックスで選択中の行インデックスを取得します。
        Description:
            選択項目がある場合は先頭の 0 始まりインデックスを返し、未選択時は None を返却します。
        Args:
            なし
        Returns:
            int | None - 選択中の行インデックス（未選択時は None）。
        """
        selection: tuple[int, ...] = self.lst_manuals.curselection()
        if not selection:
            return None
        return int(selection[0])
    #endregion
#endregion
