"""
Summary:
    Descriptionテキストの抽出・項目分割を行うBusinessモジュール。
Description:
    共通マスタ（master_code_value）の設定値を用いて正規表現を使わずに先頭ブロックを抽出し、
    チケット番号・緊急度・基本項目・丸数字紐づけの機器一覧・複数行予備品・
    対応内容の親子工程構造へ分割します。
Attachment:
    なし
Version:
    0.6.0.0
"""

#region imports
from fws_lib.general import fws_common_master
from fws_lib.general import fws_exception

from fws_apps.tkinter.fws_chat_template_v2.constant import fws_const_chat_template
from fws_apps.tkinter.fws_chat_template_v2.constant import fws_types_chat_template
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
#   4. fws_view_chat_template_description_import.py の field_specs / set_parsed_result / clear_parsed_result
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
        Description取込・分割処理を担うBusinessクラス。
    Description:
        正規表現を使用せず、固定文字列検索と先頭文字走査でチケット番号・緊急度・基本項目・
        丸数字紐づけの機器情報リスト・複数行予備品・対応内容の親子工程ツリーを抽出します。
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
            fws_exception.FwsValidationError: 開始文字列または終了文字列が見つからない場合。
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
            fws_exception.FwsValidationError: 開始文字列または終了文字列が見つからない場合。
        """
        # ① 改行正規化と開始〜EOF切り出し（複数ブロック貼付時も最初のEOF行で打ち切る）
        lines: list[str] = raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

        start_idx: int = -1
        for idx, line in enumerate(lines):
            if start_marker in line:
                start_idx = idx
                break
        if start_idx < 0:
            raise fws_exception.FwsValidationError(f"取込開始文字列 '{start_marker}' が見つかりません。")

        eof_idx: int = -1
        for idx in range(start_idx, len(lines)):
            if eof_marker in lines[idx]:
                eof_idx = idx
                break
        if eof_idx < 0:
            raise fws_exception.FwsValidationError(f"取込終了文字列 '{eof_marker}' が見つかりません。")

        description: str = "\n".join(lines[start_idx : eof_idx + 1])

        # ② チケット番号抽出（EOF行以前の最初の一致箇所から固定長で切り出す）
        ticket_number: str = ""
        for line in lines[: eof_idx + 1]:
            if ticket_prefix in line:
                pos: int = line.find(ticket_prefix)
                ticket_number = line[pos : pos + ticket_length]
                break

        # ③ 緊急度抽出（Description本文除外・開始前→EOF後・大文字小文字無視・ASCII英数字の単語境界判定）
        # 例: "workflow" の "low" や "high10" の "high1" は除外し、"緊急度Low" / "[CRITICAL]" は一致させる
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
            # "①-1 疎通確認" が親工程 "①" と誤判定されるのを防ぐため子工程を先に判定する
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
        # 例: "①②PP" → [(['①', '②'], 'PP')] / "②③saface pro" → [(['②', '③'], 'saface pro')]
        for pos_idx, pos in enumerate(positions):
            next_pos: int = positions[pos_idx + 1] if pos_idx + 1 < len(positions) else len(text)
            value: str = text[pos + 1 : next_pos].strip()
            pending_nums.append(text[pos])
            if value:
                entries.append((pending_nums, value))
                pending_nums = []

        # 末尾に値のない丸数字が残った場合も番号欠落を防ぐため空値で保持する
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
            丸数字あり行（1行複数種別混在含む）と丸数字なし行（複数ペア・単一ペア・見出し・値継承）に対応します。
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

            # ① 丸数字あり行（1行複数種別混在：単独コロン・コロン終端・1トークン・/や,連結・コロン無し次ラベル）
            # 例: "本体シリアル①JAE01 ②JN02 スレッドシリアル:②bbb01 SFP:①ccc01 / ccc02"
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
                            # 単独コロン形式: "bbb0001 SFP :" → ("bbb0001", "SFP")
                            value = " ".join(tokens[:-2])
                            next_label = tokens[-2].strip().rstrip(":：").strip()
                        elif tokens[-1][-1] in _COLON_CHARS:
                            # コロン終端形式: "JN02 スレッドシリアル:" → ("JN02", "スレッドシリアル")
                            value = " ".join(tokens[:-1])
                            next_label = tokens[-1].strip().rstrip(":：").strip()
                        elif len(tokens) == 1:
                            # 1トークン形式: "JAE01" → ("JAE01", "")
                            value, next_label = (tokens[0], "")
                        elif (
                            tokens[-2] in ("/", "／", ",")
                            or tokens[-2].endswith(("/", "／", ","))
                            or tokens[-1].startswith(("/", "／", ","))
                        ):
                            # 連結値保護: "ccc0001 / ccc0002" → ("ccc0001 / ccc0002", "")
                            value, next_label = (" ".join(tokens), "")
                        else:
                            # コロン無し次ラベル: "JN02 スレッドシリアル" → ("JN02", "スレッドシリアル")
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

            # ② 丸数字なし行（1行複数 ラベル:値 ペア／単一 ラベル:値／見出しのみ／値のみ）
            tokens = line.split()
            colon_positions: list[int] = [
                idx for idx, tok in enumerate(tokens) if any(ch in _COLON_CHARS for ch in tok)
            ]
            # 1行複数ペア例: "本体シリアル:JAE01 スレッドシリアル:bbb01 SFP:ccc01"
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

                    # 次ペアが単独コロン（"ラベル :"）の場合、その直前トークンは次ラベルなので値から除外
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
        # 丸数字が一切無い場合は、いずれかの共通値が非空なら単一機器（device_no=""）として返す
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
            # 個別指定が無い項目は、その項目全体で丸数字指定が無い（マップが空）場合のみ共通値へフォールバック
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
    #endregion
#endregion
