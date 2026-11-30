"""
Summary:
    チャットテンプレート業務ロジックモジュール。
Description:
    fws_chat_template アプリケーションにおける業務判定およびデータアクセスの調停処理を提供します。
Attachment:
    docs_fws_chat_template/implementation_plan.md
"""
#region imports
from datetime                                                       import datetime
from pathlib                                                        import Path
from typing                                                         import Any
from fws_lib.common                                                 import (
    fws_file_util,
    fws_process_util,
    fws_string_util,
)
from fws_apps.tkinter.fws_chat_template.businesses.database_access  import (
    fws_database_access_chat_template_common_reference,
    fws_database_access_chat_template_ticket_operation,
    fws_database_access_chat_template_timeline_operation,
)
from fws_apps.tkinter.fws_chat_template.businesses.entity           import (
    fws_entity_chat_template_r_spare_master,
    fws_entity_chat_template_task_template,
    fws_entity_chat_template_ticket,
    fws_entity_chat_template_ticket_device,
    fws_entity_chat_template_ticket_onsite_engineer,
    fws_entity_chat_template_ticket_onsite_spare,
    fws_entity_chat_template_ticket_planned_part,
    fws_entity_chat_template_ticket_r_spare,
    fws_entity_chat_template_ticket_timeline_task,
    fws_entity_chat_template_ticket_timeline_task_item,
)
from fws_apps.tkinter.fws_chat_template.constant                    import fws_const_chat_template
#endregion

