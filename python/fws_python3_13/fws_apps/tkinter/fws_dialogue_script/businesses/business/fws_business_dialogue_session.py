"""
Summary:
    ダイアログスクリプトツールの実行セッション管理業務ロジックモジュール。
Description:
    台本からのスナップショット開始、白紙セッション開始、検索・更新・論理削除、
    実行中の流動的行挿入・順序変更・完了/スキップ前進、後続ルート切替（replace）・
    途中差し込み（insert）・アドホック切替/差込、およびテキスト形式出力を担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from datetime import datetime
from pathlib import Path

from fws_apps.tkinter.fws_dialogue_script.businesses.business import (
    fws_business_dialogue_script,
)
from fws_apps.tkinter.fws_dialogue_script.businesses.database_access import (
    fws_database_access_dialogue_script,
)
from fws_apps.tkinter.fws_dialogue_script.businesses.database_access import (
    fws_database_access_dialogue_session,
)
from fws_apps.tkinter.fws_dialogue_script.constant import fws_const_dialogue_script
from fws_apps.tkinter.fws_dialogue_script.constant import fws_types_dialogue_script
#endregion


#region classes
class FwsBusinessDialogueSession:
    """
    Summary:
        実行セッションおよび動的分岐・進行記録の業務ロジックを提供するクラス。
    Description:
        台本系 DAO と実行セッション系 DAO を内部に保持し、
        元台本を汚さずに進行・行挿入・後続切替・途中差し込みを実行できる仕組みを提供します。
    Example:
        business = FwsBusinessDialogueSession(Path("db/fws_dialogue_script.db"))
        # -> <FwsBusinessDialogueSession object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            実行セッション管理業務ロジックを初期化し、内部 DAO を生成します。
        Args:
            db_path: Path - 自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            business = FwsBusinessDialogueSession(Path("db/fws_dialogue_script.db"))
            # -> <FwsBusinessDialogueSession object>
        """
        self._session_dao: fws_database_access_dialogue_session.FwsDatabaseAccessDialogueSession = (
            fws_database_access_dialogue_session.FwsDatabaseAccessDialogueSession(db_path)
        )
        """fws_database_access_dialogue_session.FwsDatabaseAccessDialogueSession - セッション系 DAO"""
        self._script_dao: fws_database_access_dialogue_script.FwsDatabaseAccessDialogueScript = (
            fws_database_access_dialogue_script.FwsDatabaseAccessDialogueScript(db_path)
        )
        """fws_database_access_dialogue_script.FwsDatabaseAccessDialogueScript - 台本系 DAO"""
    #endregion

    #region Public Methods
    def search_sessions(
        self,
        criteria: fws_types_dialogue_script.FwsSessionSearchCriteria,
    ) -> list[fws_types_dialogue_script.FwsSessionRecord]:
        """
        Summary:
            状態および半角・全角スペース区切りANDキーワードで実行セッション一覧を検索します。
        Args:
            criteria: fws_types_dialogue_script.FwsSessionSearchCriteria - 検索条件辞書。
        Returns:
            list[fws_types_dialogue_script.FwsSessionRecord] - 条件一致のセッション一覧。
        Example:
            sessions = business.search_sessions({"status": "in_progress", "keyword": "障害"})
            # -> [{'session_id': 'SS...', ...}]
        """
        trimmed_status: str = criteria["status"].strip()
        keywords: list[str] = fws_business_dialogue_script.split_and_keywords(
            criteria["keyword"]
        )
        return self._session_dao.select_sessions(trimmed_status, keywords)

    def get_session(self, session_id: str) -> fws_types_dialogue_script.FwsSessionRecord:
        """
        Summary:
            指定セッションIDのレコードを1件取得します。
        Args:
            session_id: str - セッションID。
        Returns:
            fws_types_dialogue_script.FwsSessionRecord - セッションレコード辞書。
        Raises:
            ValueError: 対象の未削除セッションが存在しない場合。
        Example:
            session = business.get_session("SS1")
            # -> {'session_id': 'SS1', ...}
        """
        return self._session_dao.select_session_by_id(session_id)

    def save_session(
        self,
        session_id: str,
        form_input: fws_types_dialogue_script.FwsSessionFormInput,
    ) -> None:
        """
        Summary:
            実行セッションのヘッダ情報を検証して更新します。
        Args:
            session_id: str - 更新対象セッションID。
            form_input: fws_types_dialogue_script.FwsSessionFormInput - 入力辞書。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: セッション名未入力、状態不正、または対象セッション不存在の場合。
        Example:
            business.save_session("SS1", {"title": "障害対応 #1", "category": "障害対応", "status": "completed", "memo": ""})
            # -> None
        """
        if not session_id:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_NO_SESSION_SELECTED
                )
            )
        trimmed_title: str = form_input["title"].strip()
        if not trimmed_title:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_TITLE_REQUIRED
                )
            )
        status: str = form_input["status"].strip()
        if status not in fws_const_dialogue_script.SESSION_STATUS_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_SESSION_STATUS
                )
            )
        self._session_dao.select_session_by_id(session_id)
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.update_session(
            {
                "session_id": session_id,
                "title": trimmed_title,
                "category": form_input["category"].strip(),
                "status": status,
                "memo": form_input["memo"].rstrip("\r\n"),
                "updated_at": now_iso,
            }
        )

    def set_session_status(self, session_id: str, status: str) -> None:
        """
        Summary:
            実行セッションの状態コードのみを更新します。
        Args:
            session_id: str - 対象セッションID。
            status: str - 新状態コード。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: 状態コードが不正な場合。
        Example:
            business.set_session_status("SS1", "completed")
            # -> None
        """
        if status not in fws_const_dialogue_script.SESSION_STATUS_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_SESSION_STATUS
                )
            )
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.update_session_status(session_id, status, now_iso)

    def delete_session(self, session_id: str) -> None:
        """
        Summary:
            指定セッションおよび配下の実行ステップ・分岐スナップショットを論理削除します。
        Args:
            session_id: str - 削除対象セッションID。
        Returns:
            None - 戻り値なし。
        Example:
            business.delete_session("SS1")
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.logical_delete_session(session_id, now_iso)

    def start_session_from_script(self, script_id: str) -> str:
        """
        Summary:
            指定台本からステップと分岐条件をスナップショット複製して実行セッションを開始します。
        Args:
            script_id: str - 開始元台本ID。
        Returns:
            str - 生成された新セッションID。
        Raises:
            ValueError: 台本が存在しない、またはステップが0件の場合。
        Example:
            session_id = business.start_session_from_script("SC1")
            # -> 'SS...'
        """
        script: fws_types_dialogue_script.FwsScriptRecord = (
            self._script_dao.select_script_by_id(script_id)
        )
        script_steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._script_dao.select_script_steps(script_id)
        )
        if not script_steps:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SCRIPT_HAS_NO_STEPS
                )
            )
        script_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._script_dao.select_branches_by_script(script_id)
        )

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")
        session_date: str = now.strftime(fws_const_dialogue_script.DATE_FORMAT)
        session_time: str = now.strftime(fws_const_dialogue_script.TIME_FORMAT)
        session_id: str = fws_business_dialogue_script.generate_id("SS", now)

        session_record: fws_types_dialogue_script.FwsSessionInsertRecord = {
            "session_id": session_id,
            "root_script_id": script["script_id"],
            "root_script_title": script["title"],
            "title": f"{script['title']} ({session_time})",
            "category": script["category"],
            "session_date": session_date,
            "session_time": session_time,
            "status": fws_const_dialogue_script.SESSION_STATUS_IN_PROGRESS,
            "memo": "",
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        step_records, branch_records = self._build_snapshot_records(
            session_id=session_id,
            source_script=script,
            source_steps=script_steps,
            source_branches=script_branches,
            depth=0,
            origin_type=fws_const_dialogue_script.ORIGIN_SCRIPT,
            first_step_active=True,
            now=now,
            now_iso=now_iso,
        )
        self._session_dao.create_session_with_snapshot(
            session_record,
            step_records,
            branch_records,
        )
        return session_id

    def start_blank_session(self, category: str = "") -> str:
        """
        Summary:
            台本を使わずに初期1行を持つ空の実行セッションを開始します。
        Args:
            category: str - 初期カテゴリ文字列（省略可）。
        Returns:
            str - 生成された新セッションID。
        Example:
            session_id = business.start_blank_session("問い合わせ対応")
            # -> 'SS...'
        """
        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")
        session_date: str = now.strftime(fws_const_dialogue_script.DATE_FORMAT)
        session_time: str = now.strftime(fws_const_dialogue_script.TIME_FORMAT)
        session_id: str = fws_business_dialogue_script.generate_id("SS", now)

        session_record: fws_types_dialogue_script.FwsSessionInsertRecord = {
            "session_id": session_id,
            "root_script_id": "",
            "root_script_title": "",
            "title": f"新規実行記録 ({session_date} {session_time})",
            "category": category.strip(),
            "session_date": session_date,
            "session_time": session_time,
            "status": fws_const_dialogue_script.SESSION_STATUS_IN_PROGRESS,
            "memo": "",
            "created_at": now_iso,
            "updated_at": now_iso,
        }
        initial_step: fws_types_dialogue_script.FwsSessionStepInsertRecord = {
            "session_step_id": fws_business_dialogue_script.generate_id("SR", now),
            "session_id": session_id,
            "step_order": 1,
            "depth": 0,
            "direction": fws_const_dialogue_script.DIRECTION_OUT,
            "summary": "",
            "content": "",
            "actual_response": "",
            "step_status": fws_const_dialogue_script.STEP_STATUS_ACTIVE,
            "executed_time": "",
            "origin_type": fws_const_dialogue_script.ORIGIN_MANUAL,
            "source_script_id": "",
            "source_script_title": "",
            "source_step_id": "",
            "applied_branch_label": "",
            "applied_switch_mode": "",
            "applied_target_script_id": "",
            "applied_target_script_title": "",
            "created_at": now_iso,
            "updated_at": now_iso,
        }
        self._session_dao.create_session_with_snapshot(session_record, [initial_step], [])
        return session_id

    def get_session_steps(
        self,
        session_id: str,
    ) -> list[fws_types_dialogue_script.FwsSessionStepRecord]:
        """
        Summary:
            指定セッションの実行ステップ一覧へ分岐候補件数・サマリを付与して返却します。
        Args:
            session_id: str - 対象セッションID。
        Returns:
            list[fws_types_dialogue_script.FwsSessionStepRecord] - サマリ付与済み実行ステップ一覧。
        Example:
            steps = business.get_session_steps("SS1")
            # -> [{'session_step_id': 'SR1', 'branch_count': 2, ...}]
        """
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_dao.select_session_steps(session_id)
        )
        branches: list[fws_types_dialogue_script.FwsSessionBranchRecord] = (
            self._session_dao.select_session_branches_by_session(session_id)
        )
        branch_map: dict[str, list[fws_types_dialogue_script.FwsSessionBranchRecord]] = {}
        for branch in branches:
            branch_map.setdefault(branch["session_step_id"], []).append(branch)

        for step in steps:
            step_branches: list[fws_types_dialogue_script.FwsSessionBranchRecord] = (
                branch_map.get(step["session_step_id"], [])
            )
            step["branch_count"] = len(step_branches)
            step["branch_summary"] = fws_business_dialogue_script.build_branch_summary(
                step_branches
            )
        return steps

    def get_session_step(
        self,
        session_step_id: str,
    ) -> fws_types_dialogue_script.FwsSessionStepRecord:
        """
        Summary:
            指定実行ステップIDの単件レコードを取得します。
        Args:
            session_step_id: str - 実行ステップID。
        Returns:
            fws_types_dialogue_script.FwsSessionStepRecord - 実行ステップ辞書。
        Raises:
            ValueError: 対象の未削除実行ステップが存在しない場合。
        Example:
            step = business.get_session_step("SR1")
            # -> {'session_step_id': 'SR1', ...}
        """
        step: fws_types_dialogue_script.FwsSessionStepRecord = (
            self._session_dao.select_session_step_by_id(session_step_id)
        )
        step_branches: list[fws_types_dialogue_script.FwsSessionBranchRecord] = (
            self._session_dao.select_session_branches_by_step(session_step_id)
        )
        step["branch_count"] = len(step_branches)
        step["branch_summary"] = fws_business_dialogue_script.build_branch_summary(
            step_branches
        )
        return step

    def get_session_step_branches(
        self,
        session_step_id: str,
    ) -> list[fws_types_dialogue_script.FwsSessionBranchRecord]:
        """
        Summary:
            指定実行ステップの分岐スナップショット一覧を取得します。
        Args:
            session_step_id: str - 対象実行ステップID。
        Returns:
            list[fws_types_dialogue_script.FwsSessionBranchRecord] - 分岐スナップショット一覧。
        Example:
            branches = business.get_session_step_branches("SR1")
            # -> [{'session_branch_id': 'SB1', ...}]
        """
        return self._session_dao.select_session_branches_by_step(session_step_id)

    def insert_session_step(
        self,
        session_id: str,
        direction: str,
        anchor_session_step_id: str = "",
        insert_above: bool = False,
        summary: str = "",
        content: str = "",
    ) -> str:
        """
        Summary:
            実行セッション中にイレギュラー対応用の手動ステップを任意位置へ挿入します。
        Description:
            基準行の depth を継承して自然な階層で差し込み、origin_type は manual として記録します。
        Args:
            session_id: str - 対象セッションID。
            direction: str - 方向（out / in / note）。
            anchor_session_step_id: str - 基準行ID（空文字時は末尾追加）。
            insert_above: bool - True は直上、False は直下。
            summary: str - 見出し文字列。
            content: str - 本文文字列。
        Returns:
            str - 挿入された新実行ステップID。
        Raises:
            ValueError: 方向が不正、またはセッションが存在しない場合。
        Example:
            step_id = business.insert_session_step("SS1", "in", anchor_session_step_id="SR1")
            # -> 'SR...'
        """
        if direction not in fws_const_dialogue_script.DIRECTION_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_DIRECTION
                )
            )
        self._session_dao.select_session_by_id(session_id)

        existing_steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_dao.select_session_steps(session_id)
        )
        ordered_ids: list[str] = [step["session_step_id"] for step in existing_steps]
        insert_index: int | None = fws_business_dialogue_script.resolve_insert_index(
            ordered_ids,
            anchor_session_step_id,
            insert_above,
        )
        inherited_depth: int = 0
        if anchor_session_step_id:
            for step in existing_steps:
                if step["session_step_id"] == anchor_session_step_id:
                    inherited_depth = step["depth"]
                    break

        initial_status: str = (
            fws_const_dialogue_script.STEP_STATUS_ACTIVE
            if not existing_steps
            else fws_const_dialogue_script.STEP_STATUS_PENDING
        )

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")
        new_session_step_id: str = fws_business_dialogue_script.generate_id("SR", now)
        self._session_dao.insert_session_step(
            {
                "session_step_id": new_session_step_id,
                "session_id": session_id,
                "step_order": len(existing_steps) + 1,
                "depth": inherited_depth,
                "direction": direction,
                "summary": summary.strip(),
                "content": content.rstrip("\r\n"),
                "actual_response": "",
                "step_status": initial_status,
                "executed_time": "",
                "origin_type": fws_const_dialogue_script.ORIGIN_MANUAL,
                "source_script_id": "",
                "source_script_title": "",
                "source_step_id": "",
                "applied_branch_label": "",
                "applied_switch_mode": "",
                "applied_target_script_id": "",
                "applied_target_script_title": "",
                "created_at": now_iso,
                "updated_at": now_iso,
            },
            insert_index,
        )
        return new_session_step_id

    def update_session_step(
        self,
        session_step_id: str,
        form_input: fws_types_dialogue_script.FwsSessionStepFormInput,
    ) -> None:
        """
        Summary:
            実行ステップの入力内容を検証して更新します。
        Args:
            session_step_id: str - 更新対象実行ステップID。
            form_input: fws_types_dialogue_script.FwsSessionStepFormInput - 入力辞書。
        Returns:
            None - 戻り値なし。
        Raises:
            ValueError: 方向・状態が不正、または実施時刻の形式が不正な場合。
        Example:
            business.update_session_step("SR1", form_input)
            # -> None
        """
        direction: str = form_input["direction"].strip()
        if direction not in fws_const_dialogue_script.DIRECTION_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_DIRECTION
                )
            )
        step_status: str = form_input["step_status"].strip()
        if step_status not in fws_const_dialogue_script.STEP_STATUS_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_STEP_STATUS
                )
            )
        trimmed_time: str = form_input["executed_time"].strip()
        normalized_time: str = ""
        if trimmed_time:
            normalized_time = self._validate_time(
                trimmed_time,
                fws_const_dialogue_script.MSG_WARN_EXECUTED_TIME_INVALID,
            )

        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.update_session_step(
            {
                "session_step_id": session_step_id,
                "direction": direction,
                "summary": form_input["summary"].strip(),
                "content": form_input["content"].rstrip("\r\n"),
                "actual_response": form_input["actual_response"].rstrip("\r\n"),
                "step_status": step_status,
                "executed_time": normalized_time,
                "updated_at": now_iso,
            }
        )

    def move_session_step(
        self,
        session_id: str,
        session_step_id: str,
        delta: int,
    ) -> bool:
        """
        Summary:
            指定実行ステップを上下（delta=-1 / +1）へ1行移動します。
        Args:
            session_id: str - 所属セッションID。
            session_step_id: str - 移動対象実行ステップID。
            delta: int - 移動量。
        Returns:
            bool - 移動した場合は True、端到達等で未移動の場合は False。
        Example:
            moved = business.move_session_step("SS1", "SR2", -1)
            # -> True
        """
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_dao.select_session_steps(session_id)
        )
        ordered_ids: list[str] = [step["session_step_id"] for step in steps]
        new_ordered_ids: list[str] | None = fws_business_dialogue_script.compute_moved_order(
            ordered_ids,
            session_step_id,
            delta,
        )
        if new_ordered_ids is None:
            return False
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.reorder_session_steps(session_id, new_ordered_ids, now_iso)
        return True

    def reorder_session_steps(
        self,
        session_id: str,
        ordered_step_ids: list[str],
    ) -> None:
        """
        Summary:
            ドラッグ＆ドロップ等の並び替え結果に従い実行ステップ順を永続化します。
        Args:
            session_id: str - 所属セッションID。
            ordered_step_ids: list[str] - 新しい順序の実行ステップID一覧。
        Returns:
            None - 戻り値なし。
        Example:
            business.reorder_session_steps("SS1", ["SR2", "SR1"])
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.reorder_session_steps(session_id, ordered_step_ids, now_iso)

    def delete_session_step(self, session_id: str, session_step_id: str) -> None:
        """
        Summary:
            指定実行ステップおよび配下分岐スナップショットを論理削除します。
        Args:
            session_id: str - 所属セッションID。
            session_step_id: str - 削除対象実行ステップID。
        Returns:
            None - 戻り値なし。
        Example:
            business.delete_session_step("SS1", "SR1")
            # -> None
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.logical_delete_session_step(session_id, session_step_id, now_iso)

    def complete_step_and_advance(
        self,
        session_id: str,
        session_step_id: str,
        step_form_input: fws_types_dialogue_script.FwsSessionStepFormInput | None = None,
    ) -> tuple[str, bool]:
        """
        Summary:
            現在入力を保存した上でステップを「完了」にし、次の未着手/進行中ステップを進行中へ移します。
        Args:
            session_id: str - 所属セッションID。
            session_step_id: str - 完了対象実行ステップID。
            step_form_input: fws_types_dialogue_script.FwsSessionStepFormInput | None - 事前保存する入力辞書。
        Returns:
            tuple[str, bool] - (次の進行中ステップID または空文字, 全ステップが終了したか)。
        Example:
            next_id, all_done = business.complete_step_and_advance("SS1", "SR1")
            # -> ('SR2', False)
        """
        return self._advance_step(
            session_id,
            session_step_id,
            fws_const_dialogue_script.STEP_STATUS_DONE,
            step_form_input,
        )

    def skip_step_and_advance(
        self,
        session_id: str,
        session_step_id: str,
        step_form_input: fws_types_dialogue_script.FwsSessionStepFormInput | None = None,
    ) -> tuple[str, bool]:
        """
        Summary:
            現在入力を保存した上でステップを「スキップ」にし、次の未着手/進行中ステップを進行中へ移します。
        Args:
            session_id: str - 所属セッションID。
            session_step_id: str - スキップ対象実行ステップID。
            step_form_input: fws_types_dialogue_script.FwsSessionStepFormInput | None - 事前保存する入力辞書。
        Returns:
            tuple[str, bool] - (次の進行中ステップID または空文字, 全ステップが終了したか)。
        Example:
            next_id, all_done = business.skip_step_and_advance("SS1", "SR1")
            # -> ('SR2', False)
        """
        return self._advance_step(
            session_id,
            session_step_id,
            fws_const_dialogue_script.STEP_STATUS_SKIPPED,
            step_form_input,
        )

    def count_recorded_steps_after(
        self,
        session_id: str,
        anchor_session_step_id: str,
    ) -> int:
        """
        Summary:
            指定ステップより後に存在する記録済み（未着手以外または実返答あり）ステップ件数を数えます。
        Description:
            後続切替（replace）実行時の上書き確認ダイアログ表示判定に使用します。
        Args:
            session_id: str - 対象セッションID。
            anchor_session_step_id: str - 基準実行ステップID。
        Returns:
            int - 記録済み後続ステップ件数。
        Raises:
            ValueError: 基準ステップが存在しない場合。
        Example:
            count = business.count_recorded_steps_after("SS1", "SR2")
            # -> 1
        """
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_dao.select_session_steps(session_id)
        )
        anchor_order: int | None = None
        for step in steps:
            if step["session_step_id"] == anchor_session_step_id:
                anchor_order = step["step_order"]
                break
        if anchor_order is None:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_STEP_NOT_FOUND,
                    [anchor_session_step_id],
                )
            )
        count: int = 0
        for step in steps:
            if step["step_order"] > anchor_order:
                if (
                    step["step_status"] != fws_const_dialogue_script.STEP_STATUS_PENDING
                    or step["actual_response"].strip() != ""
                ):
                    count += 1
        return count

    def apply_session_branch(
        self,
        session_id: str,
        anchor_session_step_id: str,
        session_branch_id: str,
        current_step_input: fws_types_dialogue_script.FwsSessionStepFormInput | None = None,
    ) -> tuple[str, int, str]:
        """
        Summary:
            定義済みの分岐条件スナップショットを適用して後続切替または途中差し込みを実行します。
        Args:
            session_id: str - 対象セッションID。
            anchor_session_step_id: str - 分岐元実行ステップID。
            session_branch_id: str - 適用する分岐スナップショットID。
            current_step_input: fws_types_dialogue_script.FwsSessionStepFormInput | None - 事前保存する入力辞書。
        Returns:
            tuple[str, int, str] - (展開先頭実行ステップID, 展開件数, 切替先台本名)。
        Raises:
            ValueError: 分岐または切替先台本が存在しない、またはステップ0件の場合。
        Example:
            first_id, count, target_title = business.apply_session_branch("SS1", "SR2", "SB1")
            # -> ('SR...', 3, '例外対応フロー')
        """
        if current_step_input is not None:
            self.update_session_step(anchor_session_step_id, current_step_input)

        branch: fws_types_dialogue_script.FwsSessionBranchRecord = (
            self._session_dao.select_session_branch_by_id(session_branch_id)
        )
        if (
            branch["session_id"] != session_id
            or branch["session_step_id"] != anchor_session_step_id
        ):
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_BRANCH_NOT_FOUND,
                    [session_branch_id],
                )
            )

        return self._apply_script_transition(
            session_id=session_id,
            anchor_session_step_id=anchor_session_step_id,
            target_script_id=branch["target_script_id"],
            switch_mode=branch["switch_mode"],
            condition_label=branch["condition_label"],
        )

    def apply_adhoc_script_switch(
        self,
        session_id: str,
        anchor_session_step_id: str,
        target_script_id: str,
        switch_mode: str,
        condition_label: str = "",
        current_step_input: fws_types_dialogue_script.FwsSessionStepFormInput | None = None,
    ) -> tuple[str, int, str]:
        """
        Summary:
            事前定義されていない任意台本をその場で後続切替または途中差し込みします。
        Args:
            session_id: str - 対象セッションID。
            anchor_session_step_id: str - 基準実行ステップID。
            target_script_id: str - 切替・差し込み先台本ID。
            switch_mode: str - 切替方式（replace / insert）。
            condition_label: str - 任意メモラベル（空時は '手動切替' または '手動差込'）。
            current_step_input: fws_types_dialogue_script.FwsSessionStepFormInput | None - 事前保存する入力辞書。
        Returns:
            tuple[str, int, str] - (展開先頭実行ステップID, 展開件数, 切替先台本名)。
        Raises:
            ValueError: 切替方式不正、切替先未選択/不在、またはステップ0件の場合。
        Example:
            first_id, count, target_title = business.apply_adhoc_script_switch(
                "SS1", "SR2", "SC3", "insert", "想定外の質問"
            )
            # -> ('SR...', 2, '保留・確認フロー')
        """
        if switch_mode not in fws_const_dialogue_script.SWITCH_MODE_LABELS:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_INVALID_SWITCH_MODE
                )
            )
        trimmed_target_id: str = target_script_id.strip()
        if not trimmed_target_id:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_ADHOC_TARGET_REQUIRED
                )
            )
        if current_step_input is not None:
            self.update_session_step(anchor_session_step_id, current_step_input)

        resolved_label: str = condition_label.strip()
        if not resolved_label:
            resolved_label = (
                "手動切替"
                if switch_mode == fws_const_dialogue_script.SWITCH_MODE_REPLACE
                else "手動差込"
            )
        return self._apply_script_transition(
            session_id=session_id,
            anchor_session_step_id=anchor_session_step_id,
            target_script_id=trimmed_target_id,
            switch_mode=switch_mode,
            condition_label=resolved_label,
        )

    def format_session_transcript(self, session_id: str) -> str:
        """
        Summary:
            実行セッションのやり取り・実返答・分岐履歴をコピーしやすいテキスト形式で整形します。
        Args:
            session_id: str - 対象セッションID。
        Returns:
            str - 整形済みトランスクリプト文字列。
        Example:
            text = business.format_session_transcript("SS1")
            # -> '【実行記録】...'
        """
        session: fws_types_dialogue_script.FwsSessionRecord = (
            self._session_dao.select_session_by_id(session_id)
        )
        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_dao.select_session_steps(session_id)
        )
        status_label: str = fws_const_dialogue_script.SESSION_STATUS_LABELS.get(
            session["status"],
            session["status"],
        )
        lines: list[str] = [
            f"【実行記録】{session['title']}",
            f"日時: {session['session_date']} {session['session_time']} / 状態: {status_label}",
        ]
        if session["category"]:
            lines.append(f"カテゴリ: {session['category']}")
        if session["root_script_title"]:
            lines.append(f"開始台本: {session['root_script_title']}")
        lines.append("-" * 60)

        for step in steps:
            symbol: str = fws_const_dialogue_script.STEP_STATUS_SYMBOLS.get(
                step["step_status"],
                "○",
            )
            arrow: str = fws_const_dialogue_script.DIRECTION_ARROWS.get(
                step["direction"],
                "→",
            )
            indent: str = f"{'  ' * step['depth']}↳ " if step["depth"] > 0 else ""
            time_part: str = f"{step['executed_time']} " if step["executed_time"] else ""
            header_text: str = f"#{step['step_order']:02d} [{symbol}] {time_part}{indent}{arrow}"
            if step["summary"]:
                header_text = f"{header_text} {step['summary']}"
            lines.append(header_text)

            body_indent: str = "    " + ("  " * step["depth"])
            if step["content"]:
                for content_line in step["content"].splitlines():
                    lines.append(f"{body_indent}{content_line}")
            if step["actual_response"]:
                resp_lines: list[str] = step["actual_response"].splitlines()
                lines.append(f"{body_indent}実返答: {resp_lines[0]}")
                for extra_line in resp_lines[1:]:
                    lines.append(f"{body_indent}        {extra_line}")
            if step["applied_switch_mode"]:
                mode_short: str = fws_const_dialogue_script.SWITCH_MODE_SHORT_LABELS.get(
                    step["applied_switch_mode"],
                    step["applied_switch_mode"],
                )
                lines.append(
                    f"{body_indent}[分岐適用: {mode_short}] "
                    f"{step['applied_branch_label']} → {step['applied_target_script_title']}"
                )
        return "\n".join(lines)

    def get_current_date_str(self) -> str:
        """
        Summary:
            現在日付を YYYY-MM-DD 形式で返却します。
        Args:
            なし
        Returns:
            str - 現在日付文字列。
        Example:
            today = business.get_current_date_str()
            # -> '2026-12-30'
        """
        return datetime.now().strftime(fws_const_dialogue_script.DATE_FORMAT)

    def get_current_time_str(self) -> str:
        """
        Summary:
            現在時刻を HH:MM 形式で返却します。
        Args:
            なし
        Returns:
            str - 現在時刻文字列。
        Example:
            now_time = business.get_current_time_str()
            # -> '10:30'
        """
        return datetime.now().strftime(fws_const_dialogue_script.TIME_FORMAT)
    #endregion

    #region Private Methods
    def _advance_step(
        self,
        session_id: str,
        session_step_id: str,
        new_status: str,
        step_form_input: fws_types_dialogue_script.FwsSessionStepFormInput | None,
    ) -> tuple[str, bool]:
        """
        Summary:
            対象ステップの入力を保存した上で指定ステータスへ遷移し、次ステップを進行中化します。
        Args:
            session_id: str - セッションID。
            session_step_id: str - 対象実行ステップID。
            new_status: str - 遷移先ステータス（done / skipped）。
            step_form_input: fws_types_dialogue_script.FwsSessionStepFormInput | None - 事前保存入力。
        Returns:
            tuple[str, bool] - (次の進行中ステップID または空文字, 全ステップ終了フラグ)。
        """
        if step_form_input is not None:
            self.update_session_step(session_step_id, step_form_input)

        steps: list[fws_types_dialogue_script.FwsSessionStepRecord] = (
            self._session_dao.select_session_steps(session_id)
        )
        current_index: int = -1
        for index, step in enumerate(steps):
            if step["session_step_id"] == session_step_id:
                current_index = index
                break
        if current_index < 0:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_STEP_NOT_FOUND,
                    [session_step_id],
                )
            )

        current_step: fws_types_dialogue_script.FwsSessionStepRecord = steps[current_index]
        executed_time: str = (
            current_step["executed_time"]
            if current_step["executed_time"]
            else self.get_current_time_str()
        )
        next_active_step_id: str = ""
        for step in steps[current_index + 1 :]:
            if step["step_status"] in (
                fws_const_dialogue_script.STEP_STATUS_PENDING,
                fws_const_dialogue_script.STEP_STATUS_ACTIVE,
            ):
                next_active_step_id = step["session_step_id"]
                break

        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._session_dao.advance_step_status(
            session_id=session_id,
            current_step_id=session_step_id,
            new_status=new_status,
            executed_time=executed_time,
            next_active_step_id=next_active_step_id,
            updated_at=now_iso,
        )

        finished_statuses: set[str] = {
            fws_const_dialogue_script.STEP_STATUS_DONE,
            fws_const_dialogue_script.STEP_STATUS_SKIPPED,
        }
        all_finished: bool = all(
            (step["session_step_id"] == session_step_id)
            or (step["step_status"] in finished_statuses)
            for step in steps
        )
        return (next_active_step_id, all_finished)

    def _apply_script_transition(
        self,
        session_id: str,
        anchor_session_step_id: str,
        target_script_id: str,
        switch_mode: str,
        condition_label: str,
    ) -> tuple[str, int, str]:
        """
        Summary:
            指定台本を後続切替または途中差し込みとして対象セッションへ原子的に展開します。
        Args:
            session_id: str - 対象セッションID。
            anchor_session_step_id: str - トリガー実行ステップID。
            target_script_id: str - 切替先台本ID。
            switch_mode: str - 切替方式（replace / insert）。
            condition_label: str - 適用条件ラベル。
        Returns:
            tuple[str, int, str] - (先頭展開ステップID, 展開件数, 切替先台本名)。
        Raises:
            ValueError: 切替先台本不在・ステップ0件・アンカー不在の場合。
        """
        anchor: fws_types_dialogue_script.FwsSessionStepRecord = (
            self._session_dao.select_session_step_by_id(anchor_session_step_id)
        )
        if anchor["session_id"] != session_id:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_SESSION_STEP_NOT_FOUND,
                    [anchor_session_step_id],
                )
            )
        try:
            target_script: fws_types_dialogue_script.FwsScriptRecord = (
                self._script_dao.select_script_by_id(target_script_id)
            )
        except ValueError as err:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_BRANCH_TARGET_NOT_FOUND
                )
            ) from err

        target_steps: list[fws_types_dialogue_script.FwsScriptStepRecord] = (
            self._script_dao.select_script_steps(target_script_id)
        )
        if not target_steps:
            raise ValueError(
                fws_const_dialogue_script.get_message(
                    fws_const_dialogue_script.MSG_WARN_TARGET_SCRIPT_EMPTY
                )
            )
        target_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] = (
            self._script_dao.select_branches_by_script(target_script_id)
        )

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")
        anchor_status: str = (
            fws_const_dialogue_script.STEP_STATUS_DONE
            if anchor["step_status"]
            in (
                fws_const_dialogue_script.STEP_STATUS_PENDING,
                fws_const_dialogue_script.STEP_STATUS_ACTIVE,
            )
            else anchor["step_status"]
        )
        anchor_executed_time: str = (
            anchor["executed_time"]
            if anchor["executed_time"]
            else now.strftime(fws_const_dialogue_script.TIME_FORMAT)
        )

        if switch_mode == fws_const_dialogue_script.SWITCH_MODE_INSERT:
            new_depth: int = min(
                anchor["depth"] + 1,
                fws_const_dialogue_script.MAX_INSERT_DEPTH,
            )
            origin_type: str = fws_const_dialogue_script.ORIGIN_BRANCH_INSERT
        else:
            new_depth = anchor["depth"]
            origin_type = fws_const_dialogue_script.ORIGIN_BRANCH_REPLACE

        new_step_records, new_branch_records = self._build_snapshot_records(
            session_id=session_id,
            source_script=target_script,
            source_steps=target_steps,
            source_branches=target_branches,
            depth=new_depth,
            origin_type=origin_type,
            first_step_active=True,
            now=now,
            now_iso=now_iso,
        )
        self._session_dao.apply_branch_transition(
            session_id=session_id,
            anchor_session_step_id=anchor_session_step_id,
            anchor_step_status=anchor_status,
            anchor_executed_time=anchor_executed_time,
            applied_branch_label=condition_label,
            switch_mode=switch_mode,
            target_script_id=target_script["script_id"],
            target_script_title=target_script["title"],
            new_step_records=new_step_records,
            new_branch_records=new_branch_records,
            updated_at=now_iso,
        )
        return (
            new_step_records[0]["session_step_id"],
            len(new_step_records),
            target_script["title"],
        )

    @staticmethod
    def _build_snapshot_records(
        session_id: str,
        source_script: fws_types_dialogue_script.FwsScriptRecord,
        source_steps: list[fws_types_dialogue_script.FwsScriptStepRecord],
        source_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord],
        depth: int,
        origin_type: str,
        first_step_active: bool,
        now: datetime,
        now_iso: str,
    ) -> tuple[
        list[fws_types_dialogue_script.FwsSessionStepInsertRecord],
        list[fws_types_dialogue_script.FwsSessionBranchInsertRecord],
    ]:
        """
        Summary:
            台本ステップ群・分岐群から実行セッション登録用スナップショットレコード群を生成します。
        Args:
            session_id: str - 登録先セッションID。
            source_script: fws_types_dialogue_script.FwsScriptRecord - 元台本。
            source_steps: list[fws_types_dialogue_script.FwsScriptStepRecord] - 元ステップ群。
            source_branches: list[fws_types_dialogue_script.FwsScriptBranchRecord] - 元分岐群。
            depth: int - 展開階層。
            origin_type: str - 出典種別コード。
            first_step_active: bool - 先頭ステップを進行中状態にする場合は True。
            now: datetime - ID採番基準日時。
            now_iso: str - 作成・更新日時（ISO 8601 形式）。
        Returns:
            tuple[list[FwsSessionStepInsertRecord], list[FwsSessionBranchInsertRecord]] - 変換結果タプル。
        """
        step_id_map: dict[str, str] = {}
        step_records: list[fws_types_dialogue_script.FwsSessionStepInsertRecord] = []
        for index, step in enumerate(source_steps):
            new_session_step_id: str = fws_business_dialogue_script.generate_id("SR", now)
            step_id_map[step["step_id"]] = new_session_step_id
            step_status: str = (
                fws_const_dialogue_script.STEP_STATUS_ACTIVE
                if (first_step_active and index == 0)
                else fws_const_dialogue_script.STEP_STATUS_PENDING
            )
            step_records.append(
                {
                    "session_step_id": new_session_step_id,
                    "session_id": session_id,
                    "step_order": index + 1,
                    "depth": depth,
                    "direction": step["direction"],
                    "summary": step["summary"],
                    "content": step["content"],
                    "actual_response": "",
                    "step_status": step_status,
                    "executed_time": "",
                    "origin_type": origin_type,
                    "source_script_id": source_script["script_id"],
                    "source_script_title": source_script["title"],
                    "source_step_id": step["step_id"],
                    "applied_branch_label": "",
                    "applied_switch_mode": "",
                    "applied_target_script_id": "",
                    "applied_target_script_title": "",
                    "created_at": now_iso,
                    "updated_at": now_iso,
                }
            )

        branch_records: list[fws_types_dialogue_script.FwsSessionBranchInsertRecord] = []
        for branch in source_branches:
            mapped_session_step_id: str | None = step_id_map.get(branch["step_id"])
            if mapped_session_step_id is None:
                continue
            branch_records.append(
                {
                    "session_branch_id": fws_business_dialogue_script.generate_id("SB", now),
                    "session_id": session_id,
                    "session_step_id": mapped_session_step_id,
                    "display_order": branch["display_order"],
                    "condition_label": branch["condition_label"],
                    "switch_mode": branch["switch_mode"],
                    "target_script_id": branch["target_script_id"],
                    "target_script_title": branch["target_script_title"],
                    "memo": branch["memo"],
                    "created_at": now_iso,
                    "updated_at": now_iso,
                }
            )
        return (step_records, branch_records)

    @staticmethod
    def _validate_time(time_text: str, error_message_id: str) -> str:
        """
        Summary:
            時刻文字列が厳密な HH:MM 形式（00:00〜23:59）であることを検証します。
        Args:
            time_text: str - 検証対象の時刻文字列。
            error_message_id: str - 不正時に使用する共通マスタメッセージID。
        Returns:
            str - 検証済み HH:MM 文字列。
        Raises:
            ValueError: HH:MM 厳密形式でない場合。
        """
        try:
            parsed: datetime = datetime.strptime(time_text, fws_const_dialogue_script.TIME_FORMAT)
        except ValueError as err:
            raise ValueError(fws_const_dialogue_script.get_message(error_message_id)) from err
        formatted: str = parsed.strftime(fws_const_dialogue_script.TIME_FORMAT)
        if time_text != formatted:
            raise ValueError(fws_const_dialogue_script.get_message(error_message_id))
        return formatted
    #endregion
#endregion
