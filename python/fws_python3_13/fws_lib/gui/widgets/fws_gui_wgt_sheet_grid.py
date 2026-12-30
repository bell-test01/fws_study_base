"""
Summary:
    方眼紙グリッドUIコンポーネントモジュール。
Description:
    4領域固定ヘッダ（コーナー・列ヘッダ・行ヘッダ・データ本体）の tk.Canvas と
    単一セル重ね合わせ ttk.Entry を用いた汎用方眼紙シートの描画、スクロール同期、
    列幅のドラッグ変更、Excel 準拠 2 モード操作、矩形範囲選択、選択範囲の一括消去、
    TSV 範囲コピー・カット＆ペースト、現在日付・時刻ショートカット入力、セル罫線設定、Undo / Redo、
    インデント左側セルロック、行の挿入・削除、およびインデント階層に基づく行折り畳み・一括開閉機能を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
import bisect
import csv
from datetime import datetime
from functools import partial
import io
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_window
#endregion


#region classes
class FwsSheetGrid(ttk.Frame):
    """
    Summary:
        汎用方眼紙グリッド UI コンポーネントクラス。
    Description:
        4領域固定ヘッダ付き方眼紙グリッドの描画・スクロール同期・列幅ドラッグ変更・
        セル編集・キーボード移動・矩形範囲選択・選択範囲の一括消去・TSV 範囲コピー＆ペースト・
        セル罫線設定・Undo / Redo・インデントロック・右クリック行操作・インデント階層に基づく行折り畳み・一括開閉を自律カプセル化して提供します。
    Example:
        fws_sheet_grid_obj = FwsSheetGrid(parent)
        # -> <FwsSheetGrid widget>
    """

    EVENT_CVS_SHEET_SELECT: str = "cvs_sheet_select"
    """str - 選択セル変化時に発火するカスタムイベント識別名"""
    EVENT_CVS_SHEET_CELLS_CHANGE: str = "cvs_sheet_cells_change"
    """str - セル値変化時に発火するカスタムイベント識別名"""
    EVENT_CVS_SHEET_ROW_CHANGE: str = "cvs_sheet_row_change"
    """str - 行挿入・削除確定時に発火するカスタムイベント識別名"""
    _RESIZE_HANDLE_MARGIN: int = 5
    """int - 列ヘッダ境界のリサイズ当たり判定幅（左右各ピクセル）"""
    _PASTE_NEWLINE_REPLACEMENT: str = " "
    """str - TSV貼り付け時にセル内改行を置換する文字列"""
    _FOLD_TOGGLE_WIDTH: int = 18
    """int - 行ヘッダ右端の折り畳みトグル記号配置幅（ピクセル）"""
    _BORDER_SIDES_ORDER: tuple[str, ...] = ("t", "r", "b", "l")
    """tuple[str, ...] - セル罫線辺コードの正規化順序（上・右・下・左）"""

    #region Constructor
    def __init__(
        self,
        parent: tk.Misc,
        default_row_count: int = 40,
        default_col_count: int = 20,
        row_header_width: int = 58,
        col_header_height: int = 24,
        cell_width: int = 140,
        min_cell_width: int = 30,
        cell_height: int = 28,
        max_undo_history: int = 50,
        enable_indent_lock: bool = False,
        cell_font: tuple[str, int] = ("Meiryo UI", 9),
        event_scope: str = "",
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            方眼紙グリッドの設定値、ウィジェット属性、および内部状態属性を初期化します。
        Description:
            フレームの伸縮設定を構成し、グリッド寸法・Undo上限・インデントロック設定・
            フォント・4領域キャンバス関連ウィジェットおよび状態管理属性をすべて初期化し、
            レイアウト構築・イベント接続・テーマ適用まで完結させます。
        Args:
            parent: tk.Misc - 親ウィジェット。
            default_row_count: int - シートの既定行数。
            default_col_count: int - シートの既定列数。
            row_header_width: int - 行番号ヘッダ列の幅（ピクセル）。
            col_header_height: int - 列ヘッダ行の高さ（ピクセル）。
            cell_width: int - セルの標準幅（ピクセル）。
            min_cell_width: int - セルの最小幅（ピクセル）。
            cell_height: int - セルの標準高さ（ピクセル）。
            max_undo_history: int - Undo / Redo 履歴保持上限件数。
            enable_indent_lock: bool - インデント左側セルロック機能の有効フラグ。
            cell_font: tuple[str, int] - セル表示フォント。
            event_scope: str - 同一ウィンドウ上で複数配置する際のイベント識別スコープ名。既定値は空文字。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        Example:
            fws_sheet_grid_obj = FwsSheetGrid(parent, default_row_count=40)
            # -> <FwsSheetGrid widget>
        """
        super().__init__(parent, **kwargs)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        self._default_row_count: int = default_row_count
        """int - シートの既定行数"""
        self._default_col_count: int = default_col_count
        """int - シートの既定列数"""
        self._row_header_width: int = row_header_width
        """int - 行番号ヘッダ列の幅（ピクセル）"""
        self._col_header_height: int = col_header_height
        """int - 列ヘッダ行の高さ（ピクセル）"""
        self._cell_width: int = cell_width
        """int - セルの標準幅（ピクセル）"""
        self._min_cell_width: int = min_cell_width
        """int - セルの最小幅（ピクセル）"""
        self._cell_height: int = cell_height
        """int - セルの標準高さ（ピクセル）"""
        self._max_undo_history: int = max_undo_history
        """int - Undo / Redo 履歴保持上限件数"""
        self._enable_indent_lock: bool = enable_indent_lock
        """bool - 最左非空セルより左側セルのロック制御有効フラグ"""
        self._cell_font: tuple[str, int] = cell_font
        """tuple[str, int] - セル表示フォント"""
        self._event_scope: str = event_scope
        """str - イベント送出時に付与する識別スコープ名"""

        self.cvs_corner: tk.Canvas
        """tk.Canvas - 左上コーナー描画キャンバス"""
        self.cvs_col_header: tk.Canvas
        """tk.Canvas - 固定列ヘッダ描画キャンバス"""
        self.cvs_row_header: tk.Canvas
        """tk.Canvas - 固定行ヘッダ描画キャンバス"""
        self.cvs_sheet: tk.Canvas
        """tk.Canvas - 方眼紙データ本体描画キャンバス"""
        self.scr_sheet_y: ttk.Scrollbar
        """ttk.Scrollbar - 方眼紙シート用縦スクロールバー"""
        self.scr_sheet_x: ttk.Scrollbar
        """ttk.Scrollbar - 方眼紙シート用横スクロールバー"""
        self.mnu_sheet_row: tk.Menu
        """tk.Menu - 行操作用右クリックメニュー"""
        self.mnu_sheet_borders: tk.Menu
        """tk.Menu - セル罫線設定用サブメニュー"""
        self.ent_cell_editor: ttk.Entry | None = None
        """ttk.Entry | None - セル上へ重ね配置する単一セル入力ウィジェット"""

        self._cells: dict[str, str] = {}
        """dict[str, str] - セル座標キー（R{row}C{col}）とセル文字列の保持辞書"""
        self._col_widths: dict[int, int] = {}
        """dict[int, int] - 既定幅から変更された列インデックスと列幅（ピクセル）の保持辞書"""
        self._borders: dict[str, str] = {}
        """dict[str, str] - セル座標キー（R{row}C{col}）と罫線辺コード（trbl）の保持辞書"""
        self._row_count: int = default_row_count
        """int - 現在の方眼紙行数"""
        self._col_count: int = default_col_count
        """int - 現在の方眼紙列数"""
        self._selected_cell: tuple[int, int] | None = None
        """tuple[int, int] | None - 選択中セル座標（row, col）"""
        self._selection_end: tuple[int, int] | None = None
        """tuple[int, int] | None - 矩形選択の終端セル座標（row, col）。単一選択時は選択起点と同一"""
        self._is_dragging_selection: bool = False
        """bool - マウス左ドラッグによる矩形範囲選択中フラグ"""
        self._editing_cell: tuple[int, int] | None = None
        """tuple[int, int] | None - 編集中セル座標（row, col）"""
        self._editor_window_id: int | None = None
        """int | None - セル編集ウィジェットのキャンバスウィンドウID"""
        self._ime_caret_item_id: int
        """int - 日本語 IME 変換枠の位置追従用キャンバス不可視テキストアイテムID"""
        self._resizing_col: int | None = None
        """int | None - ドラッグリサイズ中の対象列インデックス"""
        self._resize_start_x_root: int = 0
        """int - 列幅ドラッグ開始時のスクリーンX座標"""
        self._resize_start_width: int = 0
        """int - 列幅ドラッグ開始時の対象列幅（ピクセル）"""
        self._undo_stack: list[tuple[dict[str, str], dict[str, str], tuple[int, int] | None]] = []
        """list[tuple[dict[str, str], dict[str, str], tuple[int, int] | None]] - Undo 用状態スナップショットスタック"""
        self._redo_stack: list[tuple[dict[str, str], dict[str, str], tuple[int, int] | None]] = []
        """list[tuple[dict[str, str], dict[str, str], tuple[int, int] | None]] - Redo 用状態スナップショットスタック"""
        self._collapsed_rows: set[int] = set()
        """set[int] - 折り畳み状態にある親行の 0 始まり論理行インデックス集合"""
        self._highlighted_row_range: tuple[int, int] | None = None
        """tuple[int, int] | None - 外部連携による強調表示対象の論理行範囲（開始行, 終了行）"""
        self._last_row_shift: tuple[str, int] | None = None
        """tuple[str, int] | None - 直前の行挿入・削除操作情報（("insert" | "delete", 基準論理行)）"""

        self._init_layout()
        self._bind_events()
        fws_gui_util_style.apply_widget_theme(self)

    def _init_layout(self) -> None:
        """
        Summary:
            4領域キャンバス、縦横スクロールバー、および右クリックメニューを構築します。
        Description:
            左上コーナー・固定列ヘッダ・固定行ヘッダ・データ本体の4キャンバスと
            双方向同期付きスクロールバーおよび右クリック行操作メニューを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 4領域（左上コーナー・列ヘッダ・行ヘッダ・本体）を bd=0 / highlightthickness=0 で1pxズレなく整列配置
        self.cvs_corner = tk.Canvas(
            self,
            width=self._row_header_width,
            height=self._col_header_height,
            highlightthickness=0,
            bd=0,
        )
        self.cvs_corner.grid(row=0, column=0, sticky=tk.NSEW)

        self.cvs_col_header = tk.Canvas(
            self,
            height=self._col_header_height,
            highlightthickness=0,
            bd=0,
        )
        self.cvs_col_header.grid(row=0, column=1, sticky=tk.EW)

        self.cvs_row_header = tk.Canvas(
            self,
            width=self._row_header_width,
            highlightthickness=0,
            bd=0,
        )
        self.cvs_row_header.grid(row=1, column=0, sticky=tk.NS)

        # insertwidth=0, insertofftime=0 によりキャンバス上の文字カーソル表示と点滅タイマーを無効化しつつ Tk 内部の IME キャレット位置を有効に保つ
        self.cvs_sheet = tk.Canvas(
            self,
            highlightthickness=0,
            bd=0,
            insertwidth=0,
            insertofftime=0,
        )
        self.cvs_sheet.grid(row=1, column=1, sticky=tk.NSEW)

        self.scr_sheet_y = ttk.Scrollbar(
            self,
            orient=tk.VERTICAL,
            command=self._on_yview_command,
        )
        self.scr_sheet_y.grid(row=1, column=2, sticky=tk.NS)

        self.scr_sheet_x = ttk.Scrollbar(
            self,
            orient=tk.HORIZONTAL,
            command=self._on_xview_command,
        )
        self.scr_sheet_x.grid(row=2, column=1, sticky=tk.EW)

        self.cvs_sheet.configure(
            yscrollcommand=self._on_sheet_yscroll,
            xscrollcommand=self._on_sheet_xscroll,
        )

        # redraw_sheet() の delete("sheet_content") で消去されない専用タグで IME 変換枠追従用テキストを生成する（cvs_sheet は X=0 が C0 左端）
        self._ime_caret_item_id = self.cvs_sheet.create_text(
            6,
            4,
            text="",
            anchor=tk.NW,
            font=self._cell_font,
            tags="ime_caret",
        )

        # 右クリックメニューを部品内へ内包し、親画面の apply_color_mode() 対象に含める
        self.mnu_sheet_row = tk.Menu(self.cvs_sheet, tearoff=0)
        self.mnu_sheet_borders = tk.Menu(self.mnu_sheet_row, tearoff=0)
        self.mnu_sheet_borders.add_command(
            label="格子",
            command=partial(self._apply_border_preset, "grid"),
        )
        self.mnu_sheet_borders.add_command(
            label="外枠",
            command=partial(self._apply_border_preset, "outer"),
        )
        self.mnu_sheet_borders.add_command(
            label="下罫線",
            command=partial(self._apply_border_preset, "bottom"),
        )
        self.mnu_sheet_borders.add_separator()
        self.mnu_sheet_borders.add_command(
            label="罫線なし (Ctrl+Shift+_)",
            command=partial(self._apply_border_preset, "none"),
        )
        self.mnu_sheet_row.add_command(
            label="上に行を挿入 (Ctrl+Alt+I)",
            command=self._insert_row_above_selected,
        )
        self.mnu_sheet_row.add_command(
            label="行を削除 (Ctrl+Alt+D)",
            command=self._delete_selected_row,
        )
        self.mnu_sheet_row.add_separator()
        self.mnu_sheet_row.add_cascade(
            label="罫線 (Ctrl+1)",
            menu=self.mnu_sheet_borders,
        )
        self.mnu_sheet_row.add_separator()
        self.mnu_sheet_row.add_command(
            label="すべて折り畳む",
            command=self._collapse_all_rows,
        )
        self.mnu_sheet_row.add_command(
            label="すべて展開",
            command=self._expand_all_rows,
        )

    def _bind_events(self) -> None:
        """
        Summary:
            キャンバスに対するマウス操作およびキーボードショートカットをバインドします。
        Description:
            クリック・ドラッグ範囲選択・ダブルクリック・右クリック・ホイールスクロールに加え、
            選択状態専用のセル移動・Shift範囲選択・編集開始・直接文字入力編集開始・
            範囲消去・コピー/カット/ペースト・日付/時刻入力・Undo/Redo・行挿入削除キーを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cvs_sheet.bind("<Button-1>", self._on_canvas_click)
        self.cvs_sheet.bind("<B1-Motion>", self._on_canvas_drag)
        self.cvs_sheet.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.cvs_sheet.bind("<Shift-Button-1>", self._on_canvas_shift_click)
        self.cvs_sheet.bind("<Double-Button-1>", self._on_canvas_double_click)
        self.cvs_sheet.bind("<Button-3>", self._on_canvas_right_click)
        self.cvs_sheet.bind("<MouseWheel>", self._on_canvas_mouse_wheel)
        self.cvs_sheet.bind("<Shift-MouseWheel>", self._on_canvas_shift_mouse_wheel)

        # 選択状態でのセル移動・範囲選択・編集開始・消去・コピー/カット/ペースト・日付/時刻入力・Undo/Redo（OS標準操作の特例として Ctrl+C/X/V/Z/Y 等を割当）
        self.cvs_sheet.bind("<Up>", partial(self._on_canvas_move_key, d_row=-1, d_col=0))
        self.cvs_sheet.bind("<Down>", partial(self._on_canvas_move_key, d_row=1, d_col=0))
        self.cvs_sheet.bind("<Left>", partial(self._on_canvas_move_key, d_row=0, d_col=-1))
        self.cvs_sheet.bind("<Right>", partial(self._on_canvas_move_key, d_row=0, d_col=1))
        self.cvs_sheet.bind("<Shift-Up>", partial(self._on_canvas_shift_arrow, d_row=-1, d_col=0))
        self.cvs_sheet.bind("<Shift-Down>", partial(self._on_canvas_shift_arrow, d_row=1, d_col=0))
        self.cvs_sheet.bind("<Shift-Left>", partial(self._on_canvas_shift_arrow, d_row=0, d_col=-1))
        self.cvs_sheet.bind("<Shift-Right>", partial(self._on_canvas_shift_arrow, d_row=0, d_col=1))
        self.cvs_sheet.bind("<Return>", partial(self._on_canvas_move_key, d_row=1, d_col=0))
        self.cvs_sheet.bind("<Shift-Return>", partial(self._on_canvas_move_key, d_row=-1, d_col=0))
        self.cvs_sheet.bind("<Tab>", partial(self._on_canvas_move_key, d_row=0, d_col=1))
        self.cvs_sheet.bind("<Shift-Tab>", partial(self._on_canvas_move_key, d_row=0, d_col=-1))
        self.cvs_sheet.bind("<F2>", self._on_canvas_f2_key)
        self.cvs_sheet.bind("<Delete>", self._on_canvas_delete_key)
        self.cvs_sheet.bind("<BackSpace>", self._on_canvas_delete_key)
        self.cvs_sheet.bind("<Control-c>", self._on_canvas_copy_key)
        self.cvs_sheet.bind("<Control-C>", self._on_canvas_copy_key)
        self.cvs_sheet.bind("<Control-x>", self._on_canvas_cut_key)
        self.cvs_sheet.bind("<Control-X>", self._on_canvas_cut_key)
        self.cvs_sheet.bind("<Control-v>", self._on_canvas_paste_key)
        self.cvs_sheet.bind("<Control-V>", self._on_canvas_paste_key)
        self.cvs_sheet.bind("<Control-semicolon>", self._on_canvas_insert_date_key)
        self.cvs_sheet.bind("<Control-colon>", self._on_canvas_insert_time_key)
        self.cvs_sheet.bind("<Control-Key-1>", self._on_border_menu_key)
        self.cvs_sheet.bind("<Control-underscore>", self._on_border_clear_key)
        self.cvs_sheet.bind("<Control-Shift-underscore>", self._on_border_clear_key)
        self.cvs_sheet.bind("<Control-z>", self._on_canvas_undo_key)
        self.cvs_sheet.bind("<Control-y>", self._on_canvas_redo_key)

        # アプリ独自ショートカット規約に従い Control+Alt 同時押しで行挿入・削除をバインド
        self.cvs_sheet.bind("<Control-Alt-i>", self._on_canvas_insert_row_key)
        self.cvs_sheet.bind("<Control-Alt-d>", self._on_canvas_delete_row_key)

        # 個別キーバインド（矢印・F2・Delete・Ctrl+Z 等）より低優先のフォールバックとして直接文字入力を捕捉する
        self.cvs_sheet.bind("<KeyPress>", self._on_canvas_key_press)

        # 列ヘッダ・行ヘッダのイベント接続
        self.cvs_col_header.bind("<Motion>", self._on_col_header_motion)
        self.cvs_col_header.bind("<Leave>", self._on_col_header_leave)
        self.cvs_col_header.bind("<ButtonPress-1>", self._on_col_header_press)
        self.cvs_col_header.bind("<B1-Motion>", self._on_col_header_drag)
        self.cvs_col_header.bind("<ButtonRelease-1>", self._on_col_header_release)
        self.cvs_col_header.bind("<Shift-MouseWheel>", self._on_canvas_shift_mouse_wheel)

        self.cvs_row_header.bind("<Motion>", self._on_row_header_motion)
        self.cvs_row_header.bind("<Leave>", self._on_row_header_leave)
        self.cvs_row_header.bind("<Button-1>", self._on_row_header_click)
        self.cvs_row_header.bind("<Button-3>", self._on_row_header_right_click)
        self.cvs_row_header.bind("<MouseWheel>", self._on_canvas_mouse_wheel)
    #endregion

    #region Getter / Setter
    def set_cells(
        self,
        cells: dict[str, str],
        col_widths: dict[int, int],
        borders: dict[str, str],
        clear_history: bool,
    ) -> None:
        """
        Summary:
            セル辞書データ・列幅マップ・罫線マップをシートへ読み込み、必要に応じて履歴・選択状態・行列数・スクロール位置を初期化します。
        Description:
            編集中のセル入力を破棄した上で非空セル辞書・正規化済み列幅マップ・正規化済み罫線マップを保持し、
            clear_history が True の場合は左上セル (0, 0) を初期選択（フォーカスは奪わない）した上で
            Undo/Redo履歴・折り畳み状態・ハイライト行範囲・直近行シフト情報・行列数を初期値へ戻します。
            再拡張・再描画後、clear_history が True の場合はスクロール位置も左上 (0.0, 0.0) へ戻し、IME 位置を同期します。
        Args:
            cells: dict[str, str] - セル座標キー（R{row}C{col}）と文字列値の辞書。
            col_widths: dict[int, int] - 既定幅から変更された列インデックスと列幅（ピクセル）の辞書。
            borders: dict[str, str] - セル座標キー（R{row}C{col}）と罫線辺コード（trbl）の辞書。
            clear_history: bool - 履歴・選択状態・行列数・スクロール位置をリセットする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_sheet_grid_obj.set_cells({"R0C0": "手順1"}, {0: 200}, {"R0C0": "trbl"}, clear_history=True)
            # -> セルデータ・列幅・罫線が読み込まれ再描画される
        """
        self._discard_cell_edit()
        self._cells = {key: val for key, val in cells.items() if val}
        self._borders = self._normalize_borders(borders)
        if clear_history:
            # シート切替・新規作成時は左上 (0, 0) を初期選択する（一覧操作を妨げないようフォーカスは奪わない）
            self._selected_cell = (0, 0)
            self._selection_end = (0, 0)
            self._is_dragging_selection = False
            self._undo_stack.clear()
            self._redo_stack.clear()
            self._collapsed_rows.clear()
            self._highlighted_row_range = None
            self._last_row_shift = None
            self._row_count = self._default_row_count
            self._col_count = self._default_col_count

        normalized_col_widths: dict[int, int] = {}
        for col, width in col_widths.items():
            if col < 0:
                continue
            clamped_width: int = max(self._min_cell_width, width)
            if clamped_width != self._cell_width:
                normalized_col_widths[col] = clamped_width
        self._col_widths = normalized_col_widths

        self._expand_grid_for_cells()
        self._prune_collapsed_rows()
        self.redraw_sheet()
        if clear_history:
            self.cvs_sheet.xview_moveto(0.0)
            self.cvs_sheet.yview_moveto(0.0)
            self.cvs_col_header.xview_moveto(0.0)
            self.cvs_row_header.yview_moveto(0.0)
        self._sync_ime_caret()

    def get_cells(self) -> dict[str, str]:
        """
        Summary:
            編集中セルを確定した上で現在のセル辞書コピーを取得します。
        Description:
            未確定のセル入力がある場合は先に確定処理を実行し、保持中のセルデータ辞書を複製して返却します。
        Args:
            なし
        Returns:
            dict[str, str] - セル座標キーと文字列値の辞書。
        Example:
            cells = fws_sheet_grid_obj.get_cells()
            # -> {"R0C0": "手順1"}
        """
        self.commit_cell_edit()
        return dict(self._cells)

    def get_col_widths(self) -> dict[int, int]:
        """
        Summary:
            既定幅から変更された列幅の疎マップコピーを取得します。
        Description:
            保持中の列幅辞書を複製して返却し、外部からの直接変更を防ぎます。
        Args:
            なし
        Returns:
            dict[int, int] - 列インデックスと列幅（ピクセル）の辞書。
        Example:
            col_widths = fws_sheet_grid_obj.get_col_widths()
            # -> {0: 200, 2: 80}
        """
        return dict(self._col_widths)

    def get_borders(self) -> dict[str, str]:
        """
        Summary:
            現在設定されているセル罫線の疎マップコピーを取得します。
        Description:
            保持中の罫線辞書を複製して返却し、外部からの直接変更を防ぎます。
        Args:
            なし
        Returns:
            dict[str, str] - セル座標キー（R{row}C{col}）と罫線辺コード（trbl）の辞書。
        Example:
            borders = fws_sheet_grid_obj.get_borders()
            # -> {"R0C0": "trbl", "R0C1": "b"}
        """
        return dict(self._borders)

    def set_highlighted_row_range(
        self,
        row_range: tuple[int, int] | None,
        scroll_to_top: bool = False,
    ) -> None:
        """
        Summary:
            指定した論理行範囲を強調表示し、必要に応じて先頭行へスクロールします。
        Description:
            折り畳み状態を変更せずに強調範囲を更新して再描画し、
            scroll_to_top が True かつ範囲指定がある場合は対象先頭行を可視位置へ移動します。
        Args:
            row_range: tuple[int, int] | None - 強調する論理行範囲（開始行, 終了行）。解除時は None。
            scroll_to_top: bool - 強調範囲の先頭行へスクロールする場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_sheet_grid_obj.set_highlighted_row_range((0, 3), scroll_to_top=True)
            # -> 0〜3行目が強調表示され先頭行が可視位置へスクロールされる
        """
        if row_range == self._highlighted_row_range and not scroll_to_top:
            return
        self._highlighted_row_range = row_range
        self.redraw_sheet()
        if scroll_to_top and row_range is not None:
            self._ensure_cell_visible(row_range[0], 0)

    def get_last_row_shift(self) -> tuple[str, int] | None:
        """
        Summary:
            直前に実行された行挿入または行削除操作の情報を取得します。
        Description:
            cvs_sheet_row_change イベント受信側が操作種別と基準論理行を参照するために返却します。
        Args:
            なし
        Returns:
            tuple[str, int] | None - ("insert" | "delete", 基準論理行インデックス)。未発生時は None。
        Example:
            shift = fws_sheet_grid_obj.get_last_row_shift()
            # -> ("insert", 2)
        """
        return self._last_row_shift

    def get_selected_cell(self) -> tuple[int, int] | None:
        """
        Summary:
            現在選択中のセル座標（論理行, 列）を取得します。
        Description:
            セルが未選択の場合は None を返却します。
        Args:
            なし
        Returns:
            tuple[int, int] | None - 選択中セルの (row, col)。未選択時は None。
        Example:
            selected = fws_sheet_grid_obj.get_selected_cell()
            # -> (0, 0)
        """
        return self._selected_cell
    #endregion
    
    #region Public Methods
    def commit_cell_edit(self) -> None:
        """
        Summary:
            現在編集中のセル入力値を確定し、エディタを破棄してシートを再描画します。
        Description:
            再入防止のため先に編集中状態をクリアした上で入力値を取得し、
            変化がある場合のみ Undo スナップショットを積んで保存・自動拡張し、再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_sheet_grid_obj.commit_cell_edit()
            # -> 編集中セルの入力値が確定されエディタが閉じられる
        """
        if self._editing_cell is None or self.ent_cell_editor is None:
            return

        # editor.destroy() に伴う <FocusOut> 再入を防ぐため、先に編集中状態をクリアする
        row, col = self._editing_cell
        editor: ttk.Entry = self.ent_cell_editor
        window_id: int | None = self._editor_window_id
        self._editing_cell = None
        self.ent_cell_editor = None
        self._editor_window_id = None

        new_value: str = editor.get()
        key: str = f"R{row}C{col}"
        old_value: str = self._cells.get(key, "")
        has_changes: bool = new_value != old_value

        # 値に変化があった場合のみ変更前スナップショットを積んでセル辞書を更新する
        if has_changes:
            self._push_undo_snapshot()
            if new_value:
                self._cells[key] = new_value
                # 境界行・境界列への非空入力時は次の入力に備えて1行・1列先読み拡張する
                if row >= self._row_count - 1:
                    self._row_count = row + 2
                if col >= self._col_count - 1:
                    self._col_count = col + 2
            else:
                self._cells.pop(key, None)

        if window_id is not None:
            self.cvs_sheet.delete(window_id)
        editor.destroy()
        self._prune_collapsed_rows()
        self.redraw_sheet()
        if has_changes:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_CELLS_CHANGE, scope=self._event_scope)

    def redraw_sheet(self) -> None:
        """
        Summary:
            4領域キャンバス（コーナー・列ヘッダ・行ヘッダ・方眼紙本体）を再描画してスクロール同期します。
        Description:
            各キャンバスの既存描画アイテムを消去し、累積列X座標に基づいてコーナー枠・Excel風列ラベル・
            1始まり行番号・本体背景・インデントグレーアウト・複数選択背景・格子線・非空セル・選択外枠を描画し、
            IME追従アイテムおよび編集中Entryの最前面維持と全キャンバスのスクロール領域・位置同期を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_sheet_grid_obj.redraw_sheet()
            # -> 4領域キャンバスが最新状態で再描画される
        """
        self.cvs_corner.delete("sheet_content")
        self.cvs_col_header.delete("sheet_content")
        self.cvs_row_header.delete("sheet_content")
        self.cvs_sheet.delete("sheet_content")

        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE
            if fws_gui_util_style.is_dark_mode()
            else fws_gui_util_style.LIGHT_PALETTE
        )
        col_edges: list[int] = self._get_col_edges()
        row_min_cols: dict[int, int] = self._get_row_min_cols()
        fold_ranges: dict[int, int] = self._get_fold_ranges(row_min_cols)
        visible_rows: list[int] = self._get_visible_rows(fold_ranges)
        row_to_vis: dict[int, int] = {row: idx for idx, row in enumerate(visible_rows)}
        total_width: int = col_edges[-1]
        total_height: int = len(visible_rows) * self._cell_height
        rh_w: int = self._row_header_width
        ch_h: int = self._col_header_height
        cell_h: int = self._cell_height

        # 1. 左上コーナー描画
        self.cvs_corner.create_rectangle(
            0,
            0,
            rh_w,
            ch_h,
            fill=palette["panel_bg"],
            outline="",
            tags="sheet_content",
        )
        self.cvs_corner.create_line(
            rh_w - 1,
            0,
            rh_w - 1,
            ch_h,
            fill=palette["border"],
            tags="sheet_content",
        )
        self.cvs_corner.create_line(
            0,
            ch_h - 1,
            rh_w,
            ch_h - 1,
            fill=palette["border"],
            tags="sheet_content",
        )

        # 2. 列ヘッダ（Excel風ラベル A, B, C... と境界線）描画
        self.cvs_col_header.create_rectangle(
            0,
            0,
            total_width,
            ch_h,
            fill=palette["panel_bg"],
            outline="",
            tags="sheet_content",
        )
        for col in range(self._col_count):
            x0: int = col_edges[col]
            x1: int = col_edges[col + 1]
            self.cvs_col_header.create_line(
                x1,
                0,
                x1,
                ch_h,
                fill=palette["border"],
                tags="sheet_content",
            )
            self.cvs_col_header.create_text(
                (x0 + x1) // 2,
                ch_h // 2,
                text=self._format_col_label(col),
                fill=palette["muted_fg"],
                font=self._cell_font,
                tags="sheet_content",
            )
        self.cvs_col_header.create_line(
            0,
            ch_h - 1,
            total_width,
            ch_h - 1,
            fill=palette["border"],
            tags="sheet_content",
        )

        # 3. 行ヘッダ（1始まり論理行番号・折り畳みトグル記号・境界線）描画
        self.cvs_row_header.create_rectangle(
            0,
            0,
            rh_w,
            total_height,
            fill=palette["panel_bg"],
            outline="",
            tags="sheet_content",
        )
        for vis_idx, row in enumerate(visible_rows):
            y0: int = vis_idx * cell_h
            y1: int = y0 + cell_h
            # 外部連携の強調対象行は行ヘッダ左端に縦アクセントバーを描画する
            if (
                self._highlighted_row_range is not None
                and self._highlighted_row_range[0] <= row <= self._highlighted_row_range[1]
            ):
                self.cvs_row_header.create_rectangle(
                    0,
                    y0,
                    3,
                    y1,
                    fill=palette["accent_bg"],
                    outline="",
                    tags="sheet_content",
                )
            self.cvs_row_header.create_line(
                0,
                y1,
                rh_w,
                y1,
                fill=palette["border"],
                tags="sheet_content",
            )
            self.cvs_row_header.create_text(
                (rh_w - self._FOLD_TOGGLE_WIDTH) // 2,
                y0 + cell_h // 2,
                text=str(row + 1),
                fill=palette["muted_fg"],
                font=self._cell_font,
                tags="sheet_content",
            )
            if row in fold_ranges:
                is_collapsed: bool = row in self._collapsed_rows
                toggle_char: str = "▶" if is_collapsed else "▼"
                toggle_fill: str = palette["accent_bg"] if is_collapsed else palette["muted_fg"]
                self.cvs_row_header.create_text(
                    rh_w - self._FOLD_TOGGLE_WIDTH // 2 - 1,
                    y0 + cell_h // 2,
                    text=toggle_char,
                    fill=toggle_fill,
                    font=self._cell_font,
                    tags="sheet_content",
                )
        self.cvs_row_header.create_line(
            rh_w - 1,
            0,
            rh_w - 1,
            total_height,
            fill=palette["border"],
            tags="sheet_content",
        )

        # 4. データ本体（ベース背景 ➔ インデントロックグレーアウト ➔ 複数選択背景 ➔ 格子線 ➔ 非空セルクリップ背景＆セル値 ➔ 選択外枠）描画
        selection_bounds: tuple[int, int, int, int] | None = self._get_selection_bounds()
        is_multi_selected: bool = (
            selection_bounds is not None and self._selected_cell != self._selection_end
        )
        sel_vis_bounds: tuple[int, int] | None = None
        if selection_bounds is not None:
            sel_r0, sel_r1, sel_c0, sel_c1 = selection_bounds
            sel_vis_indices: list[int] = [
                row_to_vis[r]
                for r in range(sel_r0, sel_r1 + 1)
                if r in row_to_vis
            ]
            if sel_vis_indices:
                sel_vis_bounds = (sel_vis_indices[0], sel_vis_indices[-1])

        self.cvs_sheet.create_rectangle(
            0,
            0,
            total_width,
            total_height,
            fill=palette["input_bg"],
            outline="",
            tags="sheet_content",
        )
        # 外部連携の強調対象行背景はインデントロック背景より背面へ全幅描画する
        if self._highlighted_row_range is not None:
            hl_start, hl_end = self._highlighted_row_range
            for vis_idx, row in enumerate(visible_rows):
                if hl_start <= row <= hl_end:
                    hl_y0: int = vis_idx * cell_h
                    self.cvs_sheet.create_rectangle(
                        0,
                        hl_y0,
                        total_width,
                        hl_y0 + cell_h,
                        fill=palette["hover_bg"],
                        outline="",
                        tags="sheet_content",
                    )
        if self._enable_indent_lock:
            for row, min_col in row_min_cols.items():
                if min_col <= 0:
                    continue
                lock_vis_idx: int | None = row_to_vis.get(row)
                if lock_vis_idx is None:
                    continue
                lock_y0: int = lock_vis_idx * cell_h
                self.cvs_sheet.create_rectangle(
                    0,
                    lock_y0,
                    col_edges[min_col],
                    lock_y0 + cell_h,
                    fill=palette["disabled_bg"],
                    outline="",
                    tags="sheet_content",
                )

        # 複数セル選択時は格子線の背面に範囲全体のホバー背景を描画する
        if is_multi_selected and selection_bounds is not None and sel_vis_bounds is not None:
            _, _, sel_c0, sel_c1 = selection_bounds
            sel_vis_r0, sel_vis_r1 = sel_vis_bounds
            self.cvs_sheet.create_rectangle(
                col_edges[sel_c0],
                sel_vis_r0 * cell_h,
                col_edges[sel_c1 + 1],
                (sel_vis_r1 + 1) * cell_h,
                fill=palette["hover_bg"],
                outline="",
                tags="sheet_content",
            )

        # 縦横の格子線（左端 X=0・上端 Y=0 はヘッダ側境界線と接するため col>=1 / vis_idx>=1 を描画）
        for col in range(1, self._col_count + 1):
            x_pos: int = col_edges[col]
            self.cvs_sheet.create_line(
                x_pos,
                0,
                x_pos,
                total_height,
                fill=palette["border"],
                tags="sheet_content",
            )
        for vis_idx in range(1, len(visible_rows) + 1):
            y_pos: int = vis_idx * cell_h
            self.cvs_sheet.create_line(
                0,
                y_pos,
                total_width,
                y_pos,
                fill=palette["border"],
                tags="sheet_content",
            )

        # 左上から右下への座標ソート順で表示行の非空セルを描画
        sorted_cells: list[tuple[int, int, str]] = []
        for key, value in self._cells.items():
            if not value:
                continue
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is not None:
                sorted_cells.append((parsed[0], parsed[1], value))
        sorted_cells.sort()

        for row, col, value in sorted_cells:
            cell_vis_idx: int | None = row_to_vis.get(row)
            if cell_vis_idx is None:
                continue
            cell_x0: int = col_edges[col]
            cell_y0: int = cell_vis_idx * cell_h
            cell_x1: int = col_edges[col + 1]
            cell_y1: int = cell_y0 + cell_h
            # 複数選択範囲内または強調行内の非空セルは背景を白抜きにしないよう hover_bg でクリップする
            in_multi_selection: bool = (
                is_multi_selected
                and selection_bounds is not None
                and selection_bounds[0] <= row <= selection_bounds[1]
                and selection_bounds[2] <= col <= selection_bounds[3]
            )
            in_highlight_row: bool = (
                self._highlighted_row_range is not None
                and self._highlighted_row_range[0] <= row <= self._highlighted_row_range[1]
            )
            clip_fill: str = (
                palette["hover_bg"]
                if (in_multi_selection or in_highlight_row)
                else palette["input_bg"]
            )
            # 空セル上へは文字をはみ出し表示しつつ、右隣が非空セルならその背景矩形で自然にクリップする
            self.cvs_sheet.create_rectangle(
                cell_x0 + 1,
                cell_y0 + 1,
                cell_x1,
                cell_y1,
                fill=clip_fill,
                outline="",
                tags="sheet_content",
            )
            self.cvs_sheet.create_text(
                cell_x0 + 6,
                cell_y0 + cell_h // 2,
                text=value,
                anchor=tk.W,
                fill=palette["fg"],
                font=self._cell_font,
                tags="sheet_content",
            )

        # 可視行のセル罫線を選択外枠より背面・セル文字より前面へ描画する
        for key, sides in self._borders.items():
            parsed_border: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed_border is None:
                continue
            b_row, b_col = parsed_border
            border_vis_idx: int | None = row_to_vis.get(b_row)
            if border_vis_idx is None:
                continue
            bx0: int = col_edges[b_col]
            by0: int = border_vis_idx * cell_h
            bx1: int = col_edges[b_col + 1]
            by1: int = by0 + cell_h
            # Win32 Tk の create_line は終端座標が排他的なため、角の1px欠けを防ぐ目的で +1 して描画する
            if "t" in sides:
                self.cvs_sheet.create_line(
                    bx0,
                    by0,
                    bx1 + 1,
                    by0,
                    fill=palette["fg"],
                    width=1,
                    tags="sheet_content",
                )
            if "b" in sides:
                self.cvs_sheet.create_line(
                    bx0,
                    by1,
                    bx1 + 1,
                    by1,
                    fill=palette["fg"],
                    width=1,
                    tags="sheet_content",
                )
            if "l" in sides:
                self.cvs_sheet.create_line(
                    bx0,
                    by0,
                    bx0,
                    by1 + 1,
                    fill=palette["fg"],
                    width=1,
                    tags="sheet_content",
                )
            if "r" in sides:
                self.cvs_sheet.create_line(
                    bx1,
                    by0,
                    bx1,
                    by1 + 1,
                    fill=palette["fg"],
                    width=1,
                    tags="sheet_content",
                )

        # 選択範囲（単一セルまたは矩形範囲）のアクセント強調外枠を描画
        if selection_bounds is not None and sel_vis_bounds is not None:
            _, _, sel_c0, sel_c1 = selection_bounds
            sel_vis_r0, sel_vis_r1 = sel_vis_bounds
            self.cvs_sheet.create_rectangle(
                col_edges[sel_c0] + 1,
                sel_vis_r0 * cell_h + 1,
                col_edges[sel_c1 + 1] - 1,
                (sel_vis_r1 + 1) * cell_h - 1,
                outline=palette["accent_bg"],
                width=2,
                tags="sheet_content",
            )

        # 5. IME 追従用テキスト・編集中EntryのZ順を最前面へ維持し、各キャンバスのスクロール領域と位置を同期
        self.cvs_sheet.tag_raise(self._ime_caret_item_id)
        if self._editor_window_id is not None:
            self.cvs_sheet.tag_raise(self._editor_window_id)

        self.cvs_sheet.configure(scrollregion=(0, 0, total_width, total_height))
        self.cvs_col_header.configure(scrollregion=(0, 0, total_width, ch_h))
        self.cvs_row_header.configure(scrollregion=(0, 0, rh_w, total_height))
        self.cvs_col_header.xview_moveto(self.cvs_sheet.xview()[0])
        self.cvs_row_header.yview_moveto(self.cvs_sheet.yview()[0])

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードパレットに合わせて方眼紙グリッドを再描画します。
        Description:
            fws_gui_util_style のテーマ再適用走査から呼び出されるフックメソッドとして、
            redraw_sheet() を実行して配色のみを即時反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_sheet_grid_obj.refresh_theme()
            # -> 現在のカラーモードで方眼紙グリッドが再描画される
        """
        self.redraw_sheet()
    #endregion

    #region Private Methods
    def _on_xview_command(self, *args: Any) -> None:
        """
        Summary:
            横スクロールバー操作時にデータ本体と固定列ヘッダを同時に横スクロールします。
        Description:
            横スクロールバーのコマンド引数を cvs_sheet と cvs_col_header の双方へ転送します。
        Args:
            *args: Any - Tkinter スクロールバーコマンド引数。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_sheet.xview(*args)
        self.cvs_col_header.xview(*args)

    def _on_yview_command(self, *args: Any) -> None:
        """
        Summary:
            縦スクロールバー操作時にデータ本体と固定行ヘッダを同時に縦スクロールします。
        Description:
            縦スクロールバーのコマンド引数を cvs_sheet と cvs_row_header の双方へ転送します。
        Args:
            *args: Any - Tkinter スクロールバーコマンド引数。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_sheet.yview(*args)
        self.cvs_row_header.yview(*args)

    def _on_sheet_xscroll(self, first: str, last: str) -> None:
        """
        Summary:
            データ本体の横スクロール位置変化を横スクロールバーと固定列ヘッダへ同期します。
        Description:
            ホイール操作や自動追従を含むすべての横スクロール経路で列ヘッダを xview_moveto で追従させます。
        Args:
            first: str - 表示開始位置割合文字列。
            last: str - 表示終了位置割合文字列。
        Returns:
            None - 戻り値なし。
        """
        self.scr_sheet_x.set(first, last)
        self.cvs_col_header.xview_moveto(first)

    def _on_sheet_yscroll(self, first: str, last: str) -> None:
        """
        Summary:
            データ本体の縦スクロール位置変化を縦スクロールバーと固定行ヘッダへ同期します。
        Description:
            ホイール操作や自動追従を含むすべての縦スクロール経路で行ヘッダを yview_moveto で追従させます。
        Args:
            first: str - 表示開始位置割合文字列。
            last: str - 表示終了位置割合文字列。
        Returns:
            None - 戻り値なし。
        """
        self.scr_sheet_y.set(first, last)
        self.cvs_row_header.yview_moveto(first)

    def _get_col_edges(self) -> list[int]:
        """
        Summary:
            各列の左端および最終列右端の累積 X 座標リストを算出します。
        Description:
            先頭 0 から各列の現在幅（変更辞書未登録時は既定幅）を累積加算し、
            長さ _col_count + 1 の境界座標リストを返却します。
        Args:
            なし
        Returns:
            list[int] - 列境界の累積 X 座標リスト（要素数 _col_count + 1）。
        """
        edges: list[int] = [0]
        acc_x: int = 0
        for col in range(self._col_count):
            acc_x += self._col_widths.get(col, self._cell_width)
            edges.append(acc_x)
        return edges

    def _format_col_label(self, col: int) -> str:
        """
        Summary:
            0 始まり列インデックスを Excel 風のアルファベット列ラベルへ変換します。
        Description:
            0 -> A, 25 -> Z, 26 -> AA の規則（1 引き繰り下がり付き 26 進変換）で文字列を生成します。
        Args:
            col: int - 0 始まり列インデックス。
        Returns:
            str - Excel 風列ラベル文字列。
        """
        chars: list[str] = []
        current: int = col
        # 0始まりを26進（A..Z, AA..）へ変換するため、商が残る場合は次の桁処理前に1繰り下げる
        while True:
            current, remainder = divmod(current, 26)
            chars.append(chr(ord("A") + remainder))
            if current == 0:
                break
            current -= 1
        return "".join(reversed(chars))

    def _find_resize_col(self, canvas_x: float) -> int | None:
        """
        Summary:
            列ヘッダ上の X 座標がリサイズ境界当たり判定内にある対象列を特定します。
        Description:
            各列の右辺境界座標と入力 X 座標の距離が _RESIZE_HANDLE_MARGIN 以内であればその列番号を返します。
        Args:
            canvas_x: float - 列ヘッダキャンバス上の X 座標。
        Returns:
            int | None - リサイズ対象の 0 始まり列インデックス。境界外の場合は None。
        """
        col_edges: list[int] = self._get_col_edges()
        for col in range(self._col_count):
            if abs(canvas_x - col_edges[col + 1]) <= self._RESIZE_HANDLE_MARGIN:
                return col
        return None

    def _parse_cell_key(self, key: str) -> tuple[int, int] | None:
        """
        Summary:
            セル座標キー文字列（R{row}C{col}）を行・列インデックスのタプルへ変換します。
        Description:
            先頭 'R' および区切り 'C' を解析し、非負整数であれば (row, col) を返却します。
        Args:
            key: str - セル座標キー文字列。
        Returns:
            tuple[int, int] | None - 解析結果の (row, col)。不正形式の場合は None。
        """
        if not key.startswith("R") or "C" not in key:
            return None
        row_part, col_part = key[1:].split("C", 1)
        if not row_part.isdigit() or not col_part.isdigit():
            return None
        return (int(row_part), int(col_part))

    def _normalize_borders(self, raw_borders: dict[str, str]) -> dict[str, str]:
        """
        Summary:
            罫線マップを検証・正規化して有効な座標キーと辺コードのみを返します。
        Description:
            不正な座標キーを除外し、辺コードを _BORDER_SIDES_ORDER 順で重複除去した非空エントリのみ返却します。
        Args:
            raw_borders: dict[str, str] - 正規化対象の罫線マップ。
        Returns:
            dict[str, str] - 正規化済みの {セル座標キー: 罫線辺コード} 辞書。
        """
        normalized: dict[str, str] = {}
        for raw_key, raw_val in raw_borders.items():
            parsed: tuple[int, int] | None = self._parse_cell_key(raw_key)
            if parsed is None:
                continue
            cleaned_sides: str = "".join(
                side for side in self._BORDER_SIDES_ORDER if side in raw_val
            )
            if cleaned_sides:
                normalized[f"R{parsed[0]}C{parsed[1]}"] = cleaned_sides
        return normalized

    def _add_border_sides(
        self,
        borders: dict[str, str],
        row: int,
        col: int,
        sides: str,
    ) -> None:
        """
        Summary:
            指定セルの罫線辞書エントリへ辺コードを追加して正規化順に格納します。
        Description:
            既存の辺コードと新規辺コードを統合し、重複を除去して _BORDER_SIDES_ORDER 順で保存します。
        Args:
            borders: dict[str, str] - 更新対象の罫線辞書。
            row: int - 対象の 0 始まり行インデックス。
            col: int - 対象の 0 始まり列インデックス。
            sides: str - 追加する罫線辺コード文字列（"t", "r", "b", "l" の組み合わせ）。
        Returns:
            None - 戻り値なし。
        """
        key: str = f"R{row}C{col}"
        merged: str = borders.get(key, "") + sides
        cleaned: str = "".join(side for side in self._BORDER_SIDES_ORDER if side in merged)
        if cleaned:
            borders[key] = cleaned

    def _remove_border_side(
        self,
        borders: dict[str, str],
        row: int,
        col: int,
        side: str,
    ) -> None:
        """
        Summary:
            指定セルの罫線辞書エントリから指定辺コードを削除します。
        Description:
            対象辺を削除した結果が空文字になった場合は辞書からキー自体を除去します。
        Args:
            borders: dict[str, str] - 更新対象の罫線辞書。
            row: int - 対象の 0 始まり行インデックス。
            col: int - 対象の 0 始まり列インデックス。
            side: str - 削除する単一辺コード（"t", "r", "b", "l"）。
        Returns:
            None - 戻り値なし。
        """
        key: str = f"R{row}C{col}"
        current: str = borders.get(key, "")
        if side not in current:
            return
        updated: str = current.replace(side, "")
        if updated:
            borders[key] = updated
        else:
            borders.pop(key, None)

    def _get_row_min_cols(self) -> dict[int, int]:
        """
        Summary:
            各行において最も左にある非空セルの列インデックスを集計します。
        Description:
            現在保持中の非空セル辞書を走査し、行インデックスごとの最小列番号を辞書として返却します。
        Args:
            なし
        Returns:
            dict[int, int] - 行インデックスをキー、最左非空セル列インデックスを値とする辞書。
        """
        row_min_cols: dict[int, int] = {}
        for key in self._cells:
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is None:
                continue
            row, col = parsed
            if row not in row_min_cols or col < row_min_cols[row]:
                row_min_cols[row] = col
        return row_min_cols

    def _is_cell_locked(self, row: int, col: int) -> bool:
        """
        Summary:
            指定セルがインデントロックにより編集禁止状態かどうかを判定します。
        Description:
            インデントロックが有効な場合、対象行の最左非空セルより左側のセルであれば True を返します。
        Args:
            row: int - 判定対象の 0 始まり行インデックス。
            col: int - 判定対象の 0 始まり列インデックス。
        Returns:
            bool - 編集禁止セルの場合は True、編集可能な場合は False。
        """
        if not self._enable_indent_lock:
            return False
        min_col: int | None = self._get_row_min_cols().get(row)
        return min_col is not None and col < min_col

    def _get_fold_ranges(
        self,
        row_min_cols: dict[int, int] | None = None,
    ) -> dict[int, int]:
        """
        Summary:
            インデント階層に基づき折り畳み可能な親行とその最終子行インデックス辞書を算出します。
        Description:
            各非空行の後続行を走査し、空行は跨ぎつつ同列またはより浅い列の非空行に到達した時点で打ち切ります。
            より深い列の非空子行が存在する親行のみ、最終子行インデックスを登録します（セクション末尾およびシート末尾の空行は除外）。
        Args:
            row_min_cols: dict[int, int] | None - 行ごとの最左非空列辞書（未指定時は内部計算）。
        Returns:
            dict[int, int] - 親行の 0 始まりインデックスをキー、最終子行インデックスを値とする辞書。
        """
        target_min_cols: dict[int, int] = (
            row_min_cols if row_min_cols is not None else self._get_row_min_cols()
        )
        fold_ranges: dict[int, int] = {}
        for parent_row, parent_col in sorted(target_min_cols.items()):
            last_child_row: int | None = None
            for r in range(parent_row + 1, self._row_count):
                col: int | None = target_min_cols.get(r)
                if col is None:
                    # 途中の空行は跨いで子行の有無を判定し、末尾の空行は折り畳み範囲に含めない
                    continue
                if col <= parent_col:
                    break
                last_child_row = r
            if last_child_row is not None:
                fold_ranges[parent_row] = last_child_row
        return fold_ranges

    def _get_visible_rows(
        self,
        fold_ranges: dict[int, int] | None = None,
    ) -> list[int]:
        """
        Summary:
            現在の折り畳み状態を反映した表示対象の 0 始まり論理行インデックスリストを返却します。
        Description:
            0 から _row_count - 1 まで昇順に走査し、折り畳み状態にある親行の配下範囲をスキップして
            表示すべき論理行インデックスのみを収集します。
        Args:
            fold_ranges: dict[int, int] | None - 折り畳み親行範囲辞書（未指定時は内部計算）。
        Returns:
            list[int] - 画面上に表示される 0 始まり論理行インデックスの昇順リスト。
        """
        ranges: dict[int, int] = (
            fold_ranges if fold_ranges is not None else self._get_fold_ranges()
        )
        visible_rows: list[int] = []
        hidden_until: int = -1
        for row in range(self._row_count):
            if row <= hidden_until:
                continue
            visible_rows.append(row)
            if row in self._collapsed_rows and row in ranges:
                hidden_until = max(hidden_until, ranges[row])
        return visible_rows

    def _prune_collapsed_rows(self) -> None:
        """
        Summary:
            現在有効な親行ではなくなった行を折り畳み状態集合から整理します。
        Description:
            セル編集・消去・行削除・Undo / Redo 後に子行を失った行インデックスを _collapsed_rows から除外します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._collapsed_rows &= set(self._get_fold_ranges().keys())

    def _expand_rows_covering(
        self,
        start_row: int,
        end_row: int,
        extra_ranges: dict[int, int] | None = None,
    ) -> None:
        """
        Summary:
            指定された論理行範囲を隠している折り畳み親行をすべて展開します。
        Description:
            現行の階層範囲および必要に応じて変更前の階層範囲を走査し、
            start_row ～ end_row を覆うまたは範囲内に含まれる折り畳み親行を _collapsed_rows から除外します。
        Args:
            start_row: int - 展開対象範囲の開始 0 始まり行インデックス。
            end_row: int - 展開対象範囲の終了 0 始まり行インデックス。
            extra_ranges: dict[int, int] | None - 変更前などの追加折り畳み範囲辞書。
        Returns:
            None - 戻り値なし。
        """
        combined_ranges: list[tuple[int, int]] = list(self._get_fold_ranges().items())
        if extra_ranges is not None:
            combined_ranges.extend(extra_ranges.items())
        to_expand: set[int] = {
            parent_row
            for parent_row, fold_end in combined_ranges
            if (parent_row < end_row and fold_end >= start_row)
            or (start_row <= parent_row <= end_row)
        }
        self._collapsed_rows -= to_expand

    def _find_visible_row_index(self, visible_rows: list[int], row: int) -> int:
        """
        Summary:
            表示行リストから指定論理行（非表示時は直近の先行表示行）のインデックスを返却します。
        Description:
            狭義単調増加の表示行リストに対して二分探索を行い、対象行が非表示の場合は直前の表示親行インデックスを返します。
        Args:
            visible_rows: list[int] - 現在の表示対象論理行インデックスリスト。
            row: int - 検索対象の 0 始まり論理行インデックス。
        Returns:
            int - visible_rows 上の 0 始まりインデックス。
        """
        return max(0, bisect.bisect_right(visible_rows, row) - 1)

    def _ensure_selection_visible_after_fold(
        self,
        visible_rows: list[int],
    ) -> None:
        """
        Summary:
            折り畳みにより選択セルや選択終端が非表示になった場合、最寄りの表示親行へ選択を退避させます。
        Description:
            _selected_cell および _selection_end の行が表示行に含まれない場合、
            該当行以下で最大の表示親行へ収束させます。
        Args:
            visible_rows: list[int] - 現在の表示対象論理行インデックスリスト。
        Returns:
            None - 戻り値なし。
        """
        if not visible_rows or self._selected_cell is None:
            return
        self._selected_cell = (
            visible_rows[self._find_visible_row_index(visible_rows, self._selected_cell[0])],
            self._selected_cell[1],
        )
        if self._selection_end is not None:
            self._selection_end = (
                visible_rows[self._find_visible_row_index(visible_rows, self._selection_end[0])],
                self._selection_end[1],
            )

    def _get_selection_bounds(self) -> tuple[int, int, int, int] | None:
        """
        Summary:
            現在の選択起点と選択終端から正規化された矩形境界座標を算出します。
        Description:
            選択起点が未設定の場合は None を返し、終端が未設定の場合は起点を終端として
            (min_row, max_row, min_col, max_col) のタプルを返却します。
        Args:
            なし
        Returns:
            tuple[int, int, int, int] | None - 正規化された矩形選択境界 (min_row, max_row, min_col, max_col)。未選択時は None。
        """
        if self._selected_cell is None:
            return None
        end_cell: tuple[int, int] = (
            self._selection_end if self._selection_end is not None else self._selected_cell
        )
        return (
            min(self._selected_cell[0], end_cell[0]),
            max(self._selected_cell[0], end_cell[0]),
            min(self._selected_cell[1], end_cell[1]),
            max(self._selected_cell[1], end_cell[1]),
        )

    def _resolve_cell_from_event(self, event: tk.Event) -> tuple[int, int] | None:
        """
        Summary:
            マウスイベント座標からデータセル領域上の (row, col) 座標を算出します。
        Description:
            cvs_sheet のスクロールオフセットを加味したキャンバス座標から、
            累積列 X 座標の二分探索および行高除算により有効セル座標を返却します。
        Args:
            event: tk.Event - マウスイベント。
        Returns:
            tuple[int, int] | None - 該当セルの (row, col)。範囲外の場合は None。
        """
        canvas_x: float = self.cvs_sheet.canvasx(event.x)
        canvas_y: float = self.cvs_sheet.canvasy(event.y)
        if canvas_x < 0 or canvas_y < 0:
            return None
        col_edges: list[int] = self._get_col_edges()
        col: int = bisect.bisect_right(col_edges, canvas_x) - 1
        vis_idx: int = int(canvas_y // self._cell_height)
        visible_rows: list[int] = self._get_visible_rows()
        if vis_idx < 0 or vis_idx >= len(visible_rows) or col < 0 or col >= self._col_count:
            return None
        return (visible_rows[vis_idx], col)

    def _resolve_clamped_cell_from_event(self, event: tk.Event) -> tuple[int, int]:
        """
        Summary:
            マウスイベント座標を現在の表示グリッド範囲内へクランプしたセル座標を算出します。
        Description:
            ドラッグ中にキャンバス外へポインタが出た場合でも範囲選択が追従できるよう、
            canvasx / canvasy の負値を 0.0 で下限補正した上で表示行・列範囲に丸めて論理座標を返却します。
        Args:
            event: tk.Event - マウスイベント。
        Returns:
            tuple[int, int] - グリッド範囲内にクランプされた (row, col) 座標。
        """
        visible_rows: list[int] = self._get_visible_rows()
        if not visible_rows:
            return (0, 0)
        canvas_x: float = max(0.0, self.cvs_sheet.canvasx(event.x))
        canvas_y: float = max(0.0, self.cvs_sheet.canvasy(event.y))
        col_edges: list[int] = self._get_col_edges()
        raw_col: int = bisect.bisect_right(col_edges, canvas_x) - 1
        raw_vis: int = int(canvas_y // self._cell_height)
        clamped_vis: int = max(0, min(len(visible_rows) - 1, raw_vis))
        clamped_col: int = max(0, min(raw_col, self._col_count - 1))
        return (visible_rows[clamped_vis], clamped_col)

    def _parse_tsv_clipboard(self, raw_text: str) -> list[list[str]]:
        """
        Summary:
            クリップボードの TSV テキストを 2 次元セル値リストへ解析・正規化します。
        Description:
            Excel 互換のタブ区切り・ダブルクォートエスケープ付きテキストを csv.reader で解析し、
            セル内改行を空白文字へ正規化します。途中の空行は空セル 1 列行 [""] として保持します。
        Args:
            raw_text: str - クリップボードから取得した生テキスト。
        Returns:
            list[list[str]] - 行・列単位に正規化されたセル文字列の 2 次元リスト。
        """
        parsed_rows: list[list[str]] = []
        for row_vals in csv.reader(io.StringIO(raw_text, newline=""), delimiter="\t"):
            # 空行をスキップすると後続行の位置が上へずれるため、空セル1件の行として保持する
            if not row_vals:
                parsed_rows.append([""])
                continue
            parsed_rows.append(
                [self._PASTE_NEWLINE_REPLACEMENT.join(cell.splitlines()) for cell in row_vals]
            )
        return parsed_rows

    def _select_cell(self, row: int, col: int) -> None:
        """
        Summary:
            指定セルを選択状態にし、再描画・可視範囲スクロール・フォーカス設定を行います。
        Description:
            選択セル座標および選択終端座標を同一セルへ更新してシートを再描画し、
            画面外の場合は可視位置へスクロールした上で IME 変換枠位置の同期およびキャンバスへのフォーカス移動を行います。
        Args:
            row: int - 選択対象の 0 始まり行インデックス。
            col: int - 選択対象の 0 始まり列インデックス。
        Returns:
            None - 戻り値なし。
        """
        self._selected_cell = (row, col)
        self._selection_end = (row, col)
        self.redraw_sheet()
        self._ensure_cell_visible(row, col)
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()
        # 外部連携側で別項目選択後に直前と同じセルを再クリックしても即座に再同期できるよう常に発火する（同値時の不要な再描画は受信側の早期リターンで抑止される）
        fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)

    def _sync_ime_caret(self) -> None:
        """
        Summary:
            日本語 IME 変換枠の位置を追従させるため、不可視テキストアイテムの座標とキャンバス内フォーカスを同期します。
        Description:
            選択セルがない場合はキャンバス内のアイテムフォーカスを解除し、選択セルがある場合は
            該当セルの左上余白位置へ不可視テキストアイテムを移動してフォーカスとカーソル位置を設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._selected_cell is None:
            self.cvs_sheet.focus("")
            return
        row, col = self._selected_cell
        visible_rows: list[int] = self._get_visible_rows()
        if row not in visible_rows:
            self.cvs_sheet.focus("")
            return
        vis_idx: int = visible_rows.index(row)
        col_edges: list[int] = self._get_col_edges()
        x_pos: int = col_edges[col] + 6
        y_pos: int = vis_idx * self._cell_height + 4
        # 不可視テキストアイテムを現在選択セル位置へ移動し、Tk 内部の IME 変換候補ウィンドウ基準座標を更新する
        self.cvs_sheet.coords(self._ime_caret_item_id, x_pos, y_pos)
        self.cvs_sheet.focus(self._ime_caret_item_id)
        self.cvs_sheet.icursor(self._ime_caret_item_id, 0)

    def _move_selection_from(self, row: int, col: int, d_row: int, d_col: int) -> None:
        """
        Summary:
            基準セルから相対移動量分だけ選択枠を表示グリッド範囲内で移動します。
        Description:
            行方向の移動がある場合は表示行リスト上でインデックス移動（クランプ）を行い論理行へ変換し、
            列方向は 0 ～ _col_count - 1 の範囲にクランプした座標を選択状態にします。
        Args:
            row: int - 移動元の 0 始まり行インデックス。
            col: int - 移動元の 0 始まり列インデックス。
            d_row: int - 行方向の移動量。
            d_col: int - 列方向の移動量。
        Returns:
            None - 戻り値なし。
        """
        next_row: int = row
        if d_row != 0:
            visible_rows: list[int] = self._get_visible_rows()
            if visible_rows:
                cur_vis: int = self._find_visible_row_index(visible_rows, row)
                next_vis: int = max(0, min(cur_vis + d_row, len(visible_rows) - 1))
                next_row = visible_rows[next_vis]
            else:
                next_row = max(0, min(row + d_row, self._row_count - 1))
        next_col: int = max(0, min(col + d_col, self._col_count - 1))
        self._select_cell(next_row, next_col)

    def _ensure_cell_visible(self, row: int, col: int) -> None:
        """
        Summary:
            指定セルがキャンバスの可視範囲外にある場合、収まる位置までスクロールします。
        Description:
            現在の表示領域と対象セルの矩形座標を縦横それぞれ比較し、
            はみ出している方向のみ xview_moveto / yview_moveto で追従させます。
        Args:
            row: int - 対象セルの 0 始まり行インデックス。
            col: int - 対象セルの 0 始まり列インデックス。
        Returns:
            None - 戻り値なし。
        """
        view_width: int = self.cvs_sheet.winfo_width()
        view_height: int = self.cvs_sheet.winfo_height()
        if view_width <= 1 or view_height <= 1:
            return

        visible_rows: list[int] = self._get_visible_rows()
        col_edges: list[int] = self._get_col_edges()
        total_width: int = col_edges[-1]
        total_height: int = len(visible_rows) * self._cell_height

        # 横方向: セルが可視範囲外なら左右端へ収まる位置へスクロールする
        x_start, x_end = self.cvs_sheet.xview()
        vis_x0: float = x_start * total_width
        vis_x1: float = x_end * total_width
        cell_x0: int = col_edges[col]
        cell_x1: int = col_edges[col + 1]
        if cell_x0 < vis_x0:
            self.cvs_sheet.xview_moveto(float(cell_x0) / total_width)
        elif cell_x1 > vis_x1:
            # 画面幅以上の広幅セルで右端がはみ出す場合は左端（入力先頭）を優先表示する
            if (cell_x1 - cell_x0) >= view_width:
                target_x: float = float(cell_x0)
            else:
                target_x = max(0.0, float(cell_x1 - view_width))
            self.cvs_sheet.xview_moveto(target_x / total_width)

        # 縦方向: 表示行インデックスが見つかった場合のみ可視範囲へスクロールする
        if total_height <= 0 or row not in visible_rows:
            return
        vis_idx: int = visible_rows.index(row)
        y_start, y_end = self.cvs_sheet.yview()
        vis_y0: float = y_start * total_height
        vis_y1: float = y_end * total_height
        cell_y0: int = vis_idx * self._cell_height
        cell_y1: int = cell_y0 + self._cell_height
        if cell_y0 < vis_y0:
            self.cvs_sheet.yview_moveto(float(cell_y0) / total_height)
        elif cell_y1 > vis_y1:
            self.cvs_sheet.yview_moveto(max(0.0, float(cell_y1 - view_height)) / total_height)

    def _expand_grid_for_cells(self) -> None:
        """
        Summary:
            保持中の非空セル座標・罫線座標および列幅指定列がすべて収まるようにグリッド行数・列数を拡張します。
        Description:
            セル辞書・罫線辞書の全キーおよび _col_widths の全列インデックスを走査し、
            現在の _row_count / _col_count を超える座標があれば拡張します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for key in self._cells:
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is not None:
                row, col = parsed
                if row >= self._row_count:
                    self._row_count = row + 1
                if col >= self._col_count:
                    self._col_count = col + 1
        for key in self._borders:
            parsed_border: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed_border is not None:
                b_row, b_col = parsed_border
                if b_row >= self._row_count:
                    self._row_count = b_row + 1
                if b_col >= self._col_count:
                    self._col_count = b_col + 1
        for col in self._col_widths:
            if col >= self._col_count:
                self._col_count = col + 1

    def _push_undo_snapshot(self) -> None:
        """
        Summary:
            現在のセル辞書・罫線辞書・選択セル位置を Undo スタックへ記録し、Redo スタックを消去します。
        Description:
            履歴上限件数を超えた場合は最古のスナップショットを破棄して上限を維持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._undo_stack.append((dict(self._cells), dict(self._borders), self._selected_cell))
        if len(self._undo_stack) > self._max_undo_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def _start_cell_edit(
        self,
        row: int,
        col: int,
        initial_text: str | None = None,
    ) -> None:
        """
        Summary:
            指定セルを選択状態にし、単一セル編集用 Entry を重ね配置します。
        Description:
            進行中の編集を確定し、インデントロック対象でない場合のみ対象セルへ ttk.Entry を配置します。
            initial_text が未指定の場合は既存セル値を全選択状態で挿入し、
            指定された場合はその文字列で上書き開始して末尾カーソル位置で編集を開始します。
        Args:
            row: int - 編集対象の 0 始まり行インデックス。
            col: int - 編集対象の 0 始まり列インデックス。
            initial_text: str | None - 直接文字入力による開始時の初期文字列（未指定時は既存セル値を使用）。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        self._is_dragging_selection = False
        # 行の最左入力セルより左のセルはインデント制約により編集不可のため静かに抑止する
        if self._is_cell_locked(row, col):
            return

        if row not in self._get_visible_rows():
            self._expand_rows_covering(row, row)
        prev_selected: tuple[int, int] | None = self._selected_cell
        self._selected_cell = (row, col)
        self._selection_end = (row, col)
        self._editing_cell = (row, col)
        self.redraw_sheet()
        self._ensure_cell_visible(row, col)
        if prev_selected != self._selected_cell:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)

        visible_rows: list[int] = self._get_visible_rows()
        vis_idx: int = visible_rows.index(row)
        col_edges: list[int] = self._get_col_edges()
        x0: int = col_edges[col]
        col_width: int = col_edges[col + 1] - x0
        y0: int = vis_idx * self._cell_height

        self.ent_cell_editor = ttk.Entry(self.cvs_sheet)
        if initial_text is None:
            self.ent_cell_editor.insert(0, self._cells.get(f"R{row}C{col}", ""))
        else:
            # 直接文字入力時は確定まで self._cells を変更せず上書き表示し、Escape で元値へ戻せるようにする
            self.ent_cell_editor.insert(0, initial_text)
        # セルの格子線（1px）を隠さず内側へ収めるため、+1 オフセットと -1 サイズで重ね配置する
        self._editor_window_id = self.cvs_sheet.create_window(
            x0 + 1,
            y0 + 1,
            anchor=tk.NW,
            width=col_width - 1,
            height=self._cell_height - 1,
            window=self.ent_cell_editor,
        )

        # 編集確定移動はすべて移動先セルの選択状態へ遷移させる
        self.ent_cell_editor.bind(
            "<Return>",
            partial(self._on_editor_commit_and_move, d_row=1, d_col=0),
        )
        self.ent_cell_editor.bind(
            "<Shift-Return>",
            partial(self._on_editor_commit_and_move, d_row=-1, d_col=0),
        )
        self.ent_cell_editor.bind(
            "<Tab>",
            partial(self._on_editor_commit_and_move, d_row=0, d_col=1),
        )
        self.ent_cell_editor.bind(
            "<Shift-Tab>",
            partial(self._on_editor_commit_and_move, d_row=0, d_col=-1),
        )
        self.ent_cell_editor.bind("<Control-semicolon>", self._on_editor_insert_date_key)
        self.ent_cell_editor.bind("<Control-colon>", self._on_editor_insert_time_key)
        self.ent_cell_editor.bind("<FocusOut>", self._on_editor_focus_out)
        self.ent_cell_editor.bind("<Escape>", self._on_editor_escape)

        self.ent_cell_editor.focus_set()
        if initial_text is None:
            self.ent_cell_editor.select_range(0, tk.END)
        self.ent_cell_editor.icursor(tk.END)

    def _discard_cell_edit(self) -> None:
        """
        Summary:
            編集中セルの変更を保存せずエディタウィジェットのみ破棄します。
        Description:
            編集中状態をクリアした上でキャンバスウィンドウと Entry ウィジェットを破棄します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # editor.destroy() に伴う <FocusOut> 再入を防ぐため、破棄前に状態属性を先クリアする
        if self._editing_cell is None or self.ent_cell_editor is None:
            return
        editor: ttk.Entry = self.ent_cell_editor
        window_id: int | None = self._editor_window_id
        self._editing_cell = None
        self.ent_cell_editor = None
        self._editor_window_id = None
        if window_id is not None:
            self.cvs_sheet.delete(window_id)
        editor.destroy()

    def _insert_row_above_selected(self) -> None:
        """
        Summary:
            現在選択中の行の上に空行を 1 行挿入し、対象行以降のセル座標を下方へシフトします。
        Description:
            選択中行以降の全セル座標を row + 1 へ移動し、データ変化がある場合のみ
            Undo 履歴を積んで拡張・再描画・可視化を行い、キャンバスへフォーカスを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._selected_cell is None:
            return
        target_row, sel_col = self._selected_cell

        new_cells: dict[str, str] = {}
        for key, value in self._cells.items():
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is None:
                continue
            row, col = parsed
            shifted_row: int = row + 1 if row >= target_row else row
            new_cells[f"R{shifted_row}C{col}"] = value

        new_borders: dict[str, str] = {}
        for key, sides in self._borders.items():
            parsed_border: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed_border is None:
                continue
            b_row, b_col = parsed_border
            shifted_b_row: int = b_row + 1 if b_row >= target_row else b_row
            new_borders[f"R{shifted_b_row}C{b_col}"] = sides

        # 対象行以降にセル値も罫線もなく変化がない場合は Undo 履歴を積まない
        if new_cells == self._cells and new_borders == self._borders:
            return

        self._push_undo_snapshot()
        self._cells = new_cells
        self._borders = new_borders
        self._expand_grid_for_cells()
        self._collapsed_rows = {
            r + 1 if r >= target_row else r for r in self._collapsed_rows
        }
        self._selected_cell = (target_row, sel_col)
        self._selection_end = (target_row, sel_col)
        self._last_row_shift = ("insert", target_row)
        self.redraw_sheet()
        self._ensure_cell_visible(target_row, sel_col)
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()
        fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_ROW_CHANGE, self._last_row_shift, scope=self._event_scope)

    def _delete_selected_row(self) -> None:
        """
        Summary:
            現在選択中の行を削除し、後続行のセル座標を上方へシフトします。
        Description:
            対象行のセルを除去して後続行を row - 1 へ詰め、データ変化がある場合のみ
            Undo 履歴を積んで行数・折り畳み状態調整・再描画・可視化を行い、キャンバスへフォーカスを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._selected_cell is None:
            return
        target_row, sel_col = self._selected_cell

        new_cells: dict[str, str] = {}
        for key, value in self._cells.items():
            parsed: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed is None:
                continue
            row, col = parsed
            if row == target_row:
                continue
            shifted_row: int = row - 1 if row > target_row else row
            new_cells[f"R{shifted_row}C{col}"] = value

        new_borders: dict[str, str] = {}
        for key, sides in self._borders.items():
            parsed_border: tuple[int, int] | None = self._parse_cell_key(key)
            if parsed_border is None:
                continue
            b_row, b_col = parsed_border
            if b_row == target_row:
                continue
            shifted_b_row: int = b_row - 1 if b_row > target_row else b_row
            new_borders[f"R{shifted_b_row}C{b_col}"] = sides

        # 対象行以降にセル値も罫線もなく変化がない場合は Undo 履歴を積まない
        if new_cells == self._cells and new_borders == self._borders:
            return

        prev_selected: tuple[int, int] | None = self._selected_cell
        self._push_undo_snapshot()
        self._cells = new_cells
        self._borders = new_borders
        # 初期行数を下回らない範囲で行数を詰めた上で残存データに合わせて再拡張する
        self._row_count = max(self._default_row_count, self._row_count - 1)
        self._expand_grid_for_cells()
        # 削除された親行の折り畳み指定は解除し、後続行の折り畳みインデックスを上方シフトして無効行を整理する
        self._collapsed_rows = {
            r - 1 if r > target_row else r
            for r in self._collapsed_rows
            if r != target_row
        }
        self._prune_collapsed_rows()
        clamped_row: int = min(target_row, self._row_count - 1)
        self._selected_cell = (clamped_row, sel_col)
        self._selection_end = (clamped_row, sel_col)
        self._last_row_shift = ("delete", target_row)
        self._ensure_selection_visible_after_fold(self._get_visible_rows())
        self.redraw_sheet()
        self._ensure_cell_visible(self._selected_cell[0], self._selected_cell[1])
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()
        fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_ROW_CHANGE, self._last_row_shift, scope=self._event_scope)
        if prev_selected != self._selected_cell:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)

    def _toggle_fold_row(self, row: int) -> None:
        """
        Summary:
            指定された親行の折り畳み状態と展開状態を切り替えます。
        Description:
            対象行が折り畳み中の場合は展開し、展開中の場合は折り畳んで選択位置の可視退避を行った上で
            シート再描画・IME位置同期・フォーカス復帰を実行します。
        Args:
            row: int - トグル対象の 0 始まり論理行インデックス。
        Returns:
            None - 戻り値なし。
        """
        prev_selected: tuple[int, int] | None = self._selected_cell
        if row in self._collapsed_rows:
            self._collapsed_rows.discard(row)
        else:
            self._collapsed_rows.add(row)
            self._ensure_selection_visible_after_fold(self._get_visible_rows())
        self.redraw_sheet()
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()
        if prev_selected != self._selected_cell:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)

    def _collapse_all_rows(self) -> None:
        """
        Summary:
            シート内のすべての折り畳み可能な親行を一括で折り畳みます。
        Description:
            編集中セルを確定した上で現在の階層親行をすべて折り畳み集合へ登録し、
            非表示になった選択位置を表示行へ退避させて再描画・IME同期・フォーカス復帰を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        prev_selected: tuple[int, int] | None = self._selected_cell
        self._collapsed_rows = set(self._get_fold_ranges().keys())
        self._ensure_selection_visible_after_fold(self._get_visible_rows())
        self.redraw_sheet()
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()
        if prev_selected != self._selected_cell:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)

    def _expand_all_rows(self) -> None:
        """
        Summary:
            シート内のすべての折り畳みを一括で展開します。
        Description:
            編集中セルを確定して折り畳み集合を空にし、再描画・選択セルの可視スクロール・
            IME位置同期・フォーカス復帰を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        self._collapsed_rows.clear()
        self.redraw_sheet()
        if self._selected_cell is not None:
            self._ensure_cell_visible(self._selected_cell[0], self._selected_cell[1])
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()

    def _resolve_row_header_row(self, event: tk.Event) -> int | None:
        """
        Summary:
            行ヘッダキャンバス上のイベント Y 座標から対応する 0 始まり論理行インデックスを解決します。
        Description:
            cvs_row_header.canvasy を用いて表示行インデックスを算出し、visible_rows 経由で論理行インデックスを返却します。
        Args:
            event: tk.Event - 行ヘッダ上のマウスイベント。
        Returns:
            int | None - 対応する 0 始まり論理行インデックス。範囲外の場合は None。
        """
        canvas_y: float = self.cvs_row_header.canvasy(event.y)
        if canvas_y < 0:
            return None
        vis_idx: int = int(canvas_y // self._cell_height)
        visible_rows: list[int] = self._get_visible_rows()
        if vis_idx < 0 or vis_idx >= len(visible_rows):
            return None
        return visible_rows[vis_idx]

    def _on_col_header_motion(self, event: tk.Event) -> None:
        """
        Summary:
            列ヘッダ上のマウス移動時に列境界ホバーを判定し、カーソル形状を切り替えます。
        Description:
            ドラッグリサイズ中でない場合に列境界当たり判定を行い、該当時は左右リサイズカーソルを設定します。
        Args:
            event: tk.Event - マウス移動イベント。
        Returns:
            None - 戻り値なし。
        """
        if self._resizing_col is not None:
            return
        canvas_x: float = self.cvs_col_header.canvasx(event.x)
        cursor_name: str = "sb_h_double_arrow" if self._find_resize_col(canvas_x) is not None else ""
        self.cvs_col_header.configure(cursor=cursor_name)

    def _on_col_header_leave(self, _event: tk.Event) -> None:
        """
        Summary:
            列ヘッダからマウスが離れた際にリサイズカーソルを解除します。
        Description:
            ドラッグリサイズ中でない場合のみ列ヘッダキャンバスのカーソルを標準へ戻します。
        Args:
            _event: tk.Event - マウス離脱イベント。
        Returns:
            None - 戻り値なし。
        """
        if self._resizing_col is None:
            self.cvs_col_header.configure(cursor="")

    def _on_col_header_press(self, event: tk.Event) -> None:
        """
        Summary:
            列ヘッダ左クリック時に編集確定および列幅ドラッグリサイズの開始判定を行います。
        Description:
            編集中セルがあれば確定し、列境界当たり判定内の場合はリサイズ開始状態（対象列・開始X・開始幅）を記録します。
        Args:
            event: tk.Event - マウス左ボタン押下イベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        canvas_x: float = self.cvs_col_header.canvasx(event.x)
        target_col: int | None = self._find_resize_col(canvas_x)
        if target_col is None:
            self.cvs_sheet.focus_set()
            return
        self._resizing_col = target_col
        self._resize_start_x_root = event.x_root
        self._resize_start_width = self._col_widths.get(target_col, self._cell_width)
        self.cvs_col_header.configure(cursor="sb_h_double_arrow")

    def _on_col_header_drag(self, event: tk.Event) -> None:
        """
        Summary:
            列ヘッダドラッグ中にスクリーンX座標差分から対象列幅をリアルタイム更新します。
        Description:
            scrollregion 変動による揺らぎを避けるためスクリーンX差分で最小幅以上の新幅を算出し、
            変化がある場合のみ保持辞書を更新してシート全体を再描画します。
        Args:
            event: tk.Event - 左ドラッグ移動イベント。
        Returns:
            None - 戻り値なし。
        """
        if self._resizing_col is None:
            return
        # scrollregion 変動に伴う canvasx の揺らぎを避けるためスクリーンX差分で幅を算出する
        delta_x: int = event.x_root - self._resize_start_x_root
        new_width: int = max(self._min_cell_width, self._resize_start_width + delta_x)
        current_width: int = self._col_widths.get(self._resizing_col, self._cell_width)
        if new_width == current_width:
            return
        if new_width == self._cell_width:
            self._col_widths.pop(self._resizing_col, None)
        else:
            self._col_widths[self._resizing_col] = new_width
        self.redraw_sheet()

    def _on_col_header_release(self, event: tk.Event) -> None:
        """
        Summary:
            列ヘッダドラッグ完了時にリサイズ状態を終了し、IME追従位置とカーソルを再同期します。
        Description:
            リサイズ対象列を解除し、列幅変更後のセル座標に合わせて IME 変換枠位置とホバーカーソルを更新します。
        Args:
            event: tk.Event - マウス左ボタン解放イベント。
        Returns:
            None - 戻り値なし。
        """
        if self._resizing_col is None:
            return
        self._resizing_col = None
        self._sync_ime_caret()
        self._on_col_header_motion(event)

    def _on_row_header_motion(self, event: tk.Event) -> None:
        """
        Summary:
            行ヘッダ上のマウス移動時に折り畳み可能行を判定し、カーソル形状を切り替えます。
        Description:
            マウス位置に対応する論理行が折り畳み可能な親行であれば hand2 カーソルを表示し、それ以外は標準へ戻します。
        Args:
            event: tk.Event - マウス移動イベント。
        Returns:
            None - 戻り値なし。
        """
        row: int | None = self._resolve_row_header_row(event)
        cursor_name: str = "hand2" if row is not None and row in self._get_fold_ranges() else ""
        self.cvs_row_header.configure(cursor=cursor_name)

    def _on_row_header_leave(self, _event: tk.Event) -> None:
        """
        Summary:
            行ヘッダからマウスが離れた際にカーソル形状を標準へ戻します。
        Description:
            行ヘッダキャンバスの cursor 設定を空文字へ戻します。
        Args:
            _event: tk.Event - マウス離脱イベント。
        Returns:
            None - 戻り値なし。
        """
        self.cvs_row_header.configure(cursor="")

    def _on_row_header_click(self, event: tk.Event) -> None:
        """
        Summary:
            行ヘッダ左クリック時に編集確定、折り畳み対象行の開閉トグル、またはフォーカス移動を行います。
        Description:
            編集中のセルがあれば確定し、クリック行が折り畳み可能な親行であれば折り畳み状態を切り替えます。
            それ以外の行の場合はデータ本体キャンバスへフォーカスを移します。
        Args:
            event: tk.Event - マウス左クリックイベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        row: int | None = self._resolve_row_header_row(event)
        if row is not None and row in self._get_fold_ranges():
            self._toggle_fold_row(row)
            return
        self.cvs_sheet.focus_set()

    def _on_row_header_right_click(self, event: tk.Event) -> None:
        """
        Summary:
            行ヘッダ右クリック時に対象論理行の先頭列を選択して行操作メニューを表示します。
        Description:
            編集中セルを確定した上でクリック位置に対応する表示行から論理行を解決し、
            先頭列 (row, 0) を選択してコンテキストメニューを展開します。
        Args:
            event: tk.Event - マウス右クリックイベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        row: int | None = self._resolve_row_header_row(event)
        if row is None:
            return
        self._select_cell(row, 0)
        try:
            self.mnu_sheet_row.tk_popup(event.x_root, event.y_root)
        finally:
            self.mnu_sheet_row.grab_release()

    def _on_canvas_click(self, event: tk.Event) -> None:
        """
        Summary:
            キャンバスシングルクリック時に対象セルを選択状態にし、ドラッグ範囲選択を開始します。
        Description:
            編集中のセルがあれば確定し、有効なデータセル上であればドラッグ中フラグを立ててそのセルを選択します。
        Args:
            event: tk.Event - マウスクリックイベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        target: tuple[int, int] | None = self._resolve_cell_from_event(event)
        if target is None:
            self._is_dragging_selection = False
            self.cvs_sheet.focus_set()
            return
        self._is_dragging_selection = True
        self._select_cell(target[0], target[1])

    def _on_canvas_drag(self, event: tk.Event) -> None:
        """
        Summary:
            キャンバス左ドラッグ中に選択終端セルを追従させて矩形範囲選択を更新します。
        Description:
            ドラッグ状態かつ起点セルが確定している場合、キャンバス外も含めてクランプ座標を算出し、
            終端セルが変化したときのみ再描画および可視範囲スクロールを実行します。
        Args:
            event: tk.Event - マウス左ドラッグイベント。
        Returns:
            None - 戻り値なし。
        """
        if not self._is_dragging_selection or self._selected_cell is None:
            return
        target: tuple[int, int] = self._resolve_clamped_cell_from_event(event)
        if target == self._selection_end:
            return
        self._selection_end = target
        self.redraw_sheet()
        self._ensure_cell_visible(target[0], target[1])

    def _on_canvas_release(self, _event: tk.Event) -> None:
        """
        Summary:
            キャンバス左ボタン解放時にドラッグ範囲選択状態を終了します。
        Description:
            マウス左ドラッグによる範囲選択中フラグを解除します。
        Args:
            _event: tk.Event - マウス左ボタン解放イベント。
        Returns:
            None - 戻り値なし。
        """
        self._is_dragging_selection = False

    def _on_canvas_shift_click(self, event: tk.Event) -> None:
        """
        Summary:
            Shift+クリック時に現在の選択起点からクリック位置までを矩形選択します。
        Description:
            編集中セルがあれば確定し、既存の選択起点がある場合は終端セルを更新して再描画・追従します。
            選択起点が未設定の場合は通常クリックと同様に起点セルを選択します。
        Args:
            event: tk.Event - Shift+マウスクリックイベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        target: tuple[int, int] | None = self._resolve_cell_from_event(event)
        if target is None:
            self._is_dragging_selection = False
            self.cvs_sheet.focus_set()
            return
        self._is_dragging_selection = True
        if self._selected_cell is None:
            self._select_cell(target[0], target[1])
            return
        self._selection_end = target
        self.redraw_sheet()
        self._ensure_cell_visible(target[0], target[1])
        self.cvs_sheet.focus_set()

    def _on_canvas_double_click(self, event: tk.Event) -> None:
        """
        Summary:
            キャンバスダブルクリック時に対象セルの編集を開始します。
        Description:
            クリック位置が有効なデータセル上であれば重ね合わせ編集を開始します。
        Args:
            event: tk.Event - マウスダブルクリックイベント。
        Returns:
            None - 戻り値なし。
        """
        target: tuple[int, int] | None = self._resolve_cell_from_event(event)
        if target is None:
            return
        self._start_cell_edit(target[0], target[1])

    def _on_canvas_right_click(self, event: tk.Event) -> None:
        """
        Summary:
            キャンバス右クリック時に選択範囲を維持または対象セルを選択してコンテキストメニューを表示します。
        Description:
            編集中セルを確定し、右クリック位置が現在の選択範囲内であれば選択範囲を保持してフォーカスを戻し、
            範囲外であれば該当セルを選択した上で行操作メニューを展開します。
        Args:
            event: tk.Event - マウス右クリックイベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        target: tuple[int, int] | None = self._resolve_cell_from_event(event)
        if target is None:
            return
        bounds: tuple[int, int, int, int] | None = self._get_selection_bounds()
        in_selection: bool = (
            bounds is not None
            and bounds[0] <= target[0] <= bounds[1]
            and bounds[2] <= target[1] <= bounds[3]
        )
        # 矩形選択範囲内の右クリック時は範囲罫線設定等のため選択範囲を維持する
        if in_selection:
            self.cvs_sheet.focus_set()
        else:
            self._select_cell(target[0], target[1])
        try:
            self.mnu_sheet_row.tk_popup(event.x_root, event.y_root)
        finally:
            self.mnu_sheet_row.grab_release()

    def _on_canvas_move_key(self, _event: tk.Event, d_row: int, d_col: int) -> str:
        """
        Summary:
            選択状態での方向移動キー押下時に選択枠を移動します。
        Description:
            未選択時は R0C0 を選択し、選択済み時は相対移動量に応じて選択セルを移動します。
        Args:
            _event: tk.Event - キーイベント。
            d_row: int - 行方向の移動量。
            d_col: int - 列方向の移動量。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if self._selected_cell is None:
            self._select_cell(0, 0)
        else:
            self._move_selection_from(self._selected_cell[0], self._selected_cell[1], d_row, d_col)
        return "break"

    def _on_canvas_shift_arrow(self, _event: tk.Event, d_row: int, d_col: int) -> str:
        """
        Summary:
            Shift+矢印キー押下時に選択終端セルを移動し、矩形選択範囲を拡張・縮小します。
        Description:
            終端セルを基準に移動先座標を算出し、現行グリッド端を超える場合は自動拡張した上で
            先に scrollregion を再描画更新してから可視範囲スクロールを実行します。
        Args:
            _event: tk.Event - Shift+矢印キーイベント。
            d_row: int - 行方向の移動量。
            d_col: int - 列方向の移動量。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if self._selected_cell is None:
            return "break"
        base_end: tuple[int, int] = (
            self._selection_end if self._selection_end is not None else self._selected_cell
        )
        new_row: int = base_end[0]
        if d_row != 0:
            visible_rows: list[int] = self._get_visible_rows()
            if visible_rows:
                cur_vis: int = self._find_visible_row_index(visible_rows, base_end[0])
                next_vis: int = cur_vis + d_row
                if next_vis < 0:
                    new_row = visible_rows[0]
                elif next_vis >= len(visible_rows):
                    self._row_count += 1
                    new_row = self._row_count - 1
                else:
                    new_row = visible_rows[next_vis]
            else:
                new_row = max(0, base_end[0] + d_row)
                if new_row >= self._row_count:
                    self._row_count = new_row + 1
        new_col: int = max(0, base_end[1] + d_col)
        if new_col >= self._col_count:
            self._col_count = new_col + 1
        self._selection_end = (new_row, new_col)
        # 拡張後の scrollregion を確定させてから可視範囲スクロールを追従させる
        self.redraw_sheet()
        self._ensure_cell_visible(new_row, new_col)
        return "break"

    def _on_canvas_f2_key(self, _event: tk.Event) -> str:
        """
        Summary:
            選択状態での F2 キー押下時に現在選択中セルの編集を開始します。
        Description:
            セルが選択されている場合に重ね合わせ編集を開始します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if self._selected_cell is not None:
            self._start_cell_edit(self._selected_cell[0], self._selected_cell[1])
        return "break"

    def _copy_selection_to_clipboard(self) -> None:
        """
        Summary:
            現在の選択範囲のうち表示されている行を TSV 形式でクリップボードへコピーします。
        Description:
            選択矩形範囲のうち現在表示されている行のセル値のみをタブ区切り・改行区切りの TSV 文字列へ整形し、
            OS クリップボードへ設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        bounds: tuple[int, int, int, int] | None = self._get_selection_bounds()
        if bounds is None:
            return
        min_row, max_row, min_col, max_col = bounds
        visible_set: set[int] = set(self._get_visible_rows())
        lines: list[str] = [
            "\t".join(
                self._cells.get(f"R{row}C{col}", "")
                for col in range(min_col, max_col + 1)
            )
            for row in range(min_row, max_row + 1)
            if row in visible_set
        ]
        # 選択行がすべて折り畳み中で可視行が無い場合は既存クリップボードを保護して終了する
        if not lines:
            return
        tsv_text: str = "\n".join(lines)
        self.clipboard_clear()
        self.clipboard_append(tsv_text)
        self.update_idletasks()

    def _clear_selected_cells(self) -> None:
        """
        Summary:
            現在の選択範囲のうち表示されている行の非空セルを一括消去します。
        Description:
            表示行限定の選択矩形範囲内に非空セルが 1 件以上存在する場合のみ Undo 履歴を 1 回記録し、
            該当セルを削除して折り畳み整合性整理・再描画・変更イベント発火を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        bounds: tuple[int, int, int, int] | None = self._get_selection_bounds()
        if bounds is None:
            return
        min_row, max_row, min_col, max_col = bounds
        visible_set: set[int] = set(self._get_visible_rows())
        target_keys: list[str] = [
            f"R{row}C{col}"
            for row in range(min_row, max_row + 1)
            if row in visible_set
            for col in range(min_col, max_col + 1)
            if f"R{row}C{col}" in self._cells
        ]
        if not target_keys:
            return
        self._push_undo_snapshot()
        for key in target_keys:
            self._cells.pop(key, None)
        self._prune_collapsed_rows()
        self.redraw_sheet()
        fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_CELLS_CHANGE, scope=self._event_scope)

    def _set_selected_cell_value(self, text: str) -> None:
        """
        Summary:
            現在選択中の単一セルへ指定文字列を上書き設定します。
        Description:
            未選択・インデントロック対象・現在値と同値の場合は何もしません。
            変更時は Undo 履歴を記録して値を設定し、再描画および変更通知イベントを発火します。
        Args:
            text: str - 設定する文字列。
        Returns:
            None - 戻り値なし。
        """
        if self._selected_cell is None:
            return
        row_idx, col_idx = self._selected_cell
        if self._is_cell_locked(row_idx, col_idx):
            return
        key: str = f"R{row_idx}C{col_idx}"
        if self._cells.get(key, "") == text:
            return
        self._push_undo_snapshot()
        if text:
            self._cells[key] = text
            # 境界行・境界列への非空入力時は次の入力に備えて1行・1列先読み拡張する
            if row_idx >= self._row_count - 1:
                self._row_count = row_idx + 2
            if col_idx >= self._col_count - 1:
                self._col_count = col_idx + 2
        else:
            self._cells.pop(key, None)
        self._selection_end = self._selected_cell
        self._prune_collapsed_rows()
        self.redraw_sheet()
        fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_CELLS_CHANGE, scope=self._event_scope)

    def _on_canvas_delete_key(self, _event: tk.Event) -> str:
        """
        Summary:
            選択状態での Delete / BackSpace キー押下時に選択範囲内のセル内容を一括消去します。
        Description:
            共通消去ヘルパーを呼び出して表示行内の選択セルを一括消去します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._clear_selected_cells()
        return "break"

    def _on_canvas_copy_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+C キー押下時に現在の選択範囲のうち表示されている行を TSV 形式でクリップボードへコピーします。
        Description:
            共通コピーヘルパーを呼び出して OS クリップボードへ TSV 文字列を設定します。
        Args:
            _event: tk.Event - Ctrl+C キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._copy_selection_to_clipboard()
        return "break"

    def _on_canvas_cut_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+X キー押下時に選択範囲を TSV 形式でコピーして表示行内のセルを一括消去します。
        Description:
            未選択時はイベント抑止のみ行い、選択時は共通コピー処理・共通消去処理を順に実行します。
        Args:
            _event: tk.Event - Ctrl+X キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if self._get_selection_bounds() is None:
            return "break"
        self._copy_selection_to_clipboard()
        self._clear_selected_cells()
        return "break"

    def _on_canvas_insert_date_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+; キー押下時に現在選択中セルへ本日の日付（YYYY/MM/DD）を設定します。
        Description:
            選択セルの値を現在日付文字列へ置き換えます。
        Args:
            _event: tk.Event - Ctrl+; キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._set_selected_cell_value(datetime.now().strftime("%Y/%m/%d"))
        return "break"

    def _on_canvas_insert_time_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+: キー押下時に現在選択中セルへ現在時刻（HH:MM）を設定します。
        Description:
            選択セルの値を現在時刻文字列へ置き換えます。
        Args:
            _event: tk.Event - Ctrl+: キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._set_selected_cell_value(datetime.now().strftime("%H:%M"))
        return "break"

    def _on_canvas_paste_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+V キー押下時にクリップボードの TSV データを現在の選択起点から一括貼り付けします。
        Description:
            クリップボードのテキストを TSV 解析し、変更がある場合は Undo スナップショットを 1 回記録して
            論理行範囲へ一括反映します。対象範囲を隠す折り畳みは自動展開し、貼り付け範囲全体を選択状態にして
            再描画・スクロール追従・IME 同期を行います。
        Args:
            _event: tk.Event - Ctrl+V キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        bounds: tuple[int, int, int, int] | None = self._get_selection_bounds()
        if bounds is None:
            return "break"
        try:
            raw_text: str = self.clipboard_get()
        except tk.TclError:
            return "break"
        if not raw_text:
            return "break"

        parsed_rows: list[list[str]] = self._parse_tsv_clipboard(raw_text)
        max_cols: int = max((len(row_vals) for row_vals in parsed_rows), default=0)
        if max_cols == 0:
            return "break"

        start_row: int = bounds[0]
        start_col: int = bounds[2]
        end_row: int = start_row + len(parsed_rows) - 1
        end_col: int = start_col + max_cols - 1
        prev_fold_ranges: dict[int, int] = self._get_fold_ranges()

        updates: list[tuple[str, str]] = []
        has_changes: bool = False
        for row_offset, row_vals in enumerate(parsed_rows):
            for col_offset, val in enumerate(row_vals):
                key: str = f"R{start_row + row_offset}C{start_col + col_offset}"
                updates.append((key, val))
                if val != self._cells.get(key, ""):
                    has_changes = True

        # 値変化がある貼り付けのみ履歴を 1 回積み、空文字は辞書から削除してインデントロック範囲を再計算させる
        if has_changes:
            self._push_undo_snapshot()
            for key, val in updates:
                if val:
                    self._cells[key] = val
                else:
                    self._cells.pop(key, None)

        if end_row >= self._row_count:
            self._row_count = end_row + 1
        if end_col >= self._col_count:
            self._col_count = end_col + 1

        self._expand_rows_covering(start_row, end_row, extra_ranges=prev_fold_ranges)
        self._prune_collapsed_rows()
        prev_selected: tuple[int, int] | None = self._selected_cell
        self._selected_cell = (start_row, start_col)
        self._selection_end = (end_row, end_col)
        # 拡張後の scrollregion を確定させてから起点セルへ可視スクロール追従する
        self.redraw_sheet()
        self._ensure_cell_visible(start_row, start_col)
        self._sync_ime_caret()
        if has_changes:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_CELLS_CHANGE, scope=self._event_scope)
        if prev_selected != self._selected_cell:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)
        return "break"

    def _on_border_menu_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+1 キー押下時に現在選択中セル付近へ罫線設定メニューをポップアップ表示します。
        Description:
            編集中セルを確定した上で選択セルを可視範囲へ収め、
            スクロールオフセット補正およびビューポート内クランプを行ったスクリーン座標に罫線サブメニューを展開します。
        Args:
            _event: tk.Event - Ctrl+1 キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self.commit_cell_edit()
        if self._selected_cell is None:
            return "break"
        sel_row, sel_col = self._selected_cell
        self._ensure_cell_visible(sel_row, sel_col)
        visible_rows: list[int] = self._get_visible_rows()
        if not visible_rows:
            return "break"
        vis_idx: int = self._find_visible_row_index(visible_rows, sel_row)
        col_edges: list[int] = self._get_col_edges()
        cell_x0: int = col_edges[sel_col]
        cell_y1: int = (vis_idx + 1) * self._cell_height
        # スクロールオフセットを差し引きビューポート内にクランプしてスクリーン座標へ変換する
        view_w: int = max(1, self.cvs_sheet.winfo_width())
        view_h: int = max(1, self.cvs_sheet.winfo_height())
        local_x: int = max(0, min(int(cell_x0 - self.cvs_sheet.canvasx(0)), view_w - 1))
        local_y: int = max(0, min(int(cell_y1 - self.cvs_sheet.canvasy(0)), view_h - 1))
        popup_x: int = self.cvs_sheet.winfo_rootx() + local_x
        popup_y: int = self.cvs_sheet.winfo_rooty() + local_y
        try:
            self.mnu_sheet_borders.tk_popup(popup_x, popup_y)
        finally:
            self.mnu_sheet_borders.grab_release()
        return "break"

    def _on_border_clear_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+Shift+_ キー押下時に現在の選択範囲の罫線を解除します。
        Description:
            罫線プリセット "none" を適用し、イベント伝播を抑止します。
        Args:
            _event: tk.Event - Ctrl+Shift+_ キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._apply_border_preset("none")
        return "break"

    def _apply_border_preset(self, preset: str) -> None:
        """
        Summary:
            現在の選択範囲に対して指定プリセットの罫線設定を適用します。
        Description:
            "grid"（格子）・"outer"（外枠）・"bottom"（下罫線）・"none"（罫線なし）を適用します。
            "none" 時は選択範囲外周に隣接するセルの対向辺も除去して境界線の残存を防ぎます。
            変更が発生した場合のみ Undo スナップショットを記録して再描画します。
        Args:
            preset: str - 適用する罫線プリセット名（"grid" / "outer" / "bottom" / "none"）。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()
        selection_bounds: tuple[int, int, int, int] | None = self._get_selection_bounds()
        if selection_bounds is None:
            return
        min_row, max_row, min_col, max_col = selection_bounds
        new_borders: dict[str, str] = dict(self._borders)

        if preset == "none":
            for row in range(min_row, max_row + 1):
                for col in range(min_col, max_col + 1):
                    new_borders.pop(f"R{row}C{col}", None)
            # 選択範囲の共有境界線を確実に消去するため、隣接外周セルの対向辺もあわせて除去する
            if min_row > 0:
                for col in range(min_col, max_col + 1):
                    self._remove_border_side(new_borders, min_row - 1, col, "b")
            for col in range(min_col, max_col + 1):
                self._remove_border_side(new_borders, max_row + 1, col, "t")
            if min_col > 0:
                for row in range(min_row, max_row + 1):
                    self._remove_border_side(new_borders, row, min_col - 1, "r")
            for row in range(min_row, max_row + 1):
                self._remove_border_side(new_borders, row, max_col + 1, "l")
        elif preset == "grid":
            for row in range(min_row, max_row + 1):
                for col in range(min_col, max_col + 1):
                    self._add_border_sides(new_borders, row, col, "trbl")
        elif preset == "outer":
            for row in range(min_row, max_row + 1):
                for col in range(min_col, max_col + 1):
                    sides: str = ""
                    if row == min_row:
                        sides += "t"
                    if col == max_col:
                        sides += "r"
                    if row == max_row:
                        sides += "b"
                    if col == min_col:
                        sides += "l"
                    if sides:
                        self._add_border_sides(new_borders, row, col, sides)
        elif preset == "bottom":
            for col in range(min_col, max_col + 1):
                self._add_border_sides(new_borders, max_row, col, "b")

        if new_borders == self._borders:
            return
        self._push_undo_snapshot()
        self._borders = new_borders
        self.redraw_sheet()
        self.cvs_sheet.focus_set()

    def _restore_history_snapshot(
        self,
        cells: dict[str, str],
        borders: dict[str, str],
        selected_cell: tuple[int, int] | None,
    ) -> None:
        """
        Summary:
            Undo / Redo で取得したスナップショットを現在のシート状態へ復元します。
        Description:
            セル辞書・罫線辞書・選択座標を反映してグリッド拡張および折り畳み整合性整理を行い、
            復元後の選択セルが折り畳みに隠れている場合は対象範囲を展開して再描画・可視化・IME同期を実行します。
            セル値に変化がある場合のみ cvs_sheet_cells_change を発火します。
        Args:
            cells: dict[str, str] - 復元するセル辞書。
            borders: dict[str, str] - 復元する罫線辞書。
            selected_cell: tuple[int, int] | None - 復元する選択セル座標。
        Returns:
            None - 戻り値なし。
        """
        prev_selected: tuple[int, int] | None = self._selected_cell
        cells_changed: bool = cells != self._cells
        self._cells = cells
        self._borders = borders
        self._selected_cell = selected_cell
        self._selection_end = selected_cell
        self._expand_grid_for_cells()
        self._prune_collapsed_rows()
        if (
            self._selected_cell is not None
            and self._selected_cell[0] not in self._get_visible_rows()
        ):
            self._expand_rows_covering(self._selected_cell[0], self._selected_cell[0])
        self.redraw_sheet()
        if self._selected_cell is not None:
            self._ensure_cell_visible(self._selected_cell[0], self._selected_cell[1])
        self._sync_ime_caret()
        if cells_changed:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_CELLS_CHANGE, scope=self._event_scope)
        if prev_selected != self._selected_cell:
            fws_gui_wgt_window.emit_event(self, self.EVENT_CVS_SHEET_SELECT, self._selected_cell, scope=self._event_scope)

    def _on_canvas_undo_key(self, _event: tk.Event) -> str:
        """
        Summary:
            選択状態での Ctrl+Z キー押下時に直前の変更を元に戻します。
        Description:
            現在状態を Redo スタックへ退避して Undo スタックから復元し、再描画・スクロール追従します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if not self._undo_stack:
            return "break"
        self._redo_stack.append((dict(self._cells), dict(self._borders), self._selected_cell))
        prev_cells, prev_borders, prev_selected = self._undo_stack.pop()
        self._restore_history_snapshot(prev_cells, prev_borders, prev_selected)
        return "break"

    def _on_canvas_redo_key(self, _event: tk.Event) -> str:
        """
        Summary:
            選択状態での Ctrl+Y キー押下時に取り消した変更をやり直します。
        Description:
            現在状態を Undo スタックへ退避して Redo スタックから復元し、再描画・スクロール追従します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if not self._redo_stack:
            return "break"
        self._undo_stack.append((dict(self._cells), dict(self._borders), self._selected_cell))
        if len(self._undo_stack) > self._max_undo_history:
            self._undo_stack.pop(0)
        next_cells, next_borders, next_selected = self._redo_stack.pop()
        self._restore_history_snapshot(next_cells, next_borders, next_selected)
        return "break"

    def _on_canvas_insert_row_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+Alt+I キー押下時に選択行の上へ空行を挿入します。
        Description:
            _insert_row_above_selected() を呼び出して行挿入を実行します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._insert_row_above_selected()
        return "break"

    def _on_canvas_delete_row_key(self, _event: tk.Event) -> str:
        """
        Summary:
            Ctrl+Alt+D キー押下時に選択行を削除します。
        Description:
            _delete_selected_row() を呼び出して行削除を実行します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._delete_selected_row()
        return "break"

    def _on_canvas_key_press(self, event: tk.Event) -> str | None:
        """
        Summary:
            セル選択状態での直接文字入力時に、その文字を初期値として編集を開始または追記します。
        Description:
            修飾キー（Control / Alt）なしの印字可能文字または全角スペースが入力された場合に、
            未編集状態であれば現在選択中セルの上書き編集を開始し、Windows IME の連続確定キューにより
            すでにエディタが開いている場合は既存エディタの末尾へ追記してイベント伝播を抑止します。
        Args:
            event: tk.Event - キー押下イベント。
        Returns:
            str | None - 編集を開始または追記した場合は "break"、対象外キーの場合は None。
        """
        if self._selected_cell is None:
            return None
        # Windows Tkinter では 0x0008 が NumLock のためマスクせず、Control(0x0004)・Alt(0x20000) のみ除外する
        if int(event.state) & (0x0004 | 0x20000):
            return None
        # 全角スペース(\u3000)は isprintable() が False になるため明示許可し、制御文字のみ除外する
        if not event.char or not all(ch.isprintable() or ch == "\u3000" for ch in event.char):
            return None
        # Windows IME 確定文字列は 1 文字ずつ連続 <KeyPress> として到達するため、2 文字目以降は既存エディタへ追記する
        if self.ent_cell_editor is not None:
            self.ent_cell_editor.insert(tk.END, event.char)
            self.ent_cell_editor.icursor(tk.END)
            return "break"
        self._start_cell_edit(
            self._selected_cell[0],
            self._selected_cell[1],
            initial_text=event.char,
        )
        return "break"

    def _on_canvas_mouse_wheel(self, event: tk.Event) -> None:
        """
        Summary:
            キャンバス上での縦方向マウスホイールスクロールを処理します。
        Description:
            ホイール回転量に応じてキャンバスを縦スクロールします。
        Args:
            event: tk.Event - マウスホイールイベント。
        Returns:
            None - 戻り値なし。
        """
        # Windows の標準マウスホイール刻み幅（120単位）をスクロールユニットへ換算する
        self.cvs_sheet.yview_scroll(-1 * (event.delta // 120), "units")

    def _on_canvas_shift_mouse_wheel(self, event: tk.Event) -> None:
        """
        Summary:
            キャンバス上での Shift+マウスホイールによる横スクロールを処理します。
        Description:
            ホイール回転量に応じてキャンバスを横スクロールします。
        Args:
            event: tk.Event - Shift+マウスホイールイベント。
        Returns:
            None - 戻り値なし。
        """
        # Windows の標準マウスホイール刻み幅（120単位）を横スクロールユニットへ換算する
        self.cvs_sheet.xview_scroll(-1 * (event.delta // 120), "units")

    def _on_editor_commit_and_move(self, _event: tk.Event, d_row: int, d_col: int) -> str:
        """
        Summary:
            セル編集中に確定移動キーが押された際に入力を確定して次セルを選択します。
        Description:
            現在編集中の座標を控えた上で確定処理を行い、指定移動量先のセルを選択状態にします。
        Args:
            _event: tk.Event - キーイベント。
            d_row: int - 行方向の移動量。
            d_col: int - 列方向の移動量。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        if self._editing_cell is None:
            return "break"
        row, col = self._editing_cell
        self.commit_cell_edit()
        self._move_selection_from(row, col, d_row, d_col)
        return "break"

    def _insert_text_into_editor(self, text: str) -> None:
        """
        Summary:
            セル編集中 Entry のカーソル位置へ指定文字列を挿入します。
        Description:
            選択範囲がある場合は先に削除し、挿入位置（tk.INSERT）へ文字列を差し込みます。
        Args:
            text: str - 挿入する文字列。
        Returns:
            None - 戻り値なし。
        """
        if self.ent_cell_editor is None:
            return
        if self.ent_cell_editor.selection_present():
            self.ent_cell_editor.delete(tk.SEL_FIRST, tk.SEL_LAST)
        self.ent_cell_editor.insert(tk.INSERT, text)

    def _on_editor_insert_date_key(self, _event: tk.Event) -> str:
        """
        Summary:
            セル編集中に Ctrl+; キーが押された際に現在日付（YYYY/MM/DD）をカーソル位置へ挿入します。
        Description:
            選択範囲がある場合は置換する形で日付文字列を挿入します。
        Args:
            _event: tk.Event - Ctrl+; キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._insert_text_into_editor(datetime.now().strftime("%Y/%m/%d"))
        return "break"

    def _on_editor_insert_time_key(self, _event: tk.Event) -> str:
        """
        Summary:
            セル編集中に Ctrl+: キーが押された際に現在時刻（HH:MM）をカーソル位置へ挿入します。
        Description:
            選択範囲がある場合は置換する形で時刻文字列を挿入します。
        Args:
            _event: tk.Event - Ctrl+: キーイベント。
        Returns:
            str - Tkinter 標準イベント伝播抑止用の "break"。
        """
        self._insert_text_into_editor(datetime.now().strftime("%H:%M"))
        return "break"

    def _on_editor_focus_out(self, _event: tk.Event) -> None:
        """
        Summary:
            セルエディタのフォーカス喪失時に編集内容を確定します。
        Description:
            現在編集中のセル値をシートへ保存してエディタを閉じます。
        Args:
            _event: tk.Event - フォーカス喪失イベント。
        Returns:
            None - 戻り値なし。
        """
        self.commit_cell_edit()

    def _on_editor_escape(self, _event: tk.Event) -> str:
        """
        Summary:
            セル編集中に Escape キーが押された際の編集破棄処理を行います。
        Description:
            入力中の値を反映せずエディタを破棄し、現在セルを選択状態へ戻して再描画します。
        Args:
            _event: tk.Event - キーイベント。
        Returns:
            str - イベント伝播抑止用の "break"。
        """
        self._discard_cell_edit()
        self.redraw_sheet()
        self._sync_ime_caret()
        self.cvs_sheet.focus_set()
        return "break"
    #endregion
#endregion
