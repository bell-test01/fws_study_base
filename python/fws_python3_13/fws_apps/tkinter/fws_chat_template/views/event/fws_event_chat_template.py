"""
Summary:
    メイン画面イベント処理モジュール。
Description:
    fws_chat_template アプリケーションのメイン画面UIイベント受付、最前面固定・透過度制御、
    時系列タスクカードの追加・削除管理、Viewウィジェット操作、およびウィンドウ終了時のセッション保存を行います。
ScreenName:
    メイン画面
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import json
import tkinter as tk
from datetime                                                   import datetime
from pathlib                                                    import Path
from typing                                                     import Any
from fws_lib.tkinter.util                                       import fws_util_lib_style, fws_util_lib_window
from fws_lib.tkinter.views.view                                 import fws_view_lib_dialog_utils
from fws_apps.tkinter.fws_chat_template.constant                import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.event             import fws_event_chat_template_work_folder_select
from fws_apps.tkinter.fws_chat_template.views.logic             import fws_logic_chat_template
from fws_apps.tkinter.fws_chat_template.views.view              import fws_view_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component    import fws_view_component_chat_template_timeline_block
#endregion

#region class
class FwsEventChatTemplate:
    """
    Summary:
        メイン画面イベントクラス。
    Description:
        メイン画面のEvent層を提供し、Viewの保持、最前面固定・透過度制御イベントのバインド、
        時系列タスクカードの追加・削除イベント制御、および画面終了時のセッション保存処理を行います。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            メイン画面ViewおよびLogicを初期化し、イベントのバインドおよび起動時初期表示設定を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_obj: fws_view_chat_template.FwsViewChatTemplate = fws_view_chat_template.FwsViewChatTemplate()
        """fws_view_chat_template.FwsViewChatTemplate - メイン画面ビューインスタンス"""

        self._fws_logic_chat_template_obj: fws_logic_chat_template.FwsLogicChatTemplate = fws_logic_chat_template.FwsLogicChatTemplate()
        """fws_logic_chat_template.FwsLogicChatTemplate - メイン画面ロジックインスタンス"""

        self._candidate_ticket_numbers: list[str] = []
        """list[str] - チケット番号の候補リスト"""

        self._candidate_prefectures: list[str] = []
        """list[str] - 県域の候補リスト"""

        self._candidate_building_names: list[str] = []
        """list[str] - ビル名の候補リスト"""

        self._is_key_locked: bool = False
        """bool - チケットキー確定・ロック状態フラグ"""

        self._is_refreshing_timeline: bool = False
        """bool - 時系列リフレッシュ実行中フラグ（再入防止用）"""

        self._work_folder_candidates: list[str] = []
        """list[str] - 現在のチケット番号に一致する作業フォルダ候補リスト"""

        # 機種マスタデータをDBから取得してテーブルコンポーネントへ設定
        model_names: list[str] = self._fws_logic_chat_template_obj.get_device_model_names()
        self._fws_view_chat_template_obj.tbl_device.set_model_candidates(model_names)

        # 交換パーツマスタデータをDBから取得してテーブルコンポーネントへ設定
        part_names: list[str] = self._fws_logic_chat_template_obj.get_part_names()
        self._fws_view_chat_template_obj.tbl_planned_part.set_part_candidates(part_names)

        # R指定予備品マスタデータをDBから取得してテーブルコンポーネントへ設定
        r_spare_master_map: dict[str, dict[str, str]] = self._fws_logic_chat_template_obj.get_r_spare_masters()
        self._fws_view_chat_template_obj.tbl_r_spare.set_rm_candidates(list(r_spare_master_map.keys()))
        self._fws_view_chat_template_obj.tbl_onsite_spare.set_master_map(r_spare_master_map)

        self._bind_events()
        self._load_initial_display()

    def _bind_events(self) -> None:
        """
        Summary:
            画面イベントのバインドを行います。
        Description:
            最前面固定チェックボックス切り替え、透過度スライダー変更、機器情報操作、交換予定パーツ操作、
            チケット情報確定・曖昧検索、時系列作業分類選択、メニュー項目ダブルクリック、およびウィンドウ終了イベントを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 最前面固定・透過度制御イベント
        self._fws_view_chat_template_obj.chk_topmost.configure(command=self.chk_topmost_click)
        self._fws_view_chat_template_obj.scl_alpha.configure(command=self.scl_alpha_change)

        # 機器情報テーブルイベント
        self._fws_view_chat_template_obj.tbl_device.set_callbacks(
            device_docs_provider=self._get_device_docs,
            on_folder_click=self.txt_device_folder_click,
            on_file_double_click=self.trv_checksheet_files_double_click,
        )

        # 交換予定パーツリストイベント
        self._fws_view_chat_template_obj.tbl_planned_part.set_callbacks(
            host_provider=self._get_device_hostnames,
        )

        # オンサイト報告予備品管理イベント
        self._fws_view_chat_template_obj.tbl_onsite_spare.set_callbacks(
            ticket_rm_provider=self._fws_view_chat_template_obj.tbl_r_spare.get_data,
        )

        # チケット基本情報・Descriptionイベント
        # cmb_ticket_number
        self._fws_view_chat_template_obj.cmb_ticket_number.bind("<<ComboboxSelected>>", self.cmb_ticket_number_confirm)
        self._fws_view_chat_template_obj.cmb_ticket_number.bind("<Return>", self.cmb_ticket_number_confirm)
        self._fws_view_chat_template_obj.cmb_ticket_number.bind("<FocusOut>", self.cmb_ticket_number_confirm)
        self._fws_view_chat_template_obj.cmb_ticket_number.bind("<KeyRelease>", self.cmb_ticket_number_key_release)

        # cmb_prefecture
        self._fws_view_chat_template_obj.cmb_prefecture.bind("<<ComboboxSelected>>", self.cmb_prefecture_confirm)
        self._fws_view_chat_template_obj.cmb_prefecture.bind("<Return>", self.cmb_prefecture_confirm)
        self._fws_view_chat_template_obj.cmb_prefecture.bind("<FocusOut>", self.cmb_prefecture_confirm)
        self._fws_view_chat_template_obj.cmb_prefecture.bind("<KeyRelease>", self.cmb_prefecture_key_release)

        # cmb_building_name
        self._fws_view_chat_template_obj.cmb_building_name.bind("<<ComboboxSelected>>", self.cmb_building_name_confirm)
        self._fws_view_chat_template_obj.cmb_building_name.bind("<Return>", self.cmb_building_name_confirm)
        self._fws_view_chat_template_obj.cmb_building_name.bind("<FocusOut>", self.cmb_building_name_confirm)
        self._fws_view_chat_template_obj.cmb_building_name.bind("<KeyRelease>", self.cmb_building_name_key_release)

        self._fws_view_chat_template_obj.btn_delete.configure(command=self.btn_delete_click)
        self._fws_view_chat_template_obj.btn_unlock.configure(command=self.btn_unlock_click)
        self._fws_view_chat_template_obj.btn_save.configure(command=self.btn_save_click)
        self._fws_view_chat_template_obj.txt_work_folder.set_callbacks(on_click=self.txt_work_folder_click)

        # Descriptionブロックイベント
        self._fws_view_chat_template_obj.blk_desc.set_callbacks(
            on_compare=self.btn_desc_compare_click,
        )

        # 設定タブイベント
        self._fws_view_chat_template_obj.ent_winmerge_path.bind("<FocusOut>", self.ent_winmerge_path_focus_out)
        self._fws_view_chat_template_obj.ent_font_size.bind("<FocusOut>", self.ent_font_size_focus_out)
        self._fws_view_chat_template_obj.ent_font_size.bind("<Return>", self.ent_font_size_key_press)
        self._fws_view_chat_template_obj.chk_dark_mode.configure(command=self.chk_dark_mode_click)

        # 時系列メニュー操作イベント
        self._fws_view_chat_template_obj.cmb_work_category.bind("<<ComboboxSelected>>", self.cmb_work_category_select)
        self._fws_view_chat_template_obj.lst_timeline_menu.bind("<Double-Button-1>", self.lst_timeline_menu_double_click)

        # 時系列ブロックイベント
        self._fws_view_chat_template_obj.blk_timeline.set_callbacks(
            on_refresh_sort=self.btn_refresh_sort_click,
            on_delete=self._on_card_deleted,
            on_check_change=self._on_checklist_changed,
            on_skip_change=self._on_checklist_skip_changed,
            on_extra_change=self._on_extra_data_changed,
            on_memo_change=self._on_memo_changed,
            on_complete_change=self._on_card_complete_changed,
            on_reorder=self._on_cards_reordered,
            device_provider=self._get_device_records,
            planned_part_provider=self._fws_view_chat_template_obj.tbl_planned_part.get_data,
            onsite_spare_provider=self._fws_view_chat_template_obj.tbl_onsite_spare.get_data,
            device_docs_provider=self._get_device_docs,
            on_folder_click=self.txt_device_folder_click,
            on_file_double_click=self.trv_checksheet_files_double_click,
        )

        # 画面終了イベント
        self._fws_view_chat_template_obj.protocol("WM_DELETE_WINDOW", self.win_main_close)

    def _load_initial_display(self) -> None:
        """
        Summary:
            起動時の初期表示設定を行います。
        Description:
            作業分類コンボボックスに分類一覧を設定し、初期値 "ALL" を選択して初期メニュー一覧を投入します。
            チケット基本情報の全候補リストおよび過去保守員履歴候補リストを初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 作業分類一覧の設定
        categories: list[str] = self._fws_logic_chat_template_obj.get_work_categories()
        self._fws_view_chat_template_obj.cmb_work_category["values"] = categories
        self._fws_view_chat_template_obj.cmb_work_category.set("ALL")
        self.cmb_work_category_select()

        # チケット候補一覧の初期化
        self._update_all_candidates()

        # 過去オンサイト報告保守員履歴候補の初期化
        self._refresh_onsite_engineer_history()

        # WinMergeパスの初期表示設定
        self._fws_view_chat_template_obj.ent_winmerge_path.delete(0, tk.END)
        self._fws_view_chat_template_obj.ent_winmerge_path.insert(0, fws_const_chat_template.load_winmerge_path())

        # フォントサイズの初期表示設定
        current_font_size: int = fws_const_chat_template.load_font_size()
        self._fws_view_chat_template_obj.ent_font_size.delete(0, tk.END)
        self._fws_view_chat_template_obj.ent_font_size.insert(0, str(current_font_size))

        # ダークモードの初期表示設定および適用
        is_dark: bool = fws_const_chat_template.load_dark_mode()
        self._fws_view_chat_template_obj.var_dark_mode.set(is_dark)
        fws_util_lib_style.apply_color_mode(
            self._fws_view_chat_template_obj,
            is_dark,
            app_font=self._fws_view_chat_template_obj.app_font,
        )

        self._set_status_msg(fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_READY))
    #endregion

    #region PublicMethod
    def start(self) -> None:
        """
        Summary:
            メイン画面のイベントループを開始します。
        Description:
            Tkinterのメインループを実行し、GUI画面を表示してイベント待機状態に入ります。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_obj.mainloop()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def chk_topmost_click(self) -> None:
        """
        Summary:
            最前面固定チェックボックス押下時のイベント処理を行います。
        Description:
            最前面固定フラグ（var_topmost）の値を取得し、ウィンドウの最前面表示属性を切り替えます。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            最前面固定チェックボックスクリック - チェック状態に応じてウィンドウが最前面に固定または解除される。
        """
        is_topmost: bool = self._fws_view_chat_template_obj.var_topmost.get()
        fws_util_lib_window.set_window_topmost(self._fws_view_chat_template_obj, is_topmost)

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def scl_alpha_change(self, event: Any = None) -> None:
        """
        Summary:
            透過度スライダー変更時のイベント処理を行います。
        Description:
            スライダーの現在値（0.2〜1.0）を取得し、ウィンドウの透過度属性を設定します。
        Args:
            event: Any - スライダー値変更イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            透過度スライダードラッグ操作 - スライダー値に応じてウィンドウ全体の透明度が動的に変化する。
        """
        alpha_val: float = float(self._fws_view_chat_template_obj.scl_alpha.get())
        fws_util_lib_window.set_window_alpha(self._fws_view_chat_template_obj, alpha_val)

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_work_category_select(self, event: Any = None) -> None:
        """
        Summary:
            作業分類コンボボックス選択時のイベント処理を行います。
        Description:
            選択された作業分類に対応するタスクメニュー項目を取得し、メニューリストボックスへ反映します。
        Args:
            event: Any - コンボボックス選択イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            作業分類コンボボックス選択 - 選択された分類のタスク一覧がメニューリストボックスに表示される。
        """
        category_name: str = self._fws_view_chat_template_obj.cmb_work_category.get()
        task_items: list[dict[str, str]] = self._fws_logic_chat_template_obj.get_task_menu_items(category_name)
        self._fws_view_chat_template_obj.menu_task_items = task_items

        self._fws_view_chat_template_obj.lst_timeline_menu.delete(0, tk.END)
        for item in task_items:
            self._fws_view_chat_template_obj.lst_timeline_menu.insert(tk.END, item["task_name"])

        if task_items:
            self._fws_view_chat_template_obj.lst_timeline_menu.selection_set(0)
            self._fws_view_chat_template_obj.lst_timeline_menu.activate(0)

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def lst_timeline_menu_double_click(self, event: Any = None) -> None:
        """
        Summary:
            時系列メニューリストボックスダブルクリック時のイベント処理を行います。
        Description:
            チケット番号・県域・ビル名の特定状態およびキーロック状態を検証し、未特定・未ロックの場合は
            エラーメッセージを表示してタスクカードの追加をブロックします。
            特定・ロック済みの場合はLogic層経由で新規タスクおよびチェックリストを即時DB登録（オートセーブ）し、
            時系列ブロックコンポーネント（blk_timeline）に新しいタスクカードを追加します。
        Args:
            event: Any - ダブルクリックイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            メニュー項目ダブルクリック - チケット確定・ロック状態であれば該当タスクがDB即時登録され時系列エリアに追加される。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()

        if not (ticket_number and prefecture and building_name):
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED_NOT_IDENTIFIED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )
            return

        if not self._is_key_locked:
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_NOT_LOCKED_SAVE_FIRST,
                    [
                        fws_const_chat_template.MSG_PARAM_TICKET,
                        fws_const_chat_template.MSG_PARAM_SAVE,
                    ],
                )
            )
            return

        selected_indices: tuple[int, ...] = self._fws_view_chat_template_obj.lst_timeline_menu.curselection()
        if not selected_indices:
            return

        idx: int = int(selected_indices[0])
        task_info: dict[str, str] = self._fws_view_chat_template_obj.menu_task_items[idx]
        task_template_id: str = task_info.get("task_template_id", "")
        category_name: str = task_info.get("category_name", "")
        task_name: str = task_info.get("task_name", "")

        selected_card:fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard | None = self._fws_view_chat_template_obj.blk_timeline.selected_card
        sort_order: str = self._fws_view_chat_template_obj.blk_timeline.get_sort_order()
        ordered_item_numbers: list[int] | None = (
            self._fws_view_chat_template_obj.blk_timeline.get_ordered_item_numbers()
            if (
                selected_card is not None
                or sort_order == fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL
            )
            else None
        )
        if (
            selected_card is not None
            and sort_order == fws_const_chat_template.TIMELINE_SORT_ORDER_CATEGORY
        ):
            self._fws_view_chat_template_obj.blk_timeline.cmb_sort_order.set(
                fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL
            )

        insert_after_item_number: int | None = (
            selected_card.item_number if selected_card is not None else None
        )
        task_data: dict[str, Any] = self._fws_logic_chat_template_obj.add_timeline_task(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            category_name=category_name,
            task_name=task_name,
            task_template_id=task_template_id,
            ordered_item_numbers=ordered_item_numbers,
            insert_after_item_number=insert_after_item_number,
        )

        self._fws_view_chat_template_obj.blk_timeline.add_card(
            task_time=task_data["task_time"],
            category_name=task_data["category_name"],
            task_name=task_data["task_name"],
            task_template_id=task_data["task_template_id"],
            item_number=task_data["item_number"],
            checklist_items=task_data["check_items"],
            memo=task_data["memo"],
            insert_after_card=selected_card,
        )
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
                [
                    fws_const_chat_template.MSG_PARAM_TASK,
                    task_name,
                    fws_const_chat_template.MSG_PARAM_ADD_TO_TIMELINE,
                ],
            )
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_ticket_number_key_release(self, event: Any = None) -> None:
        """
        Summary:
            チケット番号コンボボックスのキー入力時の曖昧一致絞り込みを行います。
        Description:
            チケット番号の入力文字列に基づき、チケット番号候補リストから曖昧一致（部分一致・大文字小文字無視）で
            絞り込んだリストをコンボボックスの選択肢（values）へ動的に反映します。
        Args:
            event: Any - キーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            チケット番号入力 - 入力文字に応じてチケット番号の選択肢が曖昧一致で動的に絞り込まれる。
        """
        view = self._fws_view_chat_template_obj
        view.cmb_ticket_number["values"] = self._filter_candidates(
            view.cmb_ticket_number.get(),
            self._candidate_ticket_numbers,
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_prefecture_key_release(self, event: Any = None) -> None:
        """
        Summary:
            県域コンボボックスのキー入力時の曖昧一致絞り込みを行います。
        Description:
            県域の入力文字列に基づき、県域候補リストから曖昧一致（部分一致・大文字小文字無視）で
            絞り込んだリストをコンボボックスの選択肢（values）へ動的に反映します。
        Args:
            event: Any - キーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            県域入力 - 入力文字に応じて県域の選択肢が曖昧一致で動的に絞り込まれる。
        """
        view = self._fws_view_chat_template_obj
        view.cmb_prefecture["values"] = self._filter_candidates(
            view.cmb_prefecture.get(),
            self._candidate_prefectures,
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_building_name_key_release(self, event: Any = None) -> None:
        """
        Summary:
            ビル名コンボボックスのキー入力時の曖昧一致絞り込みを行います。
        Description:
            ビル名の入力文字列に基づき、ビル名候補リストから曖昧一致（部分一致・大文字小文字無視）で
            絞り込んだリストをコンボボックスの選択肢（values）へ動的に反映します。
        Args:
            event: Any - キーイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ビル名入力 - 入力文字に応じてビル名の選択肢が曖昧一致で動的に絞り込まれる。
        """
        view = self._fws_view_chat_template_obj
        view.cmb_building_name["values"] = self._filter_candidates(
            view.cmb_building_name.get(),
            self._candidate_building_names,
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_ticket_number_confirm(self, event: Any = None) -> None:
        """
        Summary:
            チケット番号コンボボックス確定時（選択、Enter、FocusOut）のイベント処理を行います。
        Description:
            チケット番号、県域、ビル名の入力値に基づき候補を絞り込み、他項目の候補を更新します。
            候補が1件の場合は自動設定し、3項目が揃っていればチケット情報を読み込みます。
        Args:
            event: Any - イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            チケット番号確定（Enter押下、ロストフォーカス、候補選択） - 県域・ビル名が絞り込まれ、一意に定まればチケット情報が読み込まれる。
        """
        self._confirm_ticket_keys()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_prefecture_confirm(self, event: Any = None) -> None:
        """
        Summary:
            県域コンボボックス確定時（選択、Enter、FocusOut）のイベント処理を行います。
        Description:
            県域、チケット番号、ビル名の入力値に基づき候補を絞り込み、他項目の候補を更新します。
            候補が1件の場合は自動設定し、3項目が揃っていればチケット情報を読み込みます。
        Args:
            event: Any - イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            県域確定（Enter押下、ロストフォーカス、候補選択） - チケット番号・ビル名が絞り込まれ、一意に定まればチケット情報が読み込まれる。
        """
        self._confirm_ticket_keys()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def cmb_building_name_confirm(self, event: Any = None) -> None:
        """
        Summary:
            ビル名コンボボックス確定時（選択、Enter、FocusOut）のイベント処理を行います。
        Description:
            ビル名、チケット番号、県域の入力値に基づき候補を絞り込み、他項目の候補を更新します。
            候補が1件の場合は自動設定し、3項目が揃っていればチケット情報を読み込みます。
        Args:
            event: Any - イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            ビル名確定（Enter押下、ロストフォーカス、候補選択） - チケット番号・県域が絞り込まれ、一意に定まればチケット情報が読み込まれる。
        """
        self._confirm_ticket_keys()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_delete_click(self) -> None:
        """
        Summary:
            チケット削除ボタン押下時のイベント処理を行います。
        Description:
            チケット番号、県域、ビル名を取得し、確認ダイアログで「はい」が選択された場合に
            Logic層経由でチケット基本情報および全関連テーブル（Description、機器明細、交換予定パーツ、
            R指定予備品、オンサイト報告予備品、オンサイト報告連絡先・所属・保守員、時系列タスク・チェックリスト）を論理削除します。
            削除後はロック解除および画面クリア、過去オンサイト報告所属・保守員履歴候補の更新、ステータスバー更新を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            削除ボタンクリック - 確認ダイアログが表示され、承認するとチケットが論理削除されて画面が初期状態に戻る。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()

        if not (ticket_number and prefecture and building_name):
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )
            return

        if not fws_view_lib_dialog_utils.ask_yes_no(
            fws_const_chat_template.get_message(fws_const_chat_template.MSG_PARAM_CONFIRM_DELETE_TITLE),
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_WARN_CONFIRM_DELETE_TICKET,
                [
                    fws_const_chat_template.MSG_PARAM_TICKET,
                    ticket_number,
                    fws_const_chat_template.MSG_PARAM_DELETE,
                    prefecture,
                    building_name,
                ],
            ),
            parent=self._fws_view_chat_template_obj,
        ):
            return

        self._fws_logic_chat_template_obj.delete_ticket(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
        )
        self.btn_unlock_click()
        self._refresh_onsite_engineer_history()
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
                [
                    fws_const_chat_template.MSG_PARAM_TICKET,
                    ticket_number,
                    fws_const_chat_template.MSG_PARAM_DELETE,
                ],
            )
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_unlock_click(self) -> None:
        """
        Summary:
            ロック解除ボタン押下時のイベント処理を行います。
        Description:
            キー入力コンボボックスのロックを解除して活性化し、
            チケット番号・県域・ビル名、Description、機器情報、交換予定パーツ、R指定予備品、
            オンサイト報告予備品、オンサイト報告保守員、時系列タスクの全要素を初期状態へクリアします。
            全チケット基本情報の候補リストを再取得して初期化します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ロック解除ボタンクリック - キー入力のロックが解除され、全入力要素がクリアされる。
        """
        self._change_key_lock_state(is_lock=False)
        self._fws_view_chat_template_obj.cmb_ticket_number.set("")
        self._fws_view_chat_template_obj.cmb_prefecture.set("")
        self._fws_view_chat_template_obj.cmb_building_name.set("")
        self._update_ticket_links("", "")
        self._update_all_candidates()
        self._fws_view_chat_template_obj.blk_desc.clear_text()
        self._fws_view_chat_template_obj.tbl_device.clear_rows()
        self._fws_view_chat_template_obj.tbl_planned_part.clear_rows()
        self._fws_view_chat_template_obj.tbl_r_spare.clear_all()
        self._fws_view_chat_template_obj.tbl_onsite_spare.clear_rows()
        self._fws_view_chat_template_obj.tbl_onsite_engineer.clear_all()
        self._fws_view_chat_template_obj.blk_timeline.clear_cards()
        self._set_status_msg(
            fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_UNLOCKED_AND_CLEARED)
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_save_click(self) -> None:
        """
        Summary:
            左ペイン統一保存ボタン押下時のイベント処理を行います。
        Description:
            チケットキー3項目（チケット番号・県域・ビル名）の必須入力チェックを行った上で、
            左ペイン全6セクションの入力値を収集し、Logic層経由でデータベースへ一括保存します。
            保存後はキー入力のロック、チケット候補リストの更新、過去オンサイト報告所属・保守員履歴の更新、
            およびステータスバーの更新を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            保存ボタンクリック - チケット基本情報および左ペイン全セクションが一括保存され、キー入力がロックされる。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()

        if not (ticket_number and prefecture and building_name):
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )
            return

        description: str = self._fws_view_chat_template_obj.blk_desc.get_text()
        devices_data: list[dict[str, str]] = self._fws_view_chat_template_obj.tbl_device.get_data()
        planned_parts_data: list[dict[str, str]] = self._fws_view_chat_template_obj.tbl_planned_part.get_data()
        r_spares_data: list[dict[str, Any]] = self._fws_view_chat_template_obj.tbl_r_spare.get_data()
        onsite_spares_data: list[dict[str, str]] = self._fws_view_chat_template_obj.tbl_onsite_spare.get_data()
        onsite_data: dict[str, Any] = self._fws_view_chat_template_obj.tbl_onsite_engineer.get_data()

        self._fws_logic_chat_template_obj.save_ticket_left_pane(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            description=description,
            devices_data=devices_data,
            planned_parts_data=planned_parts_data,
            r_spares_data=r_spares_data,
            onsite_spares_data=onsite_spares_data,
            onsite_data=onsite_data,
        )
        self._change_key_lock_state(is_lock=True)
        self._update_ticket_links(ticket_number, prefecture)
        self._update_all_candidates()
        self._refresh_onsite_engineer_history()
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
                [
                    fws_const_chat_template.MSG_PARAM_TICKET,
                    ticket_number,
                    fws_const_chat_template.MSG_PARAM_SAVE,
                ],
            )
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_desc_compare_click(self) -> None:
        """
        Summary:
            Description比較ボタン押下時のイベント処理を行います。
        Description:
            入力必須項目を検証後、Logic層経由で最新有効レコードと現在入力中のDescriptionの差分比較（WinMerge起動）を要求します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            Description比較ボタンクリック - WinMergeが起動し、差分比較画面が表示される。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()

        # 必須入力チェック（チケット番号、県域、ビル名）
        if not (ticket_number and prefecture and building_name):
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )
            return

        # キー確定・ロック状態チェック
        if not self._is_key_locked:
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_NOT_LOCKED,
                    [fws_const_chat_template.MSG_PARAM_TICKET],
                )
            )
            return

        current_description: str = self._fws_view_chat_template_obj.blk_desc.get_text()

        self._fws_logic_chat_template_obj.compare_description(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            current_description=current_description,
        )
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_LAUNCHED,
                [fws_const_chat_template.MSG_PARAM_WINMERGE],
            )
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_refresh_sort_click(self) -> None:
        """
        Summary:
            時系列ソートリフレッシュボタン押下時のイベント処理を行います。
        Description:
            再入実行を防止しつつチケットキーの確定・ロック状態を検証し、
            入力中要素のFocusOut保存を確定させた上で状態整合性を再検証し、
            選択された並び替え条件に基づきDBから最新時系列タスク一覧を再取得して再描画します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            リフレッシュボタンクリック - 入力中の変更が確定され、選択された並び替え順で時系列タスクカードが再描画される。
        """
        if self._is_refreshing_timeline:
            return

        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if not (ticket_number and prefecture and building_name) or not self._is_key_locked:
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_NOT_LOCKED,
                    [fws_const_chat_template.MSG_PARAM_TICKET],
                )
            )
            return

        try:
            self._is_refreshing_timeline = True
            self._fws_view_chat_template_obj.blk_timeline.flush_focus()
            try:
                if not self._fws_view_chat_template_obj.winfo_exists():
                    return
            except tk.TclError:
                return
            if not self._is_key_locked or self._get_ticket_keys() != (ticket_number, prefecture, building_name):
                return

            sort_order: str = self._fws_view_chat_template_obj.blk_timeline.get_sort_order()
            timeline_data: list[dict[str, Any]] = self._fws_logic_chat_template_obj.get_ticket_timeline(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                sort_order=sort_order,
            )
            self._fws_view_chat_template_obj.blk_timeline.set_cards_data(timeline_data)
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_INFO_TIMELINE_REFRESHED,
                    [sort_order],
                )
            )
        finally:
            self._is_refreshing_timeline = False

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def win_main_close(self) -> None:
        """
        Summary:
            メインウィンドウ終了処理を行います。
        Description:
            現在のウィンドウサイズをセッションファイルへ保存した上で、メインウィンドウを破棄してアプリケーションを安全に終了します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ウィンドウ右上の閉じるボタン押下 - ウィンドウサイズ保存後にアプリ終了。
        """
        self._save_session()
        self._fws_view_chat_template_obj.destroy()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def ent_winmerge_path_focus_out(self, event: Any = None) -> None:
        """
        Summary:
            WinMergeパス入力欄のフォーカスアウトイベント処理を行います。
        Description:
            入力されたパス文字列を session.json に即時保存します。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            WinMergeパス入力欄からのフォーカス離脱 - 設定値が即座に session.json へ保存される。
        """
        new_path: str = self._fws_view_chat_template_obj.ent_winmerge_path.get().strip()
        fws_const_chat_template.save_winmerge_path(new_path)
        self._set_status_msg(fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_READY))

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def ent_font_size_focus_out(self, event: Any = None) -> None:
        """
        Summary:
            フォントサイズ入力欄のフォーカスアウトイベント処理を行います。
        Description:
            入力されたフォントサイズを検証し、有効値であれば session.json への保存および画面フォントへの即時反映を行います。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            フォントサイズ入力欄からのフォーカス離脱 - 設定値が検証・保存され、画面フォントに即時反映される。
        """
        self._apply_and_save_font_size()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def ent_font_size_key_press(self, event: Any = None) -> None:
        """
        Summary:
            フォントサイズ入力欄のReturnキー押下イベント処理を行います。
        Description:
            入力されたフォントサイズを検証し、有効値であれば session.json への保存および画面フォントへの即時反映を行います。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            フォントサイズ入力欄でのReturnキー押下 - 設定値が検証・保存され、画面フォントに即時反映される。
        """
        self._apply_and_save_font_size()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def chk_dark_mode_click(self) -> None:
        """
        Summary:
            ダークモードチェックボックス押下時のイベント処理を行います。
        Description:
            チェック状態（var_dark_mode）を取得し、画面全体のカラーモードを即時切り替えて
            session.json へ保存し、ステータスバーを更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        UserAction:
            ダークモードチェックボックスクリック - ダークモード/ライトモードが即時切り替わり、設定が保存される。
        """
        is_dark: bool = self._fws_view_chat_template_obj.var_dark_mode.get()
        fws_util_lib_style.apply_color_mode(
            self._fws_view_chat_template_obj,
            is_dark,
            app_font=self._fws_view_chat_template_obj.app_font,
        )
        self._fws_view_chat_template_obj.blk_timeline.refresh_selection_style()
        fws_const_chat_template.save_dark_mode(is_dark)
        mode_param: str = (
            fws_const_chat_template.MSG_PARAM_DARK_MODE
            if is_dark
            else fws_const_chat_template.MSG_PARAM_LIGHT_MODE
        )
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_COLOR_MODE_SWITCHED,
                [
                    fws_const_chat_template.MSG_PARAM_COLOR_MODE,
                    mode_param,
                ],
            )
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def txt_work_folder_click(self, target_path: str) -> None:
        """
        Summary:
            作業フォルダハイパーリンククリック時のイベント処理を行います。
        Description:
            作業フォルダ候補が1件のみの場合は直接エクスプローラーで開きます。
            複数件存在する場合は候補選択ダイアログを表示し、選択されたフォルダをエクスプローラーで開きます。
        Args:
            target_path: str - リンクに設定されたパス文字列。
        Returns:
            None - 戻り値なし。
        UserAction:
            作業フォルダリンククリック（短押し） - 単一候補時は直接、複数候補時は選択ダイアログで指定したフォルダがエクスプローラーで開く。
        """
        folder_paths: list[str] = (
            [target_path]
            if len(self._work_folder_candidates) == 1
            else list(self._work_folder_candidates)
        )
        self._open_folder_candidates(
            folder_paths,
            "作業フォルダの選択",
            "該当する作業フォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def txt_device_folder_click(self, folder_paths: list[str], title: str, message: str) -> None:
        """
        Summary:
            機器行の手順書・チェックシートフォルダハイパーリンククリック時のイベント処理を行います。
        Description:
            対象フォルダ候補が1件のみの場合は直接エクスプローラーで開き、
            複数件存在する場合は指定タイトル・メッセージで候補選択ダイアログを表示して選択されたフォルダを開きます。
        Args:
            folder_paths: list[str] - 対象フォルダ候補パスのリスト。
            title: str - 複数候補選択ダイアログのタイトル。
            message: str - 複数候補選択ダイアログの案内メッセージ。
        Returns:
            None - 戻り値なし。
        UserAction:
            機器行の手順書またはチェックシートリンククリック（短押し） - 単一候補時は直接、複数候補時は選択ダイアログで指定したフォルダがエクスプローラーで開く。
        """
        self._open_folder_candidates(folder_paths, title, message)

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def trv_checksheet_files_double_click(self, file_path: str) -> None:
        """
        Summary:
            チェックシートファイル一覧の行ダブルクリック時のイベント処理を行います。
        Description:
            Logic層経由で対象ファイルを一時フォルダへタイムスタンプ付きでコピーし、OS関連付けアプリで起動します。
            ファイル不在や起動失敗時はログ出力・ステータスバー更新および警告ダイアログ表示を行います。
        Args:
            file_path: str - ダブルクリックされたチェックシートファイルの実パス。
        Returns:
            None - 戻り値なし。
        UserAction:
            チェックシートファイル一覧の行ダブルクリック - 一時コピーされたチェックシートファイルがOS関連付けアプリで起動しステータスバーが更新される。
        """
        try:
            launched_path: str = self._fws_logic_chat_template_obj.open_checksheet_file(file_path)
        except (FileNotFoundError, OSError) as exc:
            self._handle_launch_warning(str(exc))
            return

        launched_name: str = Path(launched_path).name
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_LAUNCHED,
                [launched_name],
            )
        )
    #endregion

    #region PrivateMethod

    def _filter_candidates(self, keyword: str, candidates: list[str]) -> list[str]:
        """
        Summary:
            入力文字列に基づき候補リストを大文字小文字無視の部分一致で絞り込みます。
        Description:
            大文字小文字を無視して部分一致（曖昧一致）する候補文字列のみを抽出してリストで返却します。
            keyword が空文字の場合は言語仕様（"" in item）に基づき全件がそのまま返却されます。
        Args:
            keyword: str - 検索キーワード文字列。
            candidates: list[str] - 候補文字列リスト。
        Returns:
            list[str] - 絞り込まれた候補文字列リスト。
        """
        norm_key: str = keyword.strip().lower()
        return [item for item in candidates if norm_key in item.lower()]

    def _update_all_candidates(self) -> None:
        """
        Summary:
            全候補リストを取得し、各コンボボックスの選択肢および内部候補リストを初期化します。
        Description:
            Logic層から全件のチケット番号・県域・ビル名の候補を取得し、内部変数およびViewの各コンボボックスの values を更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        candidates: dict[str, list[str]] = self._fws_logic_chat_template_obj.get_ticket_candidates()
        self._candidate_ticket_numbers = candidates.get("ticket_numbers", [])
        self._candidate_prefectures = candidates.get("prefectures", [])
        self._candidate_building_names = candidates.get("building_names", [])

        self._fws_view_chat_template_obj.cmb_ticket_number["values"] = self._candidate_ticket_numbers
        self._fws_view_chat_template_obj.cmb_prefecture["values"] = self._candidate_prefectures
        self._fws_view_chat_template_obj.cmb_building_name["values"] = self._candidate_building_names

    def _confirm_ticket_keys(self) -> None:
        """
        Summary:
            チケット入力キー（チケット番号・県域・ビル名）の確定同期処理を行います。
        Description:
            キーロック中（_is_key_locked が True）の場合は再絞り込み・再読み込みを行わず早期終了します。
            現在の入力値に基づきLogic層から候補一覧を取得し、3項目のコンボボックス候補リストおよび内部候補リストを更新します（ヒット0件時は既存候補を維持）。
            候補が1件のみの未入力項目は自動設定し、3項目すべてが揃った場合は該当チケット情報の読み込みを試行します。
            3項目が揃っていない段階では、現在の入力内容を保持したままステータスバーのみ更新します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        if self._is_key_locked:
            return

        ticket_number, prefecture, building_name = self._get_ticket_keys()
        initial_ticket_number: str = ticket_number
        initial_prefecture: str = prefecture
        self._update_ticket_links(initial_ticket_number, initial_prefecture)

        if not (ticket_number or prefecture or building_name):
            self._update_all_candidates()
            return

        candidates: dict[str, list[str]] = self._fws_logic_chat_template_obj.get_ticket_candidates(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
        )

        ticket_numbers: list[str] = candidates.get("ticket_numbers", [])
        prefectures: list[str] = candidates.get("prefectures", [])
        building_names: list[str] = candidates.get("building_names", [])

        # 検索結果が1件も取得できなかった場合（中途半端な入力や該当なし）は、
        # コンボボックスの候補一覧（values）を空リセットせず、既存の候補一覧をそのまま維持して早期リターンする
        if not (ticket_numbers or prefectures or building_names):
            self._set_status_msg(
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_WARN_NO_MATCHING_TICKET)
            )
            return

        self._candidate_ticket_numbers = ticket_numbers
        self._fws_view_chat_template_obj.cmb_ticket_number["values"] = ticket_numbers
        if not ticket_number and len(ticket_numbers) == 1:
            self._fws_view_chat_template_obj.cmb_ticket_number.set(ticket_numbers[0])

        self._candidate_prefectures = prefectures
        self._fws_view_chat_template_obj.cmb_prefecture["values"] = prefectures
        if not prefecture and len(prefectures) == 1:
            self._fws_view_chat_template_obj.cmb_prefecture.set(prefectures[0])

        self._candidate_building_names = building_names
        self._fws_view_chat_template_obj.cmb_building_name["values"] = building_names
        if not building_name and len(building_names) == 1:
            self._fws_view_chat_template_obj.cmb_building_name.set(building_names[0])

        # 自動セット後の最新の3項目値を取得
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if (ticket_number, prefecture) != (initial_ticket_number, initial_prefecture):
            self._update_ticket_links(ticket_number, prefecture)

        if ticket_number and prefecture and building_name:
            self._load_ticket_data(ticket_number, prefecture, building_name)
        else:
            self._set_status_msg(
                fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_CANDIDATES_FILTERED)
            )

    def _update_ticket_links(self, ticket_number: str, prefecture: str = "") -> None:
        """
        Summary:
            チケットURLおよび作業フォルダハイパーリンクの表示状態と候補を更新します。
        Description:
            チケット番号が非空の場合は URL テンプレートの埋め込みリンクおよび作業フォルダ探索結果を設定します。
            作業フォルダが0件の場合は空文字で非表示・非活性とし、1件の場合は対象パスを表示します。
            2件以上ヒットした場合は先頭パスと他件数を表示します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県（未指定時は空文字）。
        Returns:
            None - 戻り値なし。
        """
        url: str = (
            fws_const_chat_template.TICKET_URL_TEMPLATE.format(ticket_number=ticket_number)
            if ticket_number
            else ""
        )
        self._fws_view_chat_template_obj.txt_ticket_url.set_link(url)

        self._work_folder_candidates = (
            self._fws_logic_chat_template_obj.search_work_folders(ticket_number, prefecture=prefecture)
            if ticket_number
            else []
        )
        if not self._work_folder_candidates:
            self._fws_view_chat_template_obj.txt_work_folder.set_link("")
        elif len(self._work_folder_candidates) == 1:
            self._fws_view_chat_template_obj.txt_work_folder.set_link(self._work_folder_candidates[0])
        else:
            self._fws_view_chat_template_obj.txt_work_folder.set_link(
                self._work_folder_candidates[0],
                text=f"{self._work_folder_candidates[0]} (他 {len(self._work_folder_candidates) - 1} 件)",
            )

    def _change_key_lock_state(self, is_lock: bool) -> None:
        """
        Summary:
            キー入力3項目の表示ウィジェットおよび制御ボタンの活性/非活性状態を切り替えます。
        Description:
            チケットキー3項目をコンボボックス入力と読み取り専用エントリー（選択・コピー可）で切り替えます。
            is_lock が True の場合は読み取り専用エントリー表示へ切り替え、削除・ロック解除ボタンを normal に設定します。
            is_lock が False の場合はコンボボックス入力表示へ切り替え、削除・ロック解除ボタンを disabled に設定します。
            内部フラグ _is_key_locked も同期更新します。
        Args:
            is_lock: bool - ロック状態（True: ロック/読み取り専用エントリー表示、False: アンロック/コンボボックス入力表示）。
        Returns:
            None - 戻り値なし。
        """
        self._is_key_locked = is_lock
        btn_state: str = "normal" if is_lock else "disabled"
        self._fws_view_chat_template_obj.set_key_lock_display(is_lock)
        self._fws_view_chat_template_obj.btn_delete["state"] = btn_state
        self._fws_view_chat_template_obj.btn_unlock["state"] = btn_state

    def _load_ticket_data(self, ticket_number: str, prefecture: str, building_name: str) -> None:
        """
        Summary:
            指定された複合キーのチケット情報、機器明細、交換予定パーツ、R指定予備品、オンサイト報告予備品、オンサイト報告保守員および時系列タスクを読み込み画面に反映します。
        Description:
            まずチケット基本情報を取得し、未登録の場合は現在の入力内容を保持したままステータスバーのみ更新して終了します。
            既存チケットが存在する場合は関連する全情報を取得して画面へ反映し、入力キーをロックします。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            None - 戻り値なし。
        """
        ticket_data: dict[str, Any] | None = self._fws_logic_chat_template_obj.get_ticket(
            ticket_number,
            prefecture,
            building_name,
        )
        if not ticket_data:
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_TARGET_NOT_EXISTS,
                    [
                        fws_const_chat_template.MSG_PARAM_TICKET,
                        ticket_number,
                    ],
                )
            )
            return

        revision: int = int(ticket_data["revision"])
        devices: list[dict[str, str]] = self._fws_logic_chat_template_obj.get_ticket_devices(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        planned_parts: list[dict[str, str]] = self._fws_logic_chat_template_obj.get_ticket_planned_parts(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        r_spares: list[dict[str, Any]] = self._fws_logic_chat_template_obj.get_ticket_r_spares(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        onsite_spares: list[dict[str, str]] = self._fws_logic_chat_template_obj.get_ticket_onsite_spares(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        onsite_info: dict[str, Any] = self._fws_logic_chat_template_obj.get_ticket_onsite_info(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        timeline_data: list[dict[str, Any]] = self._fws_logic_chat_template_obj.get_ticket_timeline(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            sort_order=self._fws_view_chat_template_obj.blk_timeline.get_sort_order(),
        )

        self._fws_view_chat_template_obj.blk_desc.set_text(ticket_data["description"])
        self._fws_view_chat_template_obj.tbl_device.set_data(devices)
        self._fws_view_chat_template_obj.tbl_planned_part.set_data(planned_parts)
        self._fws_view_chat_template_obj.tbl_r_spare.set_data(r_spares)
        self._fws_view_chat_template_obj.tbl_onsite_spare.set_data(onsite_spares)
        self._fws_view_chat_template_obj.tbl_onsite_engineer.set_data(onsite_info)
        self._fws_view_chat_template_obj.blk_timeline.set_cards_data(timeline_data)
        self._change_key_lock_state(is_lock=True)
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_TARGET_LOADED,
                [
                    fws_const_chat_template.MSG_PARAM_TICKET,
                    ticket_number,
                ],
            )
        )

    def _refresh_onsite_engineer_history(self) -> None:
        """
        Summary:
            過去オンサイト報告所属・保守員履歴一覧を再取得してテーブルコンポーネントへ反映します。
        Description:
            Logic層から最新の過去所属・保守員履歴を取得し、tbl_onsite_engineer.set_history_data へ供給します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        history_data: dict[str, Any] = self._fws_logic_chat_template_obj.get_onsite_history()
        self._fws_view_chat_template_obj.tbl_onsite_engineer.set_history_data(history_data)

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_card_deleted(
        self,
        card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard,
    ) -> None:
        """
        Summary:
            時系列タスクカード削除時のイベント処理を行います。
        Description:
            Logic層経由で該当タスクおよび紐づくチェックリストをDBから即時論理削除します。
        Args:
            card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard - 削除対象カード。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if ticket_number and prefecture and building_name:
            self._fws_logic_chat_template_obj.delete_timeline_task(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=card.item_number,
            )
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
                    [
                        fws_const_chat_template.MSG_PARAM_TASK,
                        card.task_name,
                        fws_const_chat_template.MSG_PARAM_DELETE,
                    ],
                )
            )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_checklist_changed(
        self,
        card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard,
        item_seq: int,
        is_checked: bool,
    ) -> None:
        """
        Summary:
            チェックリスト項目のチェック状態変更時のメモ自動追記およびオートセーブ処理を行います。
        Description:
            チェックON時は現在時刻付きの整形文言をメモ欄へ追記し、メモ本文およびextra_dataをDBへ即時更新します。
            また、チェック状態（is_checked）もDBへ即時更新します。
        Args:
            card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard - 対象カード。
            item_seq: int - チェック項目連番。
            is_checked: bool - チェック状態。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if not (ticket_number and prefecture and building_name):
            return

        # 1. チェックON時: メモ自動追記およびDB即時更新
        if is_checked:
            now_time_str: str = datetime.now().strftime("%H:%M")
            append_line: str = card.get_formatted_append_text(item_seq, now_time_str)
            if append_line:
                new_memo: str = card.append_memo_text(append_line)
                self._fws_logic_chat_template_obj.update_timeline_task_memo(
                    ticket_number=ticket_number,
                    prefecture=prefecture,
                    building_name=building_name,
                    item_number=card.item_number,
                    memo=new_memo,
                )
            # 補足UIが存在する場合はその入力値も即時オートセーブ
            chk_info = card.get_check_item(item_seq)
            if chk_info and chk_info.get("extra_ui"):
                extra_data_dict = chk_info["extra_ui"].get_data()
                extra_data_json = json.dumps(extra_data_dict, ensure_ascii=False) if extra_data_dict else ""
                self._fws_logic_chat_template_obj.update_timeline_checklist_extra_data(
                    ticket_number=ticket_number,
                    prefecture=prefecture,
                    building_name=building_name,
                    task_item_number=card.item_number,
                    item_seq=item_seq,
                    extra_data=extra_data_json,
                )

        # 2. チェック状態のDB即時更新
        self._fws_logic_chat_template_obj.update_timeline_checklist_status(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            task_item_number=card.item_number,
            item_seq=item_seq,
            is_checked=1 if is_checked else 0,
        )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_checklist_skip_changed(
        self,
        card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard,
        item_seq: int,
        is_skip: bool,
    ) -> None:
        """
        Summary:
            チェックリスト項目のスキップ状態変更時のオートセーブ処理を行います。
        Description:
            Logic層経由で該当チェック項目の is_skip をDBへ即時更新します。
        Args:
            card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard - 対象カード。
            item_seq: int - チェック項目連番。
            is_skip: bool - スキップ状態。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if ticket_number and prefecture and building_name:
            self._fws_logic_chat_template_obj.update_timeline_checklist_skip_status(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                task_item_number=card.item_number,
                item_seq=item_seq,
                is_skip=1 if is_skip else 0,
            )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_extra_data_changed(
        self,
        card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard,
        item_seq: int,
        extra_data: dict[str, Any],
    ) -> None:
        """
        Summary:
            チェックリスト補足UIの入力値変更（FocusOut）時のオートセーブ処理を行います。
        Description:
            補足UIからフォーカスが離脱した際に、最新の入力値辞書をJSON文字列化してDBへ即時更新します。
        Args:
            card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard - 対象カード。
            item_seq: int - チェック項目連番。
            extra_data: dict[str, Any] - 補足UI入力データ辞書。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if ticket_number and prefecture and building_name:
            extra_json: str = json.dumps(extra_data, ensure_ascii=False) if extra_data else ""
            self._fws_logic_chat_template_obj.update_timeline_checklist_extra_data(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                task_item_number=card.item_number,
                item_seq=item_seq,
                extra_data=extra_json,
            )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_memo_changed(
        self,
        card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard,
        memo: str,
    ) -> None:
        """
        Summary:
            メモ入力欄変更（FocusOut）時のオートセーブ処理を行います。
        Description:
            Logic層経由で該当タスクの memo をDBへ即時更新します。
        Args:
            card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard - 対象カード。
            memo: str - 更新後メモ文字列。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if ticket_number and prefecture and building_name:
            self._fws_logic_chat_template_obj.update_timeline_task_memo(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=card.item_number,
                memo=memo,
            )

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_card_complete_changed(
        self,
        card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard,
    ) -> None:
        """
        Summary:
            時系列タスクカード作業完了状態変更時の通知およびオートセーブ処理を行います。
        Description:
            Logic層経由で該当タスクの is_completed をDBへ即時更新し、
            カードの作業完了状態に応じてステータスバーに完了または解除メッセージを表示します。
        Args:
            card: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineCard - 対象の時系列タスクカードインスタンス。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if ticket_number and prefecture and building_name:
            self._fws_logic_chat_template_obj.update_timeline_task_completed(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=card.item_number,
                is_completed=1 if card.is_completed else 0,
            )
        msg: str = (
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_ACTION_TARGET_DONE,
                [
                    fws_const_chat_template.MSG_PARAM_TASK,
                    card.task_name,
                    fws_const_chat_template.MSG_PARAM_COMPLETE_WORK,
                ],
            )
            if card.is_completed
            else fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_TASK_UNCOMPLETED,
                [
                    fws_const_chat_template.MSG_PARAM_TASK,
                    card.task_name,
                ],
            )
        )
        self._set_status_msg(msg)

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def _on_cards_reordered(self, ordered_item_numbers: list[int]) -> None:
        """
        Summary:
            時系列タスクカードのドラッグ＆ドロップ並び替え完了時の永続化処理を行います。
        Description:
            チケットキーが確定している場合、現在の並び替え種別が作業分類順であれば時系列順へ自動切替し、
            Logic層経由で時系列タスクの表示順序（display_order）をDBへ保存してステータスバーを更新します。
        Args:
            ordered_item_numbers: list[int] - 並び替え後の item_number リスト。
        Returns:
            None - 戻り値なし。
        """
        ticket_number, prefecture, building_name = self._get_ticket_keys()
        if not (ticket_number and prefecture and building_name):
            return

        if (
            self._fws_view_chat_template_obj.blk_timeline.get_sort_order()
            == fws_const_chat_template.TIMELINE_SORT_ORDER_CATEGORY
        ):
            self._fws_view_chat_template_obj.blk_timeline.cmb_sort_order.set(
                fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL
            )

        self._fws_logic_chat_template_obj.reorder_timeline_tasks(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            ordered_item_numbers=ordered_item_numbers,
        )
        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_UPDATED,
                [fws_const_chat_template.MSG_PARAM_TIMELINE_CARD_ORDER],
            )
        )

    def _parse_valid_font_size(self, raw_text: str) -> int | None:
        """
        Summary:
            入力文字列が有効なフォントサイズかどうかを検証し整数値へ変換します。
        Description:
            文字列が半角数字のみで構成され、MIN_APP_FONT_SIZE〜MAX_APP_FONT_SIZE の範囲内である場合は整数値を返却します。
            範囲外または不正な文字列の場合は None を返却します。
        Args:
            raw_text: str - 前後空白を除去済みのフォントサイズ入力文字列。
        Returns:
            int | None - 有効なフォントサイズ整数値。不正な場合は None。
        """
        if not (raw_text.isascii() and raw_text.isdecimal()):
            return None
        size_int: int = int(raw_text)
        if not (
            fws_const_chat_template.MIN_APP_FONT_SIZE
            <= size_int
            <= fws_const_chat_template.MAX_APP_FONT_SIZE
        ):
            return None
        return size_int

    def _apply_and_save_font_size(self) -> None:
        """
        Summary:
            フォントサイズ入力値の検証・保存・即時反映を実行します。
        Description:
            入力欄のフォントサイズを検証し、正常値であれば session.json へ保存して名前付きフォントへ即時適用します。
            不正値の場合はステータスバーにエラーメッセージを表示し、入力欄を直前の有効値へ復元します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        raw_text: str = self._fws_view_chat_template_obj.ent_font_size.get().strip()
        new_size: int | None = self._parse_valid_font_size(raw_text)
        if new_size is None:
            self._set_status_msg(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_ERR_INVALID_FONT_SIZE,
                    [
                        fws_const_chat_template.MIN_APP_FONT_SIZE,
                        fws_const_chat_template.MAX_APP_FONT_SIZE,
                    ],
                )
            )
            current_valid_size: int = fws_const_chat_template.load_font_size()
            self._fws_view_chat_template_obj.ent_font_size.delete(0, tk.END)
            self._fws_view_chat_template_obj.ent_font_size.insert(0, str(current_valid_size))
            return

        fws_const_chat_template.save_font_size(new_size)
        self._fws_view_chat_template_obj.app_font.configure(size=new_size)
        self._set_status_msg(fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_READY))

    def _save_session(self) -> None:
        """
        Summary:
            現在のウィンドウサイズおよび設定タブの値をセッションファイルに保存します。
        Description:
            現在表示中のメインウィンドウのウィンドウサイズ（幅・高さ）、WinMergeパス、
            有効な値が入力されている場合のフォントサイズ、およびダークモード設定を取得し、session.json へ保存します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        width: int = self._fws_view_chat_template_obj.winfo_width()
        height: int = self._fws_view_chat_template_obj.winfo_height()
        fws_const_chat_template.save_window_geometry(
            fws_const_chat_template.VIEW_NAME_FWS_VIEW_CHAT_TEMPLATE,
            width,
            height,
        )
        winmerge_path: str = self._fws_view_chat_template_obj.ent_winmerge_path.get().strip()
        fws_const_chat_template.save_winmerge_path(winmerge_path)

        raw_font_size: str = self._fws_view_chat_template_obj.ent_font_size.get().strip()
        valid_font_size: int | None = self._parse_valid_font_size(raw_font_size)
        if valid_font_size is not None:
            fws_const_chat_template.save_font_size(valid_font_size)

        is_dark: bool = self._fws_view_chat_template_obj.var_dark_mode.get()
        fws_const_chat_template.save_dark_mode(is_dark)

    def _set_status_msg(self, text: str) -> None:
        """
        Summary:
            ステータスバーの表示メッセージを更新します。
        Description:
            Viewの lbl_status のテキストプロパティを指定メッセージで更新します。
        Args:
            text: str - 表示するメッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_obj.lbl_status.configure(text=text)

    def _get_ticket_keys(self) -> tuple[str, str, str]:
        """
        Summary:
            画面上のチケット複合キー3項目を取得します。
        Description:
            チケット番号、県域、ビル名の各コンボボックスから入力文字列を取得し、
            前後の空白を除去した3要素タプルとして返却します。
        Args:
            なし
        Returns:
            tuple[str, str, str] - (チケット番号, 県域, ビル名) のタプル。
        """
        return (
            self._fws_view_chat_template_obj.cmb_ticket_number.get().strip(),
            self._fws_view_chat_template_obj.cmb_prefecture.get().strip(),
            self._fws_view_chat_template_obj.cmb_building_name.get().strip(),
        )

    def _get_device_records(self) -> list[dict[str, str]]:
        """
        Summary:
            左ペイン機器テーブルから入力済み全行の明細データを取得します。
        Description:
            機器テーブルの get_data を呼び出し、入力済み明細行の辞書リストを返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - 明細行データ辞書リスト。
        """
        return self._fws_view_chat_template_obj.tbl_device.get_data()

    def _get_device_hostnames(self) -> list[str]:
        """
        Summary:
            左ペイン機器テーブルから入力済みホスト名の一意・昇順ソート済み一覧を取得します。
        Description:
            機器テーブルの get_data を呼び出し、空文字を除外した一意のホスト名リストを昇順ソートして返却します。
        Args:
            なし
        Returns:
            list[str] - 空文字除外・一意・昇順ソート済みホスト名リスト。
        """
        hostnames: set[str] = {
            record["hostname"]
            for record in self._get_device_records()
            if record["hostname"]
        }
        return sorted(hostnames)

    def _get_device_docs(self, model_name: str) -> dict[str, Any]:
        """
        Summary:
            指定機種名に紐づく手順書・チェックシート情報を取得します。
        Description:
            Logic層の get_device_docs を呼び出して手順書フォルダ、チェックシートフォルダ、
            およびチェックシートファイル一覧を取得して返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs, checksheet_dirs, checksheet_files を含む辞書。
        """
        return self._fws_logic_chat_template_obj.get_device_docs(model_name)

    def _open_folder_candidates(self, folder_paths: list[str], title: str, message: str) -> None:
        """
        Summary:
            フォルダ候補リストから対象フォルダを確定しエクスプローラーで開きます。
        Description:
            候補が空の場合は何もしません。1件の場合は直接開き、2件以上の場合は選択ダイアログで
            ユーザーに選択させた上でエクスプローラーを起動します。
            フォルダが存在しない場合や起動失敗時は警告表示を行います。
        Args:
            folder_paths: list[str] - 対象フォルダ候補パスのリスト。
            title: str - 複数候補選択ダイアログのタイトル。
            message: str - 複数候補選択ダイアログの案内メッセージ。
        Returns:
            None - 戻り値なし。
        """
        if not folder_paths:
            return

        target_path: str = folder_paths[0]
        if len(folder_paths) > 1:
            fws_event_chat_template_work_folder_select_obj: (
                fws_event_chat_template_work_folder_select.FwsEventChatTemplateWorkFolderSelect
            ) = fws_event_chat_template_work_folder_select.FwsEventChatTemplateWorkFolderSelect(
                self._fws_view_chat_template_obj,
                folder_paths,
                title=title,
                message=message,
            )
            target_path = fws_event_chat_template_work_folder_select_obj.selected_path
            if not target_path:
                return

        try:
            self._fws_logic_chat_template_obj.open_work_folder(target_path)
        except (FileNotFoundError, OSError) as exc:
            self._handle_launch_warning(str(exc))
            return

        self._set_status_msg(
            fws_const_chat_template.get_message(
                fws_const_chat_template.MSG_INFO_LAUNCHED,
                ["エクスプローラー"],
            )
        )

    def _handle_launch_warning(self, message: str) -> None:
        """
        Summary:
            ファイル・フォルダ起動失敗時の警告ログ出力、ステータス更新、および警告ダイアログ表示を行います。
        Description:
            アプリケーションロガーへ警告ログを出力し、ステータスバー更新および親画面中央の警告ダイアログを表示します。
        Args:
            message: str - 表示および記録する警告メッセージ。
        Returns:
            None - 戻り値なし。
        """
        logger: Any = getattr(fws_const_chat_template, "APP_LOGGER", None)
        if logger is not None:
            logger.output_warning(message)
        self._set_status_msg(message)
        fws_view_lib_dialog_utils.show_warning(
            "警告",
            message,
            parent=self._fws_view_chat_template_obj,
        )
    
    #endregion

#endregion