#region classes
class FwsBusinessChatTemplate:
    """
    Summary:
        チャットテンプレート業務ロジッククラス。
    Description:
        各DAOモジュールを呼び出してEntityやデータを取得・加工し、上位層（Logic層）へ提供する業務ロジックを担当します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            コンストラクタ。
        Description:
            ビジネスロジックの初期化を行い、各種DAOインスタンスを生成・保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_database_access_chat_template_common_reference_obj: (
            fws_database_access_chat_template_common_reference.FwsDatabaseAccessChatTemplateCommonReference
        ) = fws_database_access_chat_template_common_reference.FwsDatabaseAccessChatTemplateCommonReference()
        """fws_database_access_chat_template_common_reference.FwsDatabaseAccessChatTemplateCommonReference - 共通参照DAOインスタンス"""

        self._fws_database_access_chat_template_ticket_operation_obj: (
            fws_database_access_chat_template_ticket_operation.FwsDatabaseAccessChatTemplateTicketOperation
        ) = fws_database_access_chat_template_ticket_operation.FwsDatabaseAccessChatTemplateTicketOperation()
        """fws_database_access_chat_template_ticket_operation.FwsDatabaseAccessChatTemplateTicketOperation - チケット操作DAOインスタンス"""

        self._fws_database_access_chat_template_timeline_operation_obj: (
            fws_database_access_chat_template_timeline_operation.FwsDatabaseAccessChatTemplateTimelineOperation
        ) = fws_database_access_chat_template_timeline_operation.FwsDatabaseAccessChatTemplateTimelineOperation()
        """fws_database_access_chat_template_timeline_operation.FwsDatabaseAccessChatTemplateTimelineOperation - 時系列操作DAOインスタンス"""
    #endregion

    #region Public Methods
    def get_device_model_names(self) -> list[str]:
        """
        Summary:
            機器機種名一覧を取得します。
        Description:
            DAO経由で mst_device_models テーブルから sort_order 昇順で機種名一覧を取得して返却します。
        Args:
            なし
        Returns:
            list[str] - 機種名の文字列リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_model_names()

    def get_part_names(self) -> list[str]:
        """
        Summary:
            交換パーツ名一覧を取得します。
        Description:
            DAO経由で mst_parts テーブルから sort_order 昇順で交換パーツ名一覧を取得して返却します。
        Args:
            なし
        Returns:
            list[str] - 交換パーツ名の文字列リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_part_names()

    def get_r_spare_masters(
        self,
    ) -> list[fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster]:
        """
        Summary:
            R指定予備品マスタ一覧を取得します。
        Description:
            DAO経由で mst_r_spares テーブルから sort_order 昇順でR指定予備品マスタ Entity リストを取得して返却します。
        Args:
            なし
        Returns:
            list[fws_entity_chat_template_r_spare_master.FwsEntityChatTemplateRSpareMaster] - R指定予備品マスタ Entity リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_all_r_spares()

    def get_work_categories(self) -> list[str]:
        """
        Summary:
            全作業分類名一覧を取得します。
        Description:
            DAO経由で mst_task_templates テーブルから全作業分類名を取得して返却します。
        Args:
            なし
        Returns:
            list[str] - 作業分類名の文字列リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_all_categories()

    def get_task_templates_by_category(
        self,
        category_name: str,
    ) -> list[fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate]:
        """
        Summary:
            指定分類に属するタスクテンプレート一覧を取得します。
        Description:
            DAO経由で指定分類（または "ALL"）のタスクテンプレート Entity リストを取得して返却します。
        Args:
            category_name: str - 作業分類名（"ALL" または個別分類名）。
        Returns:
            list[fws_entity_chat_template_task_template.FwsEntityChatTemplateTaskTemplate] - タスクテンプレート Entity リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_task_templates_by_category(
            category_name
        )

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
            共通参照DAOの select_distinct_* メソッドを呼び出し、SQLレベルで重複排除（DISTINCT）された ticket_numbers, prefectures, building_names のリストを辞書で返却します。
        Args:
            ticket_number: str - チケット管理番号（未指定時は空文字）。
            prefecture: str - 都道府県（未指定時は空文字）。
            building_name: str - 物件名（未指定時は空文字）。
        Returns:
            dict[str, list[str]] - 候補リスト辞書（ticket_numbers, prefectures, building_names）。
        """
        ticket_numbers: list[str] = (
            self._fws_database_access_chat_template_common_reference_obj.select_distinct_ticket_numbers(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
            )
        )
        prefectures: list[str] = (
            self._fws_database_access_chat_template_common_reference_obj.select_distinct_prefectures(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
            )
        )
        building_names: list[str] = (
            self._fws_database_access_chat_template_common_reference_obj.select_distinct_building_names(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
            )
        )
        return {
            "ticket_numbers": ticket_numbers,
            "prefectures": prefectures,
            "building_names": building_names,
        }

    def get_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket | None:
        """
        Summary:
            指定された複合キーのチケット基本情報（最新リビジョンの詳細テキスト含む）を取得します。
        Description:
            DAO経由で tickets および ticket_descriptions から指定複合キーの Entity を取得して返却します。
            存在しない場合は None を返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket | None - チケット基本情報エンティティ、または存在しない場合は None。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_ticket_by_key(
            ticket_number,
            prefecture,
            building_name,
        )

    def compare_description(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        current_description: str,
    ) -> None:
        """
        Summary:
            現在入力中のDescriptionとDB保存済み最新DescriptionをWinMergeで差分比較します。
        Description:
            指定キーに一致する有効な tickets レコードの最新リビジョンからDescriptionを取得し、現在のDescriptionとともに
            一時ファイルへ書き出した上でWinMergeを非同期起動します。
            DBレコードが存在しない場合やWinMerge実行ファイルが存在しない場合は例外を送出します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            current_description: str - 現在画面で入力中のDescription文字列。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError - 比較対象となる保存済みデータがDBに存在しない場合。
            FileNotFoundError - WinMergeの実行ファイルが存在しない場合。
        """
        ticket_entity: (
            fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket | None
        ) = self._fws_database_access_chat_template_ticket_operation_obj.select_ticket_by_key(
            ticket_number,
            prefecture,
            building_name,
        )
        if ticket_entity is None:
            raise ValueError(fws_const_chat_template.get_message(fws_const_chat_template.MSG_ERR_COMPARE_NO_DB_RECORD))

        winmerge_path: Path = fws_const_chat_template.get_winmerge_path()
        if not fws_file_util.is_file(winmerge_path):
            raise FileNotFoundError(fws_const_chat_template.get_message(fws_const_chat_template.MSG_ERR_WINMERGE_NOT_FOUND))

        tmp_dir: Path = fws_const_chat_template.DIR_APP_TMP
        if not fws_file_util.is_dir(tmp_dir):
            fws_file_util.create_dir(tmp_dir)

        db_file: Path = tmp_dir / "db_latest_description.txt"
        current_file: Path = tmp_dir / "current_description.txt"

        fws_file_util.write_text_all(
            db_file,
            fws_string_util.unescape_newlines(ticket_entity.description),
            encoding_type="utf-8",
        )
        fws_file_util.write_text_all(
            current_file,
            fws_string_util.unescape_newlines(current_description),
            encoding_type="utf-8",
        )

        fws_process_util.start_process([str(winmerge_path), str(db_file), str(current_file), "/e", "/u"])

    def get_ticket_devices(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属する機器明細一覧（交換予定パーツ・指定予備品リスト内包）を取得します。
        Description:
            DAO経由で ticket_devices、ticket_planned_parts および ticket_r_spares テーブルから指定キー・リビジョンの有効レコード（is_deleted = 0）を取得し、
            機器明細 Entity リストとして返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] - 機器明細 Entity リスト（交換予定パーツ・指定予備品リスト内包）。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_devices_by_revision(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )

    def get_ticket_onsite_spares(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属するオンサイト報告予備品一覧を取得します。
        Description:
            DAO経由で ticket_onsite_spares テーブルから指定キー・リビジョンの有効レコード（is_deleted = 0）の
            オンサイト報告予備品 Entity リストを取得して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare] - オンサイト報告予備品 Entity リスト。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_onsite_spares_by_revision(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )

    def get_ticket_onsite_info(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer:
        """
        Summary:
            指定された複合キーおよびリビジョンに属するオンサイト報告保守員情報（連絡先・所属・保守員）を取得します。
        Description:
            DAO経由でオンサイト報告保守員関連テーブルから指定キー・リビジョンの有効レコードを取得し、
            FwsEntityChatTemplateTicketOnsiteEngineer として返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer - オンサイト報告保守員情報エンティティ。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_onsite_engineer_by_revision(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )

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
            左ペインのチケット基本情報および全関連子テーブルを一括保存（リビジョン一元化）します。
        Description:
            1. 入力データから左ペイン全体（機器明細・交換予定パーツ・指定予備品・オンサイト報告予備品・オンサイト報告保守員）を集約した FwsEntityChatTemplateTicket を構築します。
            2. チケット操作DAOの save_ticket_snapshot を呼び出し、単一トランザクション内で
               tickets の登録/リビジョン更新および各子テーブルへの分解 INSERT を一括実行します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            description: str - チケット詳細テキスト本文。
            devices_data: list[dict[str, Any]] - 機器明細データ（交換予定パーツ・指定予備品リスト内包）の辞書リスト。
            onsite_spares_data: list[dict[str, str]] - オンサイト報告予備品データの辞書リスト。
            onsite_data: dict[str, Any] - オンサイト報告保守員情報辞書（phone_numbers, affiliations）。
        Returns:
            None - 戻り値なし。
        """
        device_entities: list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] = [
            fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=item_number,
                rack_name=str(device.get("rack_name", "")).strip(),
                hostname=str(device.get("hostname", "")).strip(),
                model_name=str(device.get("model_name", "")).strip(),
                serial_number=str(device.get("serial_number", "")).strip(),
                planned_parts=[
                    fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart(
                        ticket_number=ticket_number,
                        prefecture=prefecture,
                        building_name=building_name,
                        device_item_number=item_number,
                        item_number=part_idx,
                        part_name=str(part.get("part_name", "")).strip(),
                        serial_number=str(part.get("serial_number", "")).strip(),
                        manual_file_name=str(part.get("manual_file_name", "")).strip(),
                        r_spares=[
                            fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare(
                                ticket_number=ticket_number,
                                prefecture=prefecture,
                                building_name=building_name,
                                device_item_number=item_number,
                                planned_part_item_number=part_idx,
                                item_number=spare_idx,
                                rm_number=str(spare.get("rm_number", "")).strip(),
                                model_name=str(spare.get("model_name", "")).strip(),
                            )
                            for spare_idx, spare in enumerate(part.get("r_spares", []), start=0)
                        ],
                    )
                    for part_idx, part in enumerate(device.get("planned_parts", []), start=0)
                ],
            )
            for item_number, device in enumerate(devices_data, start=0)
        ]

        onsite_spare_entities: list[
            fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare
        ] = [
            fws_entity_chat_template_ticket_onsite_spare.FwsEntityChatTemplateTicketOnsiteSpare(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=item_number,
                rm_number=str(spare.get("rm_number", "")).strip(),
                model_name=str(spare.get("model_name", "")).strip(),
                serial_number=str(spare.get("serial_number", "")).strip(),
            )
            for item_number, spare in enumerate(onsite_spares_data, start=0)
        ]

        onsite_engineer_entity: (
            fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer
        ) = fws_entity_chat_template_ticket_onsite_engineer.FwsEntityChatTemplateTicketOnsiteEngineer(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            phone_numbers=[str(p).strip() for p in onsite_data.get("phone_numbers", [])],
            affiliations=[
                {
                    "affiliation_name": str(aff.get("affiliation_name", "")).strip(),
                    "members": [
                        {
                            "engineer_name": str(member.get("engineer_name", "")).strip(),
                            "furigana": str(member.get("furigana", "")).strip(),
                        }
                        for member in aff.get("members", [])
                    ],
                }
                for aff in onsite_data.get("affiliations", [])
            ],
        )

        ticket_entity: fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket = (
            fws_entity_chat_template_ticket.FwsEntityChatTemplateTicket(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                description=description,
                devices=device_entities,
                onsite_spares=onsite_spare_entities,
                onsite_engineer=onsite_engineer_entity,
            )
        )
        self._fws_database_access_chat_template_ticket_operation_obj.save_ticket_snapshot(ticket_entity)

    def get_onsite_history(self) -> dict[str, Any]:
        """
        Summary:
            全有効チケットから集約した過去オンサイト報告所属・保守員履歴を取得します。
        Description:
            共通参照DAOからそれぞれ最新順の所属履歴・保守員履歴一覧を取得し、辞書形式で返却します。
        Args:
            なし
        Returns:
            dict[str, Any] - 履歴辞書（affiliations: list[str], members: list[dict[str, str]]）。
        """
        return {
            "affiliations": (
                self._fws_database_access_chat_template_common_reference_obj.select_affiliation_history()
            ),
            "members": (
                self._fws_database_access_chat_template_common_reference_obj.select_member_history()
            ),
        }

    def get_ticket_timeline(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        sort_order: str = fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL,
    ) -> list[fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask]:
        """
        Summary:
            指定された複合キーの最新有効リビジョンに属する時系列タスク一覧を取得します。
        Description:
            DAO経由で ticket_timeline_tasks、ticket_timeline_task_memos、ticket_timeline_task_items から
            指定キーの最新有効リビジョンのデータを取得し、集約済みタスク Entity リストとして返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            sort_order: str - 並び替え種別（デフォルト: TIMELINE_SORT_ORDER_CHRONOLOGICAL）。
        Returns:
            list[fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask] - 時系列タスクエンティティのリスト。
        """
        return self._fws_database_access_chat_template_timeline_operation_obj.select_latest_tasks_by_ticket(
            ticket_number,
            prefecture,
            building_name,
            sort_order=sort_order,
        )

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
        items: list[
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
        ] | None = None,
    ) -> dict[str, Any]:
        """
        Summary:
            新規時系列タスクレコードをDBに登録（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号およびそのリビジョンの最大 item_number を取得し、
            item_number = max + 1（初回は0）としてヘッダ・メモ・明細項目を含むタスクエンティティを構築します。
            ordered_item_numbers と insert_after_item_number に基づき挿入位置を決定し、
            時系列操作DAOの insert_task により単一トランザクションで登録・display_order 更新を行います。
            登録されたタスク情報を辞書形式で返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_template_id: str - タスクテンプレートID（未指定時は空文字）。
            ordered_item_numbers: list[int] | None - 現在の画面表示順 item_number リスト（未指定時は None）。
            insert_after_item_number: int | None - 挿入基準となる直前カードの item_number（末尾追加時は None）。
            items: list[FwsEntityChatTemplateTicketTimelineTaskItem] | None - 初期タスク明細項目リスト（未指定時は None）。
        Returns:
            dict[str, Any] - 登録された新規タスク情報の辞書。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)

        existing_tasks: list[
            fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask
        ] = self._fws_database_access_chat_template_timeline_operation_obj.select_latest_tasks_by_ticket(
            ticket_number,
            prefecture,
            building_name,
            sort_order=fws_const_chat_template.TIMELINE_SORT_ORDER_CHRONOLOGICAL,
        )
        db_item_numbers: list[int] = [t.item_number for t in existing_tasks]
        if ordered_item_numbers:
            db_item_set: set[int] = set(db_item_numbers)
            base_order: list[int] = [num for num in ordered_item_numbers if num in db_item_set]
            base_order.extend([num for num in db_item_numbers if num not in base_order])
        else:
            base_order = db_item_numbers

        if insert_after_item_number is not None and insert_after_item_number in base_order:
            insert_pos: int = base_order.index(insert_after_item_number) + 1
        else:
            insert_pos = len(base_order)

        max_item: int | None = (
            self._fws_database_access_chat_template_timeline_operation_obj.select_max_task_item_number(
                ticket_number,
                prefecture,
                building_name,
                current_rev,
            )
        )
        new_item_number: int = 0 if max_item is None else max_item + 1
        task_time: str = datetime.now().strftime("%H:%M")

        task_items: list[
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
        ] = list(items) if items is not None else []
        for task_item in task_items:
            task_item.ticket_number = ticket_number
            task_item.prefecture = prefecture
            task_item.building_name = building_name
            task_item.revision = current_rev
            task_item.task_item_number = new_item_number

        task_entity: (
            fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask
        ) = fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            revision=current_rev,
            item_number=new_item_number,
            display_order=insert_pos,
            task_template_id=task_template_id,
            category_name=category_name,
            task_name=task_name,
            task_time=task_time,
            memo="",
            is_completed=0,
            items=task_items,
            is_deleted=0,
        )

        new_order: list[int] = list(base_order)
        new_order.insert(insert_pos, new_item_number)
        self._fws_database_access_chat_template_timeline_operation_obj.insert_task(
            task_entity,
            new_order,
        )

        return {
            "item_number": new_item_number,
            "display_order": insert_pos,
            "revision": current_rev,
            "task_time": task_time,
            "category_name": category_name,
            "task_name": task_name,
            "task_template_id": task_template_id,
            "is_completed": False,
            "memo": "",
            "items": task_items,
        }

    def reorder_timeline_tasks(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        ordered_item_numbers: list[int],
    ) -> None:
        """
        Summary:
            最新リビジョンの時系列タスクカードの表示順序（display_order）をDBへ永続化します。
        Description:
            チケットの最新有効リビジョン番号を取得し、指定された item_number の並び順に従い
            display_order を 0, 1, 2... へ一括更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            ordered_item_numbers: list[int] - 並び替え後の item_number リスト。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.update_task_display_orders(
            ticket_number,
            prefecture,
            building_name,
            current_rev,
            ordered_item_numbers,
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
            最新リビジョンの単一時系列タスクを論理削除します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当 item_number のタスクレコードの is_deleted を 1 に更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.logical_delete_task_item(
            ticket_number,
            prefecture,
            building_name,
            current_rev,
            item_number,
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
            最新リビジョンの単一時系列タスクのメモ文字列を即時更新（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当 item_number のタスクの memo を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
            memo: str - 更新後メモ文字列。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.update_task_memo(
            ticket_number,
            prefecture,
            building_name,
            current_rev,
            item_number,
            memo,
        )

    def update_timeline_task_state(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        item_number: int,
        items: list[
            fws_entity_chat_template_ticket_timeline_task_item.FwsEntityChatTemplateTicketTimelineTaskItem
        ],
    ) -> None:
        """
        Summary:
            最新リビジョンの単一時系列タスクの明細項目一覧を即時更新（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号を取得し、ticket_timeline_task_items を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
            items: list[FwsEntityChatTemplateTicketTimelineTaskItem] - タスク明細項目リスト。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.save_task_items(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            revision=current_rev,
            task_item_number=item_number,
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
            最新リビジョンの単一時系列タスクの作業完了フラグを即時更新（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当 item_number のタスクの is_completed を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            item_number: int - タスク連番。
            is_completed: int - 作業完了フラグ（1: 完了、0: 未完了）。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.update_task_completed(
            ticket_number,
            prefecture,
            building_name,
            current_rev,
            item_number,
            is_completed,
        )

    def delete_ticket(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> None:
        """
        Summary:
            指定された複合キーのチケット（基本情報、詳細テキスト、機器明細、交換予定パーツ、指定予備品、オンサイト報告予備品、オンサイト報告連絡先・所属・保守員、時系列タスク）を論理削除します。
        Description:
            1. チケット操作DAOの logical_delete_ticket により tickets および左ペイン8子テーブルの全リビジョンを論理削除（is_deleted = 1）します。
            2. 時系列操作DAOの logical_delete_by_ticket により ticket_timeline_tasks の全リビジョンを論理削除（is_deleted = 1）します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            None - 戻り値なし。
        """
        self._fws_database_access_chat_template_ticket_operation_obj.logical_delete_ticket(
            ticket_number,
            prefecture,
            building_name,
        )
        self._fws_database_access_chat_template_timeline_operation_obj.logical_delete_by_ticket(
            ticket_number,
            prefecture,
            building_name,
        )

    def search_work_folders(self, ticket_number: str, prefecture: str = "") -> list[str]:
        """
        Summary:
            チケット番号および県域に紐づく作業フォルダ候補を検索して返却します。
        Description:
            WORK_FOLDER_ROOT_PATH 配下から WORK_FOLDER_SEARCH_MAX_DEPTH 階層までを対象に、
            県域が指定されている場合は "*{prefecture}*\\{ticket_number}"、未指定の場合は "{ticket_number}" をキーワードとして
            ディレクトリを探索し、文字列パスリストとして返却します。
        Args:
            ticket_number: str - 検索対象のチケット管理番号。
            prefecture: str - 絞り込み対象の県域（未指定時は空文字）。
        Returns:
            list[str] - 昇順ソート済みの作業フォルダパス文字列リスト。
        """
        trimmed_prefecture: str = prefecture.strip()
        search_keyword: str = (
            f"*{trimmed_prefecture}*\\{ticket_number}"
            if trimmed_prefecture
            else ticket_number
        )
        matched_dirs: list[Path] = fws_file_util.search_dirs_by_keyword(
            fws_const_chat_template.WORK_FOLDER_ROOT_PATH,
            search_keyword,
            max_depth=fws_const_chat_template.WORK_FOLDER_SEARCH_MAX_DEPTH,
        )
        return [str(path) for path in matched_dirs]

    def open_work_folder(self, folder_path: str) -> None:
        """
        Summary:
            指定された作業フォルダをWindowsエクスプローラーで開きます。
        Description:
            対象フォルダの存在を検証し、存在しない場合は FileNotFoundError を送出します。
            存在する場合は fws_process_util.open_in_explorer を呼び出してエクスプローラーで開きます。
        Args:
            folder_path: str - 開く対象の作業フォルダパス。
        Returns:
            None - 戻り値なし。
        Raises:
            FileNotFoundError - 対象フォルダが存在しない場合。
        """
        if not fws_file_util.is_dir(folder_path):
            raise FileNotFoundError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_TARGET_NOT_EXISTS,
                    ["フォルダ", folder_path],
                )
            )
        fws_process_util.open_in_explorer(folder_path)

    def get_device_docs(self, model_name: str) -> dict[str, Any]:
        """
        Summary:
            指定された機種名に紐づく手順書・チェックシートフォルダおよびチェックシートファイル一覧を取得します。
        Description:
            機種名の前後空白を除去し、空文字の場合はすべて空リストを返却します。
            非空の場合は "*{trimmed_model}*" をキーワードとして MANUAL_FOLDER_ROOT_PATH および CHECKSHEET_FOLDER_ROOT_PATH 配下を探索し、
            ヒットしたチェックシートフォルダ群直下の通常ファイル（"~$" 始まりの一時ファイルを除く）を収集・昇順ソートして返却します。
        Args:
            model_name: str - 検索対象の機種名。
        Returns:
            dict[str, Any] - manual_dirs, checksheet_dirs, checksheet_files を含む辞書。
        """
        trimmed_model: str = model_name.strip()
        if not trimmed_model:
            return {
                "manual_dirs": [],
                "checksheet_dirs": [],
                "checksheet_files": [],
            }

        keyword: str = f"*{trimmed_model}*"
        manual_dirs: list[str] = [
            str(path)
            for path in fws_file_util.search_dirs_by_keyword(
                fws_const_chat_template.MANUAL_FOLDER_ROOT_PATH,
                keyword,
                max_depth=fws_const_chat_template.MANUAL_FOLDER_SEARCH_MAX_DEPTH,
            )
        ]
        checksheet_dirs: list[str] = [
            str(path)
            for path in fws_file_util.search_dirs_by_keyword(
                fws_const_chat_template.CHECKSHEET_FOLDER_ROOT_PATH,
                keyword,
                max_depth=fws_const_chat_template.CHECKSHEET_FOLDER_SEARCH_MAX_DEPTH,
            )
        ]

        checksheet_files: list[dict[str, str]] = []
        for dir_path in checksheet_dirs:
            dir_path_obj: Path = Path(dir_path)
            try:
                entries: list[Path] = list(dir_path_obj.iterdir())
            except OSError as exc:
                logger: Any = getattr(fws_const_chat_template, "APP_LOGGER", None)
                if logger is not None:
                    logger.output_warning(f"チェックシートフォルダの走査に失敗しました: {dir_path} ({exc})")
                continue

            for entry in entries:
                if entry.is_file() and not entry.name.startswith("~$"):
                    checksheet_files.append(
                        {
                            "file_name": entry.name,
                            "folder_name": dir_path_obj.name,
                            "file_path": str(entry),
                            "folder_path": dir_path,
                        }
                    )

        checksheet_files.sort(key=self._get_checksheet_file_sort_key)
        return {
            "manual_dirs": manual_dirs,
            "checksheet_dirs": checksheet_dirs,
            "checksheet_files": checksheet_files,
        }

    def open_checksheet_file(self, source_file_path: str) -> str:
        """
        Summary:
            指定されたチェックシートファイルを一時フォルダへタイムスタンプ付きでコピーしOS関連付けで起動します。
        Description:
            元ファイルの存在を検証し、存在しない場合は FileNotFoundError を送出します。
            存在する場合は DIR_APP_TMP 配下へ "<stem>_YYYYMMDD_HHMMSS_mmm<suffix>" 形式でコピーした上で
            fws_process_util.open_by_os を呼び出し、コピー先ファイルパス文字列を返却します。
        Args:
            source_file_path: str - コピー元チェックシートファイルのパス。
        Returns:
            str - コピー先ファイルパスの文字列。
        Raises:
            FileNotFoundError - コピー元ファイルが存在しない場合。
        """
        source_path: Path = Path(source_file_path)
        if not fws_file_util.is_file(source_path):
            raise FileNotFoundError(
                fws_const_chat_template.get_message(
                    fws_const_chat_template.MSG_WARN_TARGET_NOT_EXISTS,
                    ["チェックシートファイル", str(source_path)],
                )
            )

        tmp_dir: Path = Path(fws_const_chat_template.DIR_APP_TMP)
        fws_file_util.create_dir(tmp_dir)

        now: datetime = datetime.now()
        timestamp: str = f"{now.strftime('%Y%m%d_%H%M%S')}_{now.microsecond // 1000:03d}"
        dest_name: str = f"{source_path.stem}_{timestamp}{source_path.suffix}"
        dest_path: Path = tmp_dir / dest_name

        fws_file_util.copy_file(source_path, dest_path)
        fws_process_util.open_by_os(dest_path)
        return str(dest_path)
    #endregion

    #region Private Methods
    def _get_checksheet_file_sort_key(self, item: dict[str, str]) -> tuple[str, str, str]:
        """
        Summary:
            チェックシートファイル情報辞書の昇順ソートキーを生成します。
        Description:
            親フォルダ名（小文字）、ファイル名（小文字）、実ファイルパスの順でタプルを生成して返却します。
        Args:
            item: dict[str, str] - チェックシートファイル情報辞書。
        Returns:
            tuple[str, str, str] - ソートキーとなる3要素タプル。
        """
        return (
            item["folder_name"].lower(),
            item["file_name"].lower(),
            item["file_path"],
        )

    def _get_current_revision(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
    ) -> int:
        """
        Summary:
            対象チケットの時系列タスクの最新有効リビジョン番号を取得します。
        Description:
            時系列タスクテーブルから最新リビジョン番号（未登録時は 1）を取得して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
        Returns:
            int - 最新リビジョン番号（最小 1）。
        """
        task_rev: int = self._fws_database_access_chat_template_timeline_operation_obj.select_max_task_revision(
            ticket_number,
            prefecture,
            building_name,
        )
        return task_rev if task_rev > 0 else 1
    #endregion
#endregion
