"""
Summary:
    オンサイト報告保守員情報（階層型：所属・保守員・複数連絡先電話・日付）グリッドコンポーネントモジュール。
Description:
    共通グリッド基盤（FwsViewComponentChatTemplateGridBase / RowBase / FormGrid）を継承・利用し、
    親コンテナ FwsViewComponentChatTemplateOnsiteEngineerTable、所属グリッド・行
    （FwsViewComponentChatTemplateOnsiteAffiliationGrid / Row）、配下保守員子グリッド・行
    （FwsViewComponentChatTemplateOnsiteMemberGrid / Row）、連絡先（電話）グリッド・行
    （FwsViewComponentChatTemplateOnsitePhoneGrid / Row）、および日付2行フォームグリッドを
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
from tkinter import ttk
from typing import Any

from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_grid_base,
)
#endregion


#region classes
class FwsViewComponentChatTemplateOnsiteEngineerTable(ttk.Frame):
    """
    Summary:
        オンサイト報告保守員情報コンポーネントクラス。
    Description:
        ttk.Frame を継承し、上段の「・所属」グリッド（配下に「・保守員」子グリッドを内包）、
        中段の「・連絡先（電話）」グリッド、および下段の「・日付」2行フォームグリッドを
        一体化した自律型GUIコンポーネントを提供します。
    """

    #region Constructor
    def __init__(
        self,
        parent: Any,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底フレームおよび内部状態変数（履歴候補リスト・配下グリッド型宣言）を初期化します。
            ウィジェットの生成・配置は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame に渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(parent, **kwargs)
        self._affiliation_grid: FwsViewComponentChatTemplateOnsiteAffiliationGrid
        """FwsViewComponentChatTemplateOnsiteAffiliationGrid - 所属グリッドコンポーネント"""
        self._phone_grid: FwsViewComponentChatTemplateOnsitePhoneGrid
        """FwsViewComponentChatTemplateOnsitePhoneGrid - 連絡先（電話）グリッドコンポーネント"""
        self._date_grid: fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid
        """fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid - 日付フォームグリッドコンポーネント"""
        self.history_affiliations: list[str] = []
        """list[str] - 履歴登録済み所属名候補リスト"""
        self.history_members: list[dict[str, str]] = []
        """list[dict[str, str]] - 履歴登録済み所属別保守員情報リスト"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            コンポーネントのUIを構築・配置します。
        Description:
            上段に「・所属」グリッド（配下に「・保守員」子グリッド内包）、
            中段に「・連絡先（電話）」グリッド、下段に「・日付」2行フォームグリッドを生成して垂直配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._affiliation_grid = FwsViewComponentChatTemplateOnsiteAffiliationGrid(
            self,
            table=self,
        )
        self._affiliation_grid.build_ui()
        self._affiliation_grid.pack(side=tk.TOP, fill=tk.X, pady=(0, 2))

        self._phone_grid = FwsViewComponentChatTemplateOnsitePhoneGrid(self)
        self._phone_grid.build_ui()
        self._phone_grid.pack(side=tk.TOP, fill=tk.X, pady=(2, 2))

        self._date_grid = fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateFormGrid(
            self,
            fields=(
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="scheduled_arrival_at",
                    label="到着予定日時",
                    widget_type="entry",
                ),
                fws_view_component_chat_template_grid_base.FwsChatTemplateFormFieldSpec(
                    key="pre_departure_at",
                    label="出発前日時",
                    widget_type="entry",
                ),
            ),
            title_text="・日付",
            initial_col_widths=(96, 224),
            min_col_widths=(72, 120),
        )
        self._date_grid.build_ui()
        self._date_grid.pack(side=tk.TOP, fill=tk.X, pady=(2, 0))

    def refresh_theme(self, sync_layout: bool = False) -> None:
        """
        Summary:
            現在テーマに合わせて所属グリッド（配下保守員含む）・電話番号グリッド・日付グリッドを再帰更新します。
        Description:
            _affiliation_grid・_phone_grid・_date_grid それぞれの refresh_theme(sync_layout=sync_layout) を呼び出します。
        Args:
            sync_layout: bool - フォント変更等に伴いレイアウト・ジオメトリの再同期を行う場合は True（デフォルト False）。
        Returns:
            None - 戻り値なし。
        """
        self._affiliation_grid.refresh_theme(sync_layout=sync_layout)
        self._phone_grid.refresh_theme(sync_layout=sync_layout)
        self._date_grid.refresh_theme(sync_layout=sync_layout)

    def set_history_data(self, history_data: dict[str, Any]) -> None:
        """
        Summary:
            過去所属・保守員履歴データを設定・更新します。
        Description:
            内部の history_affiliations および history_members を更新し、
            表示中の全所属行および配下保守員行の候補リストへ即座に反映します。
        Args:
            history_data: dict[str, Any] - 履歴データ辞書（affiliations, members）。
        Returns:
            None - 戻り値なし。
        """
        self.history_affiliations = [
            str(name)
            for name in history_data.get("affiliations", [])
            if name
        ]
        self.history_members = [
            {
                "affiliation_name": str(item.get("affiliation_name", "")),
                "engineer_name": str(item.get("engineer_name", "")),
                "furigana": str(item.get("furigana", "")),
            }
            for item in history_data.get("members", [])
            if item.get("engineer_name")
        ]
        self._affiliation_grid.refresh_candidates()

    def get_affiliation_candidates(self) -> list[str]:
        """
        Summary:
            過去履歴から構築された所属名候補リストを取得します。
        Description:
            現在保持している history_affiliations のコピーを返却します。
        Args:
            なし
        Returns:
            list[str] - 所属名候補文字列リスト。
        """
        return list(self.history_affiliations)

    def get_member_candidates(self, affiliation_name: str) -> list[str]:
        """
        Summary:
            指定所属名に紐づく過去保守員を先頭優先とした保守員名候補リストを取得します。
        Description:
            現在の所属名に紐づく過去保守員名を新しい順で先頭に配置し、
            続けてその他の全保守員履歴を出現順維持・重複除去して並べたリストを返却します。
        Args:
            affiliation_name: str - 優先基準となる所属名。
        Returns:
            list[str] - 優先順・重複除去済みの保守員名候補文字列リスト。
        """
        candidates: list[str] = []
        seen: set[str] = set()
        target_aff: str = affiliation_name.strip()

        # 現在の所属名に一致する保守員を先頭に優先配置し、残りの全履歴を重複除去して後方へ結合
        if target_aff:
            for item in self.history_members:
                if item["affiliation_name"] == target_aff:
                    engineer_name: str = item["engineer_name"]
                    if engineer_name not in seen:
                        seen.add(engineer_name)
                        candidates.append(engineer_name)

        for item in self.history_members:
            engineer_name = item["engineer_name"]
            if engineer_name not in seen:
                seen.add(engineer_name)
                candidates.append(engineer_name)

        return candidates

    def resolve_member_furigana(self, affiliation_name: str, engineer_name: str) -> str | None:
        """
        Summary:
            指定された所属名・保守員名に対応するフリガナ履歴を解決します。
        Description:
            1. 選択中の所属名および保守員名の組み合わせに一致する履歴があれば、そのフリガナを返却します。
            2. 該当組み合わせがない場合は、全履歴から該当保守員名の最新フリガナを返却します。
            3. いずれにも存在しない場合は None を返却します。
        Args:
            affiliation_name: str - 選択中の所属名。
            engineer_name: str - 検索対象の保守員名。
        Returns:
            str | None - 解決されたフリガナ文字列、または該当なし時は None。
        """
        target_aff: str = affiliation_name.strip()
        target_name: str = engineer_name.strip()
        if not target_name:
            return None

        # 所属＋保守員名の完全一致を最優先し、未一致時は全履歴から保守員名一致へフォールバック
        if target_aff:
            for item in self.history_members:
                if item["affiliation_name"] == target_aff and item["engineer_name"] == target_name:
                    return item["furigana"]

        for item in self.history_members:
            if item["engineer_name"] == target_name:
                return item["furigana"]

        return None

    def clear_all(self) -> None:
        """
        Summary:
            所属グリッド・電話番号グリッド・日付グリッドを初期状態へリセットします。
        Description:
            各グリッドの clear_rows() を呼び出し、所属・電話番号の空1行状態と日付入力欄の空文字状態を再構築します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._affiliation_grid.clear_rows()
        self._phone_grid.clear_rows()
        self._date_grid.clear_rows()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            オンサイト報告保守員情報の全入力データを取得します。
        Description:
            電話番号グリッドの電話番号文字列リスト、所属グリッドの入力データ、
            および日付グリッドの到着予定日時・出発前日時を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 入力データ辞書（phone_numbers, affiliations, scheduled_arrival_at, pre_departure_at）。
        """
        date_data: dict[str, str] = self._date_grid.get_form_data()
        return {
            "phone_numbers": [
                row_data["phone_number"]
                for row_data in self._phone_grid.get_data()
            ],
            "affiliations": self._affiliation_grid.get_data(),
            "scheduled_arrival_at": date_data["scheduled_arrival_at"],
            "pre_departure_at": date_data["pre_departure_at"],
        }

    def set_data(self, data: dict[str, Any]) -> None:
        """
        Summary:
            オンサイト報告保守員情報データを一括設定します。
        Description:
            所属リスト、電話番号文字列リスト（辞書形式へ変換）、および日付項目
            （scheduled_arrival_at, pre_departure_at）を各グリッドへ反映します。
            所属・電話番号の空配列時は各グリッド側（allow_empty=False）で空1行が補完されます。
        Args:
            data: dict[str, Any] - 設定するオンサイト報告保守員情報辞書（phone_numbers, affiliations, scheduled_arrival_at, pre_departure_at）。
        Returns:
            None - 戻り値なし。
        """
        self._affiliation_grid.set_data(data.get("affiliations", []))
        phone_items: list[dict[str, str]] = [
            {"phone_number": str(phone)}
            for phone in data.get("phone_numbers", [])
        ]
        self._phone_grid.set_data(phone_items)
        self._date_grid.set_form_data(
            {
                "scheduled_arrival_at": str(data.get("scheduled_arrival_at", "")),
                "pre_departure_at": str(data.get("pre_departure_at", "")),
            }
        )
    #endregion


