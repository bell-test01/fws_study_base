"""
Summary:
    AST解析によるモジュール単位解析結果 Entity モジュール。
Description:
    Pythonソースファイル1件分のパス情報、Docstring、定数、クラス、関数、
    本体ソースコードおよび構文エラー情報を保持する不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass
from pathlib import Path

from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_attribute
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_class
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_function


@dataclass(frozen=True)
class FwsEntityAstModule:
    """
    Summary:
        1モジュール分のAST解析結果全体を表す Entity クラス。
    Description:
        GUIに依存しない純粋なドメイン解析結果を不変で保持します。
    """

    module_id: str
    """str - 相対パス正規化ID（POSIX形式）"""
    module_name: str
    """str - ファイル名"""
    dotted_path: str
    """str - インポート用ドット区切りモジュールパス"""
    file_path: Path
    """Path - 実ファイル絶対パス"""
    relative_path: Path
    """Path - ソースルートからの相対パス"""
    category_parts: tuple[str, ...]
    """tuple[str, ...] - 相対親ディレクトリ階層タプル"""
    summary: str
    """str - モジュール概要文"""
    description: str
    """str - モジュール詳細説明文"""
    screen_name: str
    """str - イベントモジュール用 ScreenName"""
    version: str
    """str - モジュール Version 文字列"""
    constants: tuple[fws_entity_ast_attribute.FwsEntityAstAttribute, ...]
    """tuple[FwsEntityAstAttribute, ...] - トップレベル定数・変数タプル"""
    classes: tuple[fws_entity_ast_class.FwsEntityAstClass, ...]
    """tuple[FwsEntityAstClass, ...] - トップレベルクラス定義タプル"""
    functions: tuple[fws_entity_ast_function.FwsEntityAstFunction, ...]
    """tuple[FwsEntityAstFunction, ...] - トップレベル関数定義タプル"""
    source_code: str
    """str - 本体ソースコード全文"""
    parse_error: str
    """str - 構文エラー等発生時のメッセージ（正常時は空文字）"""
