"""
Summary:
    チャットテンプレートアプリのDescription取込画面Logicモジュール。
Description:
    Business層を呼び出してDescriptionテキストを解析し、構造化データおよび
    DB保存内容との項目単位差分比較結果を生成します。
    View / tkinter には依存しません。
Attachment:
    なし
Version:
    0.9.0.0
"""

#region imports
from fws_lib.general import fws_exception

from fws_apps.tkinter.fws_chat_template_v2.businesses.business import (
    fws_business_chat_template_description_import,
)
from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
#endregion

#region classes
class FwsLogicChatTemplateDescriptionImport:
    """
    Summary:
        Description取込処理を担うLogicクラス。
    Description:
        Business層への解析委譲と、DB保存レコードとの解析項目差分比較データの構築を行います。
    Example:
        fws_logic_chat_template_description_import_obj = FwsLogicChatTemplateDescriptionImport()
        # -> <FwsLogicChatTemplateDescriptionImport object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            Description取込Logicクラスを初期化し、Business層を生成します。
        Description:
            FwsBusinessChatTemplateDescriptionImport を内部で直接生成して保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_logic_chat_template_description_import_obj = FwsLogicChatTemplateDescriptionImport()
            # -> <FwsLogicChatTemplateDescriptionImport object>
        """
        self._fws_business_chat_template_description_import_obj: (
            fws_business_chat_template_description_import.FwsBusinessChatTemplateDescriptionImport
        ) = fws_business_chat_template_description_import.FwsBusinessChatTemplateDescriptionImport()
        """fws_business_chat_template_description_import.FwsBusinessChatTemplateDescriptionImport - Description解析Business"""
    #endregion

    #region Public Methods
    def import_description(
        self,
        raw_text: str,
    ) -> fws_types_chat_template.FwsDescriptionImportData:
        """
        Summary:
            生のDescriptionテキストを解析して構造化データを返却します。
        Description:
            Business層の parse_description へ処理を委譲します。
        Args:
            raw_text: str - 取込画面から入力された複数行テキスト。
        Returns:
            fws_types_chat_template.FwsDescriptionImportData - 解析済みの取込結果データ。
        Example:
            parsed_data = fws_logic_chat_template_description_import_obj.import_description(raw_text)
            print(parsed_data["ticket_number"])
            # -> TKT-20260101-00001
        """
        return self._fws_business_chat_template_description_import_obj.parse_description(raw_text)

    def build_db_parsed_data(
        self,
        db_record: fws_types_chat_template.FwsTicketRecord,
    ) -> fws_types_chat_template.FwsDescriptionImportData:
        """
        Summary:
            DB保存済みチケットレコードから比較元となる解析構造データを構築します。
        Description:
            db_record["description"] の再解析を試み、マーカー欠損等の FwsValidationError が
            発生した場合は機器・予備品・工程を空構造へフォールバックします。
            基本4項目と description 原文は常に DB 実保存値（db_record の値）を優先して上書きします。
        Args:
            db_record: fws_types_chat_template.FwsTicketRecord - DB保存済みのチケットレコード。
        Returns:
            fws_types_chat_template.FwsDescriptionImportData - 比較元の構造化データ。
        Example:
            db_parsed_data = fws_logic_chat_template_description_import_obj.build_db_parsed_data(
                db_record,
            )
            # -> <FwsDescriptionImportData dict>
        """
        try:
            db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
                self.import_description(db_record["description"])
            )
        except fws_exception.FwsValidationError:
            # 手動編集で開始/EOFマーカーが欠損したDBデータでも比較処理を継続するため空構造へ落とす
            db_parsed_data = {
                "ticket_number": "",
                "urgency": "",
                "description": "",
                "prefecture": "",
                "building_name": "",
                "devices": [],
                "spare": "",
                "work_title": "",
                "steps": [],
            }

        # description 内の旧表記より DB 上に保存されている手修正済みの実値を優先する
        db_parsed_data["ticket_number"] = db_record["ticket_number"]
        db_parsed_data["urgency"] = db_record["urgency"]
        db_parsed_data["prefecture"] = db_record["prefecture"]
        db_parsed_data["building_name"] = db_record["building_name"]
        db_parsed_data["description"] = db_record["description"]
        return db_parsed_data

    def build_diff_result(
        self,
        db_data: fws_types_chat_template.FwsDescriptionImportData,
        new_data: fws_types_chat_template.FwsDescriptionImportData,
    ) -> fws_types_chat_template.FwsDescriptionDiffResult:
        """
        Summary:
            DB保存データと今回解析データの4カテゴリ項目単位差分比較結果を生成します。
        Description:
            基本情報4項目（主キーのチケット番号は除外）・機器一覧（ホスト名突合＋パーツS/Nラベル突合）・予備品行・
            工程一覧（親番号・子番号突合）を比較し、各項目・親ノード・全体の判定ステータスを構築します。
        Args:
            db_data: fws_types_chat_template.FwsDescriptionImportData - DB保存側の解析構造データ。
            new_data: fws_types_chat_template.FwsDescriptionImportData - 今回解析側の構造データ。
        Returns:
            fws_types_chat_template.FwsDescriptionDiffResult - 4カテゴリ全体の差分比較結果。
        Example:
            diff_result = fws_logic_chat_template_description_import_obj.build_diff_result(
                db_data,
                new_data,
            )
            # -> <FwsDescriptionDiffResult dict>
        """
        basic_items: list[fws_types_chat_template.FwsDescriptionDiffItem] = (
            self._build_basic_diff_items(db_data, new_data)
        )
        basic_status: str = self._summarize_statuses([item["status"] for item in basic_items])

        devices: list[fws_types_chat_template.FwsDescriptionDiffDevice] = (
            self._build_device_diff_list(db_data["devices"], new_data["devices"])
        )
        devices_status: str = self._summarize_statuses([device["status"] for device in devices])

        spare_items: list[fws_types_chat_template.FwsDescriptionDiffItem] = (
            self._build_spare_diff_items(db_data["spare"], new_data["spare"])
        )
        spare_status: str = self._summarize_statuses([item["status"] for item in spare_items])

        steps: list[fws_types_chat_template.FwsDescriptionDiffStep] = (
            self._build_step_diff_list(db_data["steps"], new_data["steps"])
        )
        steps_status: str = self._summarize_statuses([step["row_status"] for step in steps])

        has_differences: bool = "相違あり" in (
            basic_status,
            devices_status,
            spare_status,
            steps_status,
        )
        return {
            "has_differences": has_differences,
            "basic_status": basic_status,
            "basic_items": basic_items,
            "devices_status": devices_status,
            "devices": devices,
            "spare_status": spare_status,
            "spare_items": spare_items,
            "steps_status": steps_status,
            "steps": steps,
        }
    #endregion

    #region Private Methods
    def _summarize_statuses(self, statuses: list[str]) -> str:
        """
        Summary:
            配下ステータス一覧から親カテゴリ・親ノードの集約ステータスを返します。
        Args:
            statuses: list[str] - 判定対象のステータス文字列リスト。
        Returns:
            str - 「一致」以外が1件でもあれば「相違あり」、すべて一致なら「一致」。
        """
        return "相違あり" if any(status != "一致" for status in statuses) else "一致"

    def _compare_pair_status(self, db_value: str, new_value: str) -> str:
        """
        Summary:
            2つの値を前後空白トリムして比較し、一致または変更を返します。
        Args:
            db_value: str - DB保存側の文字列値。
            new_value: str - 今回解析側の文字列値。
        Returns:
            str - 一致時は「一致」、相違時は「変更」。
        """
        return "一致" if db_value.strip() == new_value.strip() else "変更"

    def _build_basic_diff_items(
        self,
        db_data: fws_types_chat_template.FwsDescriptionImportData,
        new_data: fws_types_chat_template.FwsDescriptionImportData,
    ) -> list[fws_types_chat_template.FwsDescriptionDiffItem]:
        """
        Summary:
            基本情報4項目（緊急度・県域・ビル名・対応内容）の固定順差分リストを生成します。
        Args:
            db_data: fws_types_chat_template.FwsDescriptionImportData - DB保存側の解析構造データ。
            new_data: fws_types_chat_template.FwsDescriptionImportData - 今回解析側の構造データ。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffItem] - 基本情報4項目の差分リスト。
        """
        # 主キーである ticket_number はロック比較対象外のため除外する
        specs: tuple[tuple[str, str, str, str], ...] = (
            ("urgency", "緊急度", db_data["urgency"], new_data["urgency"]),
            ("prefecture", "県域", db_data["prefecture"], new_data["prefecture"]),
            ("building_name", "ビル名", db_data["building_name"], new_data["building_name"]),
            ("", "対応内容", db_data["work_title"], new_data["work_title"]),
        )
        return [
            {
                "field_key": field_key,
                "label": label,
                "db_value": db_value,
                "new_value": new_value,
                "status": self._compare_pair_status(db_value, new_value),
            }
            for field_key, label, db_value, new_value in specs
        ]

    def _build_device_diff_list(
        self,
        db_devices: list[fws_types_chat_template.FwsDescriptionDevice],
        new_devices: list[fws_types_chat_template.FwsDescriptionDevice],
    ) -> list[fws_types_chat_template.FwsDescriptionDiffDevice]:
        """
        Summary:
            ホスト名突合で機器一覧をペアリングし、機器単位の差分リストを生成します。
        Args:
            db_devices: list[fws_types_chat_template.FwsDescriptionDevice] - DB保存側の機器リスト。
            new_devices: list[fws_types_chat_template.FwsDescriptionDevice] - 今回解析側の機器リスト。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffDevice] - 機器単位の差分リスト。
        """
        used_db_indices: set[int] = set()
        results: list[fws_types_chat_template.FwsDescriptionDiffDevice] = []

        for new_dev in new_devices:
            new_host: str = new_dev["host_name"].strip()
            matched_idx: int | None = None
            for db_idx, db_dev in enumerate(db_devices):
                if db_idx in used_db_indices:
                    continue
                if db_dev["host_name"].strip() == new_host:
                    matched_idx = db_idx
                    break

            if matched_idx is not None:
                used_db_indices.add(matched_idx)
                results.append(self._build_paired_device_diff(db_devices[matched_idx], new_dev))
            else:
                results.append(self._build_single_side_device_diff(new_dev, is_added=True))

        for db_idx, db_dev in enumerate(db_devices):
            if db_idx not in used_db_indices:
                results.append(self._build_single_side_device_diff(db_dev, is_added=False))

        return results

    def _format_device_header(self, device_no: str, host_name: str) -> str:
        """
        Summary:
            機器親ノードの表示見出し文字列を生成します。
        Args:
            device_no: str - 機器番号。
            host_name: str - ホスト名。
        Returns:
            str - 表示見出し文字列。
        """
        host_label: str = host_name or "(ホスト名なし)"
        return f"{device_no} {host_label}" if device_no else host_label

    def _build_paired_device_diff(
        self,
        db_dev: fws_types_chat_template.FwsDescriptionDevice,
        new_dev: fws_types_chat_template.FwsDescriptionDevice,
    ) -> fws_types_chat_template.FwsDescriptionDiffDevice:
        """
        Summary:
            ペアリング済み機器1台分の属性およびパーツS/N差分を生成します。
        Args:
            db_dev: fws_types_chat_template.FwsDescriptionDevice - DB保存側の機器データ。
            new_dev: fws_types_chat_template.FwsDescriptionDevice - 今回解析側の機器データ。
        Returns:
            fws_types_chat_template.FwsDescriptionDiffDevice - 機器差分データ。
        """
        attr_specs: tuple[tuple[str, str, str, str], ...] = (
            ("", "ホスト名", db_dev["host_name"], new_dev["host_name"]),
            ("", "ラック番号", db_dev["rack_name"], new_dev["rack_name"]),
            ("", "機器種別", db_dev["device_type"], new_dev["device_type"]),
            ("", "機器名", db_dev["model_name"], new_dev["model_name"]),
            ("", "本体S/N", db_dev["serial_number"], new_dev["serial_number"]),
        )
        attributes: list[fws_types_chat_template.FwsDescriptionDiffItem] = [
            {
                "field_key": field_key,
                "label": label,
                "db_value": db_value,
                "new_value": new_value,
                "status": self._compare_pair_status(db_value, new_value),
            }
            for field_key, label, db_value, new_value in attr_specs
        ]
        part_serials: list[fws_types_chat_template.FwsDescriptionDiffItem] = (
            self._build_part_serial_diff_items(db_dev["part_serials"], new_dev["part_serials"])
        )
        parts_status: str = self._summarize_statuses([item["status"] for item in part_serials])
        all_statuses: list[str] = [item["status"] for item in attributes] + [
            item["status"] for item in part_serials
        ]
        return {
            "device_no": new_dev["device_no"],
            "header_label": self._format_device_header(new_dev["device_no"], new_dev["host_name"]),
            "status": self._summarize_statuses(all_statuses),
            "attributes": attributes,
            "parts_status": parts_status,
            "part_serials": part_serials,
        }

    def _build_single_side_device_diff(
        self,
        device: fws_types_chat_template.FwsDescriptionDevice,
        is_added: bool,
    ) -> fws_types_chat_template.FwsDescriptionDiffDevice:
        """
        Summary:
            片側のみに存在する機器（追加または削除）の差分データを生成します。
        Args:
            device: fws_types_chat_template.FwsDescriptionDevice - 対象機器データ。
            is_added: bool - 今回解析側のみなら True（追加）、DB側のみなら False（削除）。
        Returns:
            fws_types_chat_template.FwsDescriptionDiffDevice - 機器差分データ。
        """
        row_status: str = "追加" if is_added else "削除"
        attr_specs: tuple[tuple[str, str, str], ...] = (
            ("", "ホスト名", device["host_name"]),
            ("", "ラック番号", device["rack_name"]),
            ("", "機器種別", device["device_type"]),
            ("", "機器名", device["model_name"]),
            ("", "本体S/N", device["serial_number"]),
        )
        attributes: list[fws_types_chat_template.FwsDescriptionDiffItem] = [
            {
                "field_key": field_key,
                "label": label,
                "db_value": "" if is_added else value,
                "new_value": value if is_added else "",
                "status": row_status,
            }
            for field_key, label, value in attr_specs
        ]
        part_serials: list[fws_types_chat_template.FwsDescriptionDiffItem] = [
            {
                "field_key": "",
                "label": part["label"] or "パーツ",
                "db_value": "" if is_added else part["serial_number"],
                "new_value": part["serial_number"] if is_added else "",
                "status": row_status,
            }
            for part in device["part_serials"]
        ]
        parts_status: str = self._summarize_statuses([item["status"] for item in part_serials])
        return {
            "device_no": device["device_no"],
            "header_label": self._format_device_header(device["device_no"], device["host_name"]),
            "status": row_status,
            "attributes": attributes,
            "parts_status": parts_status,
            "part_serials": part_serials,
        }

    def _build_part_serial_diff_items(
        self,
        db_parts: list[fws_types_chat_template.FwsDescriptionPartSerial],
        new_parts: list[fws_types_chat_template.FwsDescriptionPartSerial],
    ) -> list[fws_types_chat_template.FwsDescriptionDiffItem]:
        """
        Summary:
            ラベル一致でパーツS/Nをペアリングし、差分項目リストを生成します。
        Args:
            db_parts: list[fws_types_chat_template.FwsDescriptionPartSerial] - DB保存側パーツS/N。
            new_parts: list[fws_types_chat_template.FwsDescriptionPartSerial] - 今回解析側パーツS/N。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffItem] - パーツS/Nの差分リスト。
        """
        used_db_indices: set[int] = set()
        results: list[fws_types_chat_template.FwsDescriptionDiffItem] = []

        for new_part in new_parts:
            new_label: str = new_part["label"].strip()
            matched_idx: int | None = None
            for db_idx, db_part in enumerate(db_parts):
                if db_idx in used_db_indices:
                    continue
                if db_part["label"].strip() == new_label:
                    matched_idx = db_idx
                    break

            display_label: str = new_part["label"] or "パーツ"
            if matched_idx is not None:
                used_db_indices.add(matched_idx)
                db_serial: str = db_parts[matched_idx]["serial_number"]
                new_serial: str = new_part["serial_number"]
                results.append(
                    {
                        "field_key": "",
                        "label": display_label,
                        "db_value": db_serial,
                        "new_value": new_serial,
                        "status": self._compare_pair_status(db_serial, new_serial),
                    }
                )
            else:
                results.append(
                    {
                        "field_key": "",
                        "label": display_label,
                        "db_value": "",
                        "new_value": new_part["serial_number"],
                        "status": "追加",
                    }
                )

        for db_idx, db_part in enumerate(db_parts):
            if db_idx not in used_db_indices:
                results.append(
                    {
                        "field_key": "",
                        "label": db_part["label"] or "パーツ",
                        "db_value": db_part["serial_number"],
                        "new_value": "",
                        "status": "削除",
                    }
                )

        return results

    def _build_spare_diff_items(
        self,
        db_spare: str,
        new_spare: str,
    ) -> list[fws_types_chat_template.FwsDescriptionDiffItem]:
        """
        Summary:
            予備品テキストを1始まり行番号で比較し、差分項目リストを生成します。
        Args:
            db_spare: str - DB保存側の予備品文字列。
            new_spare: str - 今回解析側の予備品文字列。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffItem] - 予備品行の差分リスト。
        """
        db_lines: list[str] = db_spare.splitlines()
        new_lines: list[str] = new_spare.splitlines()
        max_len: int = max(len(db_lines), len(new_lines))
        results: list[fws_types_chat_template.FwsDescriptionDiffItem] = []

        for idx in range(max_len):
            has_db: bool = idx < len(db_lines)
            has_new: bool = idx < len(new_lines)
            db_line: str = db_lines[idx] if has_db else ""
            new_line: str = new_lines[idx] if has_new else ""
            if has_db and has_new:
                status: str = self._compare_pair_status(db_line, new_line)
            elif has_new:
                status = "追加"
            else:
                status = "削除"
            results.append(
                {
                    "field_key": "",
                    "label": str(idx + 1),
                    "db_value": db_line,
                    "new_value": new_line,
                    "status": status,
                }
            )
        return results

    def _build_step_diff_list(
        self,
        db_steps: list[fws_types_chat_template.FwsDescriptionStep],
        new_steps: list[fws_types_chat_template.FwsDescriptionStep],
    ) -> list[fws_types_chat_template.FwsDescriptionDiffStep]:
        """
        Summary:
            親工程番号・子工程番号で突合し、工程一覧の差分リストを生成します。
        Args:
            db_steps: list[fws_types_chat_template.FwsDescriptionStep] - DB保存側の工程リスト。
            new_steps: list[fws_types_chat_template.FwsDescriptionStep] - 今回解析側の工程リスト。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffStep] - 工程一覧の差分リスト。
        """
        used_db_indices: set[int] = set()
        results: list[fws_types_chat_template.FwsDescriptionDiffStep] = []

        for idx, new_step in enumerate(new_steps, start=1):
            new_step_no: str = new_step["step_no"].strip()
            matched_idx: int | None = None
            for db_idx, db_step in enumerate(db_steps):
                if db_idx in used_db_indices:
                    continue
                if db_step["step_no"].strip() == new_step_no:
                    matched_idx = db_idx
                    break

            step_label: str = new_step["step_no"] or str(idx)
            if matched_idx is not None:
                used_db_indices.add(matched_idx)
                db_step_item: fws_types_chat_template.FwsDescriptionStep = db_steps[matched_idx]
                step_title_diff: str = self._compare_pair_status(
                    db_step_item["title"],
                    new_step["title"],
                )
                sub_steps: list[fws_types_chat_template.FwsDescriptionDiffItem] = (
                    self._build_sub_step_diff_items(
                        db_step_item["sub_steps"],
                        new_step["sub_steps"],
                    )
                )
                if step_title_diff == "変更":
                    row_status: str = "変更"
                elif any(sub["status"] != "一致" for sub in sub_steps):
                    row_status = "相違あり"
                else:
                    row_status = "一致"
                results.append(
                    {
                        "step_no": step_label,
                        "db_title": db_step_item["title"],
                        "new_title": new_step["title"],
                        "row_status": row_status,
                        "sub_steps": sub_steps,
                    }
                )
            else:
                added_subs: list[fws_types_chat_template.FwsDescriptionDiffItem] = [
                    {
                        "field_key": "",
                        "label": sub["sub_no"],
                        "db_value": "",
                        "new_value": sub["title"],
                        "status": "追加",
                    }
                    for sub in new_step["sub_steps"]
                ]
                results.append(
                    {
                        "step_no": step_label,
                        "db_title": "",
                        "new_title": new_step["title"],
                        "row_status": "追加",
                        "sub_steps": added_subs,
                    }
                )

        for db_idx, db_step in enumerate(db_steps):
            if db_idx not in used_db_indices:
                deleted_subs: list[fws_types_chat_template.FwsDescriptionDiffItem] = [
                    {
                        "field_key": "",
                        "label": sub["sub_no"],
                        "db_value": sub["title"],
                        "new_value": "",
                        "status": "削除",
                    }
                    for sub in db_step["sub_steps"]
                ]
                results.append(
                    {
                        "step_no": db_step["step_no"] or str(db_idx + 1),
                        "db_title": db_step["title"],
                        "new_title": "",
                        "row_status": "削除",
                        "sub_steps": deleted_subs,
                    }
                )

        return results

    def _build_sub_step_diff_items(
        self,
        db_sub_steps: list[fws_types_chat_template.FwsDescriptionSubStep],
        new_sub_steps: list[fws_types_chat_template.FwsDescriptionSubStep],
    ) -> list[fws_types_chat_template.FwsDescriptionDiffItem]:
        """
        Summary:
            子工程番号一致で子工程をペアリングし、差分項目リストを生成します。
        Args:
            db_sub_steps: list[fws_types_chat_template.FwsDescriptionSubStep] - DB保存側の子工程リスト。
            new_sub_steps: list[fws_types_chat_template.FwsDescriptionSubStep] - 今回解析側の子工程リスト。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffItem] - 子工程の差分リスト。
        """
        used_db_indices: set[int] = set()
        results: list[fws_types_chat_template.FwsDescriptionDiffItem] = []

        for new_sub in new_sub_steps:
            new_sub_no: str = new_sub["sub_no"].strip()
            matched_idx: int | None = None
            for db_idx, db_sub in enumerate(db_sub_steps):
                if db_idx in used_db_indices:
                    continue
                if db_sub["sub_no"].strip() == new_sub_no:
                    matched_idx = db_idx
                    break

            if matched_idx is not None:
                used_db_indices.add(matched_idx)
                db_title: str = db_sub_steps[matched_idx]["title"]
                new_title: str = new_sub["title"]
                results.append(
                    {
                        "field_key": "",
                        "label": new_sub["sub_no"],
                        "db_value": db_title,
                        "new_value": new_title,
                        "status": self._compare_pair_status(db_title, new_title),
                    }
                )
            else:
                results.append(
                    {
                        "field_key": "",
                        "label": new_sub["sub_no"],
                        "db_value": "",
                        "new_value": new_sub["title"],
                        "status": "追加",
                    }
                )

        for db_idx, db_sub in enumerate(db_sub_steps):
            if db_idx not in used_db_indices:
                results.append(
                    {
                        "field_key": "",
                        "label": db_sub["sub_no"],
                        "db_value": db_sub["title"],
                        "new_value": "",
                        "status": "削除",
                    }
                )

        return results
    #endregion
#endregion
