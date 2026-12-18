"""
Summary:
    右ペイン部品詳細表示 ViewModel モジュール。
Description:
    選択された1モジュールのヘッダ情報、記述ソースコード、タグ装飾付きAPI仕様セグメント、
    およびデモステージ実行用メタ情報を不変データ構造として定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FwsModelComponentDetail:
    """
    Summary:
        右ペインに表示する1モジュール分の詳細 ViewModel クラス。
    Description:
        View 層が仕様解析ロジックを持たずにそのまま描画できるよう整形済みの
        テキスト・タグ配列・デモ実行情報を不変で保持します。
    """

    module_id: str
    """str - 対象モジュールの識別キー"""
    title_text: str
    """str - ヘッダ部の見出し文字列"""
    module_path_text: str
    """str - モジュールドットパス・相対パス・バージョン文字列"""
    summary_text: str
    """str - モジュール概要および詳細説明文字列"""
    code_frame_title: str
    """str - 記述ソースコード枠のタイトル文字列"""
    source_code_text: str
    """str - 記述ソースコード欄へ表示するコード全文"""
    api_spec_segments: tuple[tuple[str, str], ...]
    """tuple[tuple[str, str], ...] - (表示文字列, タグ名) の連続タプル"""
    has_demo: bool
    """bool - 実行可能なデモモジュールの存在フラグ"""
    demo_file_path: Path | None
    """Path | None - 動的ロードするデモファイルのパス"""
    demo_entry_name: str
    """str - デモ契約エントリー関数名"""
    stage_notice_text: str
    """str - デモ未定義または不備時にステージへ表示する案内文字列"""
