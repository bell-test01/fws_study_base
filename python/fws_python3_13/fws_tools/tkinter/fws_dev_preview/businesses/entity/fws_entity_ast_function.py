"""
Summary:
    AST解析による関数・メソッド定義 Entity モジュール。
Description:
    関数およびメソッドのシグネチャ、Docstring解析結果、引数一覧、戻り値、
    例外、UserAction、デコレータ、仮想イベント一覧を保持する不変データ構造を定義します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from dataclasses import dataclass

from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_parameter
from fws_tools.tkinter.fws_dev_preview.businesses.entity import (
    fws_entity_ast_user_action,
)


@dataclass(frozen=True)
class FwsEntityAstFunction:
    """
    Summary:
        関数またはメソッドの解析結果を表す Entity クラス。
    Description:
        AST構文情報とDocstring情報を統合した関数仕様を不変で保持します。
    """

    name: str
    """str - 関数またはメソッド名"""
    signature_text: str
    """str - シグネチャ文字列表現"""
    summary: str
    """str - 概要文"""
    description: str
    """str - 詳細説明文"""
    parameters: tuple[fws_entity_ast_parameter.FwsEntityAstParameter, ...]
    """tuple[FwsEntityAstParameter, ...] - 引数定義タプル"""
    return_type: str
    """str - 戻り値の型文字列表現"""
    return_description: str
    """str - 戻り値の説明文"""
    raises: tuple[str, ...]
    """tuple[str, ...] - 例外記述タプル"""
    user_actions: tuple[fws_entity_ast_user_action.FwsEntityAstUserAction, ...]
    """tuple[FwsEntityAstUserAction, ...] - UserAction定義タプル"""
    decorators: tuple[str, ...]
    """tuple[str, ...] - デコレータ文字列表現タプル"""
    virtual_events: tuple[str, ...]
    """tuple[str, ...] - 検出されたTkinter仮想イベント名タプル"""
    is_async: bool
    """bool - 非同期関数フラグ"""
    is_private: bool
    """bool - 非公開メソッド・関数フラグ（ダンダーはFalse）"""
    line_number: int
    """int - 定義開始行番号"""
    example: str
    """str - 実行例コード文字列"""
