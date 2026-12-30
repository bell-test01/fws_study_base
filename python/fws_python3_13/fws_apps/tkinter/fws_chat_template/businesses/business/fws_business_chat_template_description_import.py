"""
Summary:
    Descriptionテキストの抽出・項目分割・差分比較・機器変換を行うBusinessモジュール。
Description:
    共通マスタ（master_code_value）の設定値を用いて正規表現を使わずに先頭ブロックを抽出し、
    チケット番号・緊急度・基本項目・丸数字紐づけの機器一覧・複数行予備品・
    対応内容の親子工程構造へ分割します。
    あわせて、DB保存データとの項目単位差分比較およびチケット機器明細形式への変換を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from fws_lib.general import fws_common_master

from fws_apps.tkinter.fws_chat_template.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region constants
_CIRCLED_NUMBERS: str = "⓪①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
"""str - 親工程・子工程判定に用いる丸数字文字集合"""

_DEVICE_CIRCLED_NUMBERS: str = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
"""str - 機器番号紐づけに用いる丸数字文字集合（⓪は工程用のため除外）"""

_ASCII_AND_FULLWIDTH_DIGITS: str = "0123456789０１２３４５６７８９"
"""str - 工程番号判定に用いる半角・全角数字文字集合"""

_HYPHEN_CHARS: str = "-－"
"""str - 子工程番号区切りに用いる半角・全角ハイフン文字集合"""

_DOT_CHARS: str = ".．"
"""str - 親工程番号区切りに用いる半角・全角ドット文字集合"""

_COLON_CHARS: str = ":："
"""str - ラベル項目区切りに用いる半角・全角コロン文字集合"""

# 【保守ポイント】新しい「■項目」を追加する際は以下を同期更新する:
#   1. この _KNOWN_FIELD_LABELS（＋必要なら _parse_body_and_steps の表記揺れ正規化）
#   2. fws_types_chat_template.py の FwsDescriptionImportData / FwsDescriptionDevice
#   3. このクラスの parse_description（返却辞書）または _build_devices（機器項目の場合）
#   4. 画面側の表示仕様
_KNOWN_FIELD_LABELS: tuple[str, ...] = (
    "県域",
    "ビル名",
    "ラック番号",
    "ホスト名",
    "機器種別",
    "機器名",
    "S/N",
    "予備品",
)
"""tuple[str, ...] - 複数行収集対象の既知 ■ラベル名一覧（対応内容を除く）"""
#endregion

#region classes
class FwsBusinessChatTemplateDescriptionImport:
    """
    Summary:
        Description取込・分割・差分比較処理を担うBusinessクラス。
    Description:
        正規表現を使用せず、固定文字列検索と先頭文字走査でチケット番号・緊急度・基本項目・
        丸数字紐づけの機器情報リスト・複数行予備品・対応内容の親子工程ツリーを抽出し、
        DB保存内容との項目単位差分比較およびチケット機器データへの変換を行います。
    Example:
        fws_business_chat_template_description_import_obj = FwsBusinessChatTemplateDescriptionImport()
        # -> <FwsBusinessChatTemplateDescriptionImport object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            Description取込Businessクラスを初期化します。
        Description:
            保持する内部状態はないため、初期化のみ行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_chat_template_description_import_obj = FwsBusinessChatTemplateDescriptionImport()
            # -> <FwsBusinessChatTemplateDescriptionImport object>
        """
        pass
    #endregion

    #region Public Methods
    def parse_description(
        self,
        raw_text: str,
    ) -> fws_types_chat_template.FwsDescriptionImportData:
        """
        Summary:
            生のDescriptionテキストから先頭ブロックを抽出し、構造化データへ分割します。
        Description:
            共通マスタの GC0001（Description取込設定）を取得し、
            ブロック切り出し・本文解析・機器紐づけの順に処理して返却します。
        Args:
            raw_text: str - 取込画面から渡された生の複数行テキスト。
        Returns:
            fws_types_chat_template.FwsDescriptionImportData - 解析済みの取込結果データ。
        Raises:
            ValueError: 開始文字列または終了文字列が見つからない場合。
        Example:
            parsed_data = fws_business_chat_template_description_import_obj.parse_description(raw_text)
            print(parsed_data["ticket_number"])
            # -> TKT-20260101-00001
        """
        # [STEP 1] 共通マスタ（GC0001 / C0001〜C0004）から抽出マーカー設定を取得
        ticket_prefix: str = fws_common_master.get_code_value(
            fws_const_chat_template.CODE_GROUP_DESCRIPTION_IMPORT,
            fws_const_chat_template.CODE_ID_TICKET_PREFIX,
        )
        ticket_length: int = fws_common_master.get_code_value(
            fws_const_chat_template.CODE_GROUP_DESCRIPTION_IMPORT,
            fws_const_chat_template.CODE_ID_TICKET_LENGTH,
        )
        start_marker: str = fws_common_master.get_code_value(
            fws_const_chat_template.CODE_GROUP_DESCRIPTION_IMPORT,
            fws_const_chat_template.CODE_ID_START_MARKER,
        )
        eof_marker: str = fws_common_master.get_code_value(
            fws_const_chat_template.CODE_GROUP_DESCRIPTION_IMPORT,
            fws_const_chat_template.CODE_ID_EOF_MARKER,
        )

        # [STEP 2] 先頭ブロック・チケット番号・緊急度の抽出
        ticket_number, urgency, description = self._extract_header_and_block(
            raw_text,
            ticket_prefix,
            ticket_length,
            start_marker,
            eof_marker,
        )

        # [STEP 3] 本文の ■ラベル別収集・対応内容タイトル・親子工程の解析
        field_lines, work_title, steps = self._parse_body_and_steps(description)

        # [STEP 4] 機器関連6項目の丸数字紐づけ・S/N分離
        devices: list[fws_types_chat_template.FwsDescriptionDevice] = self._build_devices(
            field_lines,
        )

        # [STEP 5] 取込結果データの組み立て・返却
        return {
            "ticket_number": ticket_number,
            "urgency": urgency,
            "description": description,
            "prefecture": " ".join(field_lines["県域"]),
            "building_name": " ".join(field_lines["ビル名"]),
            "devices": devices,
            "spare": "\n".join(field_lines["予備品"]),
            "work_title": work_title,
            "steps": steps,
        }

    def build_db_parsed_data(
        self,
        db_record: fws_types_chat_template.FwsTicketRecord,
    ) -> fws_types_chat_template.FwsDescriptionImportData:
        """
        Summary:
            DB保存済みチケットレコードから比較元となる解析構造データを構築します。
        Description:
            db_record["description"] の再解析を試み、マーカー欠損等の ValueError が
            発生した場合は機器・予備品・工程を空構造へフォールバックします。
            基本4項目と description 原文は常に DB 実保存値（db_record の値）を優先して上書きします。
        Args:
            db_record: fws_types_chat_template.FwsTicketRecord - DB保存済みのチケットレコード。
        Returns:
            fws_types_chat_template.FwsDescriptionImportData - 比較元の構造化データ。
        Example:
            db_parsed_data = fws_business_chat_template_description_import_obj.build_db_parsed_data(
                db_record,
            )
            # -> <FwsDescriptionImportData dict>
        """
        try:
            db_parsed_data: fws_types_chat_template.FwsDescriptionImportData = (
                self.parse_description(db_record["description"])
            )
        except ValueError:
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
            diff_result = fws_business_chat_template_description_import_obj.build_diff_result(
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

    def has_description_differences(
        self,
        left_description: str,
        right_description: str,
    ) -> bool:
        """
        Summary:
            2つのDescription文字列間に実質的な差分があるかを判定します。
        Description:
            改行コード（CRLF / CR）を LF に正規化した上で文字列比較を行います。
        Args:
            left_description: str - 比較元Description文字列。
            right_description: str - 比較先Description文字列。
        Returns:
            bool - 差分が存在する場合は True、一致する場合は False。
        Example:
            has_diff = (
                fws_business_chat_template_description_import_obj
                .has_description_differences("a\r\nb", "a\nb")
            )
            # -> False
        """
        normalized_left: str = left_description.replace("\r\n", "\n").replace("\r", "\n")
        normalized_right: str = right_description.replace("\r\n", "\n").replace("\r", "\n")
        return normalized_left != normalized_right

    def convert_parsed_devices_to_ticket_devices(
        self,
        parsed_devices: list[fws_types_chat_template.FwsDescriptionDevice],
    ) -> list[fws_types_chat_template.FwsTicketDeviceData]:
        """
        Summary:
            Description解析済み機器リストをチケット機器明細形式へ変換します。
        Description:
            機器基本情報を転写し、パーツS/Nが存在する場合は planned_parts 要素へ変換します。
        Args:
            parsed_devices: list[fws_types_chat_template.FwsDescriptionDevice] - 解析済み機器リスト。
        Returns:
            list[fws_types_chat_template.FwsTicketDeviceData] - チケット機器明細リスト。
        Example:
            ticket_devices = (
                fws_business_chat_template_description_import_obj
                .convert_parsed_devices_to_ticket_devices(parsed_data["devices"])
            )
            # -> [{'rack_name': ..., 'hostname': ..., 'planned_parts': [...]}]
        """
        ticket_devices: list[fws_types_chat_template.FwsTicketDeviceData] = []
        for device in parsed_devices:
            planned_parts: list[fws_types_chat_template.FwsTicketPlannedPartData] = [
                {
                    "part_name": part["label"],
                    "serial_number": part["serial_number"],
                    "manual_file_name": "",
                    "r_spares": [],
                }
                for part in device["part_serials"]
            ]
            ticket_devices.append(
                {
                    "rack_name": device["rack_name"],
                    "hostname": device["host_name"],
                    "model_name": device["model_name"],
                    "serial_number": device["serial_number"],
                    "planned_parts": planned_parts,
                }
            )
        return ticket_devices
    #endregion

    #region Private Methods
    def _extract_header_and_block(
        self,
        raw_text: str,
        ticket_prefix: str,
        ticket_length: int,
        start_marker: str,
        eof_marker: str,
    ) -> tuple[str, str, str]:
        """
        Summary:
            先頭1ブロックの切り出し、チケット番号抽出、緊急度検出を一括で行います。
        Description:
            ①改行正規化と開始〜EOF切り出し、②チケット番号抽出、
            ③Description本文外からの緊急度抽出（大文字小文字無視・単語境界判定）を実行します。
        Args:
            raw_text: str - 生の入力テキスト。
            ticket_prefix: str - チケット番号開始文字列。
            ticket_length: int - チケット番号抽出文字数。
            start_marker: str - 取込開始文字列。
            eof_marker: str - 取込終了文字列（EOF）。
        Returns:
            tuple[str, str, str] - (チケット番号, 緊急度, 抽出Description原文ブロック)。
        Raises:
            ValueError: 開始文字列または終了文字列が見つからない場合。
        """
        # ① 改行正規化と開始〜EOF切り出し（複数ブロック貼付時も最初のEOF行で打ち切る）
        lines: list[str] = raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

        start_idx: int = -1
        for idx, line in enumerate(lines):
            if start_marker in line:
                start_idx = idx
                break
        if start_idx < 0:
            raise ValueError(f"取込開始文字列 '{start_marker}' が見つかりません。")

        eof_idx: int = -1
        for idx in range(start_idx, len(lines)):
            if eof_marker in lines[idx]:
                eof_idx = idx
                break
        if eof_idx < 0:
            raise ValueError(f"取込終了文字列 '{eof_marker}' が見つかりません。")

        description: str = "\n".join(lines[start_idx : eof_idx + 1])

        # ② チケット番号抽出（EOF行以前の最初の一致箇所から固定長で切り出す）
        ticket_number: str = ""
        for line in lines[: eof_idx + 1]:
            if ticket_prefix in line:
                pos: int = line.find(ticket_prefix)
                ticket_number = line[pos : pos + ticket_length]
                break

        # ③ 緊急度抽出（Description本文除外・開始前→EOF後・大文字小文字無視・ASCII英数字の単語境界判定）
        urgency: str = ""
        for candidate_lines in (lines[:start_idx], lines[eof_idx + 1 :]):
            for line in candidate_lines:
                lowered_line: str = line.lower()
                best_pos: int = len(lowered_line)
                best_urgency: str = ""
                for urgency_level in fws_const_chat_template.URGENCY_LEVELS:
                    target: str = urgency_level.lower()
                    search_start: int = 0
                    while True:
                        pos = lowered_line.find(target, search_start)
                        if pos < 0:
                            break
                        end_pos: int = pos + len(target)
                        is_left_boundary: bool = pos == 0 or not (
                            lowered_line[pos - 1].isascii() and lowered_line[pos - 1].isalnum()
                        )
                        is_right_boundary: bool = end_pos == len(lowered_line) or not (
                            lowered_line[end_pos].isascii() and lowered_line[end_pos].isalnum()
                        )
                        if is_left_boundary and is_right_boundary:
                            if pos < best_pos:
                                best_pos = pos
                                best_urgency = urgency_level
                            break
                        search_start = pos + 1
                if best_urgency:
                    urgency = best_urgency
                    break
            if urgency:
                break

        return (ticket_number, urgency, description)

    def _parse_body_and_steps(
        self,
        description: str,
    ) -> tuple[dict[str, list[str]], str, list[fws_types_chat_template.FwsDescriptionStep]]:
        """
        Summary:
            抽出済み本文から ■ラベル別の複数行、対応内容タイトル、親子工程リストを解析します。
        Description:
            先頭開始行と末尾EOF行を除いた本文を走査し、既知 ■ラベル行の複数行収集と
            ■対応内容（コロン有無両対応）配下のタイトル・親子工程分割を行います。
        Args:
            description: str - 抽出済みDescription原文ブロック。
        Returns:
            tuple - (ラベル別行リスト辞書, 対応内容タイトル, 親子工程リスト)。
        """
        field_lines: dict[str, list[str]] = {label: [] for label in _KNOWN_FIELD_LABELS}
        work_title_lines: list[str] = []
        steps: list[fws_types_chat_template.FwsDescriptionStep] = []
        current_field: str = ""
        in_work_content: bool = False

        for line in description.split("\n")[1:-1]:
            stripped: str = line.strip()

            # ① ■ラベル:値 行の判定と表記揺れ正規化（Ｓ／Ｎ → S/N）
            if stripped.startswith("■"):
                body: str = stripped[1:]
                colon_idx: int = -1
                for idx, ch in enumerate(body):
                    if ch in _COLON_CHARS:
                        colon_idx = idx
                        break
                if colon_idx >= 0:
                    raw_label: str = body[:colon_idx].strip()
                    value: str = body[colon_idx + 1 :].strip()
                    normalized_label: str = (
                        raw_label.replace("Ｓ", "S")
                        .replace("ｓ", "s")
                        .replace("Ｎ", "N")
                        .replace("ｎ", "n")
                        .replace("／", "/")
                        .upper()
                    )
                    canonical_label: str = "S/N" if normalized_label == "S/N" else raw_label
                    if canonical_label == "対応内容":
                        work_title_lines = [value] if value else []
                        current_field = ""
                        in_work_content = True
                    elif canonical_label in field_lines:
                        current_field = canonical_label
                        in_work_content = False
                        if value:
                            field_lines[canonical_label].append(value)
                    else:
                        # 未知の ■ラベル出現時は直前項目の収集を終了する
                        current_field = ""
                        in_work_content = False
                    continue

            # ② コロン無し ■対応内容 見出し・空行スキップ・通常ラベル行の収集
            if stripped == "■対応内容":
                work_title_lines = []
                current_field = ""
                in_work_content = True
                continue

            if stripped == "":
                continue

            if not in_work_content:
                if current_field:
                    field_lines[current_field].append(stripped)
                continue

            # ③ 対応内容ブロック内の子工程（①-1/2-1 先行判定）・親工程（⓪〜⑳/1.）・対応内容タイトル複数行収集
            idx = 0
            if stripped[0] in _CIRCLED_NUMBERS:
                idx = 1
            else:
                while idx < len(stripped) and stripped[idx] in _ASCII_AND_FULLWIDTH_DIGITS:
                    idx += 1
            if idx > 0 and idx < len(stripped) and stripped[idx] in _HYPHEN_CHARS:
                sub_digit_start: int = idx + 1
                sub_end: int = sub_digit_start
                while sub_end < len(stripped) and stripped[sub_end] in _ASCII_AND_FULLWIDTH_DIGITS:
                    sub_end += 1
                if sub_end > sub_digit_start:
                    if not steps:
                        steps.append({"step_no": "", "title": "", "sub_steps": []})
                    steps[-1]["sub_steps"].append(
                        {"sub_no": stripped[:sub_end], "title": stripped[sub_end:].strip()}
                    )
                    continue

            if stripped[0] in _CIRCLED_NUMBERS:
                steps.append({"step_no": stripped[0], "title": stripped[1:].strip(), "sub_steps": []})
                continue
            parent_idx: int = 0
            while parent_idx < len(stripped) and stripped[parent_idx] in _ASCII_AND_FULLWIDTH_DIGITS:
                parent_idx += 1
            if parent_idx > 0 and parent_idx < len(stripped) and stripped[parent_idx] in _DOT_CHARS:
                parent_end: int = parent_idx + 1
                steps.append(
                    {
                        "step_no": stripped[:parent_end],
                        "title": stripped[parent_end:].strip(),
                        "sub_steps": [],
                    }
                )
                continue

            # 最初の工程行が現れる直前までの非空行はすべて対応内容タイトルとして半角スペース連結する
            if not steps:
                work_title_lines.append(stripped)

        return (field_lines, " ".join(work_title_lines), steps)

    def _split_circled_entries(
        self,
        text: str,
    ) -> tuple[str, list[tuple[list[str], str]]]:
        """
        Summary:
            文字列内の機器用丸数字を境界として、前置き文字列と (丸数字群, 値) リストへ分割します。
        Description:
            機器4項目（ラック番号・ホスト名・機器種別・機器名）と S/N 解析の両方で使う共通ヘルパーです。
            丸数字が無い場合は (text.strip(), []) を返却します。
        Args:
            text: str - 分割対象の文字列。
        Returns:
            tuple[str, list[tuple[list[str], str]]] - (先頭丸数字前の文字列, [(丸数字リスト, 値), ...])。
        """
        positions: list[int] = [
            idx for idx, ch in enumerate(text) if ch in _DEVICE_CIRCLED_NUMBERS
        ]
        if not positions:
            return (text.strip(), [])

        prefix: str = text[: positions[0]].strip()
        entries: list[tuple[list[str], str]] = []
        pending_nums: list[str] = []

        # 連続丸数字は直後の非空値へまとめて共有する
        for pos_idx, pos in enumerate(positions):
            next_pos: int = positions[pos_idx + 1] if pos_idx + 1 < len(positions) else len(text)
            value: str = text[pos + 1 : next_pos].strip()
            pending_nums.append(text[pos])
            if value:
                entries.append((pending_nums, value))
                pending_nums = []

        if pending_nums:
            entries.append((pending_nums, ""))

        return (prefix, entries)

    def _parse_serial_lines(
        self,
        lines: list[str],
    ) -> tuple[
        dict[str, str],
        str,
        dict[str, list[fws_types_chat_template.FwsDescriptionPartSerial]],
        list[fws_types_chat_template.FwsDescriptionPartSerial],
    ]:
        """
        Summary:
            ■S/N 配下の複数行を本体S/N と種別付きパーツS/N 一覧へ分離して解析します。
        Description:
            current_label が空文字または「本体」を含む場合は本体S/N、それ以外はパーツS/N として振り分けます。
        Args:
            lines: list[str] - ■S/N 配下で収集した非空行リスト。
        Returns:
            tuple - (本体マップ, 本体共通値, パーツマップ, パーツ共通リスト)。
        """
        current_label: str = ""
        body_map: dict[str, str] = {}
        part_map: dict[str, list[fws_types_chat_template.FwsDescriptionPartSerial]] = {}
        body_common: list[str] = []
        part_common: list[fws_types_chat_template.FwsDescriptionPartSerial] = []

        for line in lines:
            prefix, entries = self._split_circled_entries(line)

            if entries:
                if prefix:
                    current_label = prefix.strip().rstrip(":：").strip()
                last_idx: int = len(entries) - 1
                for entry_idx, (nums, raw_segment) in enumerate(entries):
                    if entry_idx == last_idx:
                        value: str = raw_segment
                        next_label: str = ""
                    else:
                        tokens: list[str] = raw_segment.split()
                        if not tokens:
                            value, next_label = ("", "")
                        elif tokens[-1] in _COLON_CHARS and len(tokens) >= 2:
                            value = " ".join(tokens[:-2])
                            next_label = tokens[-2].strip().rstrip(":：").strip()
                        elif tokens[-1][-1] in _COLON_CHARS:
                            value = " ".join(tokens[:-1])
                            next_label = tokens[-1].strip().rstrip(":：").strip()
                        elif len(tokens) == 1:
                            value, next_label = (tokens[0], "")
                        elif (
                            tokens[-2] in ("/", "／", ",")
                            or tokens[-2].endswith(("/", "／", ","))
                            or tokens[-1].startswith(("/", "／", ","))
                        ):
                            value, next_label = (" ".join(tokens), "")
                        else:
                            value = " ".join(tokens[:-1])
                            next_label = tokens[-1].strip().rstrip(":：").strip()

                    is_body: bool = current_label == "" or "本体" in current_label
                    for num in nums:
                        if is_body:
                            if num not in body_map:
                                body_map[num] = value
                            elif value:
                                body_map[num] = f"{body_map[num]}, {value}" if body_map[num] else value
                        else:
                            # 空値でも番号を part_map に登録し、機器一覧の番号和集合から漏れないようにする
                            part_list: list[fws_types_chat_template.FwsDescriptionPartSerial] = (
                                part_map.setdefault(num, [])
                            )
                            if value:
                                part_list.append(
                                    {"label": current_label, "serial_number": value}
                                )

                    if next_label:
                        current_label = next_label
                continue

            tokens = line.split()
            colon_positions: list[int] = [
                idx for idx, tok in enumerate(tokens) if any(ch in _COLON_CHARS for ch in tok)
            ]
            if len(colon_positions) >= 2:
                for pos_idx, col_pos in enumerate(colon_positions):
                    tok: str = tokens[col_pos]
                    next_col_pos: int = (
                        colon_positions[pos_idx + 1]
                        if pos_idx + 1 < len(colon_positions)
                        else len(tokens)
                    )
                    if tok in _COLON_CHARS:
                        raw_label: str = tokens[col_pos - 1] if col_pos > 0 else ""
                        value_tokens: list[str] = tokens[col_pos + 1 : next_col_pos]
                    else:
                        tok_colon_idx: int = -1
                        for idx, ch in enumerate(tok):
                            if ch in _COLON_CHARS:
                                tok_colon_idx = idx
                                break
                        raw_label = tok[:tok_colon_idx]
                        first_val: str = tok[tok_colon_idx + 1 :]
                        value_tokens = (
                            ([first_val] if first_val else [])
                            + tokens[col_pos + 1 : next_col_pos]
                        )

                    if (
                        pos_idx + 1 < len(colon_positions)
                        and tokens[next_col_pos] in _COLON_CHARS
                        and value_tokens
                    ):
                        value_tokens = value_tokens[:-1]

                    if raw_label:
                        current_label = raw_label.strip().rstrip(":：").strip()
                    pair_value: str = " ".join(value_tokens).strip()
                    if pair_value:
                        if current_label == "" or "本体" in current_label:
                            body_common.append(pair_value)
                        else:
                            part_common.append(
                                {"label": current_label, "serial_number": pair_value}
                            )
                continue

            if len(colon_positions) == 1:
                colon_idx: int = -1
                for idx, ch in enumerate(line):
                    if ch in _COLON_CHARS:
                        colon_idx = idx
                        break
                current_label = line[:colon_idx].strip().rstrip(":：").strip()
                right: str = line[colon_idx + 1 :].strip()
                if right:
                    if current_label == "" or "本体" in current_label:
                        body_common.append(right)
                    else:
                        part_common.append({"label": current_label, "serial_number": right})
                continue

            if "シリアル" in line or "s/n" in line.lower():
                current_label = line.strip().rstrip(":：").strip()
                continue

            if prefix:
                if current_label == "" or "本体" in current_label:
                    body_common.append(prefix)
                else:
                    part_common.append({"label": current_label, "serial_number": prefix})

        return (body_map, ", ".join(body_common), part_map, part_common)

    def _build_devices(
        self,
        field_lines: dict[str, list[str]],
    ) -> list[fws_types_chat_template.FwsDescriptionDevice]:
        """
        Summary:
            収集済み機器関連6項目から丸数字紐づけ済みの機器情報リストを構築します。
        Description:
            機器4項目（ラック番号・ホスト名・機器種別・機器名）を番号別マップ／共通値へ変換し、
            S/N 解析結果と合わせて _DEVICE_CIRCLED_NUMBERS 順に機器リストへ組み立てます。
        Args:
            field_lines: dict[str, list[str]] - ラベル別に収集した非空行リスト辞書。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDevice] - 機器情報リスト。
        """
        parsed_fields: dict[str, tuple[dict[str, str], str]] = {}
        for label in ("ラック番号", "ホスト名", "機器種別", "機器名"):
            prefix, entries = self._split_circled_entries(" ".join(field_lines[label]))
            if not entries:
                parsed_fields[label] = ({}, prefix)
                continue
            field_map: dict[str, str] = {}
            for nums, value in entries:
                for num in nums:
                    if num not in field_map:
                        field_map[num] = value
                    elif value:
                        field_map[num] = f"{field_map[num]} {value}" if field_map[num] else value
            parsed_fields[label] = (field_map, "")

        rack_map, rack_common = parsed_fields["ラック番号"]
        host_map, host_common = parsed_fields["ホスト名"]
        type_map, type_common = parsed_fields["機器種別"]
        model_map, model_common = parsed_fields["機器名"]
        body_map, body_common, part_map, part_common = self._parse_serial_lines(field_lines["S/N"])

        all_nums: set[str] = (
            set(rack_map)
            | set(host_map)
            | set(type_map)
            | set(model_map)
            | set(body_map)
            | set(part_map)
        )
        if not all_nums:
            if any(
                (
                    rack_common,
                    host_common,
                    type_common,
                    model_common,
                    body_common,
                    bool(part_common),
                )
            ):
                return [
                    {
                        "device_no": "",
                        "rack_name": rack_common,
                        "host_name": host_common,
                        "device_type": type_common,
                        "model_name": model_common,
                        "serial_number": body_common,
                        "part_serials": list(part_common),
                    }
                ]
            return []

        devices: list[fws_types_chat_template.FwsDescriptionDevice] = []
        for num in _DEVICE_CIRCLED_NUMBERS:
            if num not in all_nums:
                continue
            devices.append(
                {
                    "device_no": num,
                    "rack_name": rack_map.get(num, "") if rack_map else rack_common,
                    "host_name": host_map.get(num, "") if host_map else host_common,
                    "device_type": type_map.get(num, "") if type_map else type_common,
                    "model_name": model_map.get(num, "") if model_map else model_common,
                    "serial_number": body_map.get(num, "") if body_map else body_common,
                    "part_serials": list(part_map.get(num, [])) if part_map else list(part_common),
                }
            )
        return devices

    def _summarize_statuses(self, statuses: list[str]) -> str:
        """
        Summary:
            配下ステータス一覧から親カテゴリ・親ノードの集約ステータスを返します。
        Description:
            「一致」以外が1件でもあれば「相違あり」、すべて一致なら「一致」を返却します。
        Args:
            statuses: list[str] - 判定対象のステータス文字列リスト。
        Returns:
            str - 集約ステータス文字列。
        """
        return "相違あり" if any(status != "一致" for status in statuses) else "一致"

    def _compare_pair_status(self, db_value: str, new_value: str) -> str:
        """
        Summary:
            2つの値を前後空白トリムして比較し、一致または変更を返します。
        Description:
            トリム後文字列が同一であれば「一致」、異なれば「変更」を返却します。
        Args:
            db_value: str - DB保存側の文字列値。
            new_value: str - 今回解析側の文字列値。
        Returns:
            str - 判定ステータス文字列。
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
        Description:
            主キーであるチケット番号は比較対象外として4項目分の差分アイテムを作成します。
        Args:
            db_data: fws_types_chat_template.FwsDescriptionImportData - DB保存側の解析構造データ。
            new_data: fws_types_chat_template.FwsDescriptionImportData - 今回解析側の構造データ。
        Returns:
            list[fws_types_chat_template.FwsDescriptionDiffItem] - 基本情報4項目の差分リスト。
        """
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
        Description:
            今回側・DB側の機器をホスト名一致で対応付け、追加・削除・変更を判定します。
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
        Description:
            機器番号とホスト名（空時は代替文字列）を連結して返却します。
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
        Description:
            基本5属性とパーツS/Nの比較結果を集約して機器差分辞書を返却します。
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
        Description:
            is_added に応じて追加・削除の差分アイテムを組み立てます。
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
        Description:
            パーツラベルで突合して一致・変更・追加・削除を判定します。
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
        Description:
            行単位で一致・変更・追加・削除を判定して差分アイテムリストを返却します。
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
        Description:
            親工程および配下の子工程を比較し、行ステータスを含む差分リストを返却します。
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
        Description:
            子工程番号で突合して一致・変更・追加・削除を判定します。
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
