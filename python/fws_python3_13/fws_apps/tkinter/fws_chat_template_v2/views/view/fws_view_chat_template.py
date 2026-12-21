"""
Summary:
    チャットテンプレートアプリのメイン画面Viewモジュール。
Description:
    tk.Tk を継承したメインウィンドウを定義し、ウィンドウ制御バー、
    共通ステータスバー（FwsStatusBar）、および左右分割ペイン
    （左: Description取込ボタン・基本情報4項目コンボフォーム・ロック解除・
    Descriptionアコーディオン［解析・比較ボタン付］・解析結果ツリー・保存フッター、右: 作業領域）
    を配置した画面を提供します。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.general import fws_common_master
from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.utils import fws_gui_util_widget
from fws_lib.gui.widgets import fws_gui_wgt_frame_accordion
from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_status_bar
from fws_lib.gui.widgets import fws_gui_wgt_text_diff
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
from fws_apps.tkinter.fws_chat_template_v2.views.view.component import (
    fws_view_component_chat_template_parsed_tree,
)
#endregion

#region classes
class FwsViewChatTemplate(tk.Tk):
    """
    Summary:
        チャットテンプレートアプリのメインウィンドウViewクラス。
    Description:
        tk.Tk を継承し、メインウィンドウの初期表示設定、ウィンドウ制御バー、
        共通ステータスバー、および左右分割ペインのUI構築とフォーム値入出力・
        ロック表示切替・候補一覧反映・差分強調表示を担います。
    Example:
        fws_view_chat_template_obj = FwsViewChatTemplate()
        # -> <FwsViewChatTemplate object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            メインウィンドウの基底クラスとインスタンス変数を初期化します。
        Description:
            UI構築処理は build_ui へ分離し、コンストラクタでは基底クラスの初期化と
            全ウィジェット・状態変数の型宣言のみを行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj = FwsViewChatTemplate()
            # -> <FwsViewChatTemplate object>
        """
        super().__init__()
        self.frm_window_control: fws_gui_wgt_window_control_bar.FwsWindowControlBar
        """fws_gui_wgt_window_control_bar.FwsWindowControlBar - ウィンドウ制御バー"""
        self.frm_status_bar: fws_gui_wgt_status_bar.FwsStatusBar
        """fws_gui_wgt_status_bar.FwsStatusBar - 共通ステータス・メッセージバー"""
        self.btn_description_import: ttk.Button
        """ttk.Button - Description取込子画面を開くボタン"""
        self._paned_main: ttk.PanedWindow
        """ttk.PanedWindow - 左右2ペイン分割コンテナ"""
        self._frm_left: ttk.Frame
        """ttk.Frame - 左ペイン外枠フレーム"""
        self._frm_right: ttk.Frame
        """ttk.Frame - 右ペイン外枠フレーム"""
        self._is_main_sash_adjusted: bool = False
        """bool - ユーザーが左右サッシュを手動調整済みかどうか"""
        self._var_urgency: tk.StringVar
        """tk.StringVar - 緊急度入力値"""
        self._var_ticket_number: tk.StringVar
        """tk.StringVar - チケット番号入力値"""
        self._var_prefecture: tk.StringVar
        """tk.StringVar - 県域入力値"""
        self._var_building_name: tk.StringVar
        """tk.StringVar - ビル名入力値"""
        self.cmb_urgency: ttk.Combobox
        """ttk.Combobox - 緊急度コンボボックス"""
        self.cmb_ticket_number: ttk.Combobox
        """ttk.Combobox - チケット番号コンボボックス（未ロック時）"""
        self.ent_ticket_number_locked: ttk.Entry
        """ttk.Entry - チケット番号表示欄（ロック時・readonly）"""
        self.cmb_prefecture: ttk.Combobox
        """ttk.Combobox - 県域コンボボックス"""
        self.cmb_building_name: ttk.Combobox
        """ttk.Combobox - ビル名コンボボックス"""
        self.btn_unlock: ttk.Button
        """ttk.Button - チケット番号ロック解除ボタン"""
        self._paned_left: ttk.PanedWindow
        """ttk.PanedWindow - 左ペイン上下分割コンテナ"""
        self.blk_description: fws_gui_wgt_frame_accordion.FwsFrameAccordion
        """fws_gui_wgt_frame_accordion.FwsFrameAccordion - Descriptionアコーディオンブロック"""
        self.btn_toggle_description_diff: ttk.Button
        """ttk.Button - Description差分表示と編集表示の切替ボタン"""
        self.btn_analyze_compare: ttk.Button
        """ttk.Button - Description解析・比較ボタン"""
        self.txt_description: fws_gui_wgt_text_scrolled.FwsTextScrolled
        """fws_gui_wgt_text_scrolled.FwsTextScrolled - Description原文テキスト欄"""
        self.wgt_description_diff: fws_gui_wgt_text_diff.FwsTextDiff
        """fws_gui_wgt_text_diff.FwsTextDiff - DB値と現在値のDescription差分比較ビュー"""
        self._has_description_diff: bool = False
        """bool - 現在Description本文にDB差分があるかどうか"""
        self._is_showing_description_diff: bool = False
        """bool - 現在Description欄が差分比較ビュー表示中かどうか"""
        self._desc_expanded_height: int = 0
        """int - Description展開時の記憶高さ（px）"""
        self.scr_left_body: fws_gui_wgt_frame_scrolled.FwsFrameScrolled
        """fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 左ペイン下段スクロールフレーム"""
        self.blk_parsed_result: fws_gui_wgt_frame_accordion.FwsFrameAccordion
        """fws_gui_wgt_frame_accordion.FwsFrameAccordion - 解析結果アコーディオンブロック"""
        self.wgt_parsed_tree: fws_view_component_chat_template_parsed_tree.FwsViewComponentChatTemplateParsedTree
        """fws_view_component_chat_template_parsed_tree.FwsViewComponentChatTemplateParsedTree - 解析結果ツリー"""
        self.btn_save: ttk.Button
        """ttk.Button - チケット保存ボタン"""
    #endregion

    #region Public Methods
    def build_ui(self) -> None:
        """
        Summary:
            メイン画面の初期構成を構築します。
        Description:
            内部の画面初期化処理でテーマとスクロール連動を適用した後に、
            ウィジェットを生成・配置し、差分強調スタイルと解析結果ツリー配色を同期します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.build_ui()
            # -> None（メインウィンドウの初期設定と全ウィジェット配置を適用）
        """
        self._init_screen()
        # apply_color_mode で Border.TFrame を定義した後に制御バーおよび各ペインを生成する
        self._create_widgets()
        self.refresh_theme()

    def refresh_theme(self) -> None:
        """
        Summary:
            現在のカラーモードに応じてカスタム差分スタイルと子コンポーネント配色を再適用します。
        Description:
            Diff.TCombobox スタイル、解析結果ツリーの差分タグ配色、およびDescription差分ビュー配色を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.refresh_theme()
            # -> None（差分強調スタイルと各差分ビューの配色を更新）
        """
        self._configure_diff_styles()
        self.wgt_parsed_tree.refresh_theme()
        self.wgt_description_diff.refresh_theme()

    def get_ticket_form_data(self) -> fws_types_chat_template.FwsTicketFormData:
        """
        Summary:
            メイン画面左ペインのチケット入力値（5項目）を取得します。
        Description:
            4つの1行コンボボックス値は前後空白をトリムし、複数行の txt_description は
            実改行・空白を削らず end-1c で非トリム取得して返却します。
        Args:
            なし
        Returns:
            fws_types_chat_template.FwsTicketFormData - 取得した5項目のフォームデータ辞書。
        Example:
            form_data = fws_view_chat_template_obj.get_ticket_form_data()
            # -> <FwsTicketFormData dict>
        """
        return {
            "ticket_number": self._var_ticket_number.get().strip(),
            "urgency": self._var_urgency.get().strip(),
            "prefecture": self._var_prefecture.get().strip(),
            "building_name": self._var_building_name.get().strip(),
            "description": str(self.txt_description.get("1.0", "end-1c")),
        }

    def get_ticket_number(self) -> str:
        """
        Summary:
            チケット番号入力欄の値をトリムして取得します。
        Description:
            照会処理や自動読込判定などでチケット番号のみを取得する際に使用します。
        Args:
            なし
        Returns:
            str - 前後空白を除去したチケット番号。
        Example:
            ticket_number = fws_view_chat_template_obj.get_ticket_number()
            # -> 'TKT-20260101-00001'
        """
        return self._var_ticket_number.get().strip()

    def set_ticket_form_data(self, form_data: fws_types_chat_template.FwsTicketFormData) -> None:
        """
        Summary:
            メイン画面左ペインの5項目へフォームデータを反映します。
        Description:
            4つの StringVar を更新し、txt_description の内容を全消去してから
            実改行のままの description を挿入します。
        Args:
            form_data: fws_types_chat_template.FwsTicketFormData - 画面へ反映する5項目データ。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_ticket_form_data(form_data)
            # -> None（左ペインの基本情報とDescription欄を更新）
        """
        self._var_ticket_number.set(form_data["ticket_number"])
        self._var_urgency.set(form_data["urgency"])
        self._var_prefecture.set(form_data["prefecture"])
        self._var_building_name.set(form_data["building_name"])
        self.txt_description.delete("1.0", tk.END)
        self.txt_description.insert("1.0", form_data["description"])

    def set_ticket_number(self, value: str) -> None:
        """
        Summary:
            チケット番号コンボボックスの値を更新します。
        Args:
            value: str - 設定するチケット番号文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_ticket_number("TKT-20260101-00001")
            # -> None（チケット番号の値を更新）
        """
        self._var_ticket_number.set(value)

    def set_urgency(self, value: str) -> None:
        """
        Summary:
            緊急度コンボボックスの値を更新します。
        Args:
            value: str - 設定する緊急度文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_urgency("high1")
            # -> None（緊急度の値を更新）
        """
        self._var_urgency.set(value)

    def set_prefecture(self, value: str) -> None:
        """
        Summary:
            県域コンボボックスの値を更新します。
        Args:
            value: str - 設定する県域文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_prefecture("東京")
            # -> None（県域の値を更新）
        """
        self._var_prefecture.set(value)

    def set_building_name(self, value: str) -> None:
        """
        Summary:
            ビル名コンボボックスの値を更新します。
        Args:
            value: str - 設定するビル名文字列。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_building_name("本社ビル")
            # -> None（ビル名の値を更新）
        """
        self._var_building_name.set(value)

    def set_candidates(
        self,
        urgencies: list[str],
        ticket_numbers: list[str],
        prefectures: list[str],
        building_names: list[str],
    ) -> None:
        """
        Summary:
            基本情報4項目コンボボックスの候補リストを一括更新します。
        Args:
            urgencies: list[str] - 緊急度候補リスト。
            ticket_numbers: list[str] - チケット番号候補リスト。
            prefectures: list[str] - 県域候補リスト。
            building_names: list[str] - ビル名候補リスト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_candidates(["high1"], ["TKT-1"], ["東京"], ["本社ビル"])
            # -> None（各コンボボックスの values を更新）
        """
        self.cmb_urgency["values"] = urgencies
        self.cmb_ticket_number["values"] = ticket_numbers
        self.cmb_prefecture["values"] = prefectures
        self.cmb_building_name["values"] = building_names

    def set_ticket_lock_display(self, is_locked: bool) -> None:
        """
        Summary:
            チケット番号のロック状態に応じて入力欄・ロック解除ボタン・Description取込ボタンの表示を切り替えます。
        Description:
            ロック中はチケット番号を readonly Entry へ切り替えてコピー可能とし、
            ロック解除ボタンを有効化、Description取込ボタンを非活性にします。
        Args:
            is_locked: bool - ロック状態にする場合は True、解除状態は False。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_ticket_lock_display(True)
            # -> None（チケット番号を readonly 表示へ切り替え）
        """
        if is_locked:
            self.cmb_ticket_number.grid_remove()
            self.ent_ticket_number_locked.grid(row=0, column=0, sticky=tk.EW)
            self.btn_unlock.configure(state=tk.NORMAL)
            self.btn_description_import.configure(state=tk.DISABLED)
        else:
            self.ent_ticket_number_locked.grid_remove()
            self.cmb_ticket_number.grid(row=0, column=0, sticky=tk.EW)
            self.btn_unlock.configure(state=tk.DISABLED)
            self.btn_description_import.configure(state=tk.NORMAL)

    def set_basic_field_highlights(self, diff_fields: set[str]) -> None:
        """
        Summary:
            差分のある基本情報コンボボックスへ強調スタイル（Diff.TCombobox）を適用します。
        Args:
            diff_fields: set[str] - 差分がある項目キー集合（"urgency" / "prefecture" / "building_name"）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_basic_field_highlights({"prefecture"})
            # -> None（県域コンボボックスのみ差分強調表示）
        """
        field_widgets: tuple[tuple[str, ttk.Combobox], ...] = (
            ("urgency", self.cmb_urgency),
            ("prefecture", self.cmb_prefecture),
            ("building_name", self.cmb_building_name),
        )
        for field_key, widget in field_widgets:
            widget.configure(style="Diff.TCombobox" if field_key in diff_fields else "TCombobox")

    def set_description_diff_mode(
        self,
        db_description: str | None,
        current_description: str = "",
        auto_expand: bool = True,
    ) -> None:
        """
        Summary:
            Description欄の通常編集表示とDB差分比較表示を切り替えます。
        Description:
            db_description が None の場合は通常編集表示（txt_description）へ復帰し、
            切替ボタンを非表示にしてアコーディオン見出しを初期文言へ戻します。
            db_description が指定された場合は FwsTextDiff へ比較テキストを設定して切替表示し、
            auto_expand が True の場合はアコーディオンを自動展開します。
        Args:
            db_description: str | None - 比較基準のDB保存済みDescription。解除時は None。
            current_description: str - 比較先の現在Description。既定値は空文字。
            auto_expand: bool - 差分表示切替時にアコーディオンを自動展開する場合は True。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_description_diff_mode("old", "new", auto_expand=True)
            # -> None（Description欄を差分比較ビューへ切り替え展開）
        """
        if db_description is None:
            self._has_description_diff = False
            self._is_showing_description_diff = False
            self.wgt_description_diff.grid_remove()
            self.wgt_description_diff.clear()
            self.btn_toggle_description_diff.pack_forget()
            self.blk_description.set_title("Description:")
            self.txt_description.grid(row=0, column=0, sticky=tk.NSEW)
            return

        self._has_description_diff = True
        self._is_showing_description_diff = True
        self.wgt_description_diff.set_texts(db_description, current_description)
        self.txt_description.grid_remove()
        self.wgt_description_diff.grid(row=0, column=0, sticky=tk.NSEW)
        self.wgt_description_diff.refresh_theme()
        self.blk_description.set_title("Description:（DB差分あり）")
        self.btn_toggle_description_diff.configure(text="編集へ切替")
        self.btn_toggle_description_diff.pack(side=tk.RIGHT, padx=(0, 6))
        if auto_expand:
            self.blk_description.expand()

    def toggle_description_diff_view(self) -> None:
        """
        Summary:
            DB差分あり状態のDescription欄で差分比較ビューと編集テキスト欄を相互切替します。
        Description:
            差分が存在しない場合は何もしません。差分表示中は編集テキスト欄へ、
            編集テキスト表示中は差分比較ビューへ切り替えて切替ボタン文言を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.toggle_description_diff_view()
            # -> None（差分比較表示と編集表示を相互切替）
        """
        if not self._has_description_diff:
            return
        if self._is_showing_description_diff:
            self.wgt_description_diff.grid_remove()
            self.txt_description.grid(row=0, column=0, sticky=tk.NSEW)
            self.btn_toggle_description_diff.configure(text="差分へ切替")
            self._is_showing_description_diff = False
        else:
            self.txt_description.grid_remove()
            self.wgt_description_diff.grid(row=0, column=0, sticky=tk.NSEW)
            self.wgt_description_diff.refresh_theme()
            self.btn_toggle_description_diff.configure(text="編集へ切替")
            self._is_showing_description_diff = True

    def clear_all_inputs(self) -> None:
        """
        Summary:
            基本情報4項目・Description入力欄・差分比較表示・差分強調・解析結果ツリーを一括クリアします。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.clear_all_inputs()
            # -> None（全入力欄と解析結果を初期空状態へ戻す）
        """
        self._var_urgency.set("")
        self._var_ticket_number.set("")
        self._var_prefecture.set("")
        self._var_building_name.set("")
        self.txt_description.delete("1.0", tk.END)
        self.set_description_diff_mode(None)
        self.set_basic_field_highlights(set())
        self.wgt_parsed_tree.clear()

    def set_status_message(
        self,
        message: str,
        level: fws_gui_wgt_status_bar.FwsStatusLevelEnum,
    ) -> None:
        """
        Summary:
            メイン画面ステータスバーの表示メッセージと重要度レベルを更新します。
        Description:
            内部の FwsStatusBar.set_message へ委譲します。
        Args:
            message: str - 表示するメッセージ文字列。
            level: fws_gui_wgt_status_bar.FwsStatusLevelEnum - 表示重要度レベル。
        Returns:
            None - 戻り値なし。
        Example:
            fws_view_chat_template_obj.set_status_message(
                "保存しました。",
                fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            )
            # -> None（ステータスバーの文言と配色を更新）
        """
        self.frm_status_bar.set_message(message, level)
    #endregion

    #region Private Methods
    def _init_screen(self) -> None:
        """
        Summary:
            メインウィンドウの基本設定・カラーモード・マウスホイール連動を適用します。
        Description:
            タイトル・初期サイズ（表示位置はOS標準に委譲）・最小サイズ・ライトモード配色を設定し、
            TCombobox のホイール誤操作解除とスクロール連動を有効化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.title(f"{fws_const_chat_template.APP_NAME_ENGLISH} v{fws_const_chat_template.APP_VERSION}")
        self.geometry(
            f"{fws_const_chat_template.DEFAULT_WINDOW_WIDTH}x{fws_const_chat_template.DEFAULT_WINDOW_HEIGHT}"
        )
        self.minsize(fws_const_chat_template.MIN_WINDOW_WIDTH, fws_const_chat_template.MIN_WINDOW_HEIGHT)
        fws_gui_util_style.apply_color_mode(self, is_dark=False)
        fws_gui_util_widget.enable_mousewheel_scroll_chain(self)

    def _configure_diff_styles(self) -> None:
        """
        Summary:
            基本情報コンボボックス差分強調用スタイル（Diff.TCombobox）を定義・更新します。
        Description:
            ライト／ダークモードに応じた replace_line_bg を fieldbackground に適用し、
            その他の配色・状態マップを TCombobox と整合させます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        is_dark: bool = fws_gui_util_style.is_dark_mode()
        palette: dict[str, str] = (
            fws_gui_util_style.DARK_PALETTE if is_dark else fws_gui_util_style.LIGHT_PALETTE
        )
        diff_colors: dict[str, str] = (
            fws_gui_wgt_text_diff.DARK_DIFF_COLORS
            if is_dark
            else fws_gui_wgt_text_diff.LIGHT_DIFF_COLORS
        )
        style: ttk.Style = ttk.Style(self)
        style.configure(
            "Diff.TCombobox",
            fieldbackground=diff_colors["replace_line_bg"],
            background=palette["button_bg"],
            foreground=palette["fg"],
            arrowcolor=palette["fg"],
            bordercolor=palette["border"],
            selectbackground=palette["select_bg"],
            selectforeground=palette["select_fg"],
        )
        style.map(
            "Diff.TCombobox",
            fieldbackground=[
                ("disabled", palette["disabled_bg"]),
                ("readonly", diff_colors["replace_line_bg"]),
            ],
            background=[
                ("disabled", palette["disabled_bg"]),
                ("pressed", palette["accent_bg"]),
                ("active", palette["hover_bg"]),
            ],
            foreground=[("disabled", palette["disabled_fg"])],
            arrowcolor=[("disabled", palette["disabled_fg"]), ("pressed", palette["select_fg"])],
            bordercolor=[("focus", palette["accent_bg"])],
        )

    def _create_widgets(self) -> None:
        """
        Summary:
            メイン画面内のウィジェットを生成して配置します。
        Description:
            最上部にウィンドウ制御バー、直下に共通ステータスバー（初期文言: I001）、
            その直下に水平2ペイン分割コンテナを配置します。
            左ペインにはDescription取込ボタン、4項目コンボボックスの基本情報フォーム＋ロック解除ボタン、
            保存フッター、およびDescriptionアコーディオン（解析・比較ボタン付）と
            解析結果ツリーを内包する下段スクロールフレームを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self.frm_window_control = fws_gui_wgt_window_control_bar.FwsWindowControlBar(self)
        self.frm_window_control.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 0))

        self.frm_status_bar = fws_gui_wgt_status_bar.FwsStatusBar(
            self,
            initial_text=fws_common_master.get_message(fws_const_chat_template.MSG_INFO_READY),
        )
        self.frm_status_bar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(3, 5))

        self._paned_main = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self._paned_main.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        self._paned_main.bind("<Configure>", self._on_paned_main_configure)
        self._paned_main.bind("<B1-Motion>", self._on_paned_main_drag)

        # 左ペイン
        self._frm_left = ttk.Frame(self._paned_main, padding=5, style="Border.TFrame")
        self._paned_main.add(self._frm_left, weight=1)

        # 上部操作行（緊急度の直上）
        frm_left_actions: ttk.Frame = ttk.Frame(self._frm_left)
        frm_left_actions.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(0, 5))

        self.btn_description_import = ttk.Button(
            frm_left_actions,
            text="Description取込",
        )
        self.btn_description_import.pack(side=tk.LEFT)

        # ① 基本情報フォーム（4項目Combobox＋チケット番号readonly切替＋ロック解除）
        self._var_urgency = tk.StringVar()
        self._var_ticket_number = tk.StringVar()
        self._var_prefecture = tk.StringVar()
        self._var_building_name = tk.StringVar()

        frm_basic_info: ttk.Frame = ttk.Frame(self._frm_left)
        frm_basic_info.pack(side=tk.TOP, fill=tk.X, padx=2, pady=(0, 5))
        frm_basic_info.columnconfigure(0, weight=1, uniform="sub_key_row")
        frm_basic_info.columnconfigure(1, weight=1, uniform="sub_key_row")

        # 上段: 緊急度(1) : チケット番号(3) の独立フレームで見切れを防止
        frm_top_key_row: ttk.Frame = ttk.Frame(frm_basic_info)
        frm_top_key_row.grid(row=0, column=0, columnspan=2, sticky=tk.EW, pady=(0, 5))
        frm_top_key_row.columnconfigure(0, weight=1, uniform="top_key_row")
        frm_top_key_row.columnconfigure(1, weight=3, uniform="top_key_row")

        frm_urgency: ttk.Frame = ttk.Frame(frm_top_key_row)
        frm_urgency.grid(row=0, column=0, sticky=tk.EW, padx=(0, 6))
        ttk.Label(frm_urgency, text="緊急度:").pack(side=tk.LEFT, padx=(0, 4))
        self.cmb_urgency = ttk.Combobox(frm_urgency, width=1, textvariable=self._var_urgency)
        self.cmb_urgency.pack(side=tk.LEFT, fill=tk.X, expand=True)

        frm_ticket_number: ttk.Frame = ttk.Frame(frm_top_key_row)
        frm_ticket_number.grid(row=0, column=1, sticky=tk.EW)
        ttk.Label(frm_ticket_number, text="チケット番号:").pack(side=tk.LEFT, padx=(0, 4))

        # 同一セル上で未ロック用Comboboxとロック用readonly Entryを切り替える
        frm_ticket_input: ttk.Frame = ttk.Frame(frm_ticket_number)
        frm_ticket_input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        frm_ticket_input.columnconfigure(0, weight=1)
        self.cmb_ticket_number = ttk.Combobox(
            frm_ticket_input,
            width=1,
            textvariable=self._var_ticket_number,
        )
        self.cmb_ticket_number.grid(row=0, column=0, sticky=tk.EW)
        self.ent_ticket_number_locked = ttk.Entry(
            frm_ticket_input,
            width=1,
            state="readonly",
            textvariable=self._var_ticket_number,
        )
        self.ent_ticket_number_locked.grid(row=0, column=0, sticky=tk.EW)
        self.ent_ticket_number_locked.grid_remove()

        # 下段: 県域 : ビル名 を2列均等で配置
        frm_prefecture: ttk.Frame = ttk.Frame(frm_basic_info)
        frm_prefecture.grid(row=1, column=0, sticky=tk.EW, padx=(0, 6))
        ttk.Label(frm_prefecture, text="県域:").pack(side=tk.LEFT, padx=(0, 4))
        self.cmb_prefecture = ttk.Combobox(frm_prefecture, width=1, textvariable=self._var_prefecture)
        self.cmb_prefecture.pack(side=tk.LEFT, fill=tk.X, expand=True)

        frm_building_name: ttk.Frame = ttk.Frame(frm_basic_info)
        frm_building_name.grid(row=1, column=1, sticky=tk.EW)
        ttk.Label(frm_building_name, text="ビル名:").pack(side=tk.LEFT, padx=(0, 4))
        self.cmb_building_name = ttk.Combobox(
            frm_building_name,
            width=1,
            textvariable=self._var_building_name,
        )
        self.cmb_building_name.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.btn_unlock = ttk.Button(frm_basic_info, text="ロック解除", state=tk.DISABLED)
        self.btn_unlock.grid(row=2, column=1, sticky=tk.E, pady=(4, 0))

        # ② フッター（垂直 PanedWindow より先に BOTTOM 配置して常時表示を確保）
        frm_footer: ttk.Frame = ttk.Frame(self._frm_left)
        frm_footer.pack(side=tk.BOTTOM, fill=tk.X, padx=2, pady=(5, 0))

        self.btn_save = ttk.Button(frm_footer, text="保存", width=10)
        self.btn_save.pack(side=tk.RIGHT)

        # ③ 垂直分割コンテナ（上段: Descriptionアコーディオン / 下段: スクロール領域）
        self._paned_left = ttk.PanedWindow(self._frm_left, orient=tk.VERTICAL)
        self._paned_left.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.blk_description = fws_gui_wgt_frame_accordion.FwsFrameAccordion(
            self._paned_left,
            title="Description:",
            is_expanded=False,
        )
        self.btn_analyze_compare = ttk.Button(
            self.blk_description.frm_header_actions,
            text="解析・比較",
        )
        self.btn_analyze_compare.pack(side=tk.RIGHT)
        # 初期は非表示とし、差分発生時に pack(side=tk.RIGHT, padx=(0, 6)) で解析・比較の左へ表示する
        self.btn_toggle_description_diff = ttk.Button(
            self.blk_description.frm_header_actions,
            text="編集へ切替",
        )
        self.blk_description.container.columnconfigure(0, weight=1)
        self.blk_description.container.rowconfigure(0, weight=1)
        self.txt_description = fws_gui_wgt_text_scrolled.FwsTextScrolled(
            self.blk_description.container,
            width=1,
            height=1,
            wrap=tk.NONE,
            undo=True,
        )
        self.txt_description.grid(row=0, column=0, sticky=tk.NSEW)
        self.wgt_description_diff = fws_gui_wgt_text_diff.FwsTextDiff(
            self.blk_description.container,
            left_title="DB値",
            right_title="現在値",
        )
        self.wgt_description_diff.grid(row=0, column=0, sticky=tk.NSEW)
        self.wgt_description_diff.grid_remove()
        self._paned_left.add(self.blk_description, weight=0)
        self.blk_description.bind("<<AccordionToggled>>", self._on_description_accordion_toggled)

        self.scr_left_body = fws_gui_wgt_frame_scrolled.FwsFrameScrolled(
            self._paned_left,
            padding=2,
            style="Border.TFrame",
        )
        self._paned_left.add(self.scr_left_body, weight=1)

        # FwsFrameScrolled の配置先属性は content_frame
        self.blk_parsed_result = fws_gui_wgt_frame_accordion.FwsFrameAccordion(
            self.scr_left_body.content_frame,
            title="解析結果:",
            is_expanded=True,
        )
        self.blk_parsed_result.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=2, pady=2)

        self.wgt_parsed_tree = (
            fws_view_component_chat_template_parsed_tree.FwsViewComponentChatTemplateParsedTree(
                self.blk_parsed_result.container,
            )
        )
        self.wgt_parsed_tree.build_ui()
        self.wgt_parsed_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # 右ペイン
        self._frm_right = ttk.Frame(self._paned_main, padding=5, style="Border.TFrame")
        self._paned_main.add(self._frm_right, weight=1)

    def _on_paned_main_configure(self, event: Any = None) -> None:
        """
        Summary:
            左右分割ペインのサイズ変更時に初期50:50分割を適用します。
        Description:
            ユーザーが手動でサッシュを操作する前のみ、幅の半分をサッシュ位置へ設定します。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        if self._is_main_sash_adjusted:
            return
        width: int = int(event.width) if event is not None else self._paned_main.winfo_width()
        if width > 1:
            self._paned_main.sashpos(0, width // 2)

    def _on_paned_main_drag(self, event: Any = None) -> None:
        """
        Summary:
            左右分割ペインのサッシュ手動ドラッグを検知して記録します。
        Description:
            以降のリサイズ時に自動50:50再配置でユーザー調整位置を上書きしないようにします。
        Args:
            event: Any - Tkinterイベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        self._is_main_sash_adjusted = True

    def _on_description_accordion_toggled(self, event: Any = None) -> None:
        """
        Summary:
            Descriptionアコーディオンの開閉状態に連動して垂直サッシュ位置を更新します。
        Description:
            展開時は記憶高さ（未記憶時はペイン半分と200pxの大きい方）を上限クランプして設定し、
            折りたたみ時は現在高さを記憶した上でヘッダー必要高さへ縮小します。
        Args:
            event: Any - Tkinter仮想イベントオブジェクト（任意）。
        Returns:
            None - 戻り値なし。
        """
        paned_height: int = self._paned_left.winfo_height()
        if self.blk_description.is_expanded:
            # 記憶高さがなければペイン半分と200pxの大きい方を採用し、下段スクロール領域を最低60px残す
            default_height: int = max(paned_height // 2, 200)
            target_height: int = (
                self._desc_expanded_height if self._desc_expanded_height > 50 else default_height
            )
            if paned_height > 0:
                max_height: int = max(paned_height - 60, paned_height // 2)
                target_height = min(target_height, max_height)
            self._paned_left.sashpos(0, target_height)
        else:
            cur_sash: int = self._paned_left.sashpos(0)
            if cur_sash > 50:
                self._desc_expanded_height = cur_sash
            self.update_idletasks()
            self._paned_left.sashpos(0, self.blk_description.winfo_reqheight())
    #endregion
#endregion
