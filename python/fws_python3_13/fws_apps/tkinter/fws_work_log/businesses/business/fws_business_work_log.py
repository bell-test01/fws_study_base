"""
Summary:
    行動記録ツールの業務ロジックモジュール。
Description:
    行動記録の入力検証、日付・時間書式チェック、ID 採番、登録・更新・論理削除、
    行動タグおよび日付期間による検索、ならびに行動タグ候補一覧の統合を担当します。
Attachment:
    なし
Version:
    1.0.0.0
"""
#region imports
from datetime import datetime
from pathlib import Path
import uuid

from fws_apps.tkinter.fws_work_log.businesses.database_access import (
    fws_database_access_work_log,
)
from fws_apps.tkinter.fws_work_log.constant import fws_const_work_log
from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
#endregion


#region classes
class FwsBusinessWorkLog:
    """
    Summary:
        行動記録管理の業務ロジックを提供するクラス。
    Description:
        下位層の FwsDatabaseAccessWorkLog を内部で生成し、
        行動記録の検索・単件取得・登録／更新・論理削除・タグ候補統合を提供します。
    Example:
        fws_business_work_log_obj = FwsBusinessWorkLog(Path("db/fws_work_log.db"))
        # -> <FwsBusinessWorkLog object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            行動記録業務ロジックを初期化し、内部 DAO を生成します。
        Description:
            指定された DB パスで FwsDatabaseAccessWorkLog インスタンスを生成して保持します。
        Args:
            db_path: Path - 自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_work_log_obj = FwsBusinessWorkLog(Path("db/fws_work_log.db"))
            # -> <FwsBusinessWorkLog object>
        """
        self._fws_database_access_work_log_obj: (
            fws_database_access_work_log.FwsDatabaseAccessWorkLog
        ) = fws_database_access_work_log.FwsDatabaseAccessWorkLog(db_path)
        """fws_database_access_work_log.FwsDatabaseAccessWorkLog - work_logs テーブル DAO"""
    #endregion

    #region Public Methods
    def search_work_logs(
        self,
        criteria: fws_types_work_log.FwsWorkLogSearchCriteria,
    ) -> list[fws_types_work_log.FwsWorkLogRecord]:
        """
        Summary:
            検索条件を検証した上で条件に一致する行動記録一覧を取得します。
        Description:
            開始日・終了日が指定されている場合は YYYY-MM-DD の実在日付および前後関係を検証し、
            DAO へ委譲して日時降順の行動記録一覧を返却します。
        Args:
            criteria: fws_types_work_log.FwsWorkLogSearchCriteria - 行動タグ・開始日・終了日の検索条件辞書。
        Returns:
            list[fws_types_work_log.FwsWorkLogRecord] - 条件に一致する未削除の行動記録一覧。
        Raises:
            ValueError: 開始日・終了日の書式が不正、または開始日が終了日より後の場合。
        Example:
            rows = fws_business_work_log_obj.search_work_logs(
                {"action_tag": "調査", "date_from": "2026-12-01", "date_to": "2026-12-31"}
            )
            # -> [{'log_id': 'L...', 'action_tag': '調査', ...}]
        """
        trimmed_tag: str = criteria["action_tag"].strip()
        trimmed_date_from: str = criteria["date_from"].strip()
        trimmed_date_to: str = criteria["date_to"].strip()

        normalized_from: str = ""
        if trimmed_date_from:
            normalized_from = self._validate_date(
                trimmed_date_from,
                fws_const_work_log.MSG_WARN_SEARCH_DATE_FROM_INVALID,
            )

        normalized_to: str = ""
        if trimmed_date_to:
            normalized_to = self._validate_date(
                trimmed_date_to,
                fws_const_work_log.MSG_WARN_SEARCH_DATE_TO_INVALID,
            )

        if normalized_from and normalized_to and normalized_from > normalized_to:
            raise ValueError(
                fws_const_work_log.get_message(
                    fws_const_work_log.MSG_WARN_SEARCH_DATE_RANGE_INVALID
                )
            )

        return self._fws_database_access_work_log_obj.select_work_logs(
            action_tag=trimmed_tag,
            date_from=normalized_from,
            date_to=normalized_to,
        )

    def get_work_log(self, log_id: str) -> fws_types_work_log.FwsWorkLogRecord:
        """
        Summary:
            指定された行動記録IDの詳細レコードを取得します。
        Description:
            DAO へ委譲して未削除の行動記録1件を返却します。
        Args:
            log_id: str - 取得対象の行動記録ID。
        Returns:
            fws_types_work_log.FwsWorkLogRecord - 取得した行動記録レコード辞書。
        Raises:
            ValueError: 対象の未削除行動記録が存在しない場合。
        Example:
            row = fws_business_work_log_obj.get_work_log("L20261230093000123_ab12")
            # -> {'log_id': 'L20261230093000123_ab12', 'action_tag': '調査', ...}
        """
        return self._fws_database_access_work_log_obj.select_work_log_by_id(log_id)

    def get_action_tag_candidates(self) -> list[str]:
        """
        Summary:
            共通マスタの既定タグと DB 登録済みタグを統合した行動タグ候補一覧を取得します。
        Description:
            共通マスタ（GC0002）の定義順を優先して先頭に配置し、
            DB の未削除レコードに存在する独自タグを重複排除した上で末尾へ追加して返却します。
        Args:
            なし
        Returns:
            list[str] - 重複排除済みの行動タグ候補リスト。
        Example:
            tags = fws_business_work_log_obj.get_action_tag_candidates()
            # -> ['調査', '設計', '実装', ...]
        """
        candidates: list[str] = []
        seen: set[str] = set()
        for tag in fws_const_work_log.DEFAULT_ACTION_TAGS:
            cleaned: str = tag.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                candidates.append(cleaned)

        db_tags: list[str] = (
            self._fws_database_access_work_log_obj.select_distinct_action_tags()
        )
        for tag in db_tags:
            cleaned = tag.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                candidates.append(cleaned)
        return candidates

    def save_work_log(
        self,
        log_id: str,
        form_input: fws_types_work_log.FwsWorkLogFormInput,
    ) -> tuple[str, bool]:
        """
        Summary:
            行動記録を検証して新規登録または上書き更新し、(行動記録ID, 新規フラグ) を返却します。
        Description:
            行動タグの必須チェックおよび日付（YYYY-MM-DD）・時間（HH:MM）の厳密な書式検証を行います。
            log_id が空文字の場合は新規採番して INSERT し、非空の場合は既存レコードを UPDATE します。
        Args:
            log_id: str - 更新対象の行動記録ID（新規登録時は空文字）。
            form_input: fws_types_work_log.FwsWorkLogFormInput - フォームから取得した入力値辞書。
        Returns:
            tuple[str, bool] - (保存された行動記録ID, 新規登録の場合は True / 更新の場合は False)。
        Raises:
            ValueError: 行動タグ未入力、または日付・時間の形式が不正な場合。
        Example:
            saved_id, is_new = fws_business_work_log_obj.save_work_log(
                "",
                {"action_tag": "調査", "action_date": "2026-12-30", "action_time": "09:30", "memo": "確認"},
            )
            # -> ('L20261230093000123_ab12', True)
        """
        trimmed_tag: str = form_input["action_tag"].strip()
        if not trimmed_tag:
            raise ValueError(
                fws_const_work_log.get_message(fws_const_work_log.MSG_WARN_TAG_REQUIRED)
            )

        normalized_date: str = self._validate_date(
            form_input["action_date"].strip(),
            fws_const_work_log.MSG_WARN_DATE_INVALID,
        )
        normalized_time: str = self._validate_time(
            form_input["action_time"].strip(),
            fws_const_work_log.MSG_WARN_TIME_INVALID,
        )
        memo_text: str = form_input["memo"].rstrip("\r\n")

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")

        if log_id:
            self._fws_database_access_work_log_obj.update_work_log(
                {
                    "log_id": log_id,
                    "action_tag": trimmed_tag,
                    "action_date": normalized_date,
                    "action_time": normalized_time,
                    "memo": memo_text,
                    "updated_at": now_iso,
                }
            )
            return (log_id, False)

        new_log_id: str = (
            f"L{now:%Y%m%d%H%M%S}{now.microsecond // 1000:03d}_{uuid.uuid4().hex[:4]}"
        )
        self._fws_database_access_work_log_obj.insert_work_log(
            {
                "log_id": new_log_id,
                "action_tag": trimmed_tag,
                "action_date": normalized_date,
                "action_time": normalized_time,
                "memo": memo_text,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        )
        return (new_log_id, True)

    def delete_work_log(self, log_id: str) -> None:
        """
        Summary:
            指定した行動記録を論理削除します。
        Description:
            現在日時を更新日時として DAO の論理削除処理へ委譲します。
        Args:
            log_id: str - 削除対象の行動記録ID。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_work_log_obj.delete_work_log("L20261230093000123_ab12")
            # -> None（対象レコードを論理削除）
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._fws_database_access_work_log_obj.logical_delete_work_log(log_id, now_iso)

    def get_current_date_str(self) -> str:
        """
        Summary:
            現在日付を YYYY-MM-DD 形式の文字列で取得します。
        Description:
            フォームおよび検索条件の「今日」ボタン入力用に当日日付文字列を返却します。
        Args:
            なし
        Returns:
            str - 現在日付文字列（YYYY-MM-DD）。
        Example:
            today = fws_business_work_log_obj.get_current_date_str()
            # -> '2026-12-30'
        """
        return datetime.now().strftime(fws_const_work_log.DATE_FORMAT)

    def get_current_time_str(self) -> str:
        """
        Summary:
            現在時刻を HH:MM 形式の文字列で取得します。
        Description:
            フォームの初期値設定および「今」ボタン入力用に現在時刻文字列を返却します。
        Args:
            なし
        Returns:
            str - 現在時刻文字列（HH:MM）。
        Example:
            now_time = fws_business_work_log_obj.get_current_time_str()
            # -> '09:30'
        """
        return datetime.now().strftime(fws_const_work_log.TIME_FORMAT)
    #endregion

    #region Private Methods
    def _validate_date(self, date_text: str, error_message_id: str) -> str:
        """
        Summary:
            日付文字列が YYYY-MM-DD 形式の実在日付であることを検証します。
        Description:
            文字列長10文字の YYYY-MM-DD 厳密形式かつカレンダー上実在する日付かを判定し、
            不正な場合は共通マスタの警告メッセージ付き ValueError を送出します。
        Args:
            date_text: str - 検証対象の日付文字列（前後トリム済み）。
            error_message_id: str - 不正時に使用する共通マスタメッセージID。
        Returns:
            str - 検証済みの YYYY-MM-DD 文字列。
        Raises:
            ValueError: YYYY-MM-DD 形式でない、または実在しない日付の場合。
        """
        try:
            parsed: datetime = datetime.strptime(date_text, fws_const_work_log.DATE_FORMAT)
        except ValueError as err:
            raise ValueError(fws_const_work_log.get_message(error_message_id)) from err
        formatted: str = parsed.strftime(fws_const_work_log.DATE_FORMAT)
        # "2026-1-5" のような0埋め不足を弾き、DB の文字列範囲比較の整合性を保つ
        if date_text != formatted:
            raise ValueError(fws_const_work_log.get_message(error_message_id))
        return formatted

    def _validate_time(self, time_text: str, error_message_id: str) -> str:
        """
        Summary:
            時間文字列が HH:MM 形式の実在時刻であることを検証します。
        Description:
            文字列長5文字の HH:MM 厳密形式（00:00〜23:59）かを判定し、
            不正な場合は共通マスタの警告メッセージ付き ValueError を送出します。
        Args:
            time_text: str - 検証対象の時間文字列（前後トリム済み）。
            error_message_id: str - 不正時に使用する共通マスタメッセージID。
        Returns:
            str - 検証済みの HH:MM 文字列。
        Raises:
            ValueError: HH:MM 形式でない、または実在しない時刻の場合。
        """
        try:
            parsed: datetime = datetime.strptime(time_text, fws_const_work_log.TIME_FORMAT)
        except ValueError as err:
            raise ValueError(fws_const_work_log.get_message(error_message_id)) from err
        formatted: str = parsed.strftime(fws_const_work_log.TIME_FORMAT)
        # "9:5" のような0埋め不足を弾き、DB の文字列ソート順の整合性を保つ
        if time_text != formatted:
            raise ValueError(fws_const_work_log.get_message(error_message_id))
        return formatted
    #endregion
#endregion
