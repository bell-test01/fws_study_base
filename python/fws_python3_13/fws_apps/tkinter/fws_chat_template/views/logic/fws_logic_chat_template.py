"""
Summary:
    メイン画面ロジックモジュール。
Description:
    fws_chat_template アプリケーションの画面表示に関連する制御およびデータ処理の基盤を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
import json
from typing import Any

from fws_apps.tkinter.fws_chat_template.businesses.business import fws_business_chat_template
from fws_apps.tkinter.fws_chat_template.businesses.entity import (
    fws_entity_chat_template_r_spare_master,
    fws_entity_chat_template_task_template,
    fws_entity_chat_template_ticket,
    fws_entity_chat_template_ticket_device,
    fws_entity_chat_template_ticket_onsite_engineer,
    fws_entity_chat_template_ticket_onsite_spare,
    fws_entity_chat_template_ticket_timeline_task,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
#endregion

#region classes
class FwsLogicChatTemplate:
    """
    Summary:
        メイン画面ロジッククラス。
    Description:
        Viewインスタンスを直接操作せず、ビジネスデータの中継や表示用データの加工処理を担当します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            メイン画面ロジックの初期化を行い、ビジネスロジックインスタンスを生成・保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_business_chat_template_obj: fws_business_chat_template.FwsBusinessChatTemplate = (
            fws_business_chat_template.FwsBusinessChatTemplate()
        )
        """fws_business_chat_template.FwsBusinessChatTemplate - メイン業務ロジックインスタンス"""
    #endregion

    #region Public Methods
    def get_ticket_candidates(
        self,
        ticket_number: str = "",
        prefecture: str = "",
        building_name: str = "",
    ) -> dict[str, list[str]]:
        """
        Summary:
            指定条件に紐づくチケット番号・県域・ビル名の候補一覧を取得します。
        Description:
            Business層の get_ticket_candidates を呼び出し、候補リスト辞書を取得して返却します。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
        Returns:
            dict[str, list[str]] - 候補リスト辞書（ticket_numbers, prefectures, building_names）。
        """
        return self._fws_business_chat_template_obj.get_ticket_candidates(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
        )

    def get_device_model_names(self) -> list[str]:
        """
        Summary:
            機器機種名一覧を取得します。
        Description:
            Business層経由で機器機種名一覧を取得して返却します。
        Args:
            なし
        Returns:
            list[str] - 機種名の文字列リスト。
        """
        return self._fws_business_chat_template_obj.get_device_model_names()

    def get_part_names(self) -> list[str]:
        """
        Summary:
            交換パーツ名一覧を取得します。
        Description:
            Business層経由で交換パーツ名一覧を取得して返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名の文字列リスト。
        """
        return self._fws_business_chat_template_obj.get_part_names()

    def get_r_spare_masters(self) -> dict[str, dict[str, str]]:
        """
        Summary:
            R指定予備品マスタ辞書を取得します。
        Description:
            Business層経由でR指定予備品マスタ一覧を取得し、背番号をキーとした辞書へ変換して返却します。
        Args:
            なし
        Returns:
            dict[str, dict[str, str]] - {rm_number: {"model_name": ..., "description": ...}} 形式のマスタ辞書。
        """
        masters: list[
            fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster
        ] = self._fws_business_chat_template_obj.get_r_spare_masters()
        return {
            m.rm_number: {
                "model_name": m.model_name,
                "description": m.description,
            }
            for m in masters
        }

    def get_work_categories(self) -> list[str]:
        """
        Summary:
            作業分類名一覧を取得します。
        Description:
            Business層経由で全作業分類名を取得し、UI表示用として先頭に "ALL" を付与したリストを返却します。
        Args:
            なし
        Returns:
            list[str] - 先頭に "ALL" が付与された作業分類名リスト。
        """
        categories: list[str] = self._fws_business_chat_template_obj.get_work_categories()
        return ["ALL"] + [cat for cat in categories if cat != "ALL"]

    def get_task_menu_items(self, category_name: str) -> list[dict[str, str]]:
        """
        Summary:
            指定分類に属するタスクメニュー項目一覧を取得します。
        Description:
            Business層経由で指定分類（または "ALL"）のタスクテンプレート Entity リストを取得し、UI表示用の辞書リストに変換して返却します。
        Args:
            category_name: str - 作業分類名（"ALL" または個別分類名）。
        Returns:
            list[dict[str, str]] - タスクメニュー情報の辞書リスト。
        """
        templates: list[
            fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate
        ] = self._fws_business_chat_template_obj.get_task_templates_by_category(category_name)
        return [
            {
                "task_template_id": t.task_template_id,
                "category_name": t.category_name,
                "task_name": t.task_name,
            }
            for t in templates
        ]

    def get_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> dict[str, Any] | None:
        """
        Summary:
            指定された複合キーのチケット情報を取得します。
        Description:
            Business層経由でチケット基本情報および該当リビジョンのDescriptionを取得して辞書形式で返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            dict[str, Any] | None - チケット情報の辞書、または未存在時は None。
        """
        ticket: fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket | None = (
            self._fws_business_chat_template_obj.get_ticket(
                ticket_number,
                prefecture,
                building_name,
            )
        )
        if ticket is None:
            return None

        return {
            "ticket_number": ticket.ticket_number,
            "prefecture": ticket.prefecture,
            "building_name": ticket.building_name,
            "revision": ticket.revision,
            "description": ticket.description,
        }

    def compare_description(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        current_description: str,
    ) -> None:
        """
        Summary:
            現在入力中のDescriptionとDB最新レコードの差分比較を要求します。
        Description:
            Business層の compare_description を呼び出し、WinMergeによる差分比較を非同期で開始します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            current_description: str - 現在画面で入力中のDescription文字列。
        Returns:
            None - 戻り値なし。
        """
        self._fws_business_chat_template_obj.compare_description(
            ticket_number=ticket_number.strip(),
            prefecture=prefecture.strip(),
            building_name=building_name.strip(),
            current_description=current_description,
        )

    def get_ticket_devices(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[dict[str, Any]]:
        """
        Summary:
            指定された複合キーおよびリビジョンの機器明細一覧（交換予定パーツ・指定予備品リスト内包）を取得します。
        Description:
            Business層経由で機器明細 Entity リストを取得し、交換予定パーツ・指定予備品リストを含むUI表示用辞書リストへ変換して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[dict[str, Any]] - 機器明細情報（planned_parts, r_spares 内包）の辞書リスト。
        """
        devices: list[
            fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice
        ] = self._fws_business_chat_template_obj.get_ticket_devices(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        return [
            {
                "rack_name": d.rack_name,
                "hostname": d.hostname,
                "model_name": d.model_name,
                "serial_number": d.serial_number,
                "planned_parts": [
                    {
                        "part_name": p.part_name,
                        "serial_number": p.serial_number,
                        "manual_file_name": p.manual_file_name,
                        "r_spares": [
                            {
                                "rm_number": s.rm_number,
                                "model_name": s.model_name,
                            }
                            for s in p.r_spares
                        ],
                    }
                    for p in d.planned_parts
                ],
            }
            for d in devices
        ]

    def get_ticket_onsite_spares(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[dict[str, str]]:
        """
        Summary:
            指定された複合キーおよびリビジョンのオンサイト報告予備品一覧を取得します。
        Description:
            Business層経由でオンサイト報告予備品 Entity リストを取得し、UI表示用辞書リストへ変換して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[dict[str, str]] - オンサイト報告予備品情報の辞書リスト（rm_number, model_name, serial_number）。
        """
        spares: list[
            fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare
        ] = self._fws_business_chat_template_obj.get_ticket_onsite_spares(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        return [
            {
                "rm_number": s.rm_number,
                "model_name": s.model_name,
                "serial_number": s.serial_number,
            }
            for s in spares
        ]

    def get_ticket_onsite_info(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> dict[str, Any]:
        """
        Summary:
            指定された複合キーおよびリビジョンのオンサイト報告保守員情報（連絡先・所属・保守員）を取得します。
        Description:
            Business層経由でオンサイト報告保守員情報 Entity を取得し、UI表示用辞書へ変換して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            dict[str, Any] - オンサイト報告保守員情報辞書（phone_numbers, affiliations）。
        """
        engineer: (
            fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer
        ) = self._fws_business_chat_template_obj.get_ticket_onsite_info(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )
        return {
            "phone_numbers": engineer.phone_numbers,
            "affiliations": engineer.affiliations,
        }

    def save_ticket_left_pane(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        description: str,
        devices_data: list[dict[str, Any]],
        onsite_spares_data: list[dict[str, str]],
        onsite_data: dict[str, Any],
    ) -> None:
        """
        Summary:
            左ペインのチケット基本情報および全明細セクションを一括保存します。
        Description:
            必須項目（チケット番号、県域、ビル名）を検証し、Business層経由でチケット基本情報および
            左ペインの全関連セクションを同一リビジョンでデータベースへ保存します。
            必須項目が未入力の場合は ValueError を送出します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            description: str - 概要・詳細テキスト。
            devices_data: list[dict[str, Any]] - 機器明細情報（交換予定パーツ・指定予備品リスト内包）の辞書リスト。
            onsite_spares_data: list[dict[str, str]] - オンサイト報告予備品情報の辞書リスト。
            onsite_data: dict[str, Any] - オンサイト報告保守員情報の辞書。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        self._fws_business_chat_template_obj.save_ticket_left_pane(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            description=description,
            devices_data=devices_data,
            onsite_spares_data=onsite_spares_data,
            onsite_data=onsite_data,
        )

    def get_onsite_history(self) -> dict[str, Any]:
        """
        Summary:
            過去オンサイト報告所属・保守員履歴を取得します。
        Description:
            Business層経由で全有効チケットの最新有効リビジョンから集約された所属履歴および保守員履歴を取得して返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 履歴辞書（affiliations: list[str], members: list[dict[str, str]]）。
        """
        return self._fws_business_chat_template_obj.get_onsite_history()

    def get_ticket_timeline(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        sort_order: str = fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL,
    ) -> list[dict[str, Any]]:
        """
        Summary:
            指定された複合キーの最新有効リビジョンに属する時系列タスク一覧を取得します。
        Description:
            Business層経由で指定された並び替え種別（sort_order）に応じた時系列タスク Entity リストを取得し、
            UI表示用辞書リストへ変換して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            sort_order: str - 並び替え種別（デフォルト: TIMELINE_SORT_ORDER_CHRONOLOGICAL）。
        Returns:
            list[dict[str, Any]] - 時系列タスクカード情報の辞書リスト。
        """
        tasks: list[
            fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask
        ] = self._fws_business_chat_template_obj.get_ticket_timeline(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            sort_order=sort_order,
        )
        return [
            {
                "item_number": task.item_number,
                "display_order": task.display_order,
                "task_time": task.task_time,
                "category_name": task.category_name,
                "task_name": task.task_name,
                "task_template_id": task.task_template_id,
                "is_completed": bool(task.is_completed),
                "memo": task.memo,
                "state_data": self._parse_state_data(task.state_data),
            }
            for task in tasks
        ]

    def add_timeline_task(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        category_name: str,
        task_name: str,
        task_template_id: str = "",
        ordered_item_numbers: list[int] | None = None,
        insert_after_item_number: int | None = None,
        state_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Summary:
            指定チケットに新規時系列タスクを追加登録（オートセーブ）します。
        Description:
            必須キーバリデーション後、state_data 辞書を JSON 文字列へシリアライズし、
            Business層経由でタスクレコードをDBへ即時登録して状態辞書を復元したタスクデータ辞書を返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_template_id: str - タスクテンプレートID（未指定時は空文字）。
            ordered_item_numbers: list[int] | None - 現在の画面表示順 item_number リスト（未指定時は None）。
            insert_after_item_number: int | None - 挿入基準となる直前カードの item_number（末尾追加時は None）。
            state_data: dict[str, Any] | None - 初期タスク状態辞書（未指定時は None）。
        Returns:
            dict[str, Any] - 登録された新規タスク情報の辞書。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        state_dict: dict[str, Any] = dict(state_data) if state_data is not None else {}
        state_json: str = json.dumps(state_dict, ensure_ascii=False)
        added_task: dict[str, Any] = self._fws_business_chat_template_obj.add_timeline_task(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            category_name=category_name,
            task_name=task_name,
            task_template_id=task_template_id,
            ordered_item_numbers=ordered_item_numbers,
            insert_after_item_number=insert_after_item_number,
            state_data=state_json,
        )
        added_task["state_data"] = state_dict
        return added_task

    def reorder_timeline_tasks(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        ordered_item_numbers: list[int],
    ) -> None:
        """
        Summary:
            指定チケットの時系列タスクカードの表示順序をDBへ保存します。
        Description:
            必須キーバリデーション後、Business層経由で該当チケットの時系列タスクの display_order を一括更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            ordered_item_numbers: list[int] - 並び替え後の item_number リスト。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        self._fws_business_chat_template_obj.reorder_timeline_tasks(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            ordered_item_numbers=ordered_item_numbers,
        )

    def delete_timeline_task(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        item_number: int,
    ) -> None:
        """
        Summary:
            指定された単一時系列タスクを論理削除します。
        Description:
            必須キーバリデーション後、Business層経由で該当タスクを論理削除します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        self._fws_business_chat_template_obj.delete_timeline_task(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            item_number=item_number,
        )

    def update_timeline_task_memo(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        item_number: int,
        memo: str,
    ) -> None:
        """
        Summary:
            指定タスクのメモ文字列を即時更新（オートセーブ）します。
        Description:
            必須キーバリデーション後、Business層経由で該当タスクの memo を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
            memo: str - 更新後メモ文字列。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        self._fws_business_chat_template_obj.update_timeline_task_memo(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            item_number=item_number,
            memo=memo,
        )

    def update_timeline_task_state(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        item_number: int,
        state_data: dict[str, Any],
    ) -> None:
        """
        Summary:
            指定タスクの状態辞書（state_data）をJSON文字列へ変換して即時更新（オートセーブ）します。
        Description:
            必須キーバリデーション後、state_data 辞書を JSON 文字列へシリアライズし、
            Business層経由で該当タスクの state_data を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
            state_data: dict[str, Any] - タスク状態辞書。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        state_json: str = json.dumps(state_data, ensure_ascii=False)
        self._fws_business_chat_template_obj.update_timeline_task_state(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            item_number=item_number,
            state_data=state_json,
        )

    def update_timeline_task_completed(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        item_number: int,
        is_completed: int,
    ) -> None:
        """
        Summary:
            指定タスクの作業完了フラグを即時更新（オートセーブ）します。
        Description:
            必須キーバリデーション後、Business層経由で該当タスクの is_completed を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
            is_completed: int - 作業完了フラグ（1: 完了、0: 未完了）。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        self._fws_business_chat_template_obj.update_timeline_task_completed(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            item_number=item_number,
            is_completed=is_completed,
        )

    def delete_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> None:
        """
        Summary:
            指定された複合キーのチケット情報を論理削除します。
        Description:
            Business層経由でチケット基本情報、詳細テキスト、機器明細、交換予定パーツ、R指定予備品、オンサイト報告予備品、オンサイト報告連絡先・所属・保守員および時系列タスクを論理削除します。
            必須項目（チケット番号、県域、ビル名）が未入力の場合は ValueError を送出します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        if not (trimmed_number and trimmed_prefecture and trimmed_building):
            raise ValueError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_REQUIRED,
                    [fws_const_chat_template.MSG_PARAM_TICKET_KEYS],
                )
            )

        self._fws_business_chat_template_obj.delete_ticket(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
        )

    def search_work_folders(self, ticket_number: str, prefecture: str = "") -> list[str]:
        """
        Summary:
            チケット番号および県域に対応する作業フォルダ候補一覧を取得します。
        Description:
            チケット番号の前後の空白を除去し、空文字の場合は空リストを返却します。
            非空の場合は Business層経由で作業フォルダを探索してパス一覧を返却します。
        Args:
            ticket_number: str - 検索対象のチケット管理番号。
            prefecture: str - 絞り込み対象の県域（未指定時は空文字）。
        Returns:
            list[str] - 該当作業フォルダパスの文字列リスト。
        """
        trimmed_number: str = ticket_number.strip()
        if not trimmed_number:
            return []
        return self._fws_business_chat_template_obj.search_work_folders(
            trimmed_number,
            prefecture=prefecture.strip(),
        )

    def open_work_folder(self, folder_path: str) -> None:
        """
        Summary:
            指定された作業フォルダをエクスプローラーで開きます。
        Description:
            Business層経由で指定フォルダをエクスプローラーで開きます。
        Args:
            folder_path: str - 開く対象の作業フォルダパス。
        Returns:
            None - 戻り値なし。
        """
        self._fws_business_chat_template_obj.open_work_folder(folder_path)

    def get_device_docs(self, model_name: str) -> dict[str, Any]:
        """
        Summary:
            指定された機種名に対応する手順書・チェックシートフォルダおよびチェックシートファイル一覧を取得します。
        Description:
            Business層経由で手順書フォルダ、チェックシートフォルダ、およびチェックシートファイル一覧を探索して返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs, checksheet_dirs, checksheet_files を含む辞書。
        """
        return self._fws_business_chat_template_obj.get_device_docs(model_name)

    def open_checksheet_file(self, source_file_path: str) -> str:
        """
        Summary:
            指定されたチェックシートファイルを一時コピーしてOS関連付けアプリで開きます。
        Description:
            Business層経由で元ファイルを一時フォルダへタイムスタンプ付きでコピーし、OS標準アプリで開きます。
        Args:
            source_file_path: str - コピー元チェックシートファイルのパス。
        Returns:
            str - コピー先ファイルパスの文字列。
        """
        return self._fws_business_chat_template_obj.open_checksheet_file(source_file_path)
    #endregion

    #region Private Methods
    def _parse_state_data(self, raw_state: str) -> dict[str, Any]:
        """
        Summary:
            state_data の JSON文字列を辞書（dict[str, Any]）へ安全にパースします。
        Description:
            非空文字列の場合は json.loads でパースし、dict 型であればそのまま返却します。
            空文字、JSON構文エラー、または dict 以外の型の場合は空辞書 {} を返却します。
        Args:
            raw_state: str - パース対象の state_data JSON文字列。
        Returns:
            dict[str, Any] - パース済み状態辞書。
        """
        if not raw_state.strip():
            return {}
        try:
            parsed: Any = json.loads(raw_state)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    #endregion
#endregion
