"""
Summary:
    作業フォルダ選択ダイアログ用イベントモジュール。
Description:
    作業フォルダ選択ダイアログのUIイベント制御、選択パスの確定・キャンセル処理、
    およびウィンドウサイズ復元/保存を行います。
ScreenName:
    作業フォルダ選択ダイアログ
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
import tkinter as tk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_style, fws_gui_util_window

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.views.view import fws_view_chat_template_work_folder_select
#endregion

#region classes
class FwsEventChatTemplateWorkFolderSelect:
    """
    Summary:
        作業フォルダ選択ダイアログのイベントハンドラクラス。
    Description:
        Viewを初期化し、テーマ適用・ジオメトリ復元・イベントバインドを行った上でモーダル待機し、
        ユーザーが確定した作業フォルダパスを selected_path へ保持します。
    """

    #region Constructor
    def __init__(
        self,
        parent_view: tk.Widget,
        folder_paths: list[str],
        title: str = "作業フォルダの選択",
        message: str = "該当する作業フォルダが複数見つかりました。\nエクスプローラーで開くフォルダを選択してください。",
    ) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ダイアログViewを生成し、ウィンドウ初期設定およびイベント接続を行った後、ダイアログ終了まで待機します。
        Args:
            parent_view: tk.Widget - 親ウィンドウ。
            folder_paths: list[str] - 選択候補となる作業フォルダパスの文字列リスト。
            title: str - ダイアログタイトル文字列。
            message: str - 案内メッセージ文字列。
        Returns:
            None - 戻り値なし。
        """
        self.selected_path: str = ""
        """str - 選択確定された作業フォルダパス（キャンセル時は空文字）"""
        self._fws_view_chat_template_work_folder_select_obj: (
            fws_view_chat_template_work_folder_select.FwsViewChatTemplateWorkFolderSelect
        ) = fws_view_chat_template_work_folder_select.FwsViewChatTemplateWorkFolderSelect(
            parent_view,
            folder_paths,
            title=title,
            message=message,
        )
        """fws_view_chat_template_work_folder_select.FwsViewChatTemplateWorkFolderSelect - 作業フォルダ選択ビューオブジェクト"""
        self._fws_view_chat_template_work_folder_select_obj.build_ui()

        self._init_window(parent_view)
        self._bind_events()
        # キーボード操作（Enter/上下キー）に即応できるよう初期フォーカスをリストボックスへ設定してから待機する
        self._fws_view_chat_template_work_folder_select_obj.lst_folders.focus_set()
        self._fws_view_chat_template_work_folder_select_obj.wait_window(
            self._fws_view_chat_template_work_folder_select_obj
        )

    def _init_window(self, parent_view: tk.Widget) -> None:
        """
        Summary:
            ダイアログウィンドウの表示設定・テーマ・ジオメトリを初期化します。
        Description:
            テーマ適用、親ウィンドウからの -topmost 継承、およびセッション保存サイズの中央配置を行います。
        Args:
            parent_view: tk.Widget - 親ウィンドウ。
        Returns:
            None - 戻り値なし。
        """
        fws_gui_util_style.apply_widget_theme(self._fws_view_chat_template_work_folder_select_obj)

        geom: str = fws_const_chat_template.load_window_geometry(
            fws_const_chat_template.VIEW_NAME_FWS_VIEW_CHAT_TEMPLATE_WORK_FOLDER_SELECT,
            "560x300",
        )
        fws_gui_util_window.setup_child_window(
            self._fws_view_chat_template_work_folder_select_obj,
            parent_view,
            geom,
            560,
            300,
        )

    def _bind_events(self) -> None:
        """
        Summary:
            画面イベントをバインドします。
        Description:
            開くボタン・キャンセルボタン・ダブルクリック・Enter・Escape・閉じるプロトコルおよび破棄イベントを接続します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_view_chat_template_work_folder_select_obj.btn_open.configure(command=self.btn_open_click)
        self._fws_view_chat_template_work_folder_select_obj.btn_cancel.configure(command=self.btn_cancel_click)
        self._fws_view_chat_template_work_folder_select_obj.lst_folders.bind(
            "<Double-Button-1>",
            self.btn_open_click,
        )
        self._fws_view_chat_template_work_folder_select_obj.bind("<Return>", self.btn_open_click)
        self._fws_view_chat_template_work_folder_select_obj.bind("<Escape>", self.btn_cancel_click)
        self._fws_view_chat_template_work_folder_select_obj.protocol("WM_DELETE_WINDOW", self.btn_cancel_click)
        self._fws_view_chat_template_work_folder_select_obj.bind(
            "<Destroy>",
            self._win_work_folder_select_close,
            "+",
        )
    #endregion

    #region Public Methods
    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_open_click(self, event: Any = None) -> None:
        """
        Summary:
            開くボタン押下・リストダブルクリック・Enterキー押下時の確定処理を行います。
        Description:
            リストボックスで選択中のフォルダパスを selected_path へ設定し、ダイアログを破棄します。
            項目が選択されていない場合は何も行いません。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            開くボタンクリック、候補ダブルクリック、またはEnterキー押下 - 選択されたパスを確定してダイアログが閉じる。
        """
        selected_indices: tuple[int, ...] = (
            self._fws_view_chat_template_work_folder_select_obj.lst_folders.curselection()
        )
        if not selected_indices:
            return
        self.selected_path = str(
            self._fws_view_chat_template_work_folder_select_obj.lst_folders.get(int(selected_indices[0]))
        )
        self._fws_view_chat_template_work_folder_select_obj.destroy()

    @fws_const_chat_template.APP_EVENT_EXCEPTION.catch_exception
    def btn_cancel_click(self, event: Any = None) -> None:
        """
        Summary:
            キャンセルボタン押下・Escapeキー・閉じる操作時の処理を行います。
        Description:
            selected_path を空文字に設定し、ダイアログを破棄して閉じます。
        Args:
            event: Any - Tkinterイベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        UserAction:
            キャンセルボタンクリック、Escapeキー押下、または閉じるボタン押下 - 選択をキャンセルしてダイアログが閉じる。
        """
        self.selected_path = ""
        self._fws_view_chat_template_work_folder_select_obj.destroy()
    #endregion

    #region Private Methods
    def _win_work_folder_select_close(self, event: Any = None) -> None:
        """
        Summary:
            ウィンドウ破棄時に表示サイズをセッションへ保存します。
        Description:
            event.widget がダイアログ本体である場合のみ現在の幅・高さを取得して session.json へ保存します。
        Args:
            event: Any - Tkinter Destroy イベントオブジェクト（省略時はNone）。
        Returns:
            None - 戻り値なし。
        """
        # <Destroy> は子ウィジェット破棄時にもバブリング発火するため、ダイアログ本体破棄時のみ保存する
        if event is not None and event.widget is not self._fws_view_chat_template_work_folder_select_obj:
            return
        w: int = self._fws_view_chat_template_work_folder_select_obj.winfo_width()
        h: int = self._fws_view_chat_template_work_folder_select_obj.winfo_height()
        # 未描画状態（サイズ1x1以下）での異常サイズ保存を防止
        if w > 1 and h > 1:
            fws_const_chat_template.save_window_geometry(
                fws_const_chat_template.VIEW_NAME_FWS_VIEW_CHAT_TEMPLATE_WORK_FOLDER_SELECT,
                w,
                h,
            )
    #endregion
#endregion
