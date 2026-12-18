"""
Summary:
    メイン画面ロジックモジュール。
Description:
    fws_chat_template アプリケーションの画面表示に関連する制御およびデータ処理の基盤を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
Version:
    0.66.0.3
"""
#region imports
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
    fws_entity_chat_template_ticket_timeline_task_item,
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
        priority: str = "",
    ) -> dict[str, list[str]]:
        """
        Summary:
            指定条件に紐づくチケット番号・県域・ビル名・優先度の候補一覧を取得します。
        Description:
            Business層の get_ticket_candidates を呼び出し、候補リスト辞書を取得して返却します。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
            priority: str - 優先度（未指定時は空文字）。
        Returns:
            dict[str, list[str]] - 候補リスト辞書（ticket_numbers, prefectures, building_names, priorities）。
        """
        return self._fws_business_chat_template_obj.get_ticket_candidates(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            priority=priority,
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

    def get_r_spare_master_records(self) -> list[dict[str, str]]:
        """
        Summary:
            R指定予備品マスタの全レコードリストを取得します。
        Description:
            Business層経由でR指定予備品マスタ一覧を取得し、複合PK (rm_number, model_name) 単位の全件を
            辞書リストとして返却します。
        Args:
            なし
        Returns:
            list[dict[str, str]] - rm_number, model_name, item_name, description を含む辞書リスト。
        """
        masters: list[
            fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster
        ] = self._fws_business_chat_template_obj.get_r_spare_masters()
        return [
            {
                "rm_number": m.rm_number,
                "model_name": m.model_name,
                "item_name": m.item_name,
                "description": m.description,
            }
            for m in masters
        ]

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
        # UI表示用「全分類」選択肢を先頭に重複なく補完する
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
            "priority": ticket.priority,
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
                                "item_name": s.item_name,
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
            指定された複合キーおよびリビジョンのオンサイト報告保守員情報（日付・連絡先・所属・保守員）を取得します。
        Description:
            Business層経由でオンサイト報告保守員情報 Entity を取得し、UI表示用辞書へ変換して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            dict[str, Any] - オンサイト報告保守員情報辞書（scheduled_arrival_at, pre_departure_at, phone_numbers, affiliations）。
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
            "scheduled_arrival_at": engineer.scheduled_arrival_at,
            "pre_departure_at": engineer.pre_departure_at,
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
        priority: str = "",
    ) -> None:
        """
        Summary:
            左ペインのチケット基本情報および全明細セクションを一括保存します。
        Description:
            必須項目（チケット番号、県域、ビル名）を検証し、Business層経由でチケット基本情報および
            左ペインの全関連セクションを同一リビジョンでデータベースへ保存します。
            必須項目が未入力の場合は ValueError を送出します。priority は空許容の任意項目です。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            description: str - 概要・詳細テキスト。
            devices_data: list[dict[str, Any]] - 機器明細情報（交換予定パーツ・指定予備品リスト内包）の辞書リスト。
            onsite_spares_data: list[dict[str, str]] - オンサイト報告予備品情報の辞書リスト。
            onsite_data: dict[str, Any] - オンサイト報告保守員情報の辞書。
            priority: str - 優先度（空許容・未指定時は空文字）。
        Returns:
            None - 戻り値なし。
        """
        trimmed_number: str = ticket_number.strip()
        trimmed_prefecture: str = prefecture.strip()
        trimmed_building: str = building_name.strip()
        trimmed_priority: str = priority.strip()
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
            priority=trimmed_priority,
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
    ) -> list[dict[str, Any]]:
        """
        Summary:
            指定された複合キーの最新有効リビジョンに属する時系列タスク一覧を取得します。
        Description:
            Business層経由で表示順（display_order 昇順, item_number 昇順）の時系列タスク Entity リストを取得し、
            UI表示用辞書リストへ変換して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            list[dict[str, Any]] - 時系列タスクカード情報の辞書リスト。
        """
        tasks: list[
            fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask
        ] = self._fws_business_chat_template_obj.get_ticket_timeline(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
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
                "state_data": self._items_to_state_dict(task.items),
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
            必須キーバリデーション後、state_data 辞書を明細項目エンティティリストへ分解し、
            Business層経由でタスクヘッダ・メモ・明細項目をDBへ即時登録して状態辞書を復元したタスクデータ辞書を返却します。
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
        items: list[
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
        ] = self._state_dict_to_items(state_dict)
        added_task: dict[str, Any] = self._fws_business_chat_template_obj.add_timeline_task(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            category_name=category_name,
            task_name=task_name,
            task_template_id=task_template_id,
            ordered_item_numbers=ordered_item_numbers,
            insert_after_item_number=insert_after_item_number,
            items=items,
        )
        # DB保存用Entityリストを破棄し、UI描画が直接扱える state_data 辞書へ差し替える
        added_task.pop("items", None)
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
            指定タスクの状態辞書（state_data）を明細項目エンティティリストへ分解して即時更新（オートセーブ）します。
        Description:
            必須キーバリデーション後、state_data 辞書を ticket_timeline_task_items 用のエンティティリストへ変換し、
            Business層経由で該当タスクの明細項目一覧を更新します。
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

        items: list[
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
        ] = self._state_dict_to_items(state_data)
        self._fws_business_chat_template_obj.update_timeline_task_state(
            ticket_number=trimmed_number,
            prefecture=trimmed_prefecture,
            building_name=trimmed_building,
            item_number=item_number,
            items=items,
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
            Business層経由でチケット基本情報、詳細テキスト、機器明細、交換予定パーツ、R指定予備品、オンサイト報告予備品、オンサイト報告日付・連絡先・所属・保守員および時系列タスクを論理削除します。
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
            指定された機種名に対応する手順書フォルダ一覧を取得します。
        Description:
            Business層経由で正式機種名に基づく手順書フォルダ一覧を探索して返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs（手順書フォルダ一覧）を含む辞書。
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

    def resolve_checksheet_folder_path(self, model_name: str) -> str:
        """
        Summary:
            指定された機種名に対応するチェックシートフォルダパスを解決します。
        Description:
            Business層経由で正式機種名に基づくチェックシートフォルダパスを解決して返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            str - 解決されたチェックシートフォルダパス文字列。
        """
        return self._fws_business_chat_template_obj.resolve_checksheet_folder_path(model_name)

    def get_device_note_images(self, model_name: str) -> list[dict[str, str]]:
        """
        Summary:
            指定された機種名に対応する機種注意事項画像一覧を取得します。
        Description:
            Business層経由で正式機種名に基づく機種注意事項画像フォルダを探索し、
            対応画像ファイルの名称・パス辞書リストを取得して返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            list[dict[str, str]] - {"name": 拡張子無しファイル名, "path": 画像ファイルパス} の辞書リスト。
        """
        return self._fws_business_chat_template_obj.get_device_note_images(model_name)
    #endregion

    #region Private Methods
    @staticmethod
    def state_dict_to_item_tuples(
        state_data: dict[str, Any],
    ) -> list[tuple[str, str, str, str, str]]:
        """
        Summary:
            状態辞書（state_data）を正規化テーブル行タプル一覧へフラット変換します。
        Description:
            セクション辞書および作業ブロック配列（blocks, sub_blocks 等）を再帰走査し、
            (section_key, block_path, part_key, value_type, item_value) のタプルリストを生成します。
        Args:
            state_data: dict[str, Any] - 変換対象の状態辞書。
        Returns:
            list[tuple[str, str, str, str, str]] - 正規化行タプルリスト。
        """
        rows: list[tuple[str, str, str, str, str]] = []

        # 動的フォームのネスト辞書・リスト構造をEAV正規化タプルへフラット展開する（リスト要素は key.index 形式で表現）
        def _collect(section_key: str, block_path: str, mapping: dict[str, Any]) -> None:
            for key, val in mapping.items():
                if isinstance(val, list):
                    for idx, elem in enumerate(val):
                        if isinstance(elem, dict):
                            next_path: str = (
                                f"{block_path}.{key}.{idx}" if block_path else f"{key}.{idx}"
                            )
                            _collect(section_key, next_path, elem)
                elif isinstance(val, dict):
                    next_path = f"{block_path}.{key}" if block_path else key
                    _collect(section_key, next_path, val)
                else:
                    if isinstance(val, bool):
                        value_type, item_value = "bool", ("1" if val else "0")
                    elif isinstance(val, int):
                        value_type, item_value = "int", str(val)
                    else:
                        value_type, item_value = "str", ("" if val is None else str(val))
                    rows.append((section_key, block_path, str(key), value_type, item_value))

        for section_key, section_val in state_data.items():
            if isinstance(section_val, dict):
                _collect(str(section_key), "", section_val)
        return rows

    def _state_dict_to_items(
        self,
        state_data: dict[str, Any],
    ) -> list[fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem]:
        """
        Summary:
            状態辞書（state_data）を明細項目エンティティリストへ変換します。
        Description:
            state_dict_to_item_tuples を用いてフラット化した各項目を
            FwsEntityChatTemplateTicketTimelineTaskItem のリストとして返却します。
        Args:
            state_data: dict[str, Any] - 変換対象の状態辞書。
        Returns:
            list[FwsEntityChatTemplateTicketTimelineTaskItem] - 明細項目エンティティリスト。
        """
        return [
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem(
                section_key=section_key,
                block_path=block_path,
                part_key=part_key,
                value_type=value_type,
                item_value=item_value,
            )
            for section_key, block_path, part_key, value_type, item_value in self.state_dict_to_item_tuples(
                state_data
            )
        ]

    def _items_to_state_dict(
        self,
        items: list[
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
        ],
    ) -> dict[str, Any]:
        """
        Summary:
            明細項目エンティティリストからUI表示用の状態辞書（state_data）を復元します。
        Description:
            ticket_timeline_task_items の各レコードを section_key・block_path・part_key・value_type に応じて
            元のネスト構造（セクション辞書・作業ブロック配列）へ復元します。
        Args:
            items: list[FwsEntityChatTemplateTicketTimelineTaskItem] - DBから取得した明細項目リスト。
        Returns:
            dict[str, Any] - 復元済み状態辞書。
        """
        state: dict[str, Any] = {}
        for item in items:
            if item.value_type == "bool":
                decoded_val: Any = item.item_value == "1"
            elif item.value_type == "int":
                try:
                    decoded_val = int(item.item_value)
                except ValueError:
                    decoded_val = 0
            else:
                decoded_val = item.item_value

            target: dict[str, Any] = state.setdefault(item.section_key, {})
            if item.block_path:
                # "リストキー.数値インデックス" のペアを順次辿り、歯抜け時は空辞書で埋めて元のネスト配列構造を復元する
                segments: list[str] = item.block_path.split(".")
                seg_idx: int = 0
                while seg_idx + 1 < len(segments) and segments[seg_idx + 1].isdecimal():
                    list_key: str = segments[seg_idx]
                    elem_idx: int = int(segments[seg_idx + 1])
                    target_list: list[Any] = target.setdefault(list_key, [])
                    while len(target_list) <= elem_idx:
                        target_list.append({})
                    target = target_list[elem_idx]
                    seg_idx += 2
                if seg_idx < len(segments):
                    target = target.setdefault(segments[seg_idx], {})
            target[item.part_key] = decoded_val
        return state
    #endregion
#endregion
