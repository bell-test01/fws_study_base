"""
Summary:
    行動記録ツールの用語集機能業務ロジックモジュール。
Description:
    用語レコードの入力検証、ID 採番、登録・更新・論理削除、
    半角／全角スペース区切りキーワードの分割によるAND検索、
    および業務・タイミング候補一覧の取得を担当します。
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
    fws_database_access_work_log_glossary,
)
from fws_apps.tkinter.fws_work_log.constant import fws_const_work_log
from fws_apps.tkinter.fws_work_log.constant import fws_types_work_log
#endregion


#region classes
class FwsBusinessWorkLogGlossary:
    """
    Summary:
        用語集管理の業務ロジックを提供するクラス。
    Description:
        下位層の FwsDatabaseAccessWorkLogGlossary を内部で生成し、
        業務・タイミング・スペース区切りANDキーワードによる検索、単件取得、
        新規・更新保存、論理削除、および入力候補一覧取得を提供します。
    Example:
        fws_business_work_log_glossary_obj = FwsBusinessWorkLogGlossary(Path("db/fws_work_log.db"))
        # -> <FwsBusinessWorkLogGlossary object>
    """

    #region Constructor
    def __init__(self, db_path: Path) -> None:
        """
        Summary:
            用語集業務ロジックを初期化し、内部 DAO を生成します。
        Description:
            指定された DB パスで FwsDatabaseAccessWorkLogGlossary インスタンスを生成して保持します。
        Args:
            db_path: Path - 自アプリ SQLite データベースファイルパス。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_work_log_glossary_obj = FwsBusinessWorkLogGlossary(Path("db/fws_work_log.db"))
            # -> <FwsBusinessWorkLogGlossary object>
        """
        self._fws_database_access_work_log_glossary_obj: (
            fws_database_access_work_log_glossary.FwsDatabaseAccessWorkLogGlossary
        ) = fws_database_access_work_log_glossary.FwsDatabaseAccessWorkLogGlossary(db_path)
        """fws_database_access_work_log_glossary.FwsDatabaseAccessWorkLogGlossary - glossary_entries テーブル DAO"""
    #endregion

    #region Public Methods
    def search_glossary_entries(
        self,
        criteria: fws_types_work_log.FwsGlossarySearchCriteria,
    ) -> list[fws_types_work_log.FwsGlossaryRecord]:
        """
        Summary:
            業務・タイミングおよびスペース区切りANDキーワードで用語一覧を検索します。
        Description:
            キーワード文字列に含まれる全角スペース・半角スペースを区切り文字として分解し、
            重複を除去したトークン列を DAO の AND 検索クエリへ渡します。
        Args:
            criteria: fws_types_work_log.FwsGlossarySearchCriteria - 業務・タイミング・キーワードの検索条件辞書。
        Returns:
            list[fws_types_work_log.FwsGlossaryRecord] - 条件に一致する未削除の用語一覧。
        Example:
            rows = fws_business_work_log_glossary_obj.search_glossary_entries(
                {"work_category": "障害対応", "timing": "", "keyword": "疎通　ping"}
            )
            # -> [{'entry_id': 'G...', 'term': '疎通確認', ...}]
        """
        trimmed_category: str = criteria["work_category"].strip()
        trimmed_timing: str = criteria["timing"].strip()
        keywords: list[str] = self._split_and_keywords(criteria["keyword"])
        return self._fws_database_access_work_log_glossary_obj.select_glossary_entries(
            work_category=trimmed_category,
            timing=trimmed_timing,
            keywords=keywords,
        )

    def get_glossary_entry(
        self,
        entry_id: str,
    ) -> fws_types_work_log.FwsGlossaryRecord:
        """
        Summary:
            指定された用語IDの詳細レコードを取得します。
        Description:
            DAO へ委譲して未削除の用語レコード1件を返却します。
        Args:
            entry_id: str - 取得対象の用語レコードID。
        Returns:
            fws_types_work_log.FwsGlossaryRecord - 取得した用語レコード辞書。
        Raises:
            ValueError: 対象の未削除用語レコードが存在しない場合。
        Example:
            row = fws_business_work_log_glossary_obj.get_glossary_entry("G20261230100000123_ab12")
            # -> {'entry_id': 'G20261230100000123_ab12', 'term': '疎通確認', ...}
        """
        return self._fws_database_access_work_log_glossary_obj.select_glossary_entry_by_id(
            entry_id
        )

    def get_work_category_candidates(self) -> list[str]:
        """
        Summary:
            登録済みの業務候補一覧を取得します。
        Args:
            なし
        Returns:
            list[str] - 重複排除済みの業務名一覧（昇順）。
        Example:
            categories = fws_business_work_log_glossary_obj.get_work_category_candidates()
            # -> ['保守手配', '障害対応']
        """
        return self._fws_database_access_work_log_glossary_obj.select_distinct_work_categories()

    def get_timing_candidates(self) -> list[str]:
        """
        Summary:
            登録済みのタイミング候補一覧を取得します。
        Args:
            なし
        Returns:
            list[str] - 重複排除済みのタイミング名一覧（昇順）。
        Example:
            timings = fws_business_work_log_glossary_obj.get_timing_candidates()
            # -> ['一次切り分け', '完了報告']
        """
        return self._fws_database_access_work_log_glossary_obj.select_distinct_timings()

    def save_glossary_entry(
        self,
        entry_id: str,
        form_input: fws_types_work_log.FwsGlossaryFormInput,
    ) -> tuple[str, bool]:
        """
        Summary:
            用語レコードを検証して新規登録または上書き更新し、(用語ID, 新規フラグ) を返却します。
        Description:
            用語・よく使う言葉の必須チェックを行い、entry_id が空文字の場合は新規採番して INSERT、
            非空の場合は既存レコードを UPDATE します。
        Args:
            entry_id: str - 更新対象の用語ID（新規登録時は空文字）。
            form_input: fws_types_work_log.FwsGlossaryFormInput - フォームから取得した入力値辞書。
        Returns:
            tuple[str, bool] - (保存された用語ID, 新規登録の場合は True / 更新の場合は False)。
        Raises:
            ValueError: 用語・よく使う言葉が未入力の場合。
        Example:
            saved_id, is_new = fws_business_work_log_glossary_obj.save_glossary_entry(
                "",
                {"work_category": "障害対応", "timing": "一次切り分け", "term": "疎通確認", "description": "ping確認"},
            )
            # -> ('G20261230100000123_ab12', True)
        """
        trimmed_term: str = form_input["term"].strip()
        if not trimmed_term:
            raise ValueError(
                fws_const_work_log.get_message(
                    fws_const_work_log.MSG_WARN_GLOSSARY_TERM_REQUIRED
                )
            )

        trimmed_category: str = form_input["work_category"].strip()
        trimmed_timing: str = form_input["timing"].strip()
        description_text: str = form_input["description"].rstrip("\r\n")

        now: datetime = datetime.now()
        now_iso: str = now.isoformat(timespec="milliseconds")

        if entry_id:
            self._fws_database_access_work_log_glossary_obj.update_glossary_entry(
                {
                    "entry_id": entry_id,
                    "work_category": trimmed_category,
                    "timing": trimmed_timing,
                    "term": trimmed_term,
                    "description": description_text,
                    "updated_at": now_iso,
                }
            )
            return (entry_id, False)

        new_entry_id: str = (
            f"G{now:%Y%m%d%H%M%S}{now.microsecond // 1000:03d}_{uuid.uuid4().hex[:4]}"
        )
        self._fws_database_access_work_log_glossary_obj.insert_glossary_entry(
            {
                "entry_id": new_entry_id,
                "work_category": trimmed_category,
                "timing": trimmed_timing,
                "term": trimmed_term,
                "description": description_text,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        )
        return (new_entry_id, True)

    def delete_glossary_entry(self, entry_id: str) -> None:
        """
        Summary:
            指定した用語レコードを論理削除します。
        Description:
            現在日時を更新日時として DAO の論理削除処理へ委譲します。
        Args:
            entry_id: str - 削除対象の用語レコードID。
        Returns:
            None - 戻り値なし。
        Example:
            fws_business_work_log_glossary_obj.delete_glossary_entry("G20261230100000123_ab12")
            # -> None（対象レコードを論理削除）
        """
        now_iso: str = datetime.now().isoformat(timespec="milliseconds")
        self._fws_database_access_work_log_glossary_obj.logical_delete_glossary_entry(
            entry_id,
            now_iso,
        )
    #endregion

    #region Private Methods
    def _split_and_keywords(self, raw_keyword: str) -> list[str]:
        """
        Summary:
            半角・全角スペース区切りのキーワード文字列を重複排除したトークン一覧へ分解します。
        Args:
            raw_keyword: str - 検索欄へ入力された生キーワード文字列。
        Returns:
            list[str] - 空文字を除き順序を保って重複排除したキーワード一覧。
        """
        # 日本語IME環境で入力されやすい全角スペースも半角スペースと同様にAND区切りとして扱う
        normalized: str = raw_keyword.replace("\u3000", " ")
        tokens: list[str] = []
        seen_lower: set[str] = set()
        for token in normalized.split():
            lower_token: str = token.lower()
            if lower_token not in seen_lower:
                seen_lower.add(lower_token)
                tokens.append(token)
        return tokens
    #endregion
#endregion
