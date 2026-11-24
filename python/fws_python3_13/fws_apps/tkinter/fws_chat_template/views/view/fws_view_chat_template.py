"""
Summary:
    メイン画面ビューモジュール。
Description:
    fws_chat_template アプリケーションのメイン画面UIウィジェット生成およびレイアウト配置を行います。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from typing import Any

from fws_lib.tkinter.views.view.component import (
    fws_view_component_lib_accordion_block,
    fws_view_component_lib_hyperlink,
    fws_view_component_lib_scrollable_frame,
)

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view.component import (
    fws_view_component_chat_template_description_block,
    fws_view_component_chat_template_device_table,
    fws_view_component_chat_template_onsite_engineer_table,
    fws_view_component_chat_template_onsite_spare_table,
    fws_view_component_chat_template_planned_part_table,
    fws_view_component_chat_template_r_spare_table,
    fws_view_component_chat_template_timeline_block,
)
#endregion

#region classes
class FwsViewChatTemplate(tk.Tk):
    """
    Summary:
        メイン画面ビュークラス。
    Description:
        tk.Tk を継承し、最上面固定・透過度設定フレーム、全幅ステータスバー、
        チケット番号・県域・ビル名入力フォーム、および垂直分割されたアコーディオン連動の
        Descriptionエリアとスクロール対応の機器情報〜オンサイト報告保守員情報エリアを含むメイン画面UIを構築します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            親クラス（tk.Tk）の初期化、ウィンドウ属性設定、およびウィジェットの生成と配置を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        super().__init__()
        self.var_topmost: tk.BooleanVar
        """tk.BooleanVar - 最前面固定フラグ"""
        self.chk_topmost: ttk.Checkbutton
        """ttk.Checkbutton - 最前面固定チェックボックス"""
        self.scl_alpha: ttk.Scale
        """ttk.Scale - 透過度スライダー"""
        self.lbl_status: ttk.Label
        """ttk.Label - ステータスバーラベル"""
        self.app_font: tkfont.Font
        """tkfont.Font - アプリケーション標準名前付きフォント"""
        self._var_ticket_number: tk.StringVar = tk.StringVar()
        """tk.StringVar - チケット番号入力値保持変数"""
        self._var_prefecture: tk.StringVar = tk.StringVar()
        """tk.StringVar - 県域入力値保持変数"""
        self._var_building_name: tk.StringVar = tk.StringVar()
        """tk.StringVar - ビル名入力値保持変数"""
        self.txt_ticket_url: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - チケットURLハイパーリンクテキスト"""
        self.txt_work_folder: fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink
        """fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink - 作業フォルダハイパーリンクテキスト"""
        self.cmb_ticket_number: ttk.Combobox
        """ttk.Combobox - チケット番号コンボボックス"""
        self.cmb_prefecture: ttk.Combobox
        """ttk.Combobox - 県域コンボボックス"""
        self.cmb_building_name: ttk.Combobox
        """ttk.Combobox - ビル名コンボボックス"""
        self.ent_ticket_number_locked: ttk.Entry
        """ttk.Entry - ロック中チケット番号表示用読み取り専用エントリー"""
        self.ent_prefecture_locked: ttk.Entry
        """ttk.Entry - ロック中県域表示用読み取り専用エントリー"""
        self.ent_building_name_locked: ttk.Entry
        """ttk.Entry - ロック中ビル名表示用読み取り専用エントリー"""
        self.btn_delete: ttk.Button
        """ttk.Button - チケット削除ボタン"""
        self.btn_unlock: ttk.Button
        """ttk.Button - 入力キーロック解除ボタン"""
        self._paned_left: ttk.PanedWindow
        """ttk.PanedWindow - 左ペイン上下分割ペインウィンドウ"""
        self._desc_expanded_height: int = 0
        """int - Description展開時のサッシュ高さ保持用"""
        self.blk_desc: fws_view_component_chat_template_description_block.FwsViewComponentChatTemplateDescriptionBlock
        """fws_view_component_chat_template_description_block.FwsViewComponentChatTemplateDescriptionBlock - Descriptionコンポーネント"""
        self.scr_base_data: fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame
        """fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame - 機器情報〜オンサイト報告保守員情報エリア用スクロール可能フレーム"""
        self.blk_device: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - 機器情報アコーディオンブロック"""
        self.tbl_device: fws_view_component_chat_template_device_table.FwsViewComponentChatTemplateDeviceTable
        """fws_view_component_chat_template_device_table.FwsViewComponentChatTemplateDeviceTable - 機器情報テーブルコンポーネント"""
        self.blk_planned_part: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - 交換予定パーツリストアコーディオンブロック"""
        self.tbl_planned_part: fws_view_component_chat_template_planned_part_table.FwsViewComponentChatTemplatePlannedPartTable
        """fws_view_component_chat_template_planned_part_table.FwsViewComponentChatTemplatePlannedPartTable - 交換予定パーツリストテーブルコンポーネント"""
        self.blk_r_spare: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - R指定予備品リストアコーディオンブロック"""
        self.tbl_r_spare: fws_view_component_chat_template_r_spare_table.FwsViewComponentChatTemplateRSpareTable
        """fws_view_component_chat_template_r_spare_table.FwsViewComponentChatTemplateRSpareTable - R指定予備品リストテーブルコンポーネント"""
        self.blk_onsite_spare: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - オンサイト報告予備品管理アコーディオンブロック"""
        self.tbl_onsite_spare: fws_view_component_chat_template_onsite_spare_table.FwsViewComponentChatTemplateOnsiteSpareTable
        """fws_view_component_chat_template_onsite_spare_table.FwsViewComponentChatTemplateOnsiteSpareTable - オンサイト報告予備品リストテーブルコンポーネント"""
        self.blk_onsite_engineer: fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock
        """fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock - オンサイト報告保守員情報アコーディオンブロック"""
        self.tbl_onsite_engineer: fws_view_component_chat_template_onsite_engineer_table.FwsViewComponentChatTemplateOnsiteEngineerTable
        """fws_view_component_chat_template_onsite_engineer_table.FwsViewComponentChatTemplateOnsiteEngineerTable - オンサイト報告保守員情報テーブルコンポーネント"""
        self.btn_save: ttk.Button
        """ttk.Button - 左ペイン統一保存ボタン"""
        self.nbk_right: ttk.Notebook
        """ttk.Notebook - 右ペイン用ノートブック"""
        self.paned_timeline: ttk.PanedWindow
        """ttk.PanedWindow - 時系列タブ内左右分割ペインウィンドウ"""
        self.cmb_work_category: ttk.Combobox
        """ttk.Combobox - 作業分類選択コンボボックス"""
        self.lst_timeline_menu: tk.Listbox
        """tk.Listbox - 作業メニュー一覧リストボックス"""
        self.scb_timeline_menu_v: ttk.Scrollbar
        """ttk.Scrollbar - 作業メニュー一覧縦スクロールバー"""
        self.blk_timeline: fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineBlock
        """fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineBlock - 時系列親コンポーネント"""
        self.menu_task_items: list[dict[str, str]] = []
        """list[dict[str, str]] - 現在リストボックスに表示中のタスクメニュー項目情報リスト"""
        self.ent_winmerge_path: ttk.Entry
        """ttk.Entry - WinMergeパス設定入力欄"""
        self.ent_font_size: ttk.Entry
        """ttk.Entry - フォントサイズ設定入力欄"""
        self.var_dark_mode: tk.BooleanVar
        """tk.BooleanVar - ダークモード有効状態フラグ"""
        self.chk_dark_mode: ttk.Checkbutton
        """ttk.Checkbutton - ダークモード有効化チェックボックス"""

        self._init_screen()
        self._create_widgets()

    def _init_screen(self) -> None:
        """
        Summary:
            画面の基本属性を初期化します。
        Description:
            ウィンドウタイトル、セッションから復元したフォントサイズ、および復元したウィンドウサイズを設定します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 画面タイトル設定
        self.title(f"{fws_const_chat_template.APP_NAME_ENGLISH} v{fws_const_chat_template.APP_VERSION}")

        # フォント設定（session.json から復元）
        self.app_font = tkfont.Font(
            family=fws_const_chat_template.APP_FONT_NAME,
            size=fws_const_chat_template.load_font_size(),
        )
        self.option_add("*Font", self.app_font)
        style: ttk.Style = ttk.Style()
        style.configure(".", font=self.app_font)

        # 画面サイズ設定（幅x高さのみ復元、表示座標はOS標準動作に委譲）
        self.geometry(fws_const_chat_template.load_window_geometry(fws_const_chat_template.VIEW_NAME_FWS_VIEW_CHAT_TEMPLATE))

    def _create_widgets(self) -> None:
        """
        Summary:
            画面上のウィジェットを生成し配置します。
        Description:
            最上部に最前面固定・透過度制御フレーム、ステータスバーを全幅配置し、
            メインエリア（左ペイン）に検索キーフォーム、垂直分割されたアコーディオン連動のDescriptionエリアと
            機器情報〜オンサイト報告保守員情報エリア用スクロール可能フレームを配置し、
            右ペインに時系列および設定タブを配置します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        # 最前面固定・透過度制御フレーム（画面最上部に全幅配置）
        _frm_window_settings: ttk.Frame = ttk.Frame(self)
        _frm_window_settings.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 0))

        self.var_topmost = tk.BooleanVar(value=False)
        self.chk_topmost = ttk.Checkbutton(
            _frm_window_settings,
            text="最前面固定",
            variable=self.var_topmost,
        )
        self.chk_topmost.pack(side=tk.LEFT, padx=(0, 10))

        self.scl_alpha = ttk.Scale(
            _frm_window_settings,
            from_=0.2,
            to=1.0,
            value=1.0,
            orient=tk.HORIZONTAL,
            length=120,
        )
        self.scl_alpha.pack(side=tk.LEFT, padx=5)

        # ステータスバー（設定フレーム直下に全幅配置）
        _frm_status_msg: ttk.Frame = ttk.Frame(self)
        _frm_status_msg.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(3, 5))
        self.lbl_status = ttk.Label(
            _frm_status_msg,
            text=fws_const_chat_template.get_message(fws_const_chat_template.MSG_INFO_READY),
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=(5, 3),
        )
        self.lbl_status.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(3, 5))

        # オペレーションウィンドウのメインフレーム
        _frm_operation: ttk.Frame = ttk.Frame(self)
        _frm_operation.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=(3, 5))

        # 左右分割ペインウィンドウ（ステータスバー直下に配置）
        _paned_operation: ttk.PanedWindow = ttk.PanedWindow(_frm_operation, orient=tk.HORIZONTAL)
        _paned_operation.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))

        # 左ペイン（メインエリア）
        _frm_left: ttk.Frame = ttk.Frame(
            _paned_operation,
            padding=5,
            style="Border.TFrame",
        )

        #-------------------------------------------------------
        # 検索キー入力フォームフレーム（上部配置）
        #-------------------------------------------------------
        _frm_input_key: ttk.Frame = ttk.Frame(_frm_left)
        _frm_input_key.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        _frm_input_key.columnconfigure(0, weight=1)
        _frm_input_key.columnconfigure(1, weight=1)

        # チケット番号ヘッダー（2列結合して左揃え配置）
        lbl_ticket_number: ttk.Label = ttk.Label(_frm_input_key, text="チケット番号:")
        lbl_ticket_number.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 2))
        self.cmb_ticket_number = ttk.Combobox(_frm_input_key, textvariable=self._var_ticket_number)
        self.ent_ticket_number_locked = ttk.Entry(
            _frm_input_key,
            textvariable=self._var_ticket_number,
            state="readonly",
        )

        # 県域（左側: 0列目）
        lbl_prefecture: ttk.Label = ttk.Label(_frm_input_key, text="県域:")
        lbl_prefecture.grid(row=2, column=0, sticky=tk.W, pady=(0, 2))
        self.cmb_prefecture = ttk.Combobox(_frm_input_key, textvariable=self._var_prefecture)
        self.ent_prefecture_locked = ttk.Entry(
            _frm_input_key,
            textvariable=self._var_prefecture,
            state="readonly",
        )

        # ビル名（右側: 1列目）
        lbl_building_name: ttk.Label = ttk.Label(_frm_input_key, text="ビル名:")
        lbl_building_name.grid(row=2, column=1, sticky=tk.W, pady=(0, 2))
        self.cmb_building_name = ttk.Combobox(_frm_input_key, textvariable=self._var_building_name)
        self.ent_building_name_locked = ttk.Entry(
            _frm_input_key,
            textvariable=self._var_building_name,
            state="readonly",
        )

        key_widget_layouts: list[tuple[ttk.Combobox, ttk.Entry, dict[str, Any]]] = [
            (
                self.cmb_ticket_number,
                self.ent_ticket_number_locked,
                {"row": 1, "column": 0, "columnspan": 2, "sticky": tk.EW, "pady": (0, 5)},
            ),
            (
                self.cmb_prefecture,
                self.ent_prefecture_locked,
                {"row": 3, "column": 0, "sticky": tk.EW, "padx": (0, 5)},
            ),
            (
                self.cmb_building_name,
                self.ent_building_name_locked,
                {"row": 3, "column": 1, "sticky": tk.EW},
            ),
        ]
        for cmb_widget, ent_locked_widget, grid_kwargs in key_widget_layouts:
            cmb_widget.grid(**grid_kwargs)
            ent_locked_widget.grid(**grid_kwargs)
            ent_locked_widget.grid_remove()

        # 削除ボタン（県域コンボボックスの左下: row=4, column=0）
        self.btn_delete = ttk.Button(
            _frm_input_key,
            text="削除",
            state=tk.DISABLED,
        )
        self.btn_delete.grid(row=4, column=0, sticky=tk.W, pady=(4, 0))

        # ロック解除ボタン（ビル名コンボボックスの右下: row=4, column=1）
        self.btn_unlock = ttk.Button(
            _frm_input_key,
            text="ロック解除",
            state=tk.DISABLED,
        )
        self.btn_unlock.grid(row=4, column=1, sticky=tk.E, pady=(4, 0))

        # URL・作業フォルダリンクフレーム（row=5, columnspan=2）
        _frm_ticket_links: ttk.Frame = ttk.Frame(
            _frm_input_key,
            padding=5,
            style="Border.TFrame",
        )
        _frm_ticket_links.grid(row=5, column=0, columnspan=2, sticky=tk.EW, pady=(6, 0))
        _frm_ticket_links.columnconfigure(1, weight=1)

        lbl_ticket_url_title: ttk.Label = ttk.Label(_frm_ticket_links, text="URL:")
        lbl_ticket_url_title.grid(row=0, column=0, sticky=tk.NW, padx=(0, 6), pady=(0, 4))
        self.txt_ticket_url = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            _frm_ticket_links,
            width=1,
        )
        self.txt_ticket_url.grid(row=0, column=1, sticky=tk.EW, pady=(0, 4))

        lbl_work_folder_title: ttk.Label = ttk.Label(_frm_ticket_links, text="作業フォルダ:")
        lbl_work_folder_title.grid(row=1, column=0, sticky=tk.NW, padx=(0, 6))
        self.txt_work_folder = fws_view_component_lib_hyperlink.FwsViewComponentLibHyperlink(
            _frm_ticket_links,
            width=1,
        )
        self.txt_work_folder.grid(row=1, column=1, sticky=tk.EW)

        #-------------------------------------------------------
        # 左ペイン最下部フッター（統一保存ボタン）
        #-------------------------------------------------------
        _frm_left_footer: ttk.Frame = ttk.Frame(_frm_left)
        _frm_left_footer.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=(0, 5))
        self.btn_save = ttk.Button(
            _frm_left_footer,
            text="保存",
            width=12,
        )
        self.btn_save.pack(side=tk.RIGHT)

        #-------------------------------------------------------
        # 左ペイン上下分割領域（Description / 機器情報〜オンサイト報告保守員情報）
        #-------------------------------------------------------
        self._paned_left = ttk.PanedWindow(_frm_left, orient=tk.VERTICAL)
        self._paned_left.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=(2, 5))

        # 上段ペイン: Descriptionエリア（内部blk_accordionが枠線を持つため直接配置）
        self.blk_desc = fws_view_component_chat_template_description_block.FwsViewComponentChatTemplateDescriptionBlock(
            self._paned_left,
        )
        self._paned_left.add(self.blk_desc, weight=0)
        self.blk_desc.blk_accordion.bind("<<AccordionToggled>>", self._on_desc_accordion_toggled)

        # 下段ペイン: 機器情報〜オンサイト報告保守員情報エリア（スクロール可能フレーム）
        self.scr_base_data = fws_view_component_lib_scrollable_frame.FwsViewComponentLibScrollableFrame(
            self._paned_left,
            padding=2,
            style="Border.TFrame",
        )

        # 機器情報アコーディオンブロック
        self.blk_device = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(
            self.scr_base_data.content_frame,
            title="機器情報:",
            is_expanded=False,
        )
        self.blk_device.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 5))

        # 機器情報テーブルコンポーネント（配置するだけ！）
        self.tbl_device = fws_view_component_chat_template_device_table.FwsViewComponentChatTemplateDeviceTable(self.blk_device.container)
        self.tbl_device.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)

        # 交換予定パーツリストアコーディオンブロック
        self.blk_planned_part = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(
            self.scr_base_data.content_frame,
            title="交換予定パーツリスト:",
            is_expanded=False,
        )
        self.blk_planned_part.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 5))

        # 交換予定パーツリストテーブルコンポーネント
        self.tbl_planned_part = (
            fws_view_component_chat_template_planned_part_table.FwsViewComponentChatTemplatePlannedPartTable(
                self.blk_planned_part.container
            )
        )
        self.tbl_planned_part.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)

        # R指定予備品リストアコーディオンブロック
        self.blk_r_spare = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(
            self.scr_base_data.content_frame,
            title="R指定予備品リスト:",
            is_expanded=False,
        )
        self.blk_r_spare.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 5))

        # R指定予備品リストテーブルコンポーネント
        self.tbl_r_spare = (
            fws_view_component_chat_template_r_spare_table.FwsViewComponentChatTemplateRSpareTable(
                self.blk_r_spare.container
            )
        )
        self.tbl_r_spare.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)

        # オンサイト報告予備品管理アコーディオンブロック
        self.blk_onsite_spare = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(
            self.scr_base_data.content_frame,
            title="オンサイト報告予備品管理:",
            is_expanded=False,
        )
        self.blk_onsite_spare.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 5))

        # オンサイト報告予備品管理テーブルコンポーネント
        self.tbl_onsite_spare = (
            fws_view_component_chat_template_onsite_spare_table.FwsViewComponentChatTemplateOnsiteSpareTable(
                self.blk_onsite_spare.container
            )
        )
        self.tbl_onsite_spare.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)

        # オンサイト報告保守員情報アコーディオンブロック
        self.blk_onsite_engineer = fws_view_component_lib_accordion_block.FwsViewComponentLibAccordionBlock(
            self.scr_base_data.content_frame,
            title="オンサイト報告保守員情報:",
            is_expanded=False,
        )
        self.blk_onsite_engineer.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 5))

        # オンサイト報告保守員情報テーブルコンポーネント
        self.tbl_onsite_engineer = (
            fws_view_component_chat_template_onsite_engineer_table.FwsViewComponentChatTemplateOnsiteEngineerTable(
                self.blk_onsite_engineer.container
            )
        )
        self.tbl_onsite_engineer.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)

        self._paned_left.add(self.scr_base_data, weight=1)

        _paned_operation.add(_frm_left, weight=1)

        # 右ペイン（サブエリア: ノートブック）
        _frm_right: ttk.Frame = ttk.Frame(
            _paned_operation,
            padding=5,
            style="Border.TFrame",
        )

        self.nbk_right = ttk.Notebook(_frm_right)
        self.nbk_right.pack(fill=tk.BOTH, expand=True)

        # タブ1: 「時系列」タブ
        frm_tab_timeline: ttk.Frame = ttk.Frame(self.nbk_right, padding=5)
        self.nbk_right.add(frm_tab_timeline, text="時系列")

        self.paned_timeline = ttk.PanedWindow(frm_tab_timeline, orient=tk.HORIZONTAL)
        self.paned_timeline.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 時系列タブ - 左側（作業分類・メニュー選択）
        frm_timeline_left: ttk.Frame = ttk.Frame(
            self.paned_timeline,
            padding=5,
            style="Border.TFrame",
        )
        lbl_work_category: ttk.Label = ttk.Label(frm_timeline_left, text="作業分類:")
        lbl_work_category.pack(anchor=tk.W, pady=(0, 2))
        self.cmb_work_category = ttk.Combobox(frm_timeline_left, state="readonly", values=[])
        self.cmb_work_category.pack(fill=tk.X, pady=(0, 5))

        lbl_timeline_menu: ttk.Label = ttk.Label(frm_timeline_left, text="メニュー（ダブルクリックで追加）:")
        lbl_timeline_menu.pack(anchor=tk.W, pady=(0, 2))

        frm_menu_container: ttk.Frame = ttk.Frame(frm_timeline_left)
        frm_menu_container.pack(fill=tk.BOTH, expand=True)

        self.scb_timeline_menu_v = ttk.Scrollbar(frm_menu_container, orient=tk.VERTICAL)
        self.lst_timeline_menu = tk.Listbox(
            frm_menu_container,
            exportselection=False,
            selectmode=tk.SINGLE,
            yscrollcommand=self.scb_timeline_menu_v.set,
        )
        self.scb_timeline_menu_v.configure(command=self.lst_timeline_menu.yview)
        self.scb_timeline_menu_v.pack(side=tk.RIGHT, fill=tk.Y)
        self.lst_timeline_menu.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.paned_timeline.add(frm_timeline_left, weight=1)

        # 時系列タブ - 右側（時系列ブロックコンポーネント配置）
        self.blk_timeline = fws_view_component_chat_template_timeline_block.FwsViewComponentChatTemplateTimelineBlock(
            self.paned_timeline,
            padding=5,
            style="Border.TFrame",
        )
        self.paned_timeline.add(self.blk_timeline, weight=2)

        # タブ2: 「設定」タブ
        frm_tab_settings: ttk.Frame = ttk.Frame(self.nbk_right, padding=10)
        self.nbk_right.add(frm_tab_settings, text="設定")

        lbl_winmerge_path: ttk.Label = ttk.Label(frm_tab_settings, text="WinMerge パス:")
        lbl_winmerge_path.pack(anchor=tk.W, pady=(0, 2))
        self.ent_winmerge_path = ttk.Entry(frm_tab_settings)
        self.ent_winmerge_path.pack(fill=tk.X, pady=(0, 10))

        lbl_font_size: ttk.Label = ttk.Label(frm_tab_settings, text="フォントサイズ:")
        lbl_font_size.pack(anchor=tk.W, pady=(0, 2))
        self.ent_font_size = ttk.Entry(frm_tab_settings)
        self.ent_font_size.pack(fill=tk.X, pady=(0, 10))

        self.var_dark_mode = tk.BooleanVar(value=False)
        self.chk_dark_mode = ttk.Checkbutton(
            frm_tab_settings,
            text="ダークモードを有効にする",
            variable=self.var_dark_mode,
        )
        self.chk_dark_mode.pack(anchor=tk.W, pady=(0, 10))

        # 初期表示タブ設定
        self.nbk_right.select(frm_tab_timeline)

        _paned_operation.add(_frm_right, weight=1)
    #endregion

    #region Public Methods
    def set_key_lock_display(self, is_lock: bool) -> None:
        """
        Summary:
            キー入力3項目のロック状態に応じて表示ウィジェットを切り替えます。
        Description:
            is_lock が True の場合はコンボボックスを非表示（grid_remove）にし、
            文字列のドラッグ選択およびコピーが可能な読み取り専用エントリーを同一位置に表示（grid）します。
            is_lock が False の場合は読み取り専用エントリーを非表示にし、コンボボックスを再表示します。
        Args:
            is_lock: bool - ロック状態（True: 読み取り専用エントリー表示、False: コンボボックス表示）。
        Returns:
            None - 戻り値なし。
        """
        key_pairs: tuple[tuple[ttk.Combobox, ttk.Entry], ...] = (
            (self.cmb_ticket_number, self.ent_ticket_number_locked),
            (self.cmb_prefecture, self.ent_prefecture_locked),
            (self.cmb_building_name, self.ent_building_name_locked),
        )
        for cmb_widget, ent_locked_widget in key_pairs:
            if is_lock:
                cmb_widget.grid_remove()
                ent_locked_widget.grid()
            else:
                ent_locked_widget.grid_remove()
                cmb_widget.grid()
    #endregion

    #region Private Methods
    def _on_desc_accordion_toggled(self, event: Any = None) -> None:
        """
        Summary:
            Descriptionアコーディオン開閉時の上下分割ペイン高さを自動調整します。
        Description:
            展開時は記憶済みの展開高さ（未記憶時は分割ペイン全体の半分または200px以上の大きい方）へサッシュを移動し、
            折りたたみ時は現在の展開高さを記憶した上でヘッダー高さのみへサッシュを戻します。
        Args:
            event: Any - 仮想イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        if self.blk_desc.blk_accordion.is_expanded:
            self.update_idletasks()
            paned_height: int = self._paned_left.winfo_height()
            target_height: int = (
                self._desc_expanded_height
                if self._desc_expanded_height > 0
                else max(paned_height // 2, 200)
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
            self._paned_left.sashpos(0, self.blk_desc.winfo_reqheight())
    #endregion
#endregion
