"""
Summary:
    FWS テンプレートジェネレータで使用する TypedDict 型定義モジュール。
Description:
    ツリー選択判定結果、対象状態検査結果、初期ディレクトリ作成サマリー、
    および同期・展開サマリーの辞書データ構造を定義します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from pathlib import Path
from typing import TypedDict

from fws_tools.console.fws_apps_template_generator.core import fws_git_source_bundle_core
#endregion


#region classes
class FwsTargetSelection(TypedDict):
    """
    Summary:
        ツリー選択パスから判定した対象種別・アプリ名の結果型定義。
    Description:
        選択パスが対象配下に該当するかどうかと、判定された種別・アプリ名を保持します。
    Example:
        selection: FwsTargetSelection = {
            "target_type": "tools_tkinter",
            "app_name": "fws_template_generator",
            "is_matched": True,
        }
        # -> {'target_type': 'tools_tkinter', 'app_name': 'fws_template_generator', 'is_matched': True}
    """

    target_type: str
    app_name: str
    is_matched: bool


class FwsTargetInspection(TypedDict):
    """
    Summary:
        対象アプリ（または fws_lib）の妥当性検証および存在状態検査の結果型定義。
    Description:
        ルートディレクトリ・種別・アプリ名の検証結果、解決先ディレクトリ、
        git_structure.txt / git_source/ の存在有無、および同期実行可否を保持します。
    Example:
        inspection: FwsTargetInspection = {
            "target_type": "apps_tkinter",
            "app_name": "fws_sample",
            "is_valid": True,
            "validation_error": "",
            "target_dir": Path("fws_apps/tkinter/fws_sample"),
            "exists_target_dir": True,
            "exists_git_structure": True,
            "exists_git_source_dir": True,
            "can_sync": True,
        }
        # -> {'target_type': 'apps_tkinter', ...}
    """

    target_type: str
    app_name: str
    is_valid: bool
    validation_error: str
    target_dir: Path | None
    exists_target_dir: bool
    exists_git_structure: bool
    exists_git_source_dir: bool
    can_sync: bool


class FwsInitWorkspaceSummary(TypedDict):
    """
    Summary:
        初期ディレクトリ作成処理の実行結果サマリー型定義。
    Description:
        個別作成結果リスト、作成件数およびスキップ件数を保持します。
    Example:
        summary: FwsInitWorkspaceSummary = {
            "items": [],
            "created_count": 4,
            "skipped_count": 0,
        }
        # -> {'items': [], 'created_count': 4, 'skipped_count': 0}
    """

    items: list[fws_git_source_bundle_core.FwsWorkspaceInitItem]
    created_count: int
    skipped_count: int


class FwsSyncWorkspaceSummary(TypedDict):
    """
    Summary:
        git_source 同期・展開処理の実行結果サマリー型定義。
    Description:
        コア処理が返却した同期件数サマリーを保持します。
    Example:
        summary: FwsSyncWorkspaceSummary = {
            "result": {
                "deleted_files": 0,
                "deleted_dirs": 0,
                "created": 1,
                "updated": 0,
                "skipped": 2,
            },
        }
        # -> {'result': {'deleted_files': 0, ...}}
    """

    result: fws_git_source_bundle_core.FwsGitSourceSyncResult
#endregion
