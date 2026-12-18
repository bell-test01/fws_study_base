"""
Summary:
    作業対象機器・交換パーツ・指定予備品の3階層グリッドコンポーネントモジュール。
Description:
    共通グリッド基盤（FwsViewComponentChatTemplateGridBase / RowBase）を継承し、
    最上位の「・作業対象機器登録」（FwsViewComponentChatTemplateTargetDeviceGrid / Row、allow_empty=False）、
    機器行直下に開閉展開する「・交換パーツ」（FwsViewComponentChatTemplateTargetPartGrid / Row、allow_empty=True）、
    およびパーツ行直下に開閉展開する「・指定予備品」（FwsViewComponentChatTemplateTargetSpareGrid / Row、allow_empty=False）を
    トップダウン順で定義します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_grid_base,
)
#endregion


#region classes
class FwsViewComponentChatTemplateTargetDeviceGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        作業対象機器登録グリッドコンポーネントクラス（第1階層）。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全9列（ハンドル・No・パーツ開閉・ラック番号・ホスト名・
        機器名・S/N・手順書・削除）の構成で機器明細行を管理します（初期1行・最後の1行クリア）。
        機器名・交換パーツ・R指定予備品マスタの候補供給、手順書フォルダリンク通知、
        および手順書下線リンク用フォントを含むスタイル更新を担当します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_PARTS: int = 2
    """int - 交換パーツ開閉ボタン列インデックス"""
    COL_RACK: int = 3
    """int - ラック番号列インデックス"""
    COL_HOSTNAME: int = 4
    """int - ホスト名列インデックス"""
    COL_MODEL: int = 5
    """int - 機器名列インデックス"""
    COL_SERIAL: int = 6
    """int - S/N列インデックス"""
    COL_MANUAL: int = 7
    """int - 手順書列インデックス"""
    COL_DELETE: int = 8
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 46, 50, 58, 62, 50, 62, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 44, 30, 30, 30, 30, 30, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 2, 3, 3, 2, 3, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "パーツ", "ラック番号", "ホスト名", "機器名", "S/N", "手順書", "")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_PARTS})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(self, parent: Any, **kwargs: Any) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを title_text="・作業対象機器登録", add_button_text="行追加", allow_empty=False で初期化し、
            下線リンクフォント・機種名/交換パーツ/R指定予備品候補・手順書通知用コールバック属性を初期化します。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="・作業対象機器登録",
            add_button_text="行追加",
            allow_empty=False,
            **kwargs,
        )
        self._link_font: tkfont.Font | None = None
        """tkfont.Font | None - 手順書リンク用下線フォント"""
        self._last_link_font_spec: tuple[str, int] | None = None
        """tuple[str, int] | None - 直近でリンク用フォントへ同期した基準フォント仕様"""
        self.model_candidates: list[str] = []
        """list[str] - 機器名コンボボックスの選択肢候補リスト"""
        self.part_candidates: list[str] = []
        """list[str] - 交換パーツコンボボックスの選択肢候補リスト"""
        self.r_spare_records: list[dict[str, str]] = []
        """list[dict[str, str]] - R指定予備品マスタレコードリスト"""
        self._device_docs_provider: Callable[[str], dict[str, Any]]
        """Callable[[str], dict[str, Any]] - 機種別手順書探索プロバイダ関数"""
        self._on_folder_click: Callable[[list[str], str, str], None]
        """Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数"""
    #endregion

    #region Public Methods
    def set_callbacks(
        self,
        device_docs_provider: Callable[[str], dict[str, Any]],
        on_folder_click: Callable[[list[str], str, str], None],
    ) -> None:
        """
        Summary:
            手順書検索プロバイダおよびフォルダリンククリック時コールバックを設定します。
        Description:
            機種名確定時に手順書フォルダを検索するプロバイダ関数と、
            手順書リンククリック時にフォルダを開くコールバック関数を登録します。
        Args:
            device_docs_provider: Callable[[str], dict[str, Any]] - 機種別手順書探索プロバイダ関数。
            on_folder_click: Callable[[list[str], str, str], None] - フォルダリンククリック時コールバック関数。
        Returns:
            None - 戻り値なし。
        """
        self._device_docs_provider = device_docs_provider
        self._on_folder_click = on_folder_click

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器名コンボボックスの選択肢候補リストを設定・更新します。
        Description:
            内部の model_candidates を更新した上で、表示中の全機器行のコンボボックス候補を即時更新します。
        Args:
            candidates: list[str] - 設定する機種名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.model_candidates = list(candidates)
        for row in self.rows:
            row.refresh_candidates()

    def get_model_candidates(self) -> list[str]:
        """
        Summary:
            機器名コンボボックス向けの最新候補リストを返却します。
        Description:
            保持している model_candidates リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 機種名候補文字列リスト。
        """
        return self.model_candidates

    def set_part_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            子パーツグリッドの交換パーツコンボボックス選択肢候補リストを設定・更新します。
        Description:
            内部の part_candidates を更新した上で、表示中の全機器行配下の交換パーツ子グリッド候補を即時更新します。
        Args:
            candidates: list[str] - 設定する交換パーツ名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.part_candidates = list(candidates)
        for row in self.rows:
            row.refresh_part_candidates()

    def get_part_candidates(self) -> list[str]:
        """
        Summary:
            交換パーツコンボボックス向けの最新候補リストを返却します。
        Description:
            保持している part_candidates リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名候補文字列リスト。
        """
        return self.part_candidates

    def set_r_spare_records(self, records: list[dict[str, str]]) -> None:
        """
        Summary:
            R指定予備品マスタレコードリストを設定・更新します。
        Description:
            内部の r_spare_records を更新した上で、表示中の全機器行配下の指定予備品孫グリッド候補を即時更新します。
        Args:
            records: list[dict[str, str]] - rm_number, model_name, item_name, description を含むレコード辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.r_spare_records = [dict(record) for record in records]
        for row in self.rows:
            row.refresh_r_spare_candidates()

    def get_r_spare_records(self) -> list[dict[str, str]]:
        """
        Summary:
            R指定予備品マスタレコードリストを返却します。
        Description:
            保持している r_spare_records リストを返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - R指定予備品マスタレコード辞書リスト。
        """
        return self.r_spare_records

    def get_link_font(self) -> tkfont.Font | None:
        """
        Summary:
            手順書ハイパーリンク用の下線付きフォントを取得します。
        Description:
            現在保持している下線付き tkfont.Font インスタンスを返却します。
        Args:
            なし
        Returns:
            tkfont.Font | None - 手順書リンク用下線フォント（未初期化時は None）。
        """
        return self._link_font

    def get_device_docs(self, model_name: str) -> dict[str, Any]:
        """
        Summary:
            指定機種名に紐づく手順書情報を取得します。
        Description:
            登録されている _device_docs_provider コールバックを呼び出して探索結果辞書を返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs を含む機種別ドキュメント情報辞書。
        """
        return self._device_docs_provider(model_name)

    def notify_folder_click(self, folder_paths: list[str], title: str, message: str) -> None:
        """
        Summary:
            フォルダリンククリックイベントを上位コールバックへ通知します。
        Description:
            登録されている _on_folder_click コールバックを呼び出します。
        Args:
            folder_paths: list[str] - 対象フォルダパスのリスト。
            title: str - 複数候補選択ダイアログのタイトル。
            message: str - 複数候補選択ダイアログの案内メッセージ。
        Returns:
            None - 戻り値なし。
        """
        self._on_folder_click(folder_paths, title, message)
    #endregion

    #region Private Methods
    def _configure_styles(self) -> dict[str, str]:
        """
        Summary:
            下線リンクフォントを現在フォントへ同期した上で共通グリッドスタイルを更新します。
        Description:
            _sync_link_font() で _link_font を更新し、configure_target_grid_styles(self, self._link_font) へ委譲します。
        Args:
            なし
        Returns:
            dict[str, str] - 適用されたカラーパレット辞書。
        """
        style: ttk.Style = ttk.Style(self)
        self._sync_link_font(style)
        return fws_view_component_chat_template_grid_base.configure_target_grid_styles(
            self,
            link_font=self._link_font,
        )

    def _sync_link_font(self, style: ttk.Style) -> None:
        """
        Summary:
            手順書ハイパーリンク用の下線付きフォントを基準フォントに合わせて初期化・同期します。
        Description:
            ttk.Style の "." フォントからファミリーとサイズを参照し、underline=True の
            tkfont.Font インスタンスを生成または更新します。前回同期済みフォント仕様と一致する場合は更新をスキップします。
        Args:
            style: ttk.Style - 参照対象の ttk.Style オブジェクト。
        Returns:
            None - 戻り値なし。
        """
        base_font: Any = style.configure(".", "font")
        if self._link_font is None:
            self._link_font = (
                tkfont.Font(root=self, font=base_font)
                if base_font
                else tkfont.Font(root=self)
            )
            self._link_font.configure(underline=True)
            init_info: dict[str, Any] = self._link_font.actual()
            self._last_link_font_spec = (
                str(init_info.get("family", "")),
                int(init_info.get("size", 0)),
            )
            return

        if not base_font:
            return
        try:
            named_font: tkfont.Font = tkfont.nametofont(str(base_font))
            actual_info: dict[str, Any] = named_font.actual()
        except tk.TclError:
            tmp_font: tkfont.Font = tkfont.Font(root=self, font=base_font)
            actual_info = tmp_font.actual()
        font_spec: tuple[str, int] = (
            str(actual_info.get("family", "")),
            int(actual_info.get("size", 0)),
        )
        # 基準フォント仕様が未変化なら再設定をスキップし、不要なスタイル更新を抑止
        if font_spec == self._last_link_font_spec:
            return
        self._link_font.configure(
            family=font_spec[0],
            size=font_spec[1],
            underline=True,
        )
        self._last_link_font_spec = font_spec

    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateTargetDeviceRow:
        """
        Summary:
            作業対象機器登録用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateTargetDeviceRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期機器データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateTargetDeviceRow - 生成された機器明細行。
        """
        return FwsViewComponentChatTemplateTargetDeviceRow(
            grid_parent=self._frm_grid,
            grid_component=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateTargetDeviceRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        作業対象機器登録グリッドの1行分明細および配下交換パーツ子グリッド管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全9列分のセル（ハンドル・No・パーツ開閉・
        ラック番号・ホスト名・機器名・S/N・手順書ハイパーリンク・削除）と、直下の子パーツグリッド展開行
        （frm_child_row + FwsViewComponentChatTemplateTargetPartGrid）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        grid_component: FwsViewComponentChatTemplateTargetDeviceGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親機器グリッド参照、初期データ辞書、入力ウィジェット属性、子パーツグリッド参照、および手順書候補状態を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親グリッド本体フレーム。
            grid_component: FwsViewComponentChatTemplateTargetDeviceGrid - 親機器グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する機器データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=grid_component,
            initial_data=initial_data,
        )
        self._device_grid: FwsViewComponentChatTemplateTargetDeviceGrid = grid_component
        """FwsViewComponentChatTemplateTargetDeviceGrid - 親機器グリッドコンポーネント"""
        self._btn_parts: ttk.Button
        """ttk.Button - 交換パーツ子グリッド開閉ボタン"""
        self._ent_rack_name: ttk.Entry
        """ttk.Entry - ラック番号入力テキストボックス"""
        self._ent_hostname: ttk.Entry
        """ttk.Entry - ホスト名入力テキストボックス"""
        self._cmb_model: ttk.Combobox
        """ttk.Combobox - 機器名選択コンボボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - S/N入力テキストボックス"""
        self._lbl_manual: ttk.Label
        """ttk.Label - 手順書ハイパーリンク表示ラベル"""
        self._part_grid: FwsViewComponentChatTemplateTargetPartGrid
        """FwsViewComponentChatTemplateTargetPartGrid - 配下の交換パーツ子グリッド"""
        self._manual_dirs: list[str] = []
        """list[str] - 検索ヒットした手順書フォルダパスリスト"""
        self._last_refreshed_model: str = ""
        """str - 直近で手順書検索を実行した機種名"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全9列セルおよび直下の交換パーツ子グリッド展開行を構築・バインドします。
        Description:
            9列の各セルウィジェットを構築し、初期データの反映・機種名連動手順書更新・手順書クリックイベントを接続した上で、
            全列横断の frm_child_row 内に FwsViewComponentChatTemplateTargetPartGrid をマウントします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._device_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._device_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._device_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._device_grid.COL_PARTS:
                self._btn_parts = self._create_toggle_button_cell(frm_cell, self.toggle_parts)
            elif col_idx == self._device_grid.COL_RACK:
                self._ent_rack_name = self._create_entry_cell(frm_cell)
            elif col_idx == self._device_grid.COL_HOSTNAME:
                self._ent_hostname = self._create_entry_cell(frm_cell)
            elif col_idx == self._device_grid.COL_MODEL:
                self._cmb_model = self._create_combobox_cell(
                    frm_cell,
                    self._device_grid.get_model_candidates,
                    on_selected=self._refresh_docs,
                )
                self._cmb_model.bind("<FocusOut>", self._on_model_confirm, add="+")
                self._cmb_model.bind("<Return>", self._on_model_confirm, add="+")
            elif col_idx == self._device_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._device_grid.COL_MANUAL:
                self._lbl_manual = ttk.Label(
                    frm_cell,
                    text="",
                    style="TargetDeviceGridCellEven.TLabel",
                    width=1,
                    anchor=tk.W,
                    font="",
                )
                self._lbl_manual.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)
                # セル余白クリックでもリンクを開けるようセルフレームとラベルの両方にバインド
                frm_cell.bind("<Button-1>", self._on_manual_click, add="+")
                self._lbl_manual.bind("<Button-1>", self._on_manual_click, add="+")
            elif col_idx == self._device_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self._ent_rack_name.insert(0, str(self._initial_data.get("rack_name", "")))
        self._ent_hostname.insert(0, str(self._initial_data.get("hostname", "")))
        self._cmb_model.set(str(self._initial_data.get("model_name", "")))
        self._ent_serial.insert(0, str(self._initial_data.get("serial_number", "")))
        self._refresh_docs()

        self.frm_child_row = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._part_grid = FwsViewComponentChatTemplateTargetPartGrid(
            self.frm_child_row,
            device_grid=self._device_grid,
            on_geometry_change=self._device_grid.sync_geometry,
        )
        planned_parts: list[dict[str, Any]] = list(self._initial_data.get("planned_parts") or [])
        self._mount_child_grid(self._part_grid, initial_data=planned_parts)

    def toggle_parts(self) -> None:
        """
        Summary:
            交換パーツ子グリッドの展開/折りたたみを切り替えます。
        Description:
            基底クラスの _toggle_child_grid() を呼び出し、子グリッド表示状態および親 Canvas 高さを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._toggle_child_grid()

    def refresh_candidates(self) -> None:
        """
        Summary:
            機器名コンボボックスの候補一覧を最新化します。
        Description:
            親機器グリッドから最新の機種名候補リストを取得し、_cmb_model の選択肢へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_model.configure(values=self._device_grid.get_model_candidates())

    def refresh_part_candidates(self) -> None:
        """
        Summary:
            配下の交換パーツ子グリッドにおける交換パーツ候補一覧を最新化します。
        Description:
            _part_grid.refresh_candidates() を呼び出して子パーツ行のコンボボックス選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._part_grid.refresh_candidates()

    def refresh_r_spare_candidates(self) -> None:
        """
        Summary:
            配下の交換パーツ子グリッド配下にある指定予備品孫グリッドの候補一覧を最新化します。
        Description:
            _part_grid.refresh_r_spare_candidates() を呼び出して孫予備品行の候補を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._part_grid.refresh_r_spare_candidates()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            機器行および配下の交換パーツ・指定予備品入力データを取得します。
        Description:
            ラック番号・ホスト名・機種名・S/Nの各入力値の前後空白を除去し、
            配下の交換パーツ子グリッドの get_data() 結果を含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 機器データ辞書（rack_name, hostname, model_name, serial_number, planned_parts）。
        """
        return {
            "rack_name": str(self._ent_rack_name.get()).strip(),
            "hostname": str(self._ent_hostname.get()).strip(),
            "model_name": str(self._cmb_model.get()).strip(),
            "serial_number": str(self._ent_serial.get()).strip(),
            "planned_parts": self._part_grid.get_data(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            行の全入力欄・手順書リンク表示および配下の交換パーツ子グリッドを初期状態へリセットします。
        Description:
            1行目のみの状態で削除ボタンが押された際に、ラック番号・ホスト名・S/N の Entry を空にし、
            機器名 Combobox の選択値クリアおよび候補復元を行い、手順書リンク表示と子パーツグリッド（0件）を初期状態へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_rack_name.delete(0, tk.END)
        self._ent_hostname.delete(0, tk.END)
        self._cmb_model.set("")
        self._ent_serial.delete(0, tk.END)
        self.refresh_candidates()
        self._last_refreshed_model = ""
        self._manual_dirs = []
        self._apply_manual_link()
        self._part_grid.clear_rows()
    #endregion

    #region Private Methods
    def _apply_extra_row_style(self, is_even: bool) -> None:
        """
        Summary:
            行のストライプ変更時に手順書ハイパーリンクラベルのスタイルを更新します。
        Description:
            リンク有無および偶数/奇数状態に応じたスタイル・下線フォント・カーソルを適用します。
        Args:
            is_even: bool - 偶数インデックス行の場合は True。
        Returns:
            None - 戻り値なし。
        """
        self._apply_manual_link_style()

    def _on_model_confirm(self, _event: Any = None) -> None:
        """
        Summary:
            機器名コンボボックスの確定操作時に手順書表示を更新します。
        Description:
            フォーカス喪失または Return キー押下時に現在入力中の機種名に基づき手順書リンク表示を最新化します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        self._refresh_docs()

    def _on_manual_click(self, _event: Any = None) -> None:
        """
        Summary:
            手順書リンクセル押下時にフォルダオープン通知を親機器グリッドへ委譲します。
        Description:
            手順書フォルダ候補が存在する場合のみ、親機器グリッド経由でフォルダオープン処理を呼び出します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        if not self._manual_dirs:
            return
        self._device_grid.notify_folder_click(
            list(self._manual_dirs),
            "手順書フォルダの選択",
            "該当する手順書フォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    def _refresh_docs(self) -> None:
        """
        Summary:
            現在の機器名入力値に応じた手順書フォルダ候補を再取得しリンク表示を更新します。
        Description:
            直近検索済みの機種名と一致する場合は再検索をスキップします。
            機種名が非空の場合はプロバイダから manual_dirs を取得し、空文字の場合は空リストを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # FocusOut / Return 等の連続発火による同一機種名の重複検索をスキップ
        current_model: str = str(self._cmb_model.get()).strip()
        if current_model == self._last_refreshed_model:
            return
        self._last_refreshed_model = current_model

        self._manual_dirs = (
            list(self._device_grid.get_device_docs(current_model).get("manual_dirs", []))
            if current_model
            else []
        )
        self._apply_manual_link()

    def _apply_manual_link(self) -> None:
        """
        Summary:
            手順書フォルダ候補数に応じて手順書セルのテキストおよびリンクスタイルを更新します。
        Description:
            0件時は空表示・通常スタイル、1件時は先頭パス表示、2件以上は「先頭パス (他 N 件)」を表示し、
            リンク有無に応じたカーソルおよびスタイルを適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if not self._manual_dirs:
            self._lbl_manual.configure(text="")
        elif len(self._manual_dirs) == 1:
            self._lbl_manual.configure(text=self._manual_dirs[0])
        else:
            self._lbl_manual.configure(
                text=f"{self._manual_dirs[0]} (他 {len(self._manual_dirs) - 1} 件)"
            )
        self._apply_manual_link_style()

    def _apply_manual_link_style(self) -> None:
        """
        Summary:
            手順書リンクの有無および偶数/奇数ストライプ状態に応じて手順書ラベルのスタイル・フォント・カーソルを更新します。
        Description:
            option_add("*Font", ...) によるスタイルフォント上書きを回避するため、
            リンクが存在する場合は LinkEven/LinkOdd スタイル・hand2 カーソル・下線フォントを明示適用し、
            未設定時は CellEven/CellOdd スタイル・標準カーソル・空フォント（スタイル委譲）を適用します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # option_add("*Font", ...) によるスタイルフォント上書きを回避するため、font を明示切替する
        if self._manual_dirs:
            link_style: str = (
                "TargetDeviceGridLinkEven.TLabel"
                if self._is_even
                else "TargetDeviceGridLinkOdd.TLabel"
            )
            link_font: tkfont.Font | None = self._device_grid.get_link_font()
            self._lbl_manual.configure(
                style=link_style,
                cursor="hand2",
                font=link_font if link_font is not None else "",
            )
        else:
            cell_style: str = (
                "TargetDeviceGridCellEven.TLabel"
                if self._is_even
                else "TargetDeviceGridCellOdd.TLabel"
            )
            self._lbl_manual.configure(style=cell_style, cursor="", font="")
    #endregion


class FwsViewComponentChatTemplateTargetPartGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        機器行直下に展開される交換パーツインライン子グリッドコンポーネントクラス（第2階層）。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全7列（ハンドル・No・予備品開閉・交換パーツ・
        シリアル・手順書ファイル名・削除）の構成で交換パーツ明細行を管理し（allow_empty=True による初期0件表示）、
        さらに各パーツ行直下への指定予備品孫グリッド展開および候補供給を中継します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_SPARES: int = 2
    """int - 指定予備品開閉ボタン列インデックス"""
    COL_PART_NAME: int = 3
    """int - 交換パーツ列インデックス"""
    COL_SERIAL: int = 4
    """int - シリアル列インデックス"""
    COL_MANUAL_FILE: int = 5
    """int - 手順書ファイル名列インデックス"""
    COL_DELETE: int = 6
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 48, 72, 60, 76, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 44, 30, 30, 30, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 3, 2, 3, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "予備品", "交換パーツ", "シリアル", "手順書ファイル名", "")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_SPARES})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        device_grid: FwsViewComponentChatTemplateTargetDeviceGrid,
        on_geometry_change: Callable[[], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを title_text="・交換パーツ", add_button_text="パーツ追加", allow_empty=True で初期化し、
            親機器グリッド参照を保持します。ウィジェット生成は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット（機器行の frm_child_row）。
            device_grid: FwsViewComponentChatTemplateTargetDeviceGrid - 親機器グリッドコンポーネント。
            on_geometry_change: Callable[[], None] | None - 高さ・サイズ変更時の上位通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="・交換パーツ",
            add_button_text="パーツ追加",
            allow_empty=True,
            on_geometry_change=on_geometry_change,
            **kwargs,
        )
        self._device_grid: FwsViewComponentChatTemplateTargetDeviceGrid = device_grid
        """FwsViewComponentChatTemplateTargetDeviceGrid - 親機器グリッドコンポーネント"""
    #endregion

    #region Public Methods
    def get_part_candidates(self) -> list[str]:
        """
        Summary:
            交換パーツコンボボックス向けの最新候補リストを親機器グリッドから取得します。
        Description:
            親機器グリッドの get_part_candidates() 結果を返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名候補文字列リスト。
        """
        return self._device_grid.get_part_candidates()

    def get_r_spare_records(self) -> list[dict[str, str]]:
        """
        Summary:
            R指定予備品マスタレコードリストを親機器グリッドから取得します。
        Description:
            親機器グリッドの get_r_spare_records() 結果を返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - R指定予備品マスタレコード辞書リスト。
        """
        return self._device_grid.get_r_spare_records()

    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全パーツ行の交換パーツコンボボックス候補を最新化します。
        Description:
            rows 内の各行に対して refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_candidates()

    def refresh_r_spare_candidates(self) -> None:
        """
        Summary:
            配下の全指定予備品孫グリッドにおける候補一覧を最新化します。
        Description:
            rows 内の各パーツ行に対して refresh_r_spare_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_r_spare_candidates()
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateTargetPartRow:
        """
        Summary:
            交換パーツ用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateTargetPartRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期交換パーツデータ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateTargetPartRow - 生成された交換パーツ明細行。
        """
        return FwsViewComponentChatTemplateTargetPartRow(
            grid_parent=self._frm_grid,
            part_grid=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateTargetPartRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        交換パーツ子グリッドの1行分明細および配下指定予備品孫グリッド管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全7列分のセル（ハンドル・No・予備品開閉・
        交換パーツ・シリアル・手順書ファイル名・削除）と、直下の指定予備品孫グリッド展開行
        （frm_child_row + FwsViewComponentChatTemplateTargetSpareGrid）を構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        part_grid: FwsViewComponentChatTemplateTargetPartGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親交換パーツグリッド参照、初期データ辞書、入力ウィジェット属性、および配下指定予備品孫グリッド参照を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親パーツグリッド本体フレーム。
            part_grid: FwsViewComponentChatTemplateTargetPartGrid - 親交換パーツグリッド。
            initial_data: dict[str, Any] | None - 初期設定する交換パーツデータ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=part_grid,
            initial_data=initial_data,
        )
        self._part_grid: FwsViewComponentChatTemplateTargetPartGrid = part_grid
        """FwsViewComponentChatTemplateTargetPartGrid - 親交換パーツグリッド"""
        self._btn_spares: ttk.Button
        """ttk.Button - 指定予備品孫グリッド開閉ボタン"""
        self._cmb_part: ttk.Combobox
        """ttk.Combobox - 交換パーツ選択コンボボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - シリアル入力テキストボックス"""
        self._ent_manual_file: ttk.Entry
        """ttk.Entry - 手順書ファイル名入力テキストボックス"""
        self._spare_grid: FwsViewComponentChatTemplateTargetSpareGrid
        """FwsViewComponentChatTemplateTargetSpareGrid - 配下の指定予備品孫グリッド"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全7列セルおよび直下の指定予備品孫グリッド展開行を構築・バインドします。
        Description:
            7列の各セルウィジェットを構築して初期データを反映し、全列横断の frm_child_row 内に
            FwsViewComponentChatTemplateTargetSpareGrid をマウントします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._part_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._part_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._part_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._part_grid.COL_SPARES:
                self._btn_spares = self._create_toggle_button_cell(frm_cell, self.toggle_spares)
            elif col_idx == self._part_grid.COL_PART_NAME:
                self._cmb_part = self._create_combobox_cell(
                    frm_cell,
                    self._part_grid.get_part_candidates,
                )
            elif col_idx == self._part_grid.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._part_grid.COL_MANUAL_FILE:
                self._ent_manual_file = self._create_entry_cell(frm_cell)
            elif col_idx == self._part_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self._cmb_part.set(str(self._initial_data.get("part_name", "")))
        self._ent_serial.insert(0, str(self._initial_data.get("serial_number", "")))
        self._ent_manual_file.insert(0, str(self._initial_data.get("manual_file_name", "")))

        self.frm_child_row = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._spare_grid = FwsViewComponentChatTemplateTargetSpareGrid(
            self.frm_child_row,
            part_grid=self._part_grid,
            on_geometry_change=self._part_grid.sync_geometry,
        )
        r_spares: list[dict[str, Any]] = list(self._initial_data.get("r_spares") or [])
        self._mount_child_grid(self._spare_grid, initial_data=r_spares)

    def toggle_spares(self) -> None:
        """
        Summary:
            指定予備品孫グリッドの展開/折りたたみを切り替えます。
        Description:
            基底クラスの _toggle_child_grid() を呼び出し、孫グリッド表示状態および上位 Canvas 高さを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._toggle_child_grid()

    def refresh_candidates(self) -> None:
        """
        Summary:
            交換パーツコンボボックスの候補一覧を最新化します。
        Description:
            親交換パーツグリッドから最新の交換パーツ候補リストを取得し、_cmb_part の選択肢へ反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_part.configure(values=self._part_grid.get_part_candidates())

    def refresh_r_spare_candidates(self) -> None:
        """
        Summary:
            配下の指定予備品孫グリッドにおけるマスタ候補一覧を最新化します。
        Description:
            _spare_grid.refresh_candidates() を呼び出して指定予備品行の候補を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._spare_grid.refresh_candidates()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            交換パーツ行および配下の指定予備品入力データを取得します。
        Description:
            交換パーツ名・シリアル・手順書ファイル名の前後空白を除去し、
            配下の指定予備品孫グリッドの get_data() 結果を含めて辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 交換パーツデータ辞書（part_name, serial_number, manual_file_name, r_spares）。
        """
        return {
            "part_name": str(self._cmb_part.get()).strip(),
            "serial_number": str(self._ent_serial.get()).strip(),
            "manual_file_name": str(self._ent_manual_file.get()).strip(),
            "r_spares": self._spare_grid.get_data(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            パーツ行の全入力欄および配下の指定予備品孫グリッドをブランクへ初期化します。
        Description:
            交換パーツ Combobox・シリアル・手順書ファイル名を空にし、候補復元および _spare_grid.clear_rows() を実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_part.set("")
        self._ent_serial.delete(0, tk.END)
        self._ent_manual_file.delete(0, tk.END)
        self.refresh_candidates()
        self._spare_grid.clear_rows()
    #endregion


class FwsViewComponentChatTemplateTargetSpareGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        パーツ行直下に展開される指定予備品インライン孫グリッドコンポーネントクラス（第3階層）。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全6列（ハンドル・No・背番号・型番・品名・削除）の構成で
        指定予備品明細行を管理し（allow_empty=False）、R指定予備品マスタに基づく背番号起点の候補絞り込み・自動補完を提供します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_RM: int = 2
    """int - 背番号列インデックス"""
    COL_MODEL: int = 3
    """int - 型番列インデックス"""
    COL_ITEM_NAME: int = 4
    """int - 品名列インデックス"""
    COL_DELETE: int = 5
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 68, 76, 96, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 30, 30, 30, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 2, 3, 3, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "背番号", "型番", "品名", "")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        part_grid: FwsViewComponentChatTemplateTargetPartGrid,
        on_geometry_change: Callable[[], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを title_text="・指定予備品", add_button_text="予備品追加", allow_empty=False で初期化し、
            親交換パーツグリッド参照を保持します。ウィジェット生成は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット（パーツ行の frm_child_row）。
            part_grid: FwsViewComponentChatTemplateTargetPartGrid - 親交換パーツグリッドコンポーネント。
            on_geometry_change: Callable[[], None] | None - 高さ・サイズ変更時の上位通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="・指定予備品",
            add_button_text="予備品追加",
            allow_empty=False,
            on_geometry_change=on_geometry_change,
            **kwargs,
        )
        self._part_grid: FwsViewComponentChatTemplateTargetPartGrid = part_grid
        """FwsViewComponentChatTemplateTargetPartGrid - 親交換パーツグリッドコンポーネント"""
    #endregion

    #region Public Methods
    def get_rm_candidates(self) -> list[str]:
        """
        Summary:
            背番号コンボボックス向けの重複排除済み候補リストを取得します。
        Description:
            親交換パーツグリッド経由で取得した R指定予備品マスタレコードから rm_number を重複除去して返却します。
        Args:
            なし
        Returns:
            list[str] - 背番号候補文字列リスト。
        """
        records: list[dict[str, str]] = self._part_grid.get_r_spare_records()
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            [str(record.get("rm_number", "")) for record in records]
        )

    def get_records_by_rm(self, rm_number: str) -> list[dict[str, str]]:
        """
        Summary:
            指定された背番号に一致するマスタレコード群を取得します。
        Description:
            rm_number が非空の場合、R指定予備品マスタレコードから rm_number が完全一致するレコードを抽出して返却します。
        Args:
            rm_number: str - 検索対象の背番号文字列。
        Returns:
            list[dict[str, str]] - 一致したマスタレコード辞書リスト。
        """
        rm_key: str = rm_number.strip()
        if not rm_key:
            return []
        records: list[dict[str, str]] = self._part_grid.get_r_spare_records()
        return [record for record in records if str(record.get("rm_number", "")).strip() == rm_key]

    def get_model_candidates(self, rm_number: str = "") -> list[str]:
        """
        Summary:
            背番号に応じた型番コンボボックス向けの重複排除済み候補リストを取得します。
        Description:
            rm_number に一致するレコードが存在する場合はそのレコード群の model_name のみへ絞り込み、
            空または未一致の場合は全マスタレコードの model_name 重複排除リストを返却します。
        Args:
            rm_number: str - 現在入力中の背番号文字列（デフォルト ""）。
        Returns:
            list[str] - 型番候補文字列リスト。
        """
        matched: list[dict[str, str]] = self.get_records_by_rm(rm_number)
        target_records: list[dict[str, str]] = (
            matched if matched else self._part_grid.get_r_spare_records()
        )
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            [str(record.get("model_name", "")) for record in target_records]
        )

    def get_item_name_candidates(self, rm_number: str = "") -> list[str]:
        """
        Summary:
            背番号に応じた品名コンボボックス向けの重複排除済み候補リストを取得します。
        Description:
            rm_number に一致するレコードが存在する場合はそのレコード群の item_name のみへ絞り込み、
            空または未一致の場合は全マスタレコードの item_name 重複排除リストを返却します。
        Args:
            rm_number: str - 現在入力中の背番号文字列（デフォルト ""）。
        Returns:
            list[str] - 品名候補文字列リスト。
        """
        matched: list[dict[str, str]] = self.get_records_by_rm(rm_number)
        target_records: list[dict[str, str]] = (
            matched if matched else self._part_grid.get_r_spare_records()
        )
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            [str(record.get("item_name", "")) for record in target_records]
        )

    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全予備品行における背番号・型番・品名コンボボックス候補を最新化します。
        Description:
            rows 内の各行に対して refresh_candidates() を呼び出します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        for row in self.rows:
            row.refresh_candidates()
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateTargetSpareRow:
        """
        Summary:
            指定予備品用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateTargetSpareRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期指定予備品データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateTargetSpareRow - 生成された指定予備品明細行。
        """
        return FwsViewComponentChatTemplateTargetSpareRow(
            grid_parent=self._frm_grid,
            spare_grid=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateTargetSpareRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        指定予備品孫グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全6列分のセル（ハンドル・No・背番号・型番・品名・削除）を
        構築・制御し、背番号確定時における型番・品名候補絞り込みおよび単一候補時の自動補完を行います。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        spare_grid: FwsViewComponentChatTemplateTargetSpareGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親指定予備品グリッド参照、初期データ辞書、および3つのコンボボックス属性を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親予備品グリッド本体フレーム。
            spare_grid: FwsViewComponentChatTemplateTargetSpareGrid - 親指定予備品グリッド。
            initial_data: dict[str, Any] | None - 初期設定する指定予備品データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=spare_grid,
            initial_data=initial_data,
        )
        self._spare_grid: FwsViewComponentChatTemplateTargetSpareGrid = spare_grid
        """FwsViewComponentChatTemplateTargetSpareGrid - 親指定予備品グリッド"""
        self._cmb_rm: ttk.Combobox
        """ttk.Combobox - 背番号選択コンボボックス"""
        self._cmb_model: ttk.Combobox
        """ttk.Combobox - 型番選択コンボボックス"""
        self._cmb_item_name: ttk.Combobox
        """ttk.Combobox - 品名選択コンボボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全6列セルを構築し、初期値設定および背番号起点の連動・曖昧検索イベントをバインドします。
        Description:
            3つのコンボボックスすべてに bind_combobox_search() による曖昧検索を適用し、
            背番号確定イベント（<<ComboboxSelected>> / <Return> / <FocusOut>）に連動処理を接続した上で、
            初期データの背番号に応じた絞り込み候補と保存値（rm_number / model_name / item_name）を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._spare_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._spare_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._spare_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._spare_grid.COL_RM:
                self._cmb_rm = self._create_combobox_cell(
                    frm_cell,
                    self._spare_grid.get_rm_candidates,
                    on_selected=self._on_rm_confirm,
                )
                self._cmb_rm.bind("<FocusOut>", self._on_rm_confirm, add="+")
                self._cmb_rm.bind("<Return>", self._on_rm_confirm, add="+")
            elif col_idx == self._spare_grid.COL_MODEL:
                self._cmb_model = self._create_combobox_cell(
                    frm_cell,
                    self._get_current_model_candidates,
                )
            elif col_idx == self._spare_grid.COL_ITEM_NAME:
                self._cmb_item_name = self._create_combobox_cell(
                    frm_cell,
                    self._get_current_item_name_candidates,
                )
            elif col_idx == self._spare_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        rm_number: str = str(self._initial_data.get("rm_number", "")).strip()
        model_name: str = str(self._initial_data.get("model_name", "")).strip()
        item_name: str = str(self._initial_data.get("item_name", "")).strip()
        self._cmb_rm.set(rm_number)
        self._cmb_model.configure(values=self._spare_grid.get_model_candidates(rm_number))
        self._cmb_item_name.configure(values=self._spare_grid.get_item_name_candidates(rm_number))
        self._cmb_model.set(model_name)
        self._cmb_item_name.set(item_name)

    def refresh_candidates(self) -> None:
        """
        Summary:
            背番号・型番・品名コンボボックスの候補一覧を最新化します。
        Description:
            現在の背番号入力状態に応じて、背番号・型番・品名のドロップダウン候補を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm.configure(values=self._spare_grid.get_rm_candidates())
        self._cmb_model.configure(values=self._get_current_model_candidates())
        self._cmb_item_name.configure(values=self._get_current_item_name_candidates())

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            指定予備品行の入力データを取得します。
        Description:
            背番号・型番・品名の各入力値から前後空白を除去し、辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 指定予備品データ辞書（rm_number, model_name, item_name）。
        """
        return {
            "rm_number": str(self._cmb_rm.get()).strip(),
            "model_name": str(self._cmb_model.get()).strip(),
            "item_name": str(self._cmb_item_name.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            予備品行の3コンボボックスを空にして全候補を復元します。
        Description:
            1行目のみの状態で削除ボタンが押された際に、背番号・型番・品名を "" にクリアし、
            全マスタレコードベースの候補一覧へ復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm.set("")
        self._cmb_model.set("")
        self._cmb_item_name.set("")
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _get_current_model_candidates(self) -> list[str]:
        """
        Summary:
            現在の背番号入力値に応じた型番候補リストを取得します。
        Description:
            _cmb_rm の現在値を基に、絞り込み済み（未一致時は全件）の型番候補リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 型番候補文字列リスト。
        """
        return self._spare_grid.get_model_candidates(str(self._cmb_rm.get()))

    def _get_current_item_name_candidates(self) -> list[str]:
        """
        Summary:
            現在の背番号入力値に応じた品名候補リストを取得します。
        Description:
            _cmb_rm の現在値を基に、絞り込み済み（未一致時は全件）の品名候補リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 品名候補文字列リスト。
        """
        return self._spare_grid.get_item_name_candidates(str(self._cmb_rm.get()))

    def _on_rm_confirm(self, _event: Any = None) -> None:
        """
        Summary:
            背番号確定時に型番・品名候補を絞り込み、単一候補であれば自動補完します。
        Description:
            選択または入力確定された背番号に一致するマスタレコードが存在する場合、
            型番・品名コンボボックスの候補を該当レコード群に絞り込み、各候補が1件のみの場合は値を自動設定します。
            一致レコードがない場合は全件候補を維持し自動上書きは行いません。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        rm_number: str = str(self._cmb_rm.get()).strip()
        model_candidates: list[str] = self._spare_grid.get_model_candidates(rm_number)
        item_candidates: list[str] = self._spare_grid.get_item_name_candidates(rm_number)
        self._cmb_model.configure(values=model_candidates)
        self._cmb_item_name.configure(values=item_candidates)

        # 一致レコードが存在する場合のみ1件候補を自動補完し、未一致時は自由入力値を上書きしない
        matched_records: list[dict[str, str]] = self._spare_grid.get_records_by_rm(rm_number)
        if not matched_records:
            return
        if len(model_candidates) == 1:
            self._cmb_model.set(model_candidates[0])
        if len(item_candidates) == 1:
            self._cmb_item_name.set(item_candidates[0])
    #endregion
#endregion
