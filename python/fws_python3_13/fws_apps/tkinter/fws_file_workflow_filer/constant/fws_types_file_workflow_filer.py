"""
Summary:
    FWS 3ペインファイルワークフロー用の TypedDict 型定義モジュール。
Description:
    コピー計画、コピー実行結果、バッチ起動計画、参照元ブロック定義、およびワークフロープリセットのデータ構造を
    typing.TypedDict / enum.StrEnum として集約定義します。
Attachment:
    なし
Version:
    1.6.0.0
"""

#region imports
from enum import StrEnum
from typing import TypedDict
#endregion


#region classes
class FwsCopyPlan(TypedDict):
    """
    Summary:
        検証済みコピー計画を表す辞書型定義。
    Description:
        コピー元・コピー先ディレクトリ・コピー後フルパス・種別・既存有無を保持します。
    Example:
        plan: FwsCopyPlan = {
            "source_path": "C:/src/sample.txt",
            "dest_dir": "C:/work",
            "dest_path": "C:/work/sample.txt",
            "is_dir": False,
            "exists": False,
        }
        # -> {'source_path': 'C:/src/sample.txt', ...}
    """

    source_path: str
    """str - 解決済みコピー元ファイルまたはディレクトリパス"""
    dest_dir: str
    """str - 解決済みコピー先ディレクトリパス"""
    dest_path: str
    """str - 解決済みコピー後フルパス"""
    is_dir: bool
    """bool - コピー元がディレクトリの場合は True"""
    exists: bool
    """bool - コピー先に同名・同種別のエントリが既存の場合は True"""


class FwsCopyResult(TypedDict):
    """
    Summary:
        コピー実行結果を表す辞書型定義。
    Description:
        コピー元・コピー先・種別・上書き実行有無を保持します。
    Example:
        result: FwsCopyResult = {
            "source_path": "C:/src/sample.txt",
            "dest_path": "C:/work/sample.txt",
            "is_dir": False,
            "overwritten": False,
        }
        # -> {'source_path': 'C:/src/sample.txt', ...}
    """

    source_path: str
    """str - 解決済みコピー元ファイルまたはディレクトリパス"""
    dest_path: str
    """str - 解決済みコピー先フルパス"""
    is_dir: bool
    """bool - コピー対象がディレクトリの場合は True"""
    overwritten: bool
    """bool - 既存エントリへ上書きした場合は True"""


class FwsBatchLaunchPlan(TypedDict):
    """
    Summary:
        検証済みバッチ起動計画を表す辞書型定義。
    Description:
        実行対象バッチ／VBSファイルパス、作業ディレクトリ、起動時カレントディレクトリ、
        起動引数配列、同期待機フラグ、および新規コンソール作成フラグを保持します。
    Example:
        plan: FwsBatchLaunchPlan = {
            "batch_path": "C:/tools/run.bat",
            "work_dir": "C:/work",
            "cwd": "C:/work",
            "command_args": ["cmd.exe", "/c", "call", "C:/tools/run.bat", "C:/work"],
            "wait_for_exit": False,
            "create_new_console": True,
        }
        # -> {'batch_path': 'C:/tools/run.bat', ...}
    """

    batch_path: str
    """str - 解決済みバッチ／VBSファイルパス"""
    work_dir: str
    """str - 解決済み作業ディレクトリパス"""
    cwd: str
    """str - subprocess 起動時のカレントディレクトリ（GC0002 は作業ディレクトリ、GC0003 はスクリプト親フォルダ）"""
    command_args: list[str]
    """list[str] - subprocess へ渡す起動引数リスト"""
    wait_for_exit: bool
    """bool - True の場合は完了まで同期待機（GC0003、既定 .vbs / .vbe）、False の場合は非同期起動（GC0002、既定 .bat / .cmd）"""
    create_new_console: bool
    """bool - True の場合は Windows で CREATE_NEW_CONSOLE を付与（GC0002、既定 .bat / .cmd）"""


class FwsSourceBlockTypeEnum(StrEnum):
    """
    Summary:
        参照元（左ペイン）に配置可能なブロック種別を表す列挙型。
    Description:
        ディレクトリツリー表示ブロックとハイパーリンク表示ブロックを識別します。
    Example:
        block_type = FwsSourceBlockTypeEnum.DIRTREE
        print(block_type.value)
        # -> 'DIRTREE'
    """

    DIRTREE = "DIRTREE"
    """str - 読み取り専用ディレクトリツリーブロック"""
    HYPERLINK = "HYPERLINK"
    """str - 外部URLまたはファイルパスを開くハイパーリンクブロック"""


