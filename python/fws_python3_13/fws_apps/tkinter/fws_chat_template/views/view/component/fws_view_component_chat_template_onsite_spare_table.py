"""
Summary:
    オンサイト報告予備品管理グリッドコンポーネントモジュール。
Description:
    共通グリッド基盤（FwsViewComponentChatTemplateGridBase / RowBase）を継承し、
    アコーディオン直下配置用（見出しなし・インデント0・初期0行 allow_empty=True）の
    オンサイト報告予備品グリッド（FwsViewComponentChatTemplateOnsiteSpareTable）および
    明細行（FwsViewComponentChatTemplateOnsiteSpareRow）をトップダウン順で定義します。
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
class FwsViewComponentChatTemplateOnsiteSpareTable(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridBase
):
    """
    Summary:
        オンサイト報告予備品管理グリッドコンポーネントクラス。
    Description:
        FwsViewComponentChatTemplateGridBase を継承し、全6列（ハンドル・No・背番号・型番・シリアル・削除）の
        グリッドを構築します（title_text=""・add_button_text="予備品追加"・allow_empty=True）。
        チケット指定予備品優先の背番号候補、R指定予備品マスタレコードに基づく型番絞り込み・自動補完、
        および機器機種マスタ統合型番候補の解決を提供します。
    """

    COL_HANDLE: int = 0
    """int - 並び替えハンドル列インデックス"""
    COL_NO: int = 1
    """int - No列インデックス"""
    COL_RM: int = 2
    """int - 背番号列インデックス"""
    COL_MODEL: int = 3
    """int - 型番列インデックス"""
    COL_SERIAL: int = 4
    """int - シリアル列インデックス"""
    COL_DELETE: int = 5
    """int - 削除ボタン列インデックス"""
    INITIAL_COL_WIDTHS: tuple[int, ...] = (26, 30, 68, 80, 80, 46)
    """tuple[int, ...] - 各列の初期幅（ピクセル）"""
    MIN_COL_WIDTHS: tuple[int, ...] = (24, 26, 30, 30, 30, 44)
    """tuple[int, ...] - 各列の最小幅クランプ値（ピクセル）"""
    COL_WEIGHTS: tuple[int, ...] = (0, 0, 2, 3, 3, 0)
    """tuple[int, ...] - 各列の初期伸縮比率（weight）"""
    HEADER_TITLES: tuple[str, ...] = ("", "No", "背番号", "型番", "シリアル", "")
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
            基底グリッドを title_text="", add_button_text="予備品追加", allow_empty=True で初期化し、
            候補リスト・R指定予備品マスタレコードリスト・チケット指定予備品プロバイダ型宣言を初期化します。
        Args:
            parent: Any - 親ウィジェット。
            **kwargs: Any - ttk.Frame へ渡す追加オプション。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            parent,
            title_text="",
            add_button_text="予備品追加",
            allow_empty=True,
            **kwargs,
        )
        self.model_candidates: list[str] = []
        """list[str] - 機器機種マスタ候補リスト"""
        self.r_spare_records: list[dict[str, str]] = []
        """list[dict[str, str]] - R指定予備品マスタレコードリスト"""
        self.spare_model_candidates: list[str] = []
        """list[str] - 機器機種マスタとR指定予備品マスタを統合した型番候補リスト"""
        self._ticket_rm_provider: Callable[[], list[dict[str, str]]]
        """Callable[[], list[dict[str, str]]] - チケット内指定予備品リスト取得プロバイダ関数"""
    #endregion

    #region Public Methods
    def set_callbacks(
        self,
        ticket_rm_provider: Callable[[], list[dict[str, str]]],
    ) -> None:
        """
        Summary:
            チケット内指定予備品取得プロバイダコールバックを設定します。
        Description:
            必須プロバイダ関数を登録し、表示中の全行の候補一覧を更新します。
        Args:
            ticket_rm_provider: Callable[[], list[dict[str, str]]] - チケット内指定予備品データ取得プロバイダ関数。
        Returns:
            None - 戻り値なし。
        """
        self._ticket_rm_provider = ticket_rm_provider
        for row in self.rows:
            row.refresh_candidates()

    def set_model_candidates(self, candidates: list[str]) -> None:
        """
        Summary:
            機器機種マスタ候補リストを設定・更新します。
        Description:
            内部の model_candidates を更新して spare_model_candidates を再構築し、
            表示中の全行の候補リストへ反映します。
        Args:
            candidates: list[str] - 設定する機種名文字列のリスト。
        Returns:
            None - 戻り値なし。
        """
        self.model_candidates = list(candidates)
        self._rebuild_spare_model_candidates()
        for row in self.rows:
            row.refresh_candidates()

    def set_r_spare_records(self, records: list[dict[str, str]]) -> None:
        """
        Summary:
            R指定予備品マスタレコードリストを設定・更新します。
        Description:
            内部の r_spare_records を更新して spare_model_candidates を再構築し、
            表示中の全行の背番号・型番候補リストへ反映します。
        Args:
            records: list[dict[str, str]] - R指定予備品マスタレコード辞書リスト。
        Returns:
            None - 戻り値なし。
        """
        self.r_spare_records = [dict(record) for record in records]
        self._rebuild_spare_model_candidates()
        for row in self.rows:
            row.refresh_candidates()

    def get_rm_candidates(self) -> list[str]:
        """
        Summary:
            チケット登録済みRM優先＋マスタ全件の背番号候補リストを取得します。
        Description:
            ticket_rm_provider() の rm_number（非空・重複除去・出現順）を先頭に、
            続けて r_spare_records の rm_number（非空・重複除去）を並べたリストを返却します。
        Args:
            なし
        Returns:
            list[str] - 優先順で重複除去された背番号候補リスト。
        """
        # チケット登録済み RM を先頭に優先配置し、マスタ全件を後方結合して重複除去
        ticket_rms: list[str] = [
            str(record.get("rm_number", ""))
            for record in self._ticket_rm_provider()
        ]
        master_rms: list[str] = [
            str(record.get("rm_number", ""))
            for record in self.r_spare_records
        ]
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            ticket_rms,
            master_rms,
        )

    def get_matched_models_by_rm(self, rm_number: str) -> list[str]:
        """
        Summary:
            指定背番号に一致するマスタレコードから重複除去済み型番リストを抽出します。
        Description:
            r_spare_records から rm_number が完全一致するレコードの model_name を出現順・重複除去で抽出します。
            空入力または未一致時は空リストを返却します。
        Args:
            rm_number: str - 検索対象の背番号文字列。
        Returns:
            list[str] - 一致した型番文字列の重複除去リスト。
        """
        rm_key: str = rm_number.strip()
        if not rm_key:
            return []
        return fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
            [
                str(record.get("model_name", ""))
                for record in self.r_spare_records
                if str(record.get("rm_number", "")).strip() == rm_key
            ]
        )

    def get_model_candidates_for_rm(self, rm_number: str = "") -> list[str]:
        """
        Summary:
            指定背番号に応じた型番コンボボックス候補リストを取得します。
        Description:
            r_spare_records に該当背番号の model_name が存在する場合はその絞り込みリストを返却し、
            未一致または空時は spare_model_candidates 全件を返却します。
        Args:
            rm_number: str - 現在の背番号文字列（デフォルト ""）。
        Returns:
            list[str] - 型番候補文字列リスト。
        """
        # 該当 RM のマスタ型番があれば絞り込み、未一致・空時は全統合候補へフォールバック
        matched_models: list[str] = self.get_matched_models_by_rm(rm_number)
        return matched_models if matched_models else list(self.spare_model_candidates)
    #endregion

    #region Private Methods
    def _rebuild_spare_model_candidates(self) -> None:
        """
        Summary:
            オンサイト報告予備品の統合型番候補リストを再構築します。
        Description:
            model_candidates および r_spare_records 内の model_name を出現順・空文字除外・重複除去で
            結合し、spare_model_candidates を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        master_models: list[str] = [
            str(record.get("model_name", ""))
            for record in self.r_spare_records
        ]
        self.spare_model_candidates = (
            fws_view_component_chat_template_grid_base.rebuild_unique_candidates(
                self.model_candidates,
                master_models,
            )
        )

    def _create_row_instance(
        self,
        item_data: dict[str, Any] | None = None,
    ) -> FwsViewComponentChatTemplateOnsiteSpareRow:
        """
        Summary:
            オンサイト報告予備品用の明細行インスタンスを生成します。
        Description:
            FwsViewComponentChatTemplateOnsiteSpareRow を生成して返却します。
        Args:
            item_data: dict[str, Any] | None - 初期予備品データ辞書（デフォルト None）。
        Returns:
            FwsViewComponentChatTemplateOnsiteSpareRow - 生成された予備品明細行。
        """
        return FwsViewComponentChatTemplateOnsiteSpareRow(
            grid_parent=self._frm_grid,
            table=self,
            initial_data=item_data,
        )
    #endregion


