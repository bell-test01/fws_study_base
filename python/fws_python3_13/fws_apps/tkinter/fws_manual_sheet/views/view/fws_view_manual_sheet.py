"""
Summary:
    手順書シート管理アプリケーションのメイン画面ビューモジュール。
Description:
    Tkinter ルートウィンドウを継承し、最上部のウィンドウ制御バー（最前面固定・透過度調整）、
    ダークモード切替チェックボックス、原本・実行記録の2段手順書一覧ペイン、ヘッダ操作部、
    方眼紙グリッドコンポーネント、ワークフローキャンバスコンポーネント、およびメモ欄を統合したメイン画面 UI を提供します。
Attachment:
    なし
Version:
    0.11.0.0
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_apps.tkinter.fws_manual_sheet.constant import fws_const_manual_sheet
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_manual_sheet_grid,
)
from fws_apps.tkinter.fws_manual_sheet.views.view.component import (
    fws_view_component_workflow_canvas,
)
#endregion


#region classes
class FwsViewManualSheet(tk.Tk):
    """
    Summary:
        手順書シート管理画面のルートウィンドウビュークラス。
    Description:
        最上部のウィンドウ制御バー配置に加え、左右分割レイアウト、ダークモード切替、手順書検索・一覧表示、タイトル編集ヘッダ、
        方眼紙グリッドコンポーネント、およびワークフローキャンバスコンポーネントの配置・双方向連携・データ入出力を管理します。
    Example:
        fws_view_manual_sheet_obj = FwsViewManualSheet()
        # -> <FwsViewManualSheet window>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウおよび保持するウィジェット属性・コンポーネント属性を初期化します。
        Description:
            ウィンドウタイトル、既定サイズ、最小サイズ、グリッド伸縮設定を構成し、
            すべてのウィジェット属性、方眼紙グリッドおよびワークフローキャンバスコンポーネント属性を宣言します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj = FwsViewManualSheet()
            # -> <FwsViewManualSheet window>
        """
        super().__init__()
        self.title(f"{fws_const_manual_sheet.APP_NAME_JP} v{fws_const_manual_sheet.APP_VERSION}")
        self.geometry(
            f"{fws_const_manual_sheet.DEFAULT_WINDOW_WIDTH}x{fws_const_manual_sheet.DEFAULT_WINDOW_HEIGHT}"
        )
        self.minsize(fws_const_manual_sheet.MIN_WINDOW_WIDTH, fws_const_manual_sheet.MIN_WINDOW_HEIGHT)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.frm_window_control: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ最前面固定・透過度制御バー"""
        self.pwd_main: ttk.PanedWindow
        """ttk.PanedWindow - 左右ペイン分割コンテナ"""
        self.frm_left: ttk.Frame
        """ttk.Frame - 左側検索・一覧ペインフレーム"""
        self._var_dark_mode: tk.BooleanVar = tk.BooleanVar(self, value=False)
        """tk.BooleanVar - ダークモード有効状態フラグ"""
        self.chk_dark_mode: ttk.Checkbutton
        """ttk.Checkbutton - ダークモード切替チェックボックス"""
        self.ent_search: ttk.Entry
        """ttk.Entry - 検索キーワード入力欄"""
        self.lst_templates: tk.Listbox
        """tk.Listbox - 原本手順書一覧リストボックス"""
        self.scr_templates_y: ttk.Scrollbar
        """ttk.Scrollbar - 原本手順書一覧用縦スクロールバー"""
        self.lst_executions: tk.Listbox
        """tk.Listbox - 実行記録一覧リストボックス"""
        self.scr_executions_y: ttk.Scrollbar
        """ttk.Scrollbar - 実行記録一覧用縦スクロールバー"""
        self.btn_new_template: ttk.Button
        """ttk.Button - 新規原本作成ボタン"""
        self.btn_copy_execution: ttk.Button
        """ttk.Button - 実行コピー作成ボタン"""
        self.frm_right: ttk.Frame
        """ttk.Frame - 右側シート編集ペインフレーム"""
        self.frm_header: ttk.Frame
        """ttk.Frame - シートヘッダ操作フレーム"""
        self.ent_title: ttk.Entry
        """ttk.Entry - 手順書タイトル入力欄"""
        self.btn_save: ttk.Button
        """ttk.Button - 手順書保存ボタン"""
        self.btn_delete: ttk.Button
        """ttk.Button - 手順書削除ボタン"""
        self.pwd_right_body: ttk.PanedWindow
        """ttk.PanedWindow - エディタ領域とメモ欄の上下分割コンテナ"""
        self.pwd_editor: ttk.PanedWindow
        """ttk.PanedWindow - シート編集・ワークフロー図の左右分割コンテナ"""
        self.txt_memo: tk.Text
        """tk.Text - 手順書メモ入力エリア"""
        self.scr_memo_y: ttk.Scrollbar
        """ttk.Scrollbar - メモ入力エリア用縦スクロールバー"""
        self._fws_view_component_manual_sheet_grid_obj: (
            fws_view_component_manual_sheet_grid.FwsViewComponentManualSheetGrid
        )
        """fws_view_component_manual_sheet_grid.FwsViewComponentManualSheetGrid - 方眼紙シートグリッドコンポーネント"""
        self._fws_view_component_workflow_canvas_obj: (
            fws_view_component_workflow_canvas.FwsViewComponentWorkflowCanvas
        )
        """fws_view_component_workflow_canvas.FwsViewComponentWorkflowCanvas - ワークフロー図キャンバスコンポーネント"""
        self._workflow_block_ranges: dict[str, tuple[int, int]] = {}
        """dict[str, tuple[int, int]] - ワークフローノードIDと対応する論理行範囲（開始行, 終了行）の対応辞書"""
        self._is_syncing_workflow_selection: bool = False
        """bool - シート選択とワークフロー選択の双方向同期における再入防止フラグ"""
        self._cell_font: tuple[str, int] = ("Meiryo UI", 9)
        """tuple[str, int] - シート表示およびアプリ標準フォント"""
        self._workflow_node_width: int = 160
        """int - ワークフロー初期配置およびキャンバスに用いるノード幅（ピクセル）"""
        self._workflow_node_height: int = 56
        """int - ワークフロー初期配置計算に用いるノード高さ（ピクセル）"""
        self._workflow_grid_gap_y: int = 48
        """int - ワークフロー初期配置計算に用いるノード間縦ギャップ（ピクセル）"""
        self._workflow_margin_x: int = 40
        """int - ワークフロー初期配置計算に用いる左余白（ピクセル）"""
        self._workflow_margin_y: int = 30
        """int - ワークフロー初期配置計算に用いる上余白（ピクセル）"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            メイン画面の全ウィジェット配置、コンポーネント構築、およびスタイル適用を行います。
        Description:
            最上部にウィンドウ制御バー（最前面固定・透過度調整）を配置し、
            左右ペイン（ダークモード切替・検索・一覧とヘッダ・方眼紙グリッドコンポーネント）を構築して、
            初期カラーモード（ライトモード）を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.build_ui()
            # -> メイン画面UIが構築され初期描画される
        """
        self.frm_window_control = fws_gui_wgt_window_control_bar.FwsWindowControlBar(self)
        self.frm_window_control.grid(row=0, column=0, sticky=tk.EW, padx=8, pady=(8, 0))

        self.pwd_main = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.pwd_main.grid(row=1, column=0, sticky=tk.NSEW, padx=8, pady=(4, 8))

        self.frm_left = ttk.Frame(self.pwd_main, padding=8, style="Border.TFrame")
        self.frm_left.columnconfigure(0, weight=1)
        self.frm_left.rowconfigure(4, weight=1)
        self.frm_left.rowconfigure(7, weight=1)

        self.chk_dark_mode = ttk.Checkbutton(
            self.frm_left,
            text="ダークモード",
            variable=self._var_dark_mode,
        )
        self.chk_dark_mode.grid(row=0, column=0, sticky=tk.W, pady=(0, 6))

        lbl_search: ttk.Label = ttk.Label(self.frm_left, text="検索")
        lbl_search.grid(row=1, column=0, sticky=tk.W)
        self.ent_search = ttk.Entry(self.frm_left)
        self.ent_search.grid(row=2, column=0, sticky=tk.EW, pady=(2, 8))

        lbl_templates: ttk.Label = ttk.Label(self.frm_left, text="原本")
        lbl_templates.grid(row=3, column=0, sticky=tk.W)

        frm_templates: ttk.Frame = ttk.Frame(self.frm_left)
        frm_templates.grid(row=4, column=0, sticky=tk.NSEW, pady=(2, 8))
        frm_templates.columnconfigure(0, weight=1)
        frm_templates.rowconfigure(0, weight=1)

        # 右ペイン入力やセル編集中に左ペインの選択表示が解除されないよう exportselection=False を指定
        self.lst_templates = tk.Listbox(frm_templates, exportselection=False, width=30)
        self.lst_templates.grid(row=0, column=0, sticky=tk.NSEW)
        self.scr_templates_y = ttk.Scrollbar(
            frm_templates,
            orient=tk.VERTICAL,
            command=self.lst_templates.yview,
        )
        self.scr_templates_y.grid(row=0, column=1, sticky=tk.NS)
        self.lst_templates.configure(yscrollcommand=self.scr_templates_y.set)

        frm_left_buttons: ttk.Frame = ttk.Frame(self.frm_left)
        frm_left_buttons.grid(row=5, column=0, sticky=tk.EW, pady=(0, 8))
        frm_left_buttons.columnconfigure(0, weight=1)
        frm_left_buttons.columnconfigure(1, weight=1)

        self.btn_new_template = ttk.Button(frm_left_buttons, text="新規原本")
        self.btn_new_template.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))
        self.btn_copy_execution = ttk.Button(frm_left_buttons, text="実行コピー")
        self.btn_copy_execution.grid(row=0, column=1, sticky=tk.EW, padx=(4, 0))

        lbl_executions: ttk.Label = ttk.Label(self.frm_left, text="実行記録")
        lbl_executions.grid(row=6, column=0, sticky=tk.W)

        frm_executions: ttk.Frame = ttk.Frame(self.frm_left)
        frm_executions.grid(row=7, column=0, sticky=tk.NSEW, pady=(2, 0))
        frm_executions.columnconfigure(0, weight=1)
        frm_executions.rowconfigure(0, weight=1)

        self.lst_executions = tk.Listbox(frm_executions, exportselection=False, width=30)
        self.lst_executions.grid(row=0, column=0, sticky=tk.NSEW)
        self.scr_executions_y = ttk.Scrollbar(
            frm_executions,
            orient=tk.VERTICAL,
            command=self.lst_executions.yview,
        )
        self.scr_executions_y.grid(row=0, column=1, sticky=tk.NS)
        self.lst_executions.configure(yscrollcommand=self.scr_executions_y.set)

        self.frm_right = ttk.Frame(self.pwd_main, padding=8, style="Border.TFrame")
        self.frm_right.columnconfigure(0, weight=1)
        self.frm_right.rowconfigure(1, weight=1)

        self.frm_header = ttk.Frame(self.frm_right)
        self.frm_header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 8))
        self.frm_header.columnconfigure(1, weight=1)

        lbl_title: ttk.Label = ttk.Label(self.frm_header, text="タイトル")
        lbl_title.grid(row=0, column=0, sticky=tk.W)
        self.ent_title = ttk.Entry(self.frm_header, width=1)
        self.ent_title.grid(row=0, column=1, sticky=tk.EW, padx=(6, 8))
        self.btn_save = ttk.Button(self.frm_header, text="保存")
        self.btn_save.grid(row=0, column=2, sticky=tk.E, padx=(0, 4))
        self.btn_delete = ttk.Button(self.frm_header, text="削除")
        self.btn_delete.grid(row=0, column=3, sticky=tk.E)

        self.pwd_right_body = ttk.PanedWindow(self.frm_right, orient=tk.VERTICAL)
        self.pwd_right_body.grid(row=1, column=0, sticky=tk.NSEW)

        self.pwd_editor = ttk.PanedWindow(self.pwd_right_body, orient=tk.HORIZONTAL)

        self._fws_view_component_manual_sheet_grid_obj = (
            fws_view_component_manual_sheet_grid.FwsViewComponentManualSheetGrid(
                self.pwd_editor,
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
        self._fws_view_component_manual_sheet_grid_obj.build_ui()
        self.pwd_editor.add(self._fws_view_component_manual_sheet_grid_obj, weight=3)

        self._fws_view_component_workflow_canvas_obj = (
            fws_view_component_workflow_canvas.FwsViewComponentWorkflowCanvas(
                self.pwd_editor,
                node_width=self._workflow_node_width,
                node_height=self._workflow_node_height,
                grid_gap_y=self._workflow_grid_gap_y,
                margin_x=self._workflow_margin_x,
                margin_y=self._workflow_margin_y,
                canvas_font=self._cell_font,
            )
        )
        self._fws_view_component_workflow_canvas_obj.build_ui()
        self.pwd_editor.add(self._fws_view_component_workflow_canvas_obj, weight=2)
        self.pwd_right_body.add(self.pwd_editor, weight=4)

        frm_memo: ttk.Frame = ttk.Frame(self.pwd_right_body, padding=(0, 6, 0, 0))
        frm_memo.columnconfigure(0, weight=1)
        frm_memo.rowconfigure(1, weight=1)

        lbl_memo: ttk.Label = ttk.Label(frm_memo, text="メモ")
        lbl_memo.grid(row=0, column=0, sticky=tk.W)

        frm_memo_body: ttk.Frame = ttk.Frame(frm_memo)
        frm_memo_body.grid(row=1, column=0, sticky=tk.NSEW, pady=(2, 0))
        frm_memo_body.columnconfigure(0, weight=1)
        frm_memo_body.rowconfigure(0, weight=1)

        self.txt_memo = tk.Text(frm_memo_body, undo=True, wrap=tk.WORD, height=6)
        self.txt_memo.grid(row=0, column=0, sticky=tk.NSEW)
        self.scr_memo_y = ttk.Scrollbar(
            frm_memo_body,
            orient=tk.VERTICAL,
            command=self.txt_memo.yview,
        )
        self.scr_memo_y.grid(row=0, column=1, sticky=tk.NS)
        self.txt_memo.configure(yscrollcommand=self.scr_memo_y.set)
        self.pwd_right_body.add(frm_memo, weight=1)

        # シート編集・選択とワークフローキャンバスを仮想イベントのみで疎結合連携する
        self._fws_view_component_manual_sheet_grid_obj.bind(
            "<<SheetSelectionChanged>>",
            self._on_sheet_selection_changed,
        )
        self._fws_view_component_manual_sheet_grid_obj.bind(
            "<<SheetCellsChanged>>",
            self._on_sheet_cells_changed,
        )
        self._fws_view_component_manual_sheet_grid_obj.bind(
            "<<SheetRowShifted>>",
            self._on_sheet_row_shifted,
        )
        self._fws_view_component_workflow_canvas_obj.bind(
            "<<WorkflowNodeSelected>>",
            self._on_workflow_node_selected,
        )

        # 左ペインは一覧幅基準（weight=0）、右ペインのシート編集領域をウィンドウ伸縮の主体（weight=1）にする
        self.pwd_main.add(self.frm_left, weight=0)
        self.pwd_main.add(self.frm_right, weight=1)

        # apply_color_mode 内の再帰走査が子コンポーネントの refresh_theme() も一括実行する
        self.apply_color_mode(False)

    def get_dark_mode(self) -> bool:
        """
        Summary:
            現在のダークモード有効状態を取得します。
        Description:
            チェックボックスに紐付く BooleanVar の現在値を bool として返却します。
        Args:
            なし
        Returns:
            bool - ダークモードが有効な場合は True、ライトモードの場合は False。
        Example:
            is_dark = fws_view_manual_sheet_obj.get_dark_mode()
            # -> False
        """
        return bool(self._var_dark_mode.get())

    def apply_color_mode(self, is_dark: bool) -> None:
        """
        Summary:
            画面全体および子コンポーネントへ指定のカラーモードを即時適用します。
        Description:
            チェックボックスの状態変数を更新した上で、
            fws_gui_util_style.apply_color_mode() によりテーマ配色と各コンポーネントの refresh_theme() を適用します。
        Args:
            is_dark: bool - ダークモードを適用する場合は True、ライトモードの場合は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.apply_color_mode(True)
            # -> 全画面および子コンポーネントがダークモード配色へ切り替わる
        """
        self._var_dark_mode.set(is_dark)
        fws_gui_util_style.apply_color_mode(
            self,
            is_dark=is_dark,
            app_font=self._cell_font,
        )

    def set_manual_lists(
        self,
        templates: list[dict[str, Any]],
        executions: list[dict[str, Any]],
        selected_manual_id: str,
    ) -> None:
        """
        Summary:
            原本・実行記録の両リストボックスを更新し、対象IDの項目を選択状態にします。
        Description:
            各リストボックスをクリアしてタイトルのみを挿入し、
            selected_manual_id に一致する行を選択して表示範囲へスクロールします。
        Args:
            templates: list[dict[str, Any]] - 原本手順書サマリ辞書のリスト。
            executions: list[dict[str, Any]] - 実行記録サマリ辞書のリスト。
            selected_manual_id: str - 選択状態にする手順書ID（未選択時は空文字）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.set_manual_lists(templates, executions, "M20260101_0001")
            # -> 両リストボックスが更新され対象項目が選択される
        """
        self.lst_templates.delete(0, tk.END)
        for index, manual in enumerate(templates):
            self.lst_templates.insert(tk.END, str(manual["title"]))
            if str(manual["manual_id"]) == selected_manual_id:
                self.lst_templates.selection_set(index)
                self.lst_templates.see(index)

        self.lst_executions.delete(0, tk.END)
        for index, manual in enumerate(executions):
            self.lst_executions.insert(tk.END, str(manual["title"]))
            if str(manual["manual_id"]) == selected_manual_id:
                self.lst_executions.selection_set(index)
                self.lst_executions.see(index)

    def load_sheet(
        self,
        title: str,
        cells: dict[str, str],
        col_widths: dict[int, int],
        borders: dict[str, str],
        memo: str,
        workflow: dict[str, Any] | None,
        clear_history: bool,
    ) -> None:
        """
        Summary:
            手順書の内容をヘッダ・方眼紙グリッド・ワークフローキャンバス・メモ欄へ読み込みます。
        Description:
            タイトルとメモ本文を更新し、セルデータ・列幅マップ・罫線マップ・保存済みワークフロー情報を
            各コンポーネントへ反映します。履歴クリア時はメモの Undo 履歴と強調表示もリセットします。
        Args:
            title: str - 手順書タイトル。
            cells: dict[str, str] - セル座標キーと値の辞書。
            col_widths: dict[int, int] - 既定幅から変更された列インデックスと列幅（ピクセル）の辞書。
            borders: dict[str, str] - セル座標キー（R{row}C{col}）と罫線辺コード（trbl）の辞書。
            memo: str - 手順書メモ本文。
            workflow: dict[str, Any] | None - 保存済みワークフロー情報（未保存時は None）。
            clear_history: bool - Undo/Redo履歴・選択状態・行列数・スクロール位置をリセットする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.load_sheet("手順書A", {"R0C0": "開始"}, {0: 200}, {"R0C0": "trbl"}, "メモ", None, True)
            # -> ヘッダ・メモ・グリッド・ワークフローが更新される
        """
        self.ent_title.delete(0, tk.END)
        self.ent_title.insert(0, title)

        # Ctrl+S 保存直後など同内容再読込で txt_memo に不要な Undo 履歴が積まれないよう差分時のみ書換える
        if clear_history or self.txt_memo.get("1.0", "end-1c") != memo:
            self.txt_memo.delete("1.0", tk.END)
            self.txt_memo.insert("1.0", memo)
        if clear_history:
            self.txt_memo.edit_reset()

        self._fws_view_component_manual_sheet_grid_obj.set_cells(
            cells,
            col_widths,
            borders,
            clear_history,
        )
        self._sync_workflow_from_cells(
            cells,
            saved_workflow=workflow,
            preserve_selection=not clear_history,
        )
        if clear_history:
            self._fws_view_component_workflow_canvas_obj.select_node(None)

    def get_workflow(self) -> dict[str, Any] | None:
        """
        Summary:
            現在のワークフローレイアウトデータを取得します。
        Description:
            ノードが1件以上存在する場合はレイアウト辞書を返し、0件の場合は None を返却します。
        Args:
            なし
        Returns:
            dict[str, Any] | None - ワークフロー座標・エッジ辞書（0件時は None）。
        Example:
            workflow = fws_view_manual_sheet_obj.get_workflow()
            # -> {"nodes": {"0": {"x": 40, "y": 30}}, "edges": []}
        """
        layout: dict[str, Any] = self._fws_view_component_workflow_canvas_obj.get_layout_data()
        if not layout["nodes"]:
            return None
        return layout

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
        Example:
            title = fws_view_manual_sheet_obj.get_title()
            # -> "手順書A"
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
        Example:
            cells = fws_view_manual_sheet_obj.get_cells()
            # -> {"R0C0": "開始"}
        """
        return self._fws_view_component_manual_sheet_grid_obj.get_cells()

    def get_col_widths(self) -> dict[int, int]:
        """
        Summary:
            方眼紙グリッドコンポーネントから既定幅と異なる列幅の疎マップコピーを取得します。
        Description:
            コンポーネントの get_col_widths() へ委譲し、現在の列幅辞書コピーを返却します。
        Args:
            なし
        Returns:
            dict[int, int] - 列インデックスと列幅（ピクセル）の辞書。
        Example:
            col_widths = fws_view_manual_sheet_obj.get_col_widths()
            # -> {0: 200, 2: 80}
        """
        return self._fws_view_component_manual_sheet_grid_obj.get_col_widths()

    def get_borders(self) -> dict[str, str]:
        """
        Summary:
            方眼紙グリッドコンポーネントから現在設定されているセル罫線の疎マップコピーを取得します。
        Description:
            コンポーネントの get_borders() へ委譲し、現在の罫線辞書コピーを返却します。
        Args:
            なし
        Returns:
            dict[str, str] - セル座標キー（R{row}C{col}）と罫線辺コード（trbl）の辞書。
        Example:
            borders = fws_view_manual_sheet_obj.get_borders()
            # -> {"R0C0": "trbl", "R0C1": "b"}
        """
        return self._fws_view_component_manual_sheet_grid_obj.get_borders()

    def get_memo(self) -> str:
        """
        Summary:
            メモ入力欄の現在値をトリムせずに取得します。
        Description:
            tk.Text 末尾の自動付与改行のみを除いたテキスト全文を返却します。
        Args:
            なし
        Returns:
            str - 入力されているメモ本文。
        Example:
            memo = fws_view_manual_sheet_obj.get_memo()
            # -> "注意事項"
        """
        return self.txt_memo.get("1.0", "end-1c")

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
        Example:
            keyword = fws_view_manual_sheet_obj.get_search_keyword()
            # -> "点検"
        """
        return self.ent_search.get()

    def get_selected_template_index(self) -> int | None:
        """
        Summary:
            原本一覧リストボックスで選択中の行インデックスを取得します。
        Description:
            選択項目がある場合は先頭の 0 始まりインデックスを返し、未選択時は None を返却します。
        Args:
            なし
        Returns:
            int | None - 選択中の行インデックス（未選択時は None）。
        Example:
            index = fws_view_manual_sheet_obj.get_selected_template_index()
            # -> 0
        """
        selection: tuple[int, ...] = self.lst_templates.curselection()
        if not selection:
            return None
        return int(selection[0])

    def get_selected_execution_index(self) -> int | None:
        """
        Summary:
            実行記録一覧リストボックスで選択中の行インデックスを取得します。
        Description:
            選択項目がある場合は先頭の 0 始まりインデックスを返し、未選択時は None を返却します。
        Args:
            なし
        Returns:
            int | None - 選択中の行インデックス（未選択時は None）。
        Example:
            index = fws_view_manual_sheet_obj.get_selected_execution_index()
            # -> 0
        """
        selection: tuple[int, ...] = self.lst_executions.curselection()
        if not selection:
            return None
        return int(selection[0])

    def clear_template_selection(self) -> None:
        """
        Summary:
            原本一覧リストボックスの選択状態を解除します。
        Description:
            すべての行の選択をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.clear_template_selection()
            # -> 原本リストの選択状態が解除される
        """
        self.lst_templates.selection_clear(0, tk.END)

    def clear_execution_selection(self) -> None:
        """
        Summary:
            実行記録一覧リストボックスの選択状態を解除します。
        Description:
            すべての行の選択をクリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_manual_sheet_obj.clear_execution_selection()
            # -> 実行記録リストの選択状態が解除される
        """
        self.lst_executions.selection_clear(0, tk.END)
    #endregion

    #region Private Methods
    def _parse_cell_key(self, key: str) -> tuple[int, int] | None:
        """
        Summary:
            セル座標キー文字列（R{row}C{col}）を (row, col) タプルへ解析します。
        Description:
            不正形式のキーは None を返却します。
        Args:
            key: str - セル座標キー文字列。
        Returns:
            tuple[int, int] | None - 解析済みの (row, col)。不正形式時は None。
        """
        if not key.startswith("R") or "C" not in key:
            return None
        row_part, col_part = key[1:].split("C", 1)
        if not row_part.isdigit() or not col_part.isdigit():
            return None
        return (int(row_part), int(col_part))

    def _get_row_index(self, item: tuple[int, str]) -> int:
        """
        Summary:
            A列ブロックソート用に (row, text) タプルから行インデックスを取り出します。
        Description:
            無名 lambda を避けるためのソートキーヘルパーです。
        Args:
            item: tuple[int, str] - (行インデックス, セル文字列) タプル。
        Returns:
            int - 行インデックス。
        """
        return item[0]

    def _extract_workflow_blocks(self, cells: dict[str, str]) -> list[dict[str, Any]]:
        """
        Summary:
            セル辞書から A 列（col==0）を起点とするワークフローブロック一覧を抽出します。
        Description:
            A列の非空行を開始行順に並べ、各ブロックの終了行を次ブロック直前
            （末尾ブロックは最終非空行）として算出します。
        Args:
            cells: dict[str, str] - セル座標キーと値の辞書。
        Returns:
            list[dict[str, Any]] - id, label, start_row, end_row を持つブロック辞書のリスト。
        """
        col_a_entries: list[tuple[int, str]] = []
        max_populated_row: int = 0
        for key, value in cells.items():
            if not value:
                continue
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is None:
                continue
            row, col = parsed
            if row > max_populated_row:
                max_populated_row = row
            if col == 0:
                col_a_entries.append((row, value))

        col_a_entries.sort(key=self._get_row_index)
        blocks: list[dict[str, Any]] = []
        for idx, (start_row, label) in enumerate(col_a_entries):
            if idx + 1 < len(col_a_entries):
                end_row: int = col_a_entries[idx + 1][0] - 1
            else:
                end_row = max(start_row, max_populated_row)
            blocks.append({
                "id": str(start_row),
                "label": label,
                "start_row": start_row,
                "end_row": end_row,
            })
        return blocks

    def _find_workflow_node_for_row(self, row: int) -> str | None:
        """
        Summary:
            指定された論理行に対応するワークフローノードIDを検索します。
        Description:
            _workflow_block_ranges から start_row <= row を満たし、
            かつ開始行が最大のブロックのノードIDを返却します。
        Args:
            row: int - 検索対象の 0 始まり論理行インデックス。
        Returns:
            str | None - 該当するノードID。該当ブロックがない場合は None。
        """
        target_id: str | None = None
        best_start: int = -1
        for node_id, (start_row, _end_row) in self._workflow_block_ranges.items():
            if start_row <= row and start_row > best_start:
                best_start = start_row
                target_id = node_id
        return target_id

    def _apply_workflow_highlight(
        self,
        node_id: str | None,
        scroll_to_top: bool = False,
    ) -> None:
        """
        Summary:
            ワークフローノード選択状態とシートの行範囲ハイライトをペアで同期します。
        Description:
            有効なノードIDであればフロー側ノード選択とシート側ブロック行範囲強調を同時に適用し、
            無効または None の場合は双方の選択・強調表示を解除します。
        Args:
            node_id: str | None - 同期対象のワークフローノードID（解除時は None）。
            scroll_to_top: bool - シート側強調範囲の先頭行へスクロールする場合は True。
        Returns:
            None - 戻り値なし。
        """
        resolved_id: str | None = node_id if node_id in self._workflow_block_ranges else None
        self._fws_view_component_workflow_canvas_obj.select_node(resolved_id)
        row_range: tuple[int, int] | None = (
            self._workflow_block_ranges[resolved_id] if resolved_id is not None else None
        )
        self._fws_view_component_manual_sheet_grid_obj.set_highlighted_row_range(
            row_range,
            scroll_to_top=scroll_to_top,
        )

    def _sync_workflow_from_cells(
        self,
        cells: dict[str, str],
        saved_workflow: dict[str, Any] | None,
        preserve_selection: bool,
    ) -> None:
        """
        Summary:
            セル辞書から抽出した A 列ブロックとレイアウト情報を統合し、ワークフローキャンバスを更新します。
        Description:
            saved_workflow が None の場合は縦一列のノードのみを生成し（エッジは自動生成しない）、
            指定がある場合は既存ノード座標・手動エッジを維持しつつ新規ノード配置と消滅ノード除去を行います。
        Args:
            cells: dict[str, str] - セル座標キーと値の辞書。
            saved_workflow: dict[str, Any] | None - 既存または保存済みのワークフローレイアウト辞書。
            preserve_selection: bool - 更新前の選択ノードを維持する場合は True。
        Returns:
            None - 戻り値なし。
        """
        prev_selected: str | None = (
            self._fws_view_component_workflow_canvas_obj.get_selected_node_id()
        )
        blocks: list[dict[str, Any]] = self._extract_workflow_blocks(cells)
        self._workflow_block_ranges = {
            block["id"]: (block["start_row"], block["end_row"])
            for block in blocks
        }

        step_y: int = self._workflow_node_height + self._workflow_grid_gap_y
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []

        if saved_workflow is None:
            # 初回は縦一列のノードのみ生成し、接続線はユーザーの手動操作で作成させる
            for idx, block in enumerate(blocks):
                nodes.append({
                    "id": block["id"],
                    "label": block["label"],
                    "x": self._workflow_margin_x,
                    "y": self._workflow_margin_y + idx * step_y,
                })
        else:
            saved_nodes: dict[str, Any] = saved_workflow.get("nodes", {})
            edges = list(saved_workflow.get("edges", []))
            prev_node: dict[str, Any] | None = None
            for block in blocks:
                block_id: str = block["id"]
                if block_id in saved_nodes:
                    saved_pos: dict[str, Any] = saved_nodes[block_id]
                    node_x: int = int(saved_pos["x"])
                    node_y: int = int(saved_pos["y"])
                else:
                    # 新規追加されたA列ブロックは直前ノードの真下へノードのみ追加する
                    if prev_node is not None:
                        node_x = int(prev_node["x"])
                        node_y = int(prev_node["y"]) + step_y
                    else:
                        node_x = self._workflow_margin_x
                        node_y = self._workflow_margin_y

                current_node: dict[str, Any] = {
                    "id": block_id,
                    "label": block["label"],
                    "x": node_x,
                    "y": node_y,
                }
                nodes.append(current_node)
                prev_node = current_node

        self._fws_view_component_workflow_canvas_obj.set_graph(nodes, edges)

        if preserve_selection:
            selected_cell: tuple[int, int] | None = (
                self._fws_view_component_manual_sheet_grid_obj.get_selected_cell()
            )
            # シート上でセル選択中ならその行に対応するブロックを優先し、未選択時のみ直前選択ノードを維持する
            if selected_cell is not None:
                target_id: str | None = self._find_workflow_node_for_row(selected_cell[0])
            else:
                target_id = prev_selected
            # 既に再入防止フラグが立っている呼び出し元からも安全に復元できるよう元状態を退避する
            prev_syncing: bool = self._is_syncing_workflow_selection
            self._is_syncing_workflow_selection = True
            try:
                self._apply_workflow_highlight(target_id, scroll_to_top=False)
            finally:
                self._is_syncing_workflow_selection = prev_syncing

    def _shift_node_id(self, node_id: str, op: str, target_row: int) -> str | None:
        """
        Summary:
            行挿入・行削除のシフト情報に応じてノードID（論理行番号文字列）を変換します。
        Description:
            挿入時は基準行以降を +1 し、削除時は対象行を None（除去）・後続行を -1 します。
        Args:
            node_id: str - 変換対象のノードID（例: "0", "3"）。
            op: str - 操作種別（"insert" または "delete"）。
            target_row: int - 操作基準の論理行インデックス。
        Returns:
            str | None - シフト後ノードID。削除対象行または不正形式時は None。
        """
        if not node_id.isdigit():
            return None
        row: int = int(node_id)
        if op == "insert":
            return str(row + 1) if row >= target_row else node_id
        if row == target_row:
            return None
        return str(row - 1) if row > target_row else node_id

    def _on_sheet_cells_changed(self, _event: tk.Event) -> None:
        """
        Summary:
            セル値変更イベント受信時にワークフローノード・ラベル・削除連動を同期します。
        Description:
            現行レイアウト（座標・手動エッジ）を保持しつつセル辞書と再同期し、
            追加されたA列項目はノードのみ追加（自動接続なし）します。
        Args:
            _event: tk.Event - 仮想イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        cells: dict[str, str] = self._fws_view_component_manual_sheet_grid_obj.get_cells()
        current_layout: dict[str, Any] = (
            self._fws_view_component_workflow_canvas_obj.get_layout_data()
        )
        self._sync_workflow_from_cells(
            cells,
            saved_workflow=current_layout,
            preserve_selection=True,
        )

    def _on_sheet_row_shifted(self, _event: tk.Event) -> None:
        """
        Summary:
            行挿入・削除イベント受信時にワークフローのノードID・エッジ・選択状態をシフト追従させます。
        Description:
            現行レイアウト内の全ノードキーとエッジ参照を一括変換した上で再同期し、
            シフト後の選択ノードおよびシート強調範囲を更新します。
        Args:
            _event: tk.Event - 仮想イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        shift: tuple[str, int] | None = (
            self._fws_view_component_manual_sheet_grid_obj.get_last_row_shift()
        )
        if shift is None:
            return
        op, target_row = shift
        layout: dict[str, Any] = self._fws_view_component_workflow_canvas_obj.get_layout_data()
        prev_selected: str | None = (
            self._fws_view_component_workflow_canvas_obj.get_selected_node_id()
        )

        # ノード座標・エッジ端・選択中IDを行シフト後のID（論理行番号文字列）へ一括変換する
        shifted_nodes: dict[str, Any] = {}
        for node_id, pos in layout["nodes"].items():
            new_id: str | None = self._shift_node_id(node_id, op, target_row)
            if new_id is not None:
                shifted_nodes[new_id] = pos

        shifted_edges: list[dict[str, str]] = []
        for edge in layout["edges"]:
            new_from: str | None = self._shift_node_id(str(edge["from"]), op, target_row)
            new_to: str | None = self._shift_node_id(str(edge["to"]), op, target_row)
            if new_from is not None and new_to is not None:
                shifted_edge: dict[str, str] = {
                    "from": new_from,
                    "to": new_to,
                    "label": str(edge.get("label", "")),
                }
                if "from_port" in edge:
                    shifted_edge["from_port"] = str(edge["from_port"])
                if "to_port" in edge:
                    shifted_edge["to_port"] = str(edge["to_port"])
                shifted_edges.append(shifted_edge)

        shifted_selected: str | None = (
            self._shift_node_id(prev_selected, op, target_row)
            if prev_selected is not None
            else None
        )
        cells: dict[str, str] = self._fws_view_component_manual_sheet_grid_obj.get_cells()
        self._sync_workflow_from_cells(
            cells,
            saved_workflow={"nodes": shifted_nodes, "edges": shifted_edges},
            preserve_selection=False,
        )

        # 選択と強調行の再同期中に仮想イベントが連鎖発火するのを抑止する
        self._is_syncing_workflow_selection = True
        try:
            if shifted_selected is not None and shifted_selected in self._workflow_block_ranges:
                target_id: str | None = shifted_selected
            else:
                selected_cell: tuple[int, int] | None = (
                    self._fws_view_component_manual_sheet_grid_obj.get_selected_cell()
                )
                target_id = (
                    self._find_workflow_node_for_row(selected_cell[0])
                    if selected_cell is not None
                    else None
                )
            self._apply_workflow_highlight(target_id, scroll_to_top=False)
        finally:
            self._is_syncing_workflow_selection = False

    def _on_workflow_node_selected(self, _event: tk.Event) -> None:
        """
        Summary:
            ワークフローノード選択時に対応するシート行範囲を強調表示・スクロールします。
        Description:
            再入防止ガード下で、折り畳み状態を壊さずに該当ブロックの先頭行へスクロールします。
        Args:
            _event: tk.Event - 仮想イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_syncing_workflow_selection:
            return
        self._is_syncing_workflow_selection = True
        try:
            selected_id: str | None = (
                self._fws_view_component_workflow_canvas_obj.get_selected_node_id()
            )
            if selected_id is None or selected_id not in self._workflow_block_ranges:
                self._fws_view_component_manual_sheet_grid_obj.set_highlighted_row_range(None)
                return
            self._fws_view_component_manual_sheet_grid_obj.set_highlighted_row_range(
                self._workflow_block_ranges[selected_id],
                scroll_to_top=True,
            )
        finally:
            self._is_syncing_workflow_selection = False

    def _on_sheet_selection_changed(self, _event: tk.Event) -> None:
        """
        Summary:
            シートの選択セル変更時に対応するワークフローノードおよびシート行範囲ハイライトを同期します。
        Description:
            選択行以下の開始行を持つ最寄りの A 列ブロックを特定し、
            スクロール移動を伴わずにフロー選択とシート行範囲ハイライトをペアで更新します。
        Args:
            _event: tk.Event - 仮想イベントオブジェクト。
        Returns:
            None - 戻り値なし。
        """
        if self._is_syncing_workflow_selection:
            return
        self._is_syncing_workflow_selection = True
        try:
            selected_cell: tuple[int, int] | None = (
                self._fws_view_component_manual_sheet_grid_obj.get_selected_cell()
            )
            target_id: str | None = (
                self._find_workflow_node_for_row(selected_cell[0])
                if selected_cell is not None
                else None
            )
            # シート操作時に意図せずスクロール位置が変わらないよう scroll_to_top=False で同期する
            self._apply_workflow_highlight(target_id, scroll_to_top=False)
        finally:
            self._is_syncing_workflow_selection = False
    #endregion
#endregion