class FwsSourceBlock(TypedDict):
    """
    Summary:
        参照元（左ペイン）の1ブロック分の構成情報を表す辞書型定義。
    Description:
        ブロック種別、任意の見出し、対象値（ルートディレクトリまたはURL/パス）、
        ツリー表示行数、折りたたみ状態、ソート状態、および検索状態を保持します。
    Example:
        block: FwsSourceBlock = {
            "block_type": FwsSourceBlockTypeEnum.DIRTREE.value,
            "title": "入力元A",
            "target_value": "C:/src",
            "height_lines": 8,
            "is_collapsed": False,
            "sort_column": "NAME",
            "sort_descending": False,
            "search_query": "",
            "search_target": "BOTH",
        }
        # -> {'block_type': 'DIRTREE', 'title': '入力元A', ...}
    """

    block_type: str
    """str - ブロック種別（FwsSourceBlockTypeEnum の値）"""
    title: str
    """str - ブロックの任意見出し文字列"""
    target_value: str
    """str - DIRTREE 時はルートディレクトリパス、HYPERLINK 時は URL またはパス"""
    height_lines: int
    """int - DIRTREE ブロックのツリー表示行数"""
    is_collapsed: bool
    """bool - 折りたたみ状態の場合は True"""
    sort_column: str
    """str - DIRTREE ブロックのソート対象列（NAME / MTIME / SIZE）"""
    sort_descending: bool
    """bool - DIRTREE ブロックの降順ソートフラグ"""
    search_query: str
    """str - DIRTREE ブロックの検索クエリ文字列"""
    search_target: str
    """str - DIRTREE ブロックの検索対象区分（BOTH / FOLDER / FILE）"""


class FwsWorkflowPreset(TypedDict):
    """
    Summary:
        SQLite DB に永続化されるワークフロープリセット1件を表す辞書型定義。
    Description:
        プリセット名、参照元ブロック一覧、作業領域・出力先の各ルートディレクトリおよび表示状態、
        バッチファイルパス、および作成・更新日時を保持します。
    Example:
        preset: FwsWorkflowPreset = {
            "preset_name": "日次集計",
            "source_blocks": [
                {
                    "block_type": "DIRTREE",
                    "title": "入力元A",
                    "target_value": "C:/src",
                    "height_lines": 8,
                    "is_collapsed": False,
                    "sort_column": "NAME",
                    "sort_descending": False,
                    "search_query": "",
                    "search_target": "BOTH",
                }
            ],
            "work_root_dir": "C:/work",
            "dest_root_dir": "C:/dest",
            "batch_file_path": "C:/tools/run.bat",
            "work_sort_column": "NAME",
            "work_sort_descending": False,
            "work_search_query": "",
            "work_search_target": "BOTH",
            "dest_sort_column": "NAME",
            "dest_sort_descending": False,
            "dest_search_query": "",
            "dest_search_target": "BOTH",
            "created_at": "2026-12-30 12:00:00",
            "updated_at": "2026-12-30 12:00:00",
        }
        # -> {'preset_name': '日次集計', ...}
    """

    preset_name: str
    """str - プリセット名（主キー）"""
    source_blocks: list[FwsSourceBlock]
    """list[FwsSourceBlock] - 参照元（左ペイン）ブロック定義リスト（表示順）"""
    work_root_dir: str
    """str - 作業領域（中央ペイン）ルートディレクトリパス"""
    dest_root_dir: str
    """str - 出力先（右ペイン）ルートディレクトリパス"""
    batch_file_path: str
    """str - 実行バッチ／VBSファイルパス"""
    work_sort_column: str
    """str - 作業領域（中央ペイン）のソート対象列（NAME / MTIME / SIZE）"""
    work_sort_descending: bool
    """bool - 作業領域（中央ペイン）の降順ソートフラグ"""
    work_search_query: str
    """str - 作業領域（中央ペイン）の検索クエリ文字列"""
    work_search_target: str
    """str - 作業領域（中央ペイン）の検索対象区分（BOTH / FOLDER / FILE）"""
    dest_sort_column: str
    """str - 出力先（右ペイン）のソート対象列（NAME / MTIME / SIZE）"""
    dest_sort_descending: bool
    """bool - 出力先（右ペイン）の降順ソートフラグ"""
    dest_search_query: str
    """str - 出力先（右ペイン）の検索クエリ文字列"""
    dest_search_target: str
    """str - 出力先（右ペイン）の検索対象区分（BOTH / FOLDER / FILE）"""
    created_at: str
    """str - 登録日時文字列"""
    updated_at: str
    """str - 最終更新日時文字列"""
#endregion
