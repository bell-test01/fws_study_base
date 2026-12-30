"""
Summary:
    AST解析によるクラス定義 Entity モジュール。
Description:
    クラス名、継承元クラス一覧、Docstring、属性一覧、メソッド一覧を
    保持する不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass

from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_attribute
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_function


@dataclass(frozen=True)
class FwsEntityAstClass:
    """
    Summary:
        クラス定義の解析結果を表す Entity クラス。
    Description:
        継承情報、属性、メソッド群を不変で保持します。
    """

    name: str
    """str - クラス名"""
    base_classes: tuple[str, ...]
    """tuple[str, ...] - 継承元クラス名タプル"""
    summary: str
    """str - クラス概要文"""
    description: str
    """str - クラス詳細説明文"""
    attributes: tuple[fws_entity_ast_attribute.FwsEntityAstAttribute, ...]
    """tuple[FwsEntityAstAttribute, ...] - クラス属性およびインスタンス属性タプル"""
    methods: tuple[fws_entity_ast_function.FwsEntityAstFunction, ...]
    """tuple[FwsEntityAstFunction, ...] - メソッド定義タプル"""
    is_private: bool
    """bool - アンダースコア始まりの非公開クラスフラグ"""
    line_number: int
    """int - 定義開始行番号"""
    example: str
    """str - クラスレベルの実行例コード文字列"""
