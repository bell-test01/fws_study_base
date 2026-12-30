"""
Summary:
    デモモジュール検出結果および自動抽出コード Entity モジュール。
Description:
    対象モジュールに対応する外部デモモジュールの存在有無、実ファイルパス、
    エントリー関数名、自動抽出コード、状態メッセージを保持する不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FwsEntityDemoSpec:
    """
    Summary:
        1モジュールに対応するデモ定義メタ情報を表す Entity クラス。
    Description:
        外部デモファイルの解決結果と自動抽出された記述ソースコードを不変で保持します。
    """

    has_demo: bool
    """bool - 対応デモモジュールの存在フラグ"""
    demo_file_path: Path | None
    """Path | None - デモモジュール実パス（未存在時はNone）"""
    entry_function_name: str
    """str - デモ契約エントリー関数名"""
    extracted_code: str
    """str - 自動抽出された記述ソースコード"""
    status_message: str
    """str - デモ未定義または読み込みエラー時の状態メッセージ"""
