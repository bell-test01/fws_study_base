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
)
from fws_apps.tkinter.fws_chat_template.businesses.database_access  import (
    fws_database_access_chat_template_common_reference,
    fws_database_access_chat_template_ticket_operation,
    fws_database_access_chat_template_timeline_operation,
)
from fws_apps.tkinter.fws_chat_template.businesses.entity           import (
    fws_entity_chat_template_r_spare_master,
    fws_entity_chat_template_task_checklist_template,
    fws_entity_chat_template_task_template,
    fws_entity_chat_template_ticket,
    fws_entity_chat_template_ticket_device,
    fws_entity_chat_template_ticket_onsite_engineer,
    fws_entity_chat_template_ticket_onsite_spare,
    fws_entity_chat_template_ticket_planned_part,
    fws_entity_chat_template_ticket_r_spare,
    fws_entity_chat_template_ticket_timeline_task,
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

    def get_checklist_templates(
        self,
        category_name: str,
        task_name: str,
    ) -> list[fws_entity_chat_template_task_checklist_template.FwsEntityChatTemplateTaskChecklistTemplate]:
        """
        Summary:
            指定された作業のチェックリストテンプレート一覧を取得します。
        Description:
            DAO経由で作業分類名および作業名に対応するチェックリストテンプレート Entity リストを取得し、返却します。
        Args:
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
        Returns:
            list[fws_entity_chat_template_task_checklist_template.FwsEntityChatTemplateTaskChecklistTemplate] - チェックリストテンプレート Entity リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_checklist_templates(
            category_name,
            task_name,
        )

    def get_all_ticket_numbers(self) -> list[str]:
        """
        Summary:
            全チケット番号一覧を取得します。
        Description:
            DAO経由で tickets テーブルから全チケット番号を取得して返却します。
        Args:
            なし
        Returns:
            list[str] - チケット番号の文字列リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_all_ticket_numbers()

    def get_prefectures_by_ticket_number(self, ticket_number: str) -> list[str]:
        """
        Summary:
            指定されたチケット番号に紐づく県域一覧を取得します。
        Description:
            DAO経由で tickets テーブルから指定チケット番号の県域一覧を取得して返却します。
        Args:
            ticket_number: str - チケット管理番号。
        Returns:
            list[str] - 県域の文字列リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_prefectures_by_ticket_number(
            ticket_number
        )

    def get_building_names_by_ticket_number(self, ticket_number: str, prefecture: str) -> list[str]:
        """
        Summary:
            指定されたチケット番号および県域に紐づくビル名一覧を取得します。
        Description:
            DAO経由で tickets テーブルから指定チケット番号および県域のビル名一覧を取得して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
        Returns:
            list[str] - ビル名の文字列リスト。
        """
        return self._fws_database_access_chat_template_common_reference_obj.select_building_names_by_ticket_number(
            ticket_number,
            prefecture,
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

        fws_file_util.write_text_all(db_file, ticket_entity.description, encoding_type="utf-8")
        fws_file_util.write_text_all(current_file, current_description, encoding_type="utf-8")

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
            指定された複合キーおよびリビジョンに属する機器明細一覧を取得します。
        Description:
            DAO経由で ticket_devices テーブルから指定キー・リビジョンの有効レコード（is_deleted = 0）の機器明細 Entity リストを取得して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_device.FwsEntityChatTemplateTicketDevice] - 機器明細 Entity リスト。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_devices_by_revision(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )

    def get_ticket_planned_parts(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属する交換予定パーツ一覧を取得します。
        Description:
            DAO経由で ticket_planned_parts テーブルから指定キー・リビジョンの有効レコード（is_deleted = 0）の
            交換予定パーツ Entity リストを取得して返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart] - 交換予定パーツ Entity リスト。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_planned_parts_by_revision(
            ticket_number,
            prefecture,
            building_name,
            revision,
        )

    def get_ticket_r_spares(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        revision: int,
    ) -> list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare]:
        """
        Summary:
            指定された複合キーおよびリビジョンに属するR指定予備品一覧（互換品リスト内包）を取得します。
        Description:
            DAO経由で ticket_r_spares および ticket_r_spare_compats テーブルから指定キー・リビジョンの有効レコードを取得し、
            R指定予備品 Entity リストとして返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            revision: int - リビジョン番号。
        Returns:
            list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] - R指定予備品 Entity リスト。
        """
        return self._fws_database_access_chat_template_ticket_operation_obj.select_r_spares_by_revision(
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
        devices_data: list[dict[str, str]],
        planned_parts_data: list[dict[str, str]],
        r_spares_data: list[dict[str, Any]],
        onsite_spares_data: list[dict[str, str]],
        onsite_data: dict[str, Any],
    ) -> None:
        """
        Summary:
            左ペインのチケット基本情報および全関連子テーブルを一括保存（リビジョン一元化）します。
        Description:
            1. 入力データから左ペイン全体を集約した FwsEntityChatTemplateTicket を構築します。
            2. チケット操作DAOの save_ticket_snapshot を呼び出し、単一トランザクション内で
               tickets の登録/リビジョン更新および各子テーブルへの分解 INSERT を一括実行します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            description: str - チケット詳細テキスト本文。
            devices_data: list[dict[str, str]] - 機器明細データの辞書リスト。
            planned_parts_data: list[dict[str, str]] - 交換予定パーツデータの辞書リスト。
            r_spares_data: list[dict[str, Any]] - R指定予備品データの辞書リスト（[{"rm_number": str, "compats": list[str]}, ...]）。
            onsite_spares_data: list[dict[str, str]] - オンサイト報告予備品データの辞書リスト。
            onsite_data: dict[str, Any] - オンサイト報告保守員情報辞書（phone_number, affiliations）。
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
            )
            for item_number, device in enumerate(devices_data, start=0)
        ]

        planned_part_entities: list[
            fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart
        ] = [
            fws_entity_chat_template_ticket_planned_part.FwsEntityChatTemplateTicketPlannedPart(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=item_number,
                hostname=str(part.get("hostname", "")).strip(),
                part_name=str(part.get("part_name", "")).strip(),
                serial_number=str(part.get("serial_number", "")).strip(),
            )
            for item_number, part in enumerate(planned_parts_data, start=0)
        ]

        r_spare_entities: list[fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare] = [
            fws_entity_chat_template_ticket_r_spare.FwsEntityChatTemplateTicketRSpare(
                ticket_number=ticket_number,
                prefecture=prefecture,
                building_name=building_name,
                item_number=spare_idx,
                rm_number=str(spare.get("rm_number", "")).strip(),
                compats=[str(compat_rm).strip() for compat_rm in spare.get("compats", [])],
            )
            for spare_idx, spare in enumerate(r_spares_data, start=0)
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
            phone_number=str(onsite_data.get("phone_number", "")).strip(),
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
                planned_parts=planned_part_entities,
                r_spares=r_spare_entities,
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
            指定された複合キーの最新有効リビジョンに属する時系列タスク（チェックリスト内包）一覧を取得します。
        Description:
            DAO経由で ticket_timeline_tasks（sort_order に応じた並び順）および ticket_timeline_task_checklists テーブルから
            指定キーの最新有効リビジョンのデータを取得し、check_items を内包したタスク Entity リストとして返却します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            sort_order: str - 並び替え種別（デフォルト: TIMELINE_SORT_ORDER_CHRONOLOGICAL）。
        Returns:
            list[fws_entity_chat_template_ticket_timeline_task.FwsEntityChatTemplateTicketTimelineTask] - チェックリスト内包時系列タスクエンティティのリスト。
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
    ) -> dict[str, Any]:
        """
        Summary:
            新規時系列タスクおよびチェックリストレコードをDBに登録（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号およびそのリビジョンの最大 item_number を取得し、
            item_number = max + 1（初回は0）として check_items を内包したタスクエンティティを構築します。
            ordered_item_numbers と insert_after_item_number に基づき挿入位置を決定し、
            時系列操作DAOの insert_task_with_checklists により単一トランザクションで登録・display_order 更新を行います。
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
        Returns:
            dict[str, Any] - 登録された新規タスクおよびチェックリスト情報の辞書。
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

        templates: list[
            fws_entity_chat_template_task_checklist_template.FwsEntityChatTemplateTaskChecklistTemplate
        ] = self.get_checklist_templates(category_name, task_name)

        check_items: list[dict[str, Any]] = [
            {
                "checklist_template_id": tmpl.checklist_template_id,
                "task_template_id": task_template_id,
                "item_seq": tmpl.item_seq,
                "title": tmpl.title,
                "display_text": tmpl.display_text,
                "append_text": tmpl.append_text,
                "extra_builder": tmpl.extra_builder,
                "extra_data": tmpl.extra_data,
                "is_checked": False,
                "is_skip": False,
            }
            for tmpl in templates
        ]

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
            check_items=check_items,
            is_deleted=0,
        )

        new_order: list[int] = list(base_order)
        new_order.insert(insert_pos, new_item_number)
        self._fws_database_access_chat_template_timeline_operation_obj.insert_task_with_checklists(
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
            "check_items": check_items,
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
            最新リビジョンの単一時系列タスクおよびチェックリストを論理削除します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当 item_number のタスクおよびチェックリストレコードの is_deleted を 1 に更新します。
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

    def update_timeline_checklist_status(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        task_item_number: int,
        item_seq: int,
        is_checked: int,
    ) -> None:
        """
        Summary:
            最新リビジョンの単一チェック項目のチェック状態を即時更新（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当チェック項目の is_checked を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
            is_checked: int - チェック状態（1: ON、0: OFF）。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.update_checklist_status(
            ticket_number,
            prefecture,
            building_name,
            current_rev,
            task_item_number,
            item_seq,
            is_checked,
        )

    def update_timeline_checklist_skip_status(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        task_item_number: int,
        item_seq: int,
        is_skip: int,
    ) -> None:
        """
        Summary:
            最新リビジョンの単一チェック項目のスキップ状態を即時更新（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当チェック項目の is_skip を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
            is_skip: int - スキップ状態（1: ON、0: OFF）。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.update_checklist_skip_status(
            ticket_number,
            prefecture,
            building_name,
            current_rev,
            task_item_number,
            item_seq,
            is_skip,
        )

    def update_timeline_checklist_extra_data(
        self,
        ticket_number: str,
        prefecture: str,
        building_name: str,
        task_item_number: int,
        item_seq: int,
        extra_data: str,
    ) -> None:
        """
        Summary:
            最新リビジョンの単一チェック項目の補足UIデータ（JSON）を即時更新（オートセーブ）します。
        Description:
            チケットの最新有効リビジョン番号を取得し、該当チェック項目の extra_data を更新します。
        Args:
            ticket_number: str - チケット管理番号。
            prefecture: str - 都道府県。
            building_name: str - 物件名。
            task_item_number: int - 親タスク連番。
            item_seq: int - チェック項目連番。
            extra_data: str - 補足UI入力データ（JSON文字列）。
        Returns:
            None - 戻り値なし。
        """
        current_rev: int = self._get_current_revision(ticket_number, prefecture, building_name)
        self._fws_database_access_chat_template_timeline_operation_obj.update_checklist_extra_data(
            ticket_number=ticket_number,
            prefecture=prefecture,
            building_name=building_name,
            revision=current_rev,
            task_item_number=task_item_number,
            item_seq=item_seq,
            extra_data=extra_data,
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
            指定された複合キーのチケット（基本情報、詳細テキスト、機器明細、交換予定パーツ、R指定予備品、R指定予備品互換品、オンサイト報告予備品、オンサイト報告連絡先・所属・保守員、時系列タスク、チェックリスト）を論理削除します。
        Description:
            1. チケット操作DAOの logical_delete_ticket により tickets および左ペイン9子テーブルの全リビジョンを論理削除（is_deleted = 1）します。
            2. 時系列操作DAOの logical_delete_by_ticket により ticket_timeline_tasks および ticket_timeline_task_checklists の全リビジョンを論理削除（is_deleted = 1）します。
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
