"""
Summary:
    ダイアログスクリプトツールの台本管理業務ロジックモジュール。
Description:
    台本の検索（スペース区切りAND検索）・保存・複製・論理削除、カテゴリ候補統合、
    台本ステップの任意位置挿入・更新・上下移動・ドラッグ並び替え・削除・分岐サマリ付与、
    および分岐条件ルールの検証・登録・更新・削除を担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from datetime import datetime
from pathlib import Path
import uuid

from fws_apps.tkinter.fws_dialogue_script.businesses.database_access import (
    fws_database_access_dialogue_script,
)
from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
#endregion


#region classes
class FwsBusinessDialogueScript:
    """
    Summary:
        台本・ステップ・分岐条件管理の業務ロジックを提供するクラス。
    Description:
        FwsDatabaseAccessDialogueScript を内部に保持し、入力検証・ID採番・
        スペース区切りAND検索・ディープコピー複製・任意位置挿入・順序変更を提供します。
    Example:
        business = FwsBusinessDialogueScript(Path("db/fws_dialogue_script.db"))
        # -> <FwsBusinessDialogueScript object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            台本管理業務ロジックを初期化し、内部 DAO を生成します。
        Args:
            db_path: Path - 自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            business = FwsBusinessDialogueScript(Path("db/fws_dialogue_script.db"))
            # -> <FwsBusinessDialogueScript object>
        """
        self._dao: fws_database_access_dialogue_script.FwsDatabaseAccessDialogueScript = (
            fws_database_access_dialogue_script.FwsDatabaseAccessDialogueScript(db_path)
        )
        """fws_database_access_dialogue_script.FwsDatabaseAccessDialogueScript - 台本系 DAO"""
    #endregion

    #region Public Methods
    def get_category_candidates(self) -> list[str]:
        """
        Summary:
            共通マスタ既定カテゴリと DB 登録済みカテゴリを統合した候補一覧を返却します。
        Args:
            なし
        Returns:
            list[str] - 重複排除済みカテゴリ候補一覧。
        Example:
            cats = business.get_category_candidates()
            # -> ['障害対応', '問い合わせ対応', ...]
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for category in fws_const_dialogue_script.DEFAULT_CATEGORIES:
            cleaned: str = category.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                candidates.append(cleaned)
        for category in self._dao.select_distinct_categories():
            cleaned = category.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                candidates.append(cleaned)
        return candidates

    def search_scripts(
        self,
        criteria: fws_types_dialogue_script.FwsScriptSearchCriteria,
    ) -> list[fws_types_dialogue_script.FwsScriptRecord]:
        """
        Summary:
            カテゴリおよび半角・全角スペース区切りANDキーワードで台本一覧を検索します。
        Args:
            criteria: fws_types_dialogue_script.FwsScriptSearchCriteria - 検索条件辞書。
        Returns:
            list[fws_types_dialogue_script.FwsScriptRecord] - 条件一致の台本一覧。
        Example:
            scripts = business.search_scripts({"category": "", "keyword": "一次　切り分け"})
            # -> [{'script_id': 'SC...', ...}]
        """
        trimmed_category: str = criteria["category"].strip()
        keywords: list[str] = split_and_keywords(criteria["keyword"])
        return self._dao.select_scripts(trimmed_category, keywords)

    def get_all_scripts(self) -> list[fws_types_dialogue_script.FwsScriptRecord]:
        """
        Summary:
            分岐先・アドホック切替候補用の全有効台本一覧を取得します。
        Args:
            なし
        Returns:
            list[fws_types_dialogue_script.FwsScriptRecord] - 全未削除台本一覧。
        Example:
            scripts = business.get_all_scripts()
            # -> [{'script_id': 'SC...', ...}]
        """
        return self._dao.select_all_scripts()

    def get_script(self, script_id: str) -> fws_types_dialogue_script.FwsScriptRecord:
        """
        Summary:
            指定台本IDのレコードを取得します。
        Args:
            script_id: str - 台本ID。
        Returns:
            fws_types_dialogue_script.FwsScriptRecord - 台本レコード辞書。
        Raises:
            ValueError: 対象の未削除台本が存在しない場合。
        Example:
            script = business.get_script("SC1")
            # -> {'script_id': 'SC1', ...}
        """
        return self._dao.select_script_by_id(script_id)

    def save_script(
        self,
        script_id: str,
        form_input: fws_types_dialogue_script.FwsScriptFormInput,
    ) -> tuple[str, bool]:
        """
        Summary:
            台本ヘッダを検証して新規登録または更新し、(台本ID, 新規フラグ) を返却します。
        Args:
            script_id: str - 更新対象台本ID（新規時は空文字）。
            form_input: fws_types_dialogue_script.FwsScriptFormInput - 入力値辞書。
        Returns:
            tuple[str, bool] - (保存された台本ID, 新規登録時は True / 更新時は False)。
        Raises:
            ValueError: 台本名が空、または用途区分が不正な場合。
        Example:
            saved_id, is_new = business.save_script("", {"category": "障害対応", "usage_type": "both", "title": "受付", "description": ""})
            # -> ('SC...', True)
        """
        trimmed_title: str = form_input["title"].strip()
        if not trimmed_title:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SCRIPT_TITLE_REQUIRED
                )
            )
        usage_type: str = form_input["usage_type"].strip()
        if usage_type not in fws_const_dialogue_script.USAGE_TYPE_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_USAGE_TYPE
                )
            )
        trimmed_category: str = form_input["category"].strip()
        trimmed_description: str = form_input["description"].rstrip("\r\n")
        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")

        if script_id:
            self._dao.update_script(
                {
                    "script_id": script_id,
                    "category": trimmed_category,
                    "usage_type": usage_type,
                    "title": trimmed_title,
                    "description": trimmed_description,
                    "updated_at": now_iso,
                }
            )
            return (script_id, False)

        new_script_id: str = generate_id("SC", now)
        self._dao.insert_script(
            {
                "script_id": new_script_id,
                "category": trimmed_category,
                "usage_type": usage_type,
                "title": trimmed_title,
                "description": trimmed_description,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        )
        return (new_script_id, True)

    def duplicate_script(self, script_id: str) -> str:
        """
        Summary:
            指定台本と配下の全ステップ・分岐条件を複製し、新台本IDを返却します。
        Args:
            script_id: str - 複製元台本ID。
        Returns:
            str - 複製された新台本ID。
        Raises:
            ValueError: 複製元台本が存在しない場合。
        Example:
            new_id = business.duplicate_script("SC1")
            # -> 'SC...'
        """
        source_script: fws_types_dialogue_script.FwsScriptRecord = self._dao.select_script_by_id(
            script_id
        )
        source_steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._dao.select_script_steps(script_id)
        )
        source_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._dao.select_branches_by_script(script_id)
        )

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")
        new_script_id: str = generate_id("SC", now)
        new_title: str = f"{source_script['title']} (コピー)"

        script_record: fws_types_dialogue_script.FwsScriptInsertRecord = {
            "script_id": new_script_id,
            "category": source_script["category"],
            "usage_type": source_script["usage_type"],
            "title": new_title,
            "description": source_script["description"],
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        step_id_map: dict[str, str] = {}
        step_records: list[fws_types_dialogue_script.FwsScriptStepInsertRecord] = []
        for index, step in enumerate(source_steps, start=1):
            new_step_id: str = generate_id("ST", now)
            step_id_map[step["step_id"]] = new_step_id
            step_records.append(
                {
                    "step_id": new_step_id,
                    "script_id": new_script_id,
                    "step_order": index,
                    "direction": step["direction"],
                    "summary": step["summary"],
                    "content": step["content"],
                    "note": step["note"],
                    "created_at": now_iso,
                    "updated_at": now_iso,
                }
            )

        branch_records: list[fws_types_dialogue_script.FwsScriptBranchInsertRecord] = []
        for branch in source_branches:
            mapped_step_id: str | None = step_id_map.get(branch["step_id"])
            if mapped_step_id is None:
                continue
            # 自己参照分岐は新台本IDへ張り替えず元の参照先をそのまま維持する
            branch_records.append(
                {
                    "branch_id": generate_id("BR", now),
                    "script_id": new_script_id,
                    "step_id": mapped_step_id,
                    "display_order": branch["display_order"],
                    "condition_label": branch["condition_label"],
                    "switch_mode": branch["switch_mode"],
                    "target_script_id": branch["target_script_id"],
                    "memo": branch["memo"],
                    "created_at": now_iso,
                    "updated_at": now_iso,
                }
            )

        self._dao.insert_duplicated_script(script_record, step_records, branch_records)
        return new_script_id

    def delete_script(self, script_id: str) -> None:
        """
        Summary:
            指定台本および配下ステップ・分岐条件を論理削除します。
        Args:
            script_id: str - 削除対象台本ID。
        Returns:
            None - 戻り値なし。
        Example:
            business.delete_script("SC1")
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._dao.logical_delete_script(script_id, now_iso)

    def get_script_steps(
        self,
        script_id: str,
    ) -> list[fws_types_dialogue_script.FwsScriptStepRecord]:
        """
        Summary:
            指定台本のステップ一覧へ分岐件数および分岐サマリ文字列を付与して返却します。
        Args:
            script_id: str - 対象台本ID。
        Returns:
            list[fws_types_dialogue_script.FwsScriptStepRecord] - サマリ付与済みステップ一覧。
        Example:
            steps = business.get_script_steps("SC1")
            # -> [{'step_id': 'ST1', 'branch_count': 2, 'branch_summary': 'NG→切替 / 不在→差込', ...}]
        """
        steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._dao.select_script_steps(script_id)
        )
        branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._dao.select_branches_by_script(script_id)
        )
        branch_map: dict[str, list[fws_types_dialogue_script.FwsScriptBranchRecord]] = {}
        for branch in branches:
            branch_map.setdefault(branch["step_id"], []).append(branch)

        for step in steps:
            step_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
                branch_map.get(step["step_id"], [])
            )
            step["branch_count"] = len(step_branches)
            step["branch_summary"] = build_branch_summary(step_branches)
        return steps

    def get_script_step(self, step_id: str) -> fws_types_dialogue_script.FwsScriptStepRecord:
        """
        Summary:
            指定された台本ステップ単件を取得します。
        Args:
            step_id: str - 台本ステップID。
        Returns:
            fws_types_dialogue_script.FwsScriptStepRecord - ステップ辞書。
        Raises:
            ValueError: 対象の未削除ステップが存在しない場合。
        Example:
            step = business.get_script_step("ST1")
            # -> {'step_id': 'ST1', ...}
        """
        step: fws_types_dialogue_script.FwsScriptStepRecord = (
            self._dao.select_script_step_by_id(step_id)
        )
        step_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._dao.select_branches_by_step(step_id)
        )
        step["branch_count"] = len(step_branches)
        step["branch_summary"] = build_branch_summary(step_branches)
        return step

    def insert_script_step(
        self,
        script_id: str,
        direction: str,
        anchor_step_id: str = "",
        insert_above: bool = False,
        summary: str = "",
        content: str = "",
        note: str = "",
    ) -> str:
        """
        Summary:
            台本ステップをアンカー行の上下または末尾へ流動的に挿入します。
        Args:
            script_id: str - 対象台本ID。
            direction: str - 方向（out / in / note）。
            anchor_step_id: str - 基準行ステップID（空文字時は末尾追加）。
            insert_above: bool - True の場合は基準行の直上、False の場合は直下。
            summary: str - 見出し文字列。
            content: str - 本文文字列。
            note: str - 補足メモ文字列。
        Returns:
            str - 挿入された新ステップID。
        Raises:
            ValueError: 方向が不正、または台本が存在しない場合。
        Example:
            new_step_id = business.insert_script_step("SC1", "in", anchor_step_id="ST1")
            # -> 'ST...'
        """
        if direction not in fws_const_dialogue_script.DIRECTION_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_DIRECTION
                )
            )
        self._dao.select_script_by_id(script_id)

        existing_steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._dao.select_script_steps(script_id)
        )
        insert_index: int | None = resolve_insert_index(
            [step["step_id"] for step in existing_steps],
            anchor_step_id,
            insert_above,
        )

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")
        new_step_id: str = generate_id("ST", now)
        self._dao.insert_script_step(
            {
                "step_id": new_step_id,
                "script_id": script_id,
                "step_order": len(existing_steps) + 1,
                "direction": direction,
                "summary": summary.strip(),
                "content": content.rstrip("\r\n"),
                "note": note.rstrip("\r\n"),
                "created_at": now_iso,
                "updated_at": now_iso,
            },
            insert_index,
        )
        return new_step_id

    def update_script_step(
        self,
        step_id: str,
        form_input: fws_types_dialogue_script.FwsScriptStepFormInput,
    ) -> None:
        """
        Summary:
            既存の台本ステップ内容を検証・更新します。
        Args:
            step_id: str - 更新対象ステップID。
            form_input: fws_types_dialogue_script.FwsScriptStepFormInput - 入力辞書。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: 方向が不正な場合。
        Example:
            business.update_script_step("ST1", {"direction": "out", "summary": "挨拶", "content": "はい", "note": ""})
            # -> None
        """
        direction: str = form_input["direction"].strip()
        if direction not in fws_const_dialogue_script.DIRECTION_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_DIRECTION
                )
            )
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._dao.update_script_step(
            {
                "step_id": step_id,
                "direction": direction,
                "summary": form_input["summary"].strip(),
                "content": form_input["content"].rstrip("\r\n"),
                "note": form_input["note"].rstrip("\r\n"),
                "updated_at": now_iso,
            }
        )

    def move_script_step(self, script_id: str, step_id: str, delta: int) -> bool:
        """
        Summary:
            指定ステップを上下（delta=-1 / +1）へ1行移動します。
        Args:
            script_id: str - 所属台本ID。
            step_id: str - 移動対象ステップID。
            delta: int - 移動量（負で上、正で下）。
        Returns:
            bool - 移動が実行された場合は True、端到達等で移動しなかった場合は False。
        Example:
            moved = business.move_script_step("SC1", "ST2", -1)
            # -> True
        """
        steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._dao.select_script_steps(script_id)
        )
        ordered_ids: list[str] = [step["step_id"] for step in steps]
        new_ordered_ids: list[str] | None = compute_moved_order(ordered_ids, step_id, delta)
        if new_ordered_ids is None:
            return False
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._dao.reorder_script_steps(script_id, new_ordered_ids, now_iso)
        return True

    def reorder_script_steps(self, script_id: str, ordered_step_ids: list[str]) -> None:
        """
        Summary:
            ドラッグ＆ドロップ等の並び替え結果に従いステップ順を永続化します。
        Args:
            script_id: str - 所属台本ID。
            ordered_step_ids: list[str] - 新しい順序のステップID一覧。
        Returns:
            None - 戻り値なし。
        Example:
            business.reorder_script_steps("SC1", ["ST2", "ST1"])
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._dao.reorder_script_steps(script_id, ordered_step_ids, now_iso)

    def delete_script_step(self, script_id: str, step_id: str) -> None:
        """
        Summary:
            指定台本ステップおよび配下分岐条件を論理削除します。
        Args:
            script_id: str - 所属台本ID。
            step_id: str - 削除対象ステップID。
        Returns:
            None - 戻り値なし。
        Example:
            business.delete_script_step("SC1", "ST1")
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._dao.logical_delete_script_step(script_id, step_id, now_iso)

    def get_step_branches(
        self,
        step_id: str,
    ) -> list[fws_types_dialogue_script.FwsScriptBranchRecord]:
        """
        Summary:
            指定ステップの分岐条件一覧を取得します。
        Args:
            step_id: str - 対象ステップID。
        Returns:
            list[fws_types_dialogue_script.FwsScriptBranchRecord] - 分岐条件一覧。
        Example:
            branches = business.get_step_branches("ST1")
            # -> [{'branch_id': 'BR1', ...}]
        """
        return self._dao.select_branches_by_step(step_id)

    def get_branch(
        self,
        branch_id: str,
    ) -> fws_types_dialogue_script.FwsScriptBranchRecord:
        """
        Summary:
            指定分岐条件IDのレコードを1件取得します。
        Args:
            branch_id: str - 分岐条件ID。
        Returns:
            fws_types_dialogue_script.FwsScriptBranchRecord - 分岐条件辞書。
        Raises:
            ValueError: 対象の未削除分岐条件が存在しない場合。
        Example:
            branch = business.get_branch("BR1")
            # -> {'branch_id': 'BR1', ...}
        """
        return self._dao.select_branch_by_id(branch_id)

    def save_branch(
        self,
        script_id: str,
        step_id: str,
        branch_id: str,
        form_input: fws_types_dialogue_script.FwsScriptBranchFormInput,
    ) -> tuple[str, bool]:
        """
        Summary:
            分岐条件を検証して新規登録または更新し、(分岐ID, 新規フラグ) を返却します。
        Args:
            script_id: str - 所属台本ID。
            step_id: str - 所属ステップID。
            branch_id: str - 更新対象分岐ID（新規時は空文字）。
            form_input: fws_types_dialogue_script.FwsScriptBranchFormInput - 分岐入力辞書。
        Returns:
            tuple[str, bool] - (保存された分岐ID, 新規時は True / 更新時は False)。
        Raises:
            ValueError: 条件ラベル未入力、切替方式不正、切替先未選択または存在しない場合。
        Example:
            saved_id, is_new = business.save_branch("SC1", "ST1", "", {"condition_label": "NG", "switch_mode": "insert", "target_script_id": "SC2", "memo": ""})
            # -> ('BR...', True)
        """
        condition_label: str = form_input["condition_label"].strip()
        if not condition_label:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_BRANCH_CONDITION_REQUIRED
                )
            )
        switch_mode: str = form_input["switch_mode"].strip()
        if switch_mode not in fws_const_dialogue_script.SWITCH_MODE_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_SWITCH_MODE
                )
            )
        target_script_id: str = form_input["target_script_id"].strip()
        if not target_script_id:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_BRANCH_TARGET_REQUIRED
                )
            )
        try:
            self._dao.select_script_by_id(target_script_id)
        except ValueError as err:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_BRANCH_TARGET_NOT_FOUND
                )
            ) from err

        memo_text: str = form_input["memo"].rstrip("\r\n")
        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")

        if branch_id:
            self._dao.update_branch(
                {
                    "branch_id": branch_id,
                    "condition_label": condition_label,
                    "switch_mode": switch_mode,
                    "target_script_id": target_script_id,
                    "memo": memo_text,
                    "updated_at": now_iso,
                }
            )
            return (branch_id, False)

        new_branch_id: str = generate_id("BR", now)
        self._dao.insert_branch(
            {
                "branch_id": new_branch_id,
                "script_id": script_id,
                "step_id": step_id,
                "display_order": 1,
                "condition_label": condition_label,
                "switch_mode": switch_mode,
                "target_script_id": target_script_id,
                "memo": memo_text,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        )
        return (new_branch_id, True)

    def delete_branch(self, step_id: str, branch_id: str) -> None:
        """
        Summary:
            指定分岐条件を論理削除します。
        Args:
            step_id: str - 所属ステップID。
            branch_id: str - 削除対象分岐ID。
        Returns:
            None - 戻り値なし。
        Example:
            business.delete_branch("ST1", "BR1")
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._dao.logical_delete_branch(step_id, branch_id, now_iso)
    #endregion
#endregion


#region Public Functions
def generate_id(prefix: str, now: datetime | None = None) -> str:
    """
    Summary:
        プレフィックス・ミリ秒時刻・ランダム4桁からなる一意IDを生成します。
    Args:
        prefix: str - ID接頭辞（例: 'SC', 'ST', 'BR', 'SS', 'SR', 'SB'）。
        now: datetime | None - 基準日時（省略時は現在日時）。
    Returns:
        str - 生成された一意ID文字列。
    Example:
        new_id = generate_id("SC")
        # -> 'SC20261230100000123_a1b2'
    """
    timestamp: datetime = now if now is not None else datetime.now()
    return f"{prefix}{timestamp:%Y%m%d%H%M%S}{timestamp.microsecond // 1000:03d}_{uuid.uuid4().hex[:4]}"


def split_and_keywords(raw_keyword: str) -> list[str]:
    """
    Summary:
        半角・全角スペース区切りキーワードを順序維持・重複排除したトークン一覧へ分割します。
    Args:
        raw_keyword: str - 入力キーワード文字列。
    Returns:
        list[str] - 分割済みトークン一覧。
    Example:
        tokens = split_and_keywords("一次　切り分け 一次")
        # -> ['一次', '切り分け']
    """
    normalized: str = raw_keyword.replace("\u3000", " ")
    tokens: list[str] = []
    seen_lower: set[str] = set()
    for token in normalized.split():
        lower_token: str = token.lower()
        if lower_token not in seen_lower:
            seen_lower.add(lower_token)
            tokens.append(token)
    return tokens


def resolve_insert_index(
    ordered_ids: list[str],
    anchor_id: str,
    insert_above: bool,
) -> int | None:
    """
    Summary:
        アンカー行IDと挿入位置フラグから 0 始まり挿入インデックスを算出します。
    Args:
        ordered_ids: list[str] - 現在のID順リスト。
        anchor_id: str - 基準行ID（空文字または不存在時は末尾）。
        insert_above: bool - True は直上、False は直下。
    Returns:
        int | None - 挿入先インデックス（末尾追加時は None）。
    Example:
        idx = resolve_insert_index(["a", "b"], "a", False)
        # -> 1
    """
    if not anchor_id or anchor_id not in ordered_ids:
        return None
    anchor_index: int = ordered_ids.index(anchor_id)
    return anchor_index if insert_above else anchor_index + 1


def compute_moved_order(
    ordered_ids: list[str],
    target_id: str,
    delta: int,
) -> list[str] | None:
    """
    Summary:
        指定IDを delta だけ移動した新しいID順リストを算出します。
    Args:
        ordered_ids: list[str] - 現在のID順リスト。
        target_id: str - 移動対象ID。
        delta: int - 移動量（-1 で上、+1 で下）。
    Returns:
        list[str] | None - 移動後のリスト（移動不可時は None）。
    Example:
        moved = compute_moved_order(["a", "b", "c"], "b", -1)
        # -> ['b', 'a', 'c']
    """
    if delta == 0 or target_id not in ordered_ids:
        return None
    current_index: int = ordered_ids.index(target_id)
    target_index: int = max(0, min(len(ordered_ids) - 1, current_index + delta))
    if target_index == current_index:
        return None
    updated: list[str] = list(ordered_ids)
    item: str = updated.pop(current_index)
    updated.insert(target_index, item)
    return updated


def build_branch_summary(
    branches: list[fws_types_dialogue_script.FwsScriptBranchRecord]
    | list[fws_types_dialogue_script.FwsSessionBranchRecord],
) -> str:
    """
    Summary:
        分岐条件一覧から一覧列表示用の短縮サマリ文字列を生成します。
    Args:
        branches: list[FwsScriptBranchRecord] | list[FwsSessionBranchRecord] - 分岐条件一覧。
    Returns:
        str - 例: 'NG→切替 / 不在→差込'（空時は空文字）。
    Example:
        summary = build_branch_summary(branches)
        # -> 'NG→切替'
    """
    parts: list[str] = []
    for branch in branches:
        mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
            branch["switch_mode"],
            branch["switch_mode"],
        )
        parts.append(f"{branch['condition_label']}→{mode_short}")
    return " / ".join(parts)
#endregion