class FwsViewComponentChatTemplateOnsiteAffiliationGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        オンサイト報告保守員情報の「・所属」グリッドコンポーネントクラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全5列（ハンドル・No・保守員・所属・削除）の構成で
        所属明細行および配下保守員子グリッドを管理します（title_text="・所属"・add_button_text="所属追加"・allow_empty=False）。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_MEMBERS: int = 2
    """int - 保守員子グリッド開閉トグルボタン列インデックス"""
    COL_AFFILIATION: int = 3
    """int - 所属列インデックス"""
    COL_DELETE: int = 4
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 48, 180, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 44, 80, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 0, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "保守員", "所属", "")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO, COL_MEMBERS})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        table: FwsViewComponentChatTemplateOnsiteEngineerTable,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを title_text="・所属", add_button_text="所属追加", allow_empty=False で初期化し、
            親テーブルコンポーネント参照を保持します。ウィジェット生成は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            table: FwsViewComponentChatTemplateOnsiteEngineerTable - 親テーブルコンポーネント。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="・所属",
            add_button_text="所属追加",
            allow_empty=False,
            **kwargs,
        )
        self._table: FwsViewComponentChatTemplateOnsiteEngineerTable = table
        """FwsViewComponentChatTemplateOnsiteEngineerTable - 親テーブルコンポーネント"""
    #endregion

    #region Public Methods
    def get_affiliation_candidates(self) -> list[str]:
        """
        Summary:
            親テーブルから所属名履歴候補リストを取得します。
        Description:
            親テーブルの get_affiliation_candidates() 結果を返却します。
        Args:
            なし
        Returns:
            list[str] - 所属名候補文字列リスト。
        """
        return self._table.get_affiliation_candidates()

    def get_member_candidates(self, affiliation_name: str) -> list[str]:
        """
        Summary:
            親テーブルから指定所属名優先の保守員名候補リストを取得します。
        Description:
            親テーブルの get_member_candidates(affiliation_name) 結果を返却します。
        Args:
            affiliation_name: str - 優先基準となる所属名。
        Returns:
            list[str] - 保守員名候補文字列リスト。
        """
        return self._table.get_member_candidates(affiliation_name)

    def resolve_member_furigana(self, affiliation_name: str, engineer_name: str) -> str | None:
        """
        Summary:
            親テーブル経由で指定所属名・保守員名に対応するフリガナ履歴を解決します。
        Description:
            親テーブルの resolve_member_furigana(affiliation_name, engineer_name) 結果を返却します。
        Args:
            affiliation_name: str - 選択中の所属名。
            engineer_name: str - 検索対象の保守員名。
        Returns:
            str | None - 解決されたフリガナ文字列、または該当なし時は None。
        """
        return self._table.resolve_member_furigana(affiliation_name, engineer_name)

    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全所属行および配下全保守員行の候補一覧を最新化します。
        Description:
            rows 内の各所属行に対して refresh_candidates() を呼び出します。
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
    ) -> FwsViewComponentChatTemplateOnsiteAffiliationRow:
        """
        Summary:
            所属用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateOnsiteAffiliationRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期所属データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateOnsiteAffiliationRow - 生成された所属明細行。
        """
        return FwsViewComponentChatTemplateOnsiteAffiliationRow(
            grid_parent=self._frm_grid,
            affiliation_grid=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateOnsiteAffiliationRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        所属グリッドの1行分明細および配下保守員子グリッド管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全5列セル（ハンドル・No・保守員トグル・所属Combobox・削除）と、
        直下の保守員子グリッド展開行（frm_child_row + FwsViewComponentChatTemplateOnsiteMemberGrid）を
        初期折りたたみ状態（▶）で構築・制御します。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        affiliation_grid: FwsViewComponentChatTemplateOnsiteAffiliationGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底クラス初期化後に、親所属グリッド参照・トグルボタン・所属Combobox・
            配下保守員子グリッド属性を初期化します（初期状態は基底規定の折りたたみ状態）。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親所属グリッド本体フレーム。
            affiliation_grid: FwsViewComponentChatTemplateOnsiteAffiliationGrid - 親所属グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する所属データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=affiliation_grid,
            initial_data=initial_data,
        )
        self._affiliation_grid: FwsViewComponentChatTemplateOnsiteAffiliationGrid = affiliation_grid
        """FwsViewComponentChatTemplateOnsiteAffiliationGrid - 親所属グリッドコンポーネント"""
        self._btn_members: ttk.Button
        """ttk.Button - 保守員子グリッド開閉トグルボタン"""
        self._cmb_affiliation: ttk.Combobox
        """ttk.Combobox - 所属名選択コンボボックス"""
        self._member_grid: FwsViewComponentChatTemplateOnsiteMemberGrid
        """FwsViewComponentChatTemplateOnsiteMemberGrid - 配下の保守員子グリッド"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全5列セルおよび直下の保守員子グリッド展開行を構築・バインドします。
        Description:
            保守員列へ「▶」トグルボタン、所属列へ曖昧検索および変更時配下保守員候補同期付き Combobox を配置し、
            全列横断の frm_child_row 内に FwsViewComponentChatTemplateOnsiteMemberGrid を初期折りたたみ状態でマウントします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._affiliation_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._affiliation_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._affiliation_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._affiliation_grid.COL_MEMBERS:
                self._btn_members = self._create_toggle_button_cell(
                    frm_cell,
                    self.toggle_members,
                )
            elif col_idx == self._affiliation_grid.COL_AFFILIATION:
                self._cmb_affiliation = self._create_combobox_cell(
                    frm_cell,
                    self._affiliation_grid.get_affiliation_candidates,
                    on_selected=self.refresh_member_candidates,
                    on_key_release=self.refresh_member_candidates,
                )
                self._cmb_affiliation.bind(
                    "<FocusOut>",
                    self.refresh_member_candidates,
                    add="+",
                )
            elif col_idx == self._affiliation_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self._cmb_affiliation.set(str(self._initial_data.get("affiliation_name", "")))

        self.frm_child_row = ttk.Frame(
            self._grid_parent,
            style="TargetDeviceGridCellEven.TFrame",
        )
        self._member_grid = FwsViewComponentChatTemplateOnsiteMemberGrid(
            self.frm_child_row,
            affiliation_row=self,
            on_geometry_change=self._affiliation_grid.sync_geometry,
        )
        members: list[dict[str, Any]] = list(self._initial_data.get("members") or [])
        self._mount_child_grid(self._member_grid, initial_data=members)

    def toggle_members(self) -> None:
        """
        Summary:
            配下保守員子グリッドの展開/折りたたみを切り替えます。
        Description:
            基底クラスの _toggle_child_grid() を呼び出し、子グリッド表示状態および親 Canvas 高さを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._toggle_child_grid()

    def get_member_candidates(self) -> list[str]:
        """
        Summary:
            現在の所属名に応じた優先順の保守員名候補リストを取得します。
        Description:
            現在の _cmb_affiliation 入力値を基準に親所属グリッドの get_member_candidates() を呼び出して返却します。
        Args:
            なし
        Returns:
            list[str] - 優先順保守員名候補リスト。
        """
        return self._affiliation_grid.get_member_candidates(
            str(self._cmb_affiliation.get()).strip()
        )

    def resolve_member_furigana(self, engineer_name: str) -> str | None:
        """
        Summary:
            現在の所属名および指定保守員名に対応するフリガナ履歴を解決します。
        Description:
            現在の _cmb_affiliation 入力値と指定保守員名を用いて親所属グリッドの resolve_member_furigana() を呼び出します。
        Args:
            engineer_name: str - 検索対象の保守員名。
        Returns:
            str | None - 解決されたフリガナ文字列、または該当なし時は None。
        """
        return self._affiliation_grid.resolve_member_furigana(
            str(self._cmb_affiliation.get()).strip(),
            engineer_name,
        )

    def refresh_candidates(self) -> None:
        """
        Summary:
            所属名コンボボックスおよび配下全保守員行の候補一覧を最新化します。
        Description:
            親所属グリッドから最新の所属履歴候補を取得して _cmb_affiliation へ反映し、
            続けて配下保守員子グリッドの候補一覧を最新化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_affiliation.configure(values=self._affiliation_grid.get_affiliation_candidates())
        self.refresh_member_candidates()

    def refresh_member_candidates(self, _event: Any = None) -> None:
        """
        Summary:
            配下保守員子グリッドの全保守員行における候補一覧を最新化します。
        Description:
            現在の所属入力値に基づく優先順保守員候補を _member_grid.refresh_candidates() で反映します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用、デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        self._member_grid.refresh_candidates()

    def get_data(self) -> dict[str, Any]:
        """
        Summary:
            所属行および配下保守員子グリッドの入力データを取得します。
        Description:
            所属名（前後空白除去）および _member_grid.get_data() 結果を辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 所属データ辞書（affiliation_name, members）。
        """
        return {
            "affiliation_name": str(self._cmb_affiliation.get()).strip(),
            "members": self._member_grid.get_data(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            最後の1行削除時に所属名および配下保守員子グリッドを初期状態へリセットします。
        Description:
            先に所属名コンボボックスを空にして候補一覧を復元し、
            続けて _member_grid.clear_rows() を呼び出して配下保守員を空1行＋所属未指定ベース候補へリセットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 先に所属欄を空にしてから子グリッドをクリアし、子側の候補が所属未指定ベースへ戻る順序を保つ
        self._cmb_affiliation.set("")
        self._cmb_affiliation.configure(values=self._affiliation_grid.get_affiliation_candidates())
        self._member_grid.clear_rows()
    #endregion


class FwsViewComponentChatTemplateOnsiteMemberGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        所属行直下に展開される保守員インライン子グリッドコンポーネントクラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全5列（ハンドル・No・保守員名・フリガナ・削除）の構成で
        保守員明細行を管理します（title_text="・保守員"・add_button_text="保守員追加"・allow_empty=False）。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_ENGINEER_NAME: int = 2
    """int - 保守員名列インデックス"""
    COL_FURIGANA: int = 3
    """int - フリガナ列インデックス"""
    COL_DELETE: int = 4
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 104, 104, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 50, 50, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 1, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "保守員名", "フリガナ", "")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        affiliation_row: FwsViewComponentChatTemplateOnsiteAffiliationRow,
        on_geometry_change: Callable[[], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを title_text="・保守員", add_button_text="保守員追加", allow_empty=False で初期化し、
            親所属行参照を保持します。ウィジェット生成は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット（所属行の frm_child_row）。
            affiliation_row: FwsViewComponentChatTemplateOnsiteAffiliationRow - 親所属行インスタンス。
            on_geometry_change: Callable[[], None] | None - 高さ・サイズ変更時の上位通知コールバック。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="・保守員",
            add_button_text="保守員追加",
            allow_empty=False,
            on_geometry_change=on_geometry_change,
            **kwargs,
        )
        self._affiliation_row: FwsViewComponentChatTemplateOnsiteAffiliationRow = affiliation_row
        """FwsViewComponentChatTemplateOnsiteAffiliationRow - 親所属行インスタンス"""
    #endregion

    #region Public Methods
    def get_member_candidates(self) -> list[str]:
        """
        Summary:
            親所属行から現在の所属名優先の保守員名候補リストを取得します。
        Description:
            親所属行の get_member_candidates() 結果を返却します。
        Args:
            なし
        Returns:
            list[str] - 保守員名候補文字列リスト。
        """
        return self._affiliation_row.get_member_candidates()

    def resolve_member_furigana(self, engineer_name: str) -> str | None:
        """
        Summary:
            親所属行経由で指定保守員名に対応するフリガナ履歴を解決します。
        Description:
            親所属行の resolve_member_furigana(engineer_name) 結果を返却します。
        Args:
            engineer_name: str - 検索対象の保守員名。
        Returns:
            str | None - 解決されたフリガナ文字列、または該当なし時は None。
        """
        return self._affiliation_row.resolve_member_furigana(engineer_name)

    def refresh_candidates(self) -> None:
        """
        Summary:
            表示中の全保守員行における保守員名コンボボックス候補を最新化します。
        Description:
            rows 内の各保守員行に対して refresh_candidates() を呼び出します。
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
    ) -> FwsViewComponentChatTemplateOnsiteMemberRow:
        """
        Summary:
            保守員用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateOnsiteMemberRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期保守員データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateOnsiteMemberRow - 生成された保守員明細行。
        """
        return FwsViewComponentChatTemplateOnsiteMemberRow(
            grid_parent=self._frm_grid,
            member_grid=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateOnsiteMemberRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        保守員子グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全5列セル（ハンドル・No・保守員名Combobox・
        フリガナEntry・削除ボタン）を構築・制御し、保守員名選択時のフリガナ自動補完を行います。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        member_grid: FwsViewComponentChatTemplateOnsiteMemberGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親保守員グリッド参照、初期データ辞書、および入力ウィジェット属性を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親保守員グリッド本体フレーム。
            member_grid: FwsViewComponentChatTemplateOnsiteMemberGrid - 親保守員グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する保守員データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=member_grid,
            initial_data=initial_data,
        )
        self._member_grid: FwsViewComponentChatTemplateOnsiteMemberGrid = member_grid
        """FwsViewComponentChatTemplateOnsiteMemberGrid - 親保守員グリッドコンポーネント"""
        self._cmb_engineer_name: ttk.Combobox
        """ttk.Combobox - 保守員名選択コンボボックス"""
        self._ent_furigana: ttk.Entry
        """ttk.Entry - フリガナ入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全5列セルを構築し、初期値設定および曖昧検索・フリガナ自動補完イベントをバインドします。
        Description:
            保守員名 Combobox へ親所属名優先候補の bind_combobox_search() および選択時フリガナ補完を接続し、
            初期データの保守員名・フリガナを反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._member_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._member_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._member_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._member_grid.COL_ENGINEER_NAME:
                self._cmb_engineer_name = self._create_combobox_cell(
                    frm_cell,
                    self._member_grid.get_member_candidates,
                    on_selected=self._on_engineer_selected_complement,
                )
            elif col_idx == self._member_grid.COL_FURIGANA:
                self._ent_furigana = self._create_entry_cell(frm_cell)
            elif col_idx == self._member_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self._cmb_engineer_name.set(str(self._initial_data.get("engineer_name", "")))
        self._ent_furigana.insert(0, str(self._initial_data.get("furigana", "")))

    def refresh_candidates(self) -> None:
        """
        Summary:
            保守員名コンボボックスの候補一覧を最新化します。
        Description:
            親保守員グリッドから現在の所属名に応じた優先順履歴候補を取得し、選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_engineer_name.configure(values=self._member_grid.get_member_candidates())

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            保守員行の入力データを取得します。
        Description:
            保守員名およびフリガナの各入力値から前後空白を除去し、辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 保守員データ辞書（engineer_name, furigana）。
        """
        return {
            "engineer_name": str(self._cmb_engineer_name.get()).strip(),
            "furigana": str(self._ent_furigana.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            最後の1行削除時に保守員名およびフリガナを初期状態へクリアします。
        Description:
            保守員名コンボボックスおよびフリガナ入力欄を空にし、最新候補一覧を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_engineer_name.set("")
        self._ent_furigana.delete(0, tk.END)
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _on_engineer_selected_complement(self) -> None:
        """
        Summary:
            保守員名コンボボックスの候補選択後にフリガナを自動補完します。
        Description:
            選択された保守員名に対応する履歴情報からフリガナを解決し、
            該当値が存在する場合のみ _ent_furigana へ自動セットします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        selected_name: str = str(self._cmb_engineer_name.get()).strip()
        furigana: str | None = self._member_grid.resolve_member_furigana(selected_name)
        if furigana is not None:
            self._ent_furigana.delete(0, tk.END)
            self._ent_furigana.insert(0, furigana)
    #endregion


class FwsViewComponentChatTemplateOnsitePhoneGrid(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        オンサイト報告保守員情報の「・連絡先（電話）」グリッドコンポーネントクラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全4列（ハンドル・No・電話番号・削除）の構成で
        連絡先（電話）明細行を管理します（title_text="・連絡先（電話）"・add_button_text="電話追加"・allow_empty=False）。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_PHONE_NUMBER: int = 2
    """int - 電話番号列インデックス"""
    COL_DELETE: int = 3
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 228, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 60, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 1, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "電話番号", "")
    """tuple[str, ...] - 各列のヘッダ表示文字列"""
    CENTER_HEADER_COLS: frozenset[int] = frozenset({COL_NO})
    """frozenset[int] - ヘッダ文字を中央揃えにする列インデックス集合"""

    #region Constructor
    def __init__(
        self,
        parent: Any,
        **kwargs: Any,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            基底グリッドを title_text="・連絡先（電話）", add_button_text="電話追加", allow_empty=False で初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="・連絡先（電話）",
            add_button_text="電話追加",
            allow_empty=False,
            **kwargs,
        )
    #endregion

    #region Private Methods
    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateOnsitePhoneRow:
        """
        Summary:
            電話番号用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateOnsitePhoneRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期電話番号データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateOnsitePhoneRow - 生成された電話番号明細行。
        """
        return FwsViewComponentChatTemplateOnsitePhoneRow(
            grid_parent=self._frm_grid,
            phone_grid=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateOnsitePhoneRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        連絡先（電話）グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全4列セル（ハンドル・No・電話番号Entry・削除ボタン）を
        構築・制御し、電話番号辞書の取得および入力クリアを行います。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        phone_grid: FwsViewComponentChatTemplateOnsitePhoneGrid,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親電話番号グリッド参照、初期データ辞書、および電話番号 Entry 属性を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置する親電話番号グリッド本体フレーム。
            phone_grid: FwsViewComponentChatTemplateOnsitePhoneGrid - 親電話番号グリッドコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する電話番号データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=phone_grid,
            initial_data=initial_data,
        )
        self._phone_grid: FwsViewComponentChatTemplateOnsitePhoneGrid = phone_grid
        """FwsViewComponentChatTemplateOnsitePhoneGrid - 親電話番号グリッドコンポーネント"""
        self._ent_phone_number: ttk.Entry
        """ttk.Entry - 電話番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全4列セルを構築し、初期電話番号を設定します。
        Description:
            ハンドル・No・電話番号 Entry・削除ボタンの4列セルを生成し、initial_data の電話番号を反映します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._phone_grid.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._phone_grid.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._phone_grid.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._phone_grid.COL_PHONE_NUMBER:
                self._ent_phone_number = self._create_entry_cell(frm_cell)
            elif col_idx == self._phone_grid.COL_DELETE:
                self._create_delete_cell(frm_cell)

        self._ent_phone_number.insert(0, str(self._initial_data.get("phone_number", "")))

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            電話番号行の入力データを取得します。
        Description:
            電話番号入力値から前後空白を除去し、辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 電話番号データ辞書（phone_number）。
        """
        return {
            "phone_number": str(self._ent_phone_number.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            最後の1行削除時に電話番号入力値を初期状態へクリアします。
        Description:
            電話番号入力欄の内容を空にします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._ent_phone_number.delete(0, tk.END)
    #endregion
#endregion
