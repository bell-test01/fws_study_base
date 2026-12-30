"""
Summary:
    時系列タスク業務ロジックモジュール。
Description:
    時系列タスクの取得・追加・並び替え・時刻/完了/メモ/状態更新・論理削除、
    およびネストした state_data 辞書と DB 明細行リスト（items）間の可逆フラット化／復元を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from typing import Any

from fws_lib.general import fws_string

from fws_apps.tkinter.fws_chat_template.businesses.database_access import (
    fws_database_access_chat_template_timeline,
)
from fws_apps.tkinter.fws_chat_template.constant import fws_types_chat_template
#endregion

#region classes
class FwsBusinessChatTemplateTimeline:
    """
    Summary:
        時系列タスクの永続化および状態データ可逆変換を提供する業務ロジッククラス。
    Description:
        memo および state_data 内の文字列値へ DB 入出力境界で escape_newlines / unescape_newlines を
        適用し、dict / list 構造および値型（bool / int / float / str / empty_list）を完全に復元します。
    Example:
        fws_business_chat_template_timeline_obj = FwsBusinessChatTemplateTimeline()
        # -> <FwsBusinessChatTemplateTimeline object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            時系列タスク業務ロジッククラスを初期化します。
        Description:
            内部で利用する時系列タスクDAOを生成して保持します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_chat_template_timeline_obj = FwsBusinessChatTemplateTimeline()
            # -> <FwsBusinessChatTemplateTimeline object>
        """
        self._fws_database_access_chat_template_timeline_obj: (
            fws_database_access_chat_template_timeline.FwsDatabaseAccessChatTemplateTimeline
        ) = fws_database_access_chat_template_timeline.FwsDatabaseAccessChatTemplateTimeline()
        """fws_database_access_chat_template_timeline.FwsDatabaseAccessChatTemplateTimeline - 時系列タスクDAO"""
    #endregion

    #region Public Methods
    def get_tasks(
        self,
        ticket_number: str,
    ) -> list[fws_types_chat_template.FwsTimelineTaskRecord]:
        """
        Summary:
            指定チケットの時系列タスク一覧を取得し、メモ・状態辞書を復元して返却します。
        Description:
            ticket_number が空の場合は空リストを返却します。
            memo と items 内の str 値へ unescape_newlines を適用し、state_data へ可逆復元します。
        Args:
            ticket_number: str - 取得対象のチケット番号。
        Returns:
            list[fws_types_chat_template.FwsTimelineTaskRecord] - 復元済み時系列タスクリスト。
        Example:
            tasks = fws_business_chat_template_timeline_obj.get_tasks("TKT-20260101-00001")
            # -> [{'item_number': 0, 'state_data': {...}, ...}]
        """
        normalized_ticket_number: str = ticket_number.strip()
        if not normalized_ticket_number:
            return []

        raw_tasks: list[dict[str, Any]] = (
            self._fws_database_access_chat_template_timeline_obj.select_tasks_by_ticket(
                normalized_ticket_number,
            )
        )
        return [self._build_task_record(raw_task) for raw_task in raw_tasks]

    def add_task(
        self,
        ticket_number: str,
        task_template_id: str,
        category_name: str,
        task_name: str,
        task_time: str,
        insert_order: int | None = None,
    ) -> fws_types_chat_template.FwsTimelineTaskRecord:
        """
        Summary:
            新規時系列タスクを登録し、登録後のタスクレコードを返却します。
        Description:
            チケット番号を検証し、DAOの insert_task により採番・挿入・表示順再採番を行います。
        Args:
            ticket_number: str - 対象チケット番号。
            task_template_id: str - タスクテンプレートID。
            category_name: str - 作業分類名。
            task_name: str - 作業項目名。
            task_time: str - タスク時刻文字列。
            insert_order: int | None - 挿入位置（0始まり、None で末尾追加）。
        Returns:
            fws_types_chat_template.FwsTimelineTaskRecord - 登録されたタスクレコード。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            task = fws_business_chat_template_timeline_obj.add_task(
                "TKT-20260101-00001", "T0006", "手配", "手配受領", "10:00",
            )
            # -> {'item_number': 0, 'display_order': 0, ...}
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        new_item_number: int = self._fws_database_access_chat_template_timeline_obj.insert_task(
            ticket_number=normalized_ticket_number,
            task_template_id=task_template_id.strip(),
            category_name=category_name.strip(),
            task_name=task_name.strip(),
            task_time=task_time.strip(),
            insert_order=insert_order,
            now_str=now_str,
        )
        for task in self.get_tasks(normalized_ticket_number):
            if task["item_number"] == new_item_number:
                return task
        return {
            "item_number": new_item_number,
            "display_order": 0 if insert_order is None else insert_order,
            "task_template_id": task_template_id.strip(),
            "category_name": category_name.strip(),
            "task_name": task_name.strip(),
            "task_time": task_time.strip(),
            "is_completed": False,
            "memo": "",
            "items": [],
            "state_data": {},
        }

    def reorder_tasks(
        self,
        ticket_number: str,
        ordered_item_numbers: list[int],
    ) -> None:
        """
        Summary:
            時系列タスクの表示順を更新します。
        Description:
            ordered_item_numbers の並び順をDBの display_order へ永続化します。
        Args:
            ticket_number: str - 対象チケット番号。
            ordered_item_numbers: list[int] - 並び替え後の item_number リスト。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_timeline_obj.reorder_tasks("TKT-20260101-00001", [1, 0])
            # -> None
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_chat_template_timeline_obj.update_task_display_orders(
            normalized_ticket_number,
            ordered_item_numbers,
            now_str,
        )

    def update_task_time(
        self,
        ticket_number: str,
        item_number: int,
        task_time: str,
    ) -> None:
        """
        Summary:
            指定タスクの時刻を更新します。
        Description:
            task_time をトリムしてDBへ永続化します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            task_time: str - 更新後タスク時刻文字列。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_timeline_obj.update_task_time("TKT-20260101-00001", 0, "10:15")
            # -> None
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_chat_template_timeline_obj.update_task_time(
            normalized_ticket_number,
            item_number,
            task_time.strip(),
            now_str,
        )

    def update_task_completed(
        self,
        ticket_number: str,
        item_number: int,
        is_completed: bool,
    ) -> None:
        """
        Summary:
            指定タスクの作業完了状態を更新します。
        Description:
            真偽値を整数（1 / 0）へ変換してDBへ永続化します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            is_completed: bool - 作業完了フラグ。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_timeline_obj.update_task_completed("TKT-20260101-00001", 0, True)
            # -> None
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_chat_template_timeline_obj.update_task_completed(
            normalized_ticket_number,
            item_number,
            1 if is_completed else 0,
            now_str,
        )

    def update_task_memo(
        self,
        ticket_number: str,
        item_number: int,
        memo: str,
    ) -> None:
        """
        Summary:
            指定タスクのメモを更新します。
        Description:
            複数行メモ本文へ escape_newlines を適用してDBへ永続化します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            memo: str - 更新後メモ文字列（実改行）。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_timeline_obj.update_task_memo(
                "TKT-20260101-00001", 0, "1行目\n2行目",
            )
            # -> None
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_chat_template_timeline_obj.update_task_memo(
            normalized_ticket_number,
            item_number,
            fws_string.escape_newlines(memo),
            now_str,
        )

    def update_task_state(
        self,
        ticket_number: str,
        item_number: int,
        state_data: dict[str, Any],
    ) -> None:
        """
        Summary:
            ネストした state_data 辞書をフラット化してDB明細テーブルへ保存します。
        Description:
            section_key / block_path / part_key / value_type / item_value へ展開し、
            文字列値へ escape_newlines を適用した上で洗い替え保存します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - タスク連番。
            state_data: dict[str, Any] - 保存対象のネスト状態辞書。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_timeline_obj.update_task_state(
                "TKT-20260101-00001", 0, {"entry": {"is_arrived": True}},
            )
            # -> None
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord] = self._flatten_state_data(
            state_data,
        )
        self._fws_database_access_chat_template_timeline_obj.save_task_items(
            normalized_ticket_number,
            item_number,
            items,
            now_str,
        )

    def delete_task(
        self,
        ticket_number: str,
        item_number: int,
    ) -> None:
        """
        Summary:
            指定タスクおよび紐づくメモ・明細項目を論理削除します。
        Description:
            DAO経由で時系列3テーブルの該当タスク行を is_deleted = 1 に更新します。
        Args:
            ticket_number: str - 対象チケット番号。
            item_number: int - 削除対象タスク連番。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: チケット番号が空文字の場合。
        Example:
            fws_business_chat_template_timeline_obj.delete_task("TKT-20260101-00001", 0)
            # -> None
        """
        normalized_ticket_number: str = self._require_ticket_number(ticket_number)
        now_str: str = fws_string.get_datetime_to_format_string("%Y-%m-%d %H:%M:%S")
        self._fws_database_access_chat_template_timeline_obj.logical_delete_task(
            normalized_ticket_number,
            item_number,
            now_str,
        )
    #endregion

    #region Private Methods
    def _require_ticket_number(self, ticket_number: str) -> str:
        """
        Summary:
            チケット番号をトリムし、空文字の場合は例外を送出します。
        Description:
            時系列更新系メソッドで必須のチケット番号検証を共通化します。
        Args:
            ticket_number: str - 検証対象のチケット番号。
        Returns:
            str - トリム済みチケット番号。
        Raises:
            ValueError: チケット番号が空文字の場合。
        """
        normalized: str = ticket_number.strip()
        if not normalized:
            raise ValueError("チケット番号を指定してください。")
        return normalized

    def _build_task_record(
        self,
        raw_task: dict[str, Any],
    ) -> fws_types_chat_template.FwsTimelineTaskRecord:
        """
        Summary:
            DAO取得の生タスク辞書を復元済み FwsTimelineTaskRecord へ変換します。
        Description:
            memo および items 内の str 値を unescape_newlines で実改行へ戻し、state_data を復元します。
        Args:
            raw_task: dict[str, Any] - DAOから取得した生タスク辞書。
        Returns:
            fws_types_chat_template.FwsTimelineTaskRecord - 復元済みタスク辞書。
        """
        restored_items: list[fws_types_chat_template.FwsTimelineTaskItemRecord] = []
        for raw_item in raw_task["items"]:
            value_type: str = str(raw_item["value_type"])
            item_value: str = str(raw_item["item_value"])
            if value_type == "str":
                item_value = fws_string.unescape_newlines(item_value)
            restored_items.append(
                {
                    "section_key": str(raw_item["section_key"]),
                    "block_path": str(raw_item["block_path"]),
                    "part_key": str(raw_item["part_key"]),
                    "value_type": value_type,
                    "item_value": item_value,
                }
            )

        state_data: dict[str, Any] = self._unflatten_items_to_state_data(restored_items)
        return {
            "item_number": int(raw_task["item_number"]),
            "display_order": int(raw_task["display_order"]),
            "task_template_id": str(raw_task["task_template_id"]),
            "category_name": str(raw_task["category_name"]),
            "task_name": str(raw_task["task_name"]),
            "task_time": str(raw_task["task_time"]),
            "is_completed": bool(raw_task["is_completed"]),
            "memo": fws_string.unescape_newlines(str(raw_task["memo"])),
            "items": restored_items,
            "state_data": state_data,
        }

    def _flatten_state_data(
        self,
        state_data: dict[str, Any],
    ) -> list[fws_types_chat_template.FwsTimelineTaskItemRecord]:
        """
        Summary:
            ネストした state_data 辞書をDB保存用のフラット明細リストへ展開します。
        Description:
            dict はドット連結、list は [index] 表記で展開し、文字列値へ escape_newlines を適用します。
        Args:
            state_data: dict[str, Any] - 展開対象の状態辞書。
        Returns:
            list[fws_types_chat_template.FwsTimelineTaskItemRecord] - フラット化済み明細リスト。
        """
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord] = []
        for section_key, section_value in state_data.items():
            if isinstance(section_value, dict):
                self._flatten_dict(items, section_key, "", section_value)
            elif isinstance(section_value, list):
                self._flatten_list(items, section_key, "", "", section_value)
            else:
                self._append_scalar_item(items, section_key, "", "", section_value)
        return items

    def _flatten_dict(
        self,
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord],
        section_key: str,
        block_path: str,
        mapping: dict[str, Any],
    ) -> None:
        """
        Summary:
            辞書要素を block_path / part_key へ再帰的に展開します。
        Description:
            値型に応じて辞書・リスト・スカラーの展開処理へ振り分けます。
        Args:
            items: list[FwsTimelineTaskItemRecord] - 出力先リスト。
            section_key: str - セクションキー。
            block_path: str - 現在のネスト位置パス。
            mapping: dict[str, Any] - 展開対象の辞書。
        Returns:
            None - 戻り値なし。
        """
        for key, value in mapping.items():
            if isinstance(value, dict):
                next_path: str = f"{block_path}.{key}" if block_path else key
                self._flatten_dict(items, section_key, next_path, value)
            elif isinstance(value, list):
                self._flatten_list(items, section_key, block_path, key, value)
            else:
                self._append_scalar_item(items, section_key, block_path, key, value)

    def _flatten_list(
        self,
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord],
        section_key: str,
        block_path: str,
        list_key: str,
        values: list[Any],
    ) -> None:
        """
        Summary:
            リスト要素を添字付きパスへ展開します。
        Description:
            空リストは value_type="empty_list" として記録し、可逆復元を保証します。
        Args:
            items: list[FwsTimelineTaskItemRecord] - 出力先リスト。
            section_key: str - セクションキー。
            block_path: str - 現在の親パス。
            list_key: str - リスト項目キー。
            values: list[Any] - 展開対象のリスト。
        Returns:
            None - 戻り値なし。
        """
        if not values:
            items.append(
                {
                    "section_key": section_key,
                    "block_path": block_path,
                    "part_key": list_key,
                    "value_type": "empty_list",
                    "item_value": "",
                }
            )
            return

        for idx, element in enumerate(values):
            indexed_key: str = f"{list_key}[{idx}]"
            if isinstance(element, dict):
                elem_path: str = f"{block_path}.{indexed_key}" if block_path else indexed_key
                self._flatten_dict(items, section_key, elem_path, element)
            elif isinstance(element, list):
                self._flatten_list(items, section_key, block_path, indexed_key, element)
            else:
                self._append_scalar_item(items, section_key, block_path, indexed_key, element)

    def _append_scalar_item(
        self,
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord],
        section_key: str,
        block_path: str,
        part_key: str,
        value: Any,
    ) -> None:
        """
        Summary:
            スカラー値を型情報付きで明細リストへ追記します。
        Description:
            bool は int のサブクラスであるため bool を先行判定し、str 値には escape_newlines を適用します。
        Args:
            items: list[FwsTimelineTaskItemRecord] - 出力先リスト。
            section_key: str - セクションキー。
            block_path: str - ネスト位置パス。
            part_key: str - 項目キー。
            value: Any - 格納対象スカラー値。
        Returns:
            None - 戻り値なし。
        """
        if isinstance(value, bool):
            value_type: str = "bool"
            item_value: str = "1" if value else "0"
        elif isinstance(value, int):
            value_type = "int"
            item_value = str(value)
        elif isinstance(value, float):
            value_type = "float"
            item_value = str(value)
        else:
            value_type = "str"
            item_value = fws_string.escape_newlines(str(value))

        items.append(
            {
                "section_key": section_key,
                "block_path": block_path,
                "part_key": part_key,
                "value_type": value_type,
                "item_value": item_value,
            }
        )

    def _unflatten_items_to_state_data(
        self,
        items: list[fws_types_chat_template.FwsTimelineTaskItemRecord],
    ) -> dict[str, Any]:
        """
        Summary:
            フラット明細リストを元のネスト構造 state_data 辞書へ可逆復元します。
        Description:
            block_path と part_key からトークン列を解析し、添字指定でリストを拡張しながら
            元の dict / list 構造および値型を復元します。
        Args:
            items: list[FwsTimelineTaskItemRecord] - str 値をアンエスケープ済みの明細リスト。
        Returns:
            dict[str, Any] - 復元済みネスト状態辞書。
        """
        state_data: dict[str, Any] = {}
        for item in items:
            section_key: str = item["section_key"]
            converted_value: Any = self._convert_item_value(
                item["value_type"],
                item["item_value"],
            )
            tokens: list[tuple[str, list[int]]] = self._parse_path_tokens(item["block_path"])
            part_key: str = item["part_key"]
            if part_key:
                tokens.extend(self._parse_path_tokens(part_key))

            if not tokens:
                state_data[section_key] = converted_value
                continue

            if section_key not in state_data or not isinstance(state_data[section_key], (dict, list)):
                first_key, _ = tokens[0]
                state_data[section_key] = {} if first_key else []
            self._assign_nested_value(state_data[section_key], tokens, converted_value)

        return state_data

    def _parse_path_tokens(self, path_str: str) -> list[tuple[str, list[int]]]:
        """
        Summary:
            ドット・添字表記のパス文字列を (キー名, インデックスリスト) の列へ分解します。
        Description:
            正規表現を使わず文字列分割で解析します（例: "blocks[0].rows[2]" -> [("blocks", [0]), ("rows", [2])]）。
        Args:
            path_str: str - 分解対象のパス文字列。
        Returns:
            list[tuple[str, list[int]]] - トークン列。
        """
        if not path_str:
            return []

        tokens: list[tuple[str, list[int]]] = []
        for segment in path_str.split("."):
            if not segment:
                continue
            bracket_pos: int = segment.find("[")
            if bracket_pos < 0:
                tokens.append((segment, []))
                continue

            key_name: str = segment[:bracket_pos]
            indices: list[int] = []
            rest: str = segment[bracket_pos:]
            while rest.startswith("["):
                close_pos: int = rest.find("]")
                if close_pos < 0:
                    break
                indices.append(int(rest[1:close_pos]))
                rest = rest[close_pos + 1 :]
            tokens.append((key_name, indices))
        return tokens

    def _assign_nested_value(
        self,
        root_container: dict[str, Any] | list[Any],
        tokens: list[tuple[str, list[int]]],
        value: Any,
    ) -> None:
        """
        Summary:
            トークン列に従ってネストコンテナへ値を代入します。
        Description:
            SQLソート順（blocks[10] が blocks[2] より先に来る等）に依存しないよう、
            リスト要素は添字サイズまで拡張して直接格納します。
        Args:
            root_container: dict[str, Any] | list[Any] - 代入先のルートコンテナ。
            tokens: list[tuple[str, list[int]]] - 解析済みパス軸トークン列。
            value: Any - 格納する変換済み値。
        Returns:
            None - 戻り値なし。
        """
        current: Any = root_container
        last_token_idx: int = len(tokens) - 1

        for token_idx, (key_name, indices) in enumerate(tokens):
            is_last_token: bool = token_idx == last_token_idx
            next_is_dict: bool = (not is_last_token) and bool(tokens[token_idx + 1][0])

            if key_name:
                if not indices:
                    if is_last_token:
                        current[key_name] = value
                        return
                    if key_name not in current or not isinstance(current[key_name], (dict, list)):
                        current[key_name] = {} if next_is_dict else []
                    current = current[key_name]
                    continue

                if key_name not in current or not isinstance(current[key_name], list):
                    current[key_name] = []
                current = current[key_name]

            last_list_idx: int = len(indices) - 1
            for list_depth, elem_idx in enumerate(indices):
                # Lexicographical ORDER BY の影響を受けないよう添字分だけ確保して直接配置する
                while len(current) <= elem_idx:
                    current.append(None)
                is_final_slot: bool = is_last_token and list_depth == last_list_idx
                if is_final_slot:
                    current[elem_idx] = value
                    return
                if list_depth < last_list_idx:
                    if not isinstance(current[elem_idx], list):
                        current[elem_idx] = []
                elif not isinstance(current[elem_idx], (dict, list)):
                    current[elem_idx] = {} if next_is_dict else []
                current = current[elem_idx]

    def _convert_item_value(self, value_type: str, item_value: str) -> Any:
        """
        Summary:
            DB明細の value_type と文字列表現から元のPython型へ変換します。
        Description:
            bool / int / float / empty_list / str の各型へ復元します。
        Args:
            value_type: str - 値型識別子。
            item_value: str - 文字列化された格納値（str 型はアンエスケープ済み）。
        Returns:
            Any - 復元されたPython値。
        """
        if value_type == "bool":
            return item_value == "1"
        if value_type == "int":
            return int(item_value)
        if value_type == "float":
            return float(item_value)
        if value_type == "empty_list":
            return []
        return item_value
    #endregion
#endregion