class FwsViewComponentChatTemplateOnsiteSpareRow(
    fws_view_component_chat_template_grid_base.FwsViewComponentChatTemplateGridRowBase
):
    """
    Summary:
        オンサイト報告予備品グリッドの1行分明細管理クラス。
    Description:
        FwsViewComponentChatTemplateGridRowBase を継承し、全6列分のセル（ハンドル・No・背番号・型番・シリアル・削除）を
        構築・制御し、背番号確定時の型番絞り込みおよび単一候補時自動補完を行います。
    """

    #region Constructor
    def __init__(
        self,
        grid_parent: ttk.Frame,
        table: FwsViewComponentChatTemplateOnsiteSpareTable,
        initial_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親グリッドテーブル参照、初期データ辞書、および入力ウィジェット属性を初期化します。
            ウィジェット生成は build_ui() で行います。
        Args:
            grid_parent: ttk.Frame - セルを grid 配置するグリッド本体フレーム。
            table: FwsViewComponentChatTemplateOnsiteSpareTable - 親テーブルコンポーネント。
            initial_data: dict[str, Any] | None - 初期設定する予備品データ辞書（デフォルト None）。
        Returns:
            None - 戻り値なし。
        """
        super().__init__(
            grid_parent=grid_parent,
            grid_component=table,
            initial_data=initial_data,
        )
        self._table: FwsViewComponentChatTemplateOnsiteSpareTable = table
        """FwsViewComponentChatTemplateOnsiteSpareTable - 親テーブルコンポーネント"""
        self._cmb_rm: ttk.Combobox
        """ttk.Combobox - R指定背番号選択コンボボックス"""
        self._cmb_model: ttk.Combobox
        """ttk.Combobox - 型番選択コンボボックス"""
        self._ent_serial: ttk.Entry
        """ttk.Entry - シリアル番号入力テキストボックス"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            1行分の全6列セルを構築し、初期値設定および曖昧検索・背番号連動イベントをバインドします。
        Description:
            背番号・型番の両 Combobox へ bind_combobox_search() を適用し、背番号確定時に型番候補絞り込み・
            単一候補自動補完を実行するイベントを接続した上で、初期データの保存値を復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.cell_frames.clear()

        for col_idx in range(len(self._table.INITIAL_COL_WIDTHS)):
            frm_cell: ttk.Frame = self._create_cell_frame()

            if col_idx == self._table.COL_HANDLE:
                self._create_handle_cell(frm_cell)
            elif col_idx == self._table.COL_NO:
                self._create_no_cell(frm_cell)
            elif col_idx == self._table.COL_RM:
                self._cmb_rm = self._create_combobox_cell(
                    frm_cell,
                    self._table.get_rm_candidates,
                    on_selected=self._on_rm_confirmed,
                )
                self._cmb_rm.bind("<FocusOut>", self._on_rm_confirmed, add="+")
                self._cmb_rm.bind("<Return>", self._on_rm_confirmed, add="+")
            elif col_idx == self._table.COL_MODEL:
                self._cmb_model = self._create_combobox_cell(
                    frm_cell,
                    self._get_current_model_candidates,
                )
            elif col_idx == self._table.COL_SERIAL:
                self._ent_serial = self._create_entry_cell(frm_cell)
            elif col_idx == self._table.COL_DELETE:
                self._create_delete_cell(frm_cell)

        rm_number: str = str(self._initial_data.get("rm_number", "")).strip()
        model_name: str = str(self._initial_data.get("model_name", "")).strip()
        serial_number: str = str(self._initial_data.get("serial_number", "")).strip()
        self._cmb_rm.set(rm_number)
        self._cmb_model.configure(values=self._table.get_model_candidates_for_rm(rm_number))
        self._cmb_model.set(model_name)
        self._ent_serial.insert(0, serial_number)

    def refresh_candidates(self) -> None:
        """
        Summary:
            背番号・型番コンボボックスの候補一覧を最新化します。
        Description:
            現在の背番号入力状態に応じて、背番号・型番コンボボックスの選択肢を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm.configure(values=self._table.get_rm_candidates())
        self._cmb_model.configure(values=self._get_current_model_candidates())

    def get_data(self) -> dict[str, str]:
        """
        Summary:
            予備品行の入力データを取得します。
        Description:
            背番号・型番・シリアルの各入力値の前後空白を除去して辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, str] - 予備品データ辞書（rm_number, model_name, serial_number）。
        """
        return {
            "rm_number": str(self._cmb_rm.get()).strip(),
            "model_name": str(self._cmb_model.get()).strip(),
            "serial_number": str(self._ent_serial.get()).strip(),
        }

    def clear_values(self) -> None:
        """
        Summary:
            予備品行の全入力欄をクリアし候補一覧を復元します。
        Description:
            背番号・型番コンボボックスおよびシリアル入力欄を空にし、全候補リストへ復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._cmb_rm.set("")
        self._cmb_model.set("")
        self._ent_serial.delete(0, tk.END)
        self.refresh_candidates()
    #endregion

    #region Private Methods
    def _get_current_model_candidates(self) -> list[str]:
        """
        Summary:
            現在の背番号入力値に応じた型番候補リストを取得します。
        Description:
            _cmb_rm の現在値を基に、絞り込み済み（未一致時は全統合候補）の型番リストを返却します。
        Args:
            なし
        Returns:
            list[str] - 型番候補文字列リスト。
        """
        return self._table.get_model_candidates_for_rm(str(self._cmb_rm.get()))

    def _on_rm_confirmed(self, _event: Any = None) -> None:
        """
        Summary:
            背番号確定時に型番候補を絞り込み、単一候補であれば自動補完します。
        Description:
            r_spare_records から該当背番号の model_name を抽出し、1件以上一致する場合は
            _cmb_model の候補を絞り込んだ上で1件のみなら値を自動補完します。
            未一致・空時は全統合候補 spare_model_candidates を設定します。
        Args:
            _event: Any - Tkinterイベントオブジェクト（未使用）。
        Returns:
            None - 戻り値なし。
        """
        # 一致時は候補を絞り込み単一候補のみ自動補完、未一致時は自由入力値を保持したまま全候補に戻す
        matched_models: list[str] = self._table.get_matched_models_by_rm(str(self._cmb_rm.get()))
        if matched_models:
            self._cmb_model.configure(values=matched_models)
            if len(matched_models) == 1:
                self._cmb_model.set(matched_models[0])
        else:
            self._cmb_model.configure(values=list(self._table.spare_model_candidates))
    #endregion
#endregion
