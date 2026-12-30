"""
Summary:
    GUI非依存のPython AST解析エンジン Business モジュール。
Description:
    任意のPythonソースディレクトリをAST走査し、モジュール・定数・クラス・属性・
    関数・メソッド・引数・型ヒント・戻り値・仮想イベント・Docstring（FWS標準/Google/1行）を
    不変の Entity 群へ構造化します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

import ast
from pathlib import Path
import re
import textwrap
from typing import Any

from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_attribute
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_class
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_function
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_module
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_parameter
from fws_tools.tkinter.fws_dev_preview.businesses.entity import (
    fws_entity_ast_user_action,
)
from fws_tools.tkinter.fws_dev_preview.constant import fws_const_dev_preview

_SECTION_HEADERS: dict[str, str] = {
    "summary:": "summary",
    "description:": "description",
    "args:": "args",
    "returns:": "returns",
    "yields:": "yields",
    "raises:": "raises",
    "useraction:": "user_action",
    "screenname:": "screen_name",
    "attachment:": "attachment",
    "version:": "version",
    "note:": "note",
    "notes:": "note",
    "example:": "example",
    "examples:": "example",
}

_RE_ARG_FWS: re.Pattern[str] = re.compile(
    r"^(\*{0,2}[a-zA-Z_]\w*)\s*:\s*(.+?)\s+-\s+(.*)$"
)
_RE_ARG_GOOGLE_TYPED: re.Pattern[str] = re.compile(
    r"^(\*{0,2}[a-zA-Z_]\w*)\s*\((.+?)\)\s*:\s*(.*)$"
)
_RE_ARG_GOOGLE_PLAIN: re.Pattern[str] = re.compile(
    r"^(\*{0,2}[a-zA-Z_]\w*)\s*:\s*(.*)$"
)
_RE_RETURN_FWS: re.Pattern[str] = re.compile(r"^(.+?)\s+-\s+(.*)$")


class FwsBusinessAstParser:
    """
    Summary:
        PythonソースファイルをAST解析して構造化Entityを生成するBusinessクラス。
    Description:
        Tkinter等のGUI要素に一切依存せず、任意のフォルダを対象とした
        API仕様およびDocstringの解析機能を提供します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            AST解析エンジンを初期化します。
        Description:
            ステートレスな解析器として初期化を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass
    #endregion

    #region Public Methods
    def parse_directory(
        self, source_root: Path
    ) -> list[fws_entity_ast_module.FwsEntityAstModule]:
        """
        Summary:
            指定ディレクトリ配下のPythonソースファイルを再帰走査しAST解析します。
        Description:
            除外ディレクトリおよび __init__.py を除いた .py / .pyw ファイルを
            相対パス昇順で解析し、モジュールEntityのリストを返却します。
        Args:
            source_root: Path - 解析対象のルートディレクトリパス。
        Returns:
            list[fws_entity_ast_module.FwsEntityAstModule] - モジュール単位解析結果リスト。
        """
        resolved_root: Path = source_root.resolve()
        if not resolved_root.is_dir():
            return []

        target_files: list[tuple[str, Path]] = []
        file_path: Path
        # __init__.py・除外ディレクトリ・対象外拡張子を除外し相対パスを収集
        for file_path in resolved_root.rglob("*"):
            if not file_path.is_file():
                continue
            if file_path.suffix not in fws_const_dev_preview.TARGET_SOURCE_SUFFIXES:
                continue
            if file_path.name == "__init__.py":
                continue
            relative_path: Path = file_path.relative_to(resolved_root)
            if any(
                part in fws_const_dev_preview.EXCLUDED_DIR_NAMES
                for part in relative_path.parts
            ):
                continue
            target_files.append((relative_path.as_posix(), file_path))

        # OS依存の走査順を排除しツリー構築順を安定させるため相対パス昇順でソート
        target_files.sort()
        parsed_modules: list[fws_entity_ast_module.FwsEntityAstModule] = [
            self.parse_file(target_path, resolved_root)
            for _, target_path in target_files
        ]
        return parsed_modules

    def parse_file(
        self, file_path: Path, source_root: Path
    ) -> fws_entity_ast_module.FwsEntityAstModule:
        """
        Summary:
            単一のPythonソースファイルをAST解析します。
        Description:
            ファイル読込および構文解析を行い、構文エラー等が発生した場合も
            例外送出せず parse_error に記録した Entity を返却します。
        Args:
            file_path: Path - 解析対象のソースファイルパス。
            source_root: Path - 相対パス算出基準となるルートディレクトリパス。
        Returns:
            fws_entity_ast_module.FwsEntityAstModule - 1モジュール分の解析結果Entity。
        """
        resolved_file: Path = file_path.resolve()
        resolved_root: Path = source_root.resolve()
        relative_path: Path = resolved_file.relative_to(resolved_root)
        module_id: str = relative_path.as_posix()
        # ソースルート名を先頭に付与した完全修飾モジュールパスを生成
        dotted_parts: tuple[str, ...] = (
            resolved_root.name,
        ) + relative_path.with_suffix("").parts
        dotted_path: str = ".".join(dotted_parts)
        category_parts: tuple[str, ...] = (
            relative_path.parent.parts if relative_path.parent != Path(".") else ()
        )

        # 読込・構文エラー時は例外送出せず、エラー情報を保持したEntityで他モジュールの解析を継続
        try:
            source_code: str = resolved_file.read_text(encoding="utf-8")
        except Exception as err:
            return fws_entity_ast_module.FwsEntityAstModule(
                module_id=module_id,
                module_name=resolved_file.name,
                dotted_path=dotted_path,
                file_path=resolved_file,
                relative_path=relative_path,
                category_parts=category_parts,
                summary="",
                description="",
                screen_name="",
                version="",
                constants=(),
                classes=(),
                functions=(),
                source_code="",
                parse_error=f"ファイル読込エラー: {err}",
            )

        try:
            tree: ast.Module = ast.parse(source_code, filename=str(resolved_file))
        except (SyntaxError, ValueError) as err:
            error_detail: str = (
                f"構文エラー (L{err.lineno}): {err.msg}"
                if isinstance(err, SyntaxError)
                else f"構文解析エラー: {err}"
            )
            return fws_entity_ast_module.FwsEntityAstModule(
                module_id=module_id,
                module_name=resolved_file.name,
                dotted_path=dotted_path,
                file_path=resolved_file,
                relative_path=relative_path,
                category_parts=category_parts,
                summary="",
                description="",
                screen_name="",
                version="",
                constants=(),
                classes=(),
                functions=(),
                source_code=source_code,
                parse_error=error_detail,
            )

        # モジュール直下のDocstring・定数・クラス・トップレベル関数を順次抽出
        module_doc: dict[str, Any] = self._parse_docstring(ast.get_docstring(tree))
        constants: tuple[fws_entity_ast_attribute.FwsEntityAstAttribute, ...] = tuple(
            self._extract_attributes_from_body(tree.body, self_only=False)
        )
        classes: list[fws_entity_ast_class.FwsEntityAstClass] = []
        functions: list[fws_entity_ast_function.FwsEntityAstFunction] = []

        stmt: ast.stmt
        for stmt in tree.body:
            if isinstance(stmt, ast.ClassDef):
                classes.append(self._parse_class(stmt))
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(self._parse_function(stmt, is_method=False))

        return fws_entity_ast_module.FwsEntityAstModule(
            module_id=module_id,
            module_name=resolved_file.name,
            dotted_path=dotted_path,
            file_path=resolved_file,
            relative_path=relative_path,
            category_parts=category_parts,
            summary=module_doc["summary"],
            description=module_doc["description"],
            screen_name=module_doc["screen_name"],
            version=module_doc["version"],
            constants=constants,
            classes=tuple(classes),
            functions=tuple(functions),
            source_code=source_code,
            parse_error="",
        )
    #endregion

    #region Private Methods
    def _is_private_function_name(self, name: str) -> bool:
        """
        Summary:
            関数・メソッド名が非公開扱いであるかを判定します。
        Description:
            アンダースコア始まりかつダンダー（__xxx__）でない場合にTrueを返します。
        Args:
            name: str - 関数またはメソッド名。
        Returns:
            bool - 非公開であればTrue。
        """
        return name.startswith("_") and not (
            name.startswith("__") and name.endswith("__")
        )

    def _parse_class(
        self, class_node: ast.ClassDef
    ) -> fws_entity_ast_class.FwsEntityAstClass:
        """
        Summary:
            クラス定義ASTノードを解析してEntityを生成します。
        Description:
            継承元、Docstring、クラス属性、__init__内インスタンス属性、
            およびメソッド一覧を抽出します。
        Args:
            class_node: ast.ClassDef - 対象クラスのASTノード。
        Returns:
            fws_entity_ast_class.FwsEntityAstClass - クラス解析結果Entity。
        """
        base_classes: tuple[str, ...] = tuple(
            ast.unparse(base) for base in class_node.bases
        )
        class_doc: dict[str, Any] = self._parse_docstring(ast.get_docstring(class_node))

        # クラス属性を先に登録し、__init__ 内の self 属性は未登録名のみ補完（クラス定義側を優先）
        attr_map: dict[str, fws_entity_ast_attribute.FwsEntityAstAttribute] = {}
        fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute
        for fws_entity_ast_attribute_obj in self._extract_attributes_from_body(
            class_node.body, self_only=False
        ):
            attr_map[fws_entity_ast_attribute_obj.name] = fws_entity_ast_attribute_obj

        methods: list[fws_entity_ast_function.FwsEntityAstFunction] = []
        stmt: ast.stmt
        for stmt in class_node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if stmt.name == "__init__":
                    for fws_entity_ast_attribute_obj in self._extract_attributes_from_body(
                        stmt.body, self_only=True
                    ):
                        if fws_entity_ast_attribute_obj.name not in attr_map:
                            attr_map[fws_entity_ast_attribute_obj.name] = (
                                fws_entity_ast_attribute_obj
                            )
                methods.append(self._parse_function(stmt, is_method=True))

        return fws_entity_ast_class.FwsEntityAstClass(
            name=class_node.name,
            base_classes=base_classes,
            summary=class_doc["summary"],
            description=class_doc["description"],
            attributes=tuple(attr_map.values()),
            methods=tuple(methods),
            is_private=class_node.name.startswith("_"),
            line_number=class_node.lineno,
            example=class_doc["example"],
        )

    def _parse_function(
        self,
        func_node: ast.FunctionDef | ast.AsyncFunctionDef,
        is_method: bool,
    ) -> fws_entity_ast_function.FwsEntityAstFunction:
        """
        Summary:
            関数・メソッド定義ASTノードを解析してEntityを生成します。
        Description:
            シグネチャ・引数（型ヒント/デフォルト値/Docstring補完）・戻り値・
            例外・UserAction・デコレータ・仮想イベントを抽出します。
        Args:
            func_node: ast.FunctionDef | ast.AsyncFunctionDef - 対象関数ASTノード。
            is_method: bool - クラスメソッドとして定義されている場合はTrue。
        Returns:
            fws_entity_ast_function.FwsEntityAstFunction - 関数・メソッド解析結果Entity。
        """
        decorators: tuple[str, ...] = tuple(
            f"@{ast.unparse(dec)}" for dec in func_node.decorator_list
        )
        # @staticmethod は第1引数をレシーバー(self/cls)として除外しない
        is_static: bool = any(
            dec in ("@staticmethod", "@builtins.staticmethod") for dec in decorators
        )
        doc_info: dict[str, Any] = self._parse_docstring(ast.get_docstring(func_node))
        doc_args_map: dict[str, tuple[str, str]] = doc_info["args"]

        signature_text, parameters = self._build_signature_and_parameters(
            func_node, is_method and not is_static, doc_args_map
        )

        # 戻り値型はAST型アノテーションを優先し、未指定時のみDocstring記述で補完
        ast_return_type: str = (
            ast.unparse(func_node.returns) if func_node.returns is not None else ""
        )
        return_type: str = ast_return_type or doc_info["return_type"]
        if ast_return_type:
            signature_text = f"{signature_text} -> {ast_return_type}"

        virtual_events: tuple[str, ...] = self._extract_virtual_events(func_node)

        return fws_entity_ast_function.FwsEntityAstFunction(
            name=func_node.name,
            signature_text=signature_text,
            summary=doc_info["summary"],
            description=doc_info["description"],
            parameters=parameters,
            return_type=return_type,
            return_description=doc_info["return_description"],
            raises=doc_info["raises"],
            user_actions=doc_info["user_actions"],
            decorators=decorators,
            virtual_events=virtual_events,
            is_async=isinstance(func_node, ast.AsyncFunctionDef),
            is_private=self._is_private_function_name(func_node.name),
            line_number=func_node.lineno,
            example=doc_info["example"],
        )

    def _build_signature_and_parameters(
        self,
        func_node: ast.FunctionDef | ast.AsyncFunctionDef,
        skip_first_receiver: bool,
        doc_args_map: dict[str, tuple[str, str]],
    ) -> tuple[str, tuple[fws_entity_ast_parameter.FwsEntityAstParameter, ...]]:
        """
        Summary:
            関数ASTの引数定義からシグネチャ文字列と引数Entityタプルを構築します。
        Description:
            posonlyargs, args, vararg, kwonlyargs, kwarg とデフォルト値を展開し、
            AST型アノテーション優先でDocstring情報をマージします。
        Args:
            func_node: ast.FunctionDef | ast.AsyncFunctionDef - 対象関数ASTノード。
            skip_first_receiver: bool - 先頭の self/cls を引数詳細から除外するか。
            doc_args_map: dict[str, tuple[str, str]] - Docstringから得た引数名ごとの(型, 説明)。
        Returns:
            tuple[str, tuple[fws_entity_ast_parameter.FwsEntityAstParameter, ...]] - シグネチャと引数タプル。
        """
        args_node: ast.arguments = func_node.args
        # 位置専用引数と通常位置引数を連結し、後ろ詰めされるデフォルト値配列の開始位置を算出
        positional_args: list[ast.arg] = list(args_node.posonlyargs) + list(
            args_node.args
        )
        defaults_offset: int = len(positional_args) - len(args_node.defaults)
        posonly_count: int = len(args_node.posonlyargs)

        sig_parts: list[str] = []
        param_entities: list[fws_entity_ast_parameter.FwsEntityAstParameter] = []

        idx: int
        arg_node: ast.arg
        for idx, arg_node in enumerate(positional_args):
            default_expr: ast.expr | None = (
                args_node.defaults[idx - defaults_offset]
                if idx >= defaults_offset
                else None
            )
            default_str: str = (
                ast.unparse(default_expr) if default_expr is not None else ""
            )
            ast_type: str = (
                ast.unparse(arg_node.annotation)
                if arg_node.annotation is not None
                else ""
            )
            sig_parts.append(
                self._format_signature_arg(arg_node.arg, ast_type, default_str)
            )
            # インスタンス/クラスメソッドの先頭 self / cls はシグネチャに残しつつ引数一覧からは除外
            if not (
                idx == 0 and skip_first_receiver and arg_node.arg in ("self", "cls")
            ):
                param_entities.append(
                    self._create_parameter_entity(
                        arg_node.arg, ast_type, default_str, doc_args_map
                    )
                )
            # 位置専用引数の末尾に "/" セパレータを挿入
            if posonly_count > 0 and idx == posonly_count - 1:
                sig_parts.append("/")

        if args_node.vararg is not None:
            vararg_name: str = f"*{args_node.vararg.arg}"
            vararg_type: str = (
                ast.unparse(args_node.vararg.annotation)
                if args_node.vararg.annotation is not None
                else ""
            )
            sig_parts.append(self._format_signature_arg(vararg_name, vararg_type, ""))
            param_entities.append(
                self._create_parameter_entity(
                    vararg_name, vararg_type, "", doc_args_map
                )
            )
        # *args が無くキーワード専用引数がある場合は "*" セパレータを挿入
        elif args_node.kwonlyargs:
            sig_parts.append("*")

        kw_arg: ast.arg
        kw_default: ast.expr | None
        for kw_arg, kw_default in zip(args_node.kwonlyargs, args_node.kw_defaults):
            kw_default_str: str = (
                ast.unparse(kw_default) if kw_default is not None else ""
            )
            kw_type: str = (
                ast.unparse(kw_arg.annotation) if kw_arg.annotation is not None else ""
            )
            sig_parts.append(
                self._format_signature_arg(kw_arg.arg, kw_type, kw_default_str)
            )
            param_entities.append(
                self._create_parameter_entity(
                    kw_arg.arg, kw_type, kw_default_str, doc_args_map
                )
            )

        if args_node.kwarg is not None:
            kwarg_name: str = f"**{args_node.kwarg.arg}"
            kwarg_type: str = (
                ast.unparse(args_node.kwarg.annotation)
                if args_node.kwarg.annotation is not None
                else ""
            )
            sig_parts.append(self._format_signature_arg(kwarg_name, kwarg_type, ""))
            param_entities.append(
                self._create_parameter_entity(
                    kwarg_name, kwarg_type, "", doc_args_map
                )
            )

        def_prefix: str = (
            "async def" if isinstance(func_node, ast.AsyncFunctionDef) else "def"
        )
        signature_text: str = f"{def_prefix} {func_node.name}({', '.join(sig_parts)})"
        return signature_text, tuple(param_entities)

    def _format_signature_arg(
        self, arg_name: str, type_hint: str, default_value: str
    ) -> str:
        """
        Summary:
            シグネチャ表示用の1引数文字列を整形します。
        Description:
            型ヒントおよびデフォルト値の有無に応じて Python 構文文字列を組み立てます。
        Args:
            arg_name: str - 引数名（可変長記号含む）。
            type_hint: str - 型ヒント文字列。
            default_value: str - デフォルト値文字列。
        Returns:
            str - 整形済み引数文字列。
        """
        part: str = f"{arg_name}: {type_hint}" if type_hint else arg_name
        if default_value:
            part = f"{part} = {default_value}"
        return part

    def _create_parameter_entity(
        self,
        arg_name: str,
        ast_type: str,
        default_value: str,
        doc_args_map: dict[str, tuple[str, str]],
    ) -> fws_entity_ast_parameter.FwsEntityAstParameter:
        """
        Summary:
            AST引数情報とDocstring引数情報をマージしたEntityを生成します。
        Description:
            型ヒントはASTアノテーションを優先し、未指定時のみDocstring側の型で補完します。
        Args:
            arg_name: str - 引数名（可変長記号含む）。
            ast_type: str - AST型アノテーション文字列。
            default_value: str - デフォルト値文字列。
            doc_args_map: dict[str, tuple[str, str]] - Docstring解析結果辞書。
        Returns:
            fws_entity_ast_parameter.FwsEntityAstParameter - 引数Entity。
        """
        # Docstring側で可変長記号(* / **)が省略されている場合も照合できるよう両方検索
        stripped_name: str = arg_name.lstrip("*")
        doc_entry: tuple[str, str] = doc_args_map.get(
            arg_name, doc_args_map.get(stripped_name, ("", ""))
        )
        merged_type: str = ast_type or doc_entry[0]
        return fws_entity_ast_parameter.FwsEntityAstParameter(
            name=arg_name,
            type_hint=merged_type,
            default_value=default_value,
            description=doc_entry[1],
        )

    def _extract_attributes_from_body(
        self, body: list[ast.stmt], self_only: bool
    ) -> list[fws_entity_ast_attribute.FwsEntityAstAttribute]:
        """
        Summary:
            文リストから定数・クラス属性・selfインスタンス属性を抽出します。
        Description:
            AnnAssign / Assign の直後に文字列式（メンバ変数Docstring）が続く場合は
            型ヒントおよび説明文として取り込みます。
        Args:
            body: list[ast.stmt] - 走査対象のAST文リスト。
            self_only: bool - True時は __init__ 内の self.<attr> 代入のみを抽出。
        Returns:
            list[fws_entity_ast_attribute.FwsEntityAstAttribute] - 属性Entityリスト。
        """
        attributes: list[fws_entity_ast_attribute.FwsEntityAstAttribute] = []
        seen_names: set[str] = set()

        index: int
        stmt: ast.stmt
        for index, stmt in enumerate(body):
            if not isinstance(stmt, (ast.AnnAssign, ast.Assign)):
                continue
            # 代入文直後に続く文字列リテラルをFWS形式のメンバ変数Docstringとして関連付け
            following_doc: str = self._extract_following_docstring(body, index)
            doc_type, doc_desc = self._split_member_docstring(following_doc)

            if isinstance(stmt, ast.AnnAssign):
                attr_name: str = self._extract_target_name(stmt.target, self_only)
                # 同一属性名が複数回代入される場合は最初の定義を優先し重複登録を防止
                if not attr_name or attr_name in seen_names:
                    continue
                seen_names.add(attr_name)
                ast_type: str = ast.unparse(stmt.annotation)
                default_val: str = (
                    ast.unparse(stmt.value) if stmt.value is not None else ""
                )
                attributes.append(
                    fws_entity_ast_attribute.FwsEntityAstAttribute(
                        name=attr_name,
                        type_hint=ast_type or doc_type,
                        description=doc_desc,
                        default_value=default_val,
                        is_private=attr_name.startswith("_"),
                    )
                )
            elif isinstance(stmt, ast.Assign):
                default_val = ast.unparse(stmt.value)
                target_node: ast.expr
                for target_node in stmt.targets:
                    target_names: list[str] = self._extract_assign_target_names(
                        target_node, self_only
                    )
                    target_name: str
                    for target_name in target_names:
                        if target_name in seen_names:
                            continue
                        seen_names.add(target_name)
                        attributes.append(
                            fws_entity_ast_attribute.FwsEntityAstAttribute(
                                name=target_name,
                                type_hint=doc_type,
                                description=doc_desc,
                                default_value=default_val,
                                is_private=target_name.startswith("_"),
                            )
                        )
        return attributes

    def _extract_target_name(self, target: ast.expr, self_only: bool) -> str:
        """
        Summary:
            代入先ASTノードから単一の変数名または self 属性名を取得します。
        Description:
            self_only が True の場合は self.<attr>、False の場合は Name のみを抽出します。
        Args:
            target: ast.expr - 代入先ASTノード。
            self_only: bool - self属性のみ対象とするか。
        Returns:
            str - 抽出した名称（対象外は空文字）。
        """
        if self_only:
            if (
                isinstance(target, ast.Attribute)
                and isinstance(target.value, ast.Name)
                and target.value.id == "self"
            ):
                return target.attr
            return ""
        if isinstance(target, ast.Name):
            return target.id
        return ""

    def _extract_assign_target_names(
        self, target: ast.expr, self_only: bool
    ) -> list[str]:
        """
        Summary:
            Assign文のターゲット（タプルアンパック含む）から変数名一覧を取得します。
        Description:
            単一代入および複数同時代入（self.a, self.b = ...）から名称を抽出します。
        Args:
            target: ast.expr - 代入先ASTノード。
            self_only: bool - self属性のみ対象とするか。
        Returns:
            list[str] - 抽出した名称リスト。
        """
        if isinstance(target, (ast.Tuple, ast.List)):
            names: list[str] = []
            elt: ast.expr
            for elt in target.elts:
                name: str = self._extract_target_name(elt, self_only)
                if name:
                    names.append(name)
            return names
        single_name: str = self._extract_target_name(target, self_only)
        return [single_name] if single_name else []

    def _extract_following_docstring(self, body: list[ast.stmt], index: int) -> str:
        """
        Summary:
            代入文の直後に配置されたメンバ変数Docstring文字列を取得します。
        Description:
            次要素が文字列定数式である場合のみトリムした文字列を返却します。
        Args:
            body: list[ast.stmt] - AST文リスト。
            index: int - 代入文のインデックス。
        Returns:
            str - メンバ変数Docstring文字列（未存在時は空文字）。
        """
        if index + 1 >= len(body):
            return ""
        next_stmt: ast.stmt = body[index + 1]
        if (
            isinstance(next_stmt, ast.Expr)
            and isinstance(next_stmt.value, ast.Constant)
            and isinstance(next_stmt.value.value, str)
        ):
            return next_stmt.value.value.strip()
        return ""

    def _split_member_docstring(self, doc: str) -> tuple[str, str]:
        """
        Summary:
            メンバ変数Docstringを型ヒントと説明文へ分割します。
        Description:
            "型 - 説明" 形式の場合は左右に分割し、区切りがない場合は説明文のみ返します。
        Args:
            doc: str - メンバ変数Docstring文字列。
        Returns:
            tuple[str, str] - (型ヒント, 説明文) タプル。
        """
        if not doc:
            return "", ""
        match: re.Match[str] | None = _RE_RETURN_FWS.match(doc)
        if match is not None:
            return match.group(1).strip(), match.group(2).strip()
        return "", doc

    def _extract_virtual_events(
        self, func_node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> tuple[str, ...]:
        """
        Summary:
            関数本体から event_generate("<<...>>") の仮想イベント名を抽出します。
        Description:
            ASTサブツリーを走査し、検出した仮想イベント名を出現順かつ重複除去で返します。
        Args:
            func_node: ast.FunctionDef | ast.AsyncFunctionDef - 対象関数ASTノード。
        Returns:
            tuple[str, ...] - 仮想イベント名タプル。
        """
        events: list[str] = []
        sub_node: ast.AST
        # 関数AST全体を再帰走査し、event_generate("<<...>>") の仮想イベントを出現順・重複なしで収集
        for sub_node in ast.walk(func_node):
            if (
                isinstance(sub_node, ast.Call)
                and isinstance(sub_node.func, ast.Attribute)
                and sub_node.func.attr == "event_generate"
                and sub_node.args
            ):
                first_arg: ast.expr = sub_node.args[0]
                if (
                    isinstance(first_arg, ast.Constant)
                    and isinstance(first_arg.value, str)
                    and first_arg.value.startswith("<<")
                    and first_arg.value.endswith(">>")
                    and first_arg.value not in events
                ):
                    events.append(first_arg.value)
        return tuple(events)

    def _parse_docstring(self, doc: str | None) -> dict[str, Any]:
        """
        Summary:
            FWS標準・Googleスタイル・1行Docstringを統合解析します。
        Description:
            見出し前の先頭段落および各セクション見出しを解析し、構造化辞書を返却します。
        Args:
            doc: str | None - ast.get_docstring の戻り値。
        Returns:
            dict[str, Any] - summary, description, args, return_type, return_description,
                raises, user_actions, screen_name, version, example を格納した辞書。
        """
        result: dict[str, Any] = {
            "summary": "",
            "description": "",
            "args": {},
            "return_type": "",
            "return_description": "",
            "raises": (),
            "user_actions": (),
            "screen_name": "",
            "version": "",
            "example": "",
        }
        if not doc:
            return result

        sections: dict[str, list[str]] = {
            "pre": [],
            "summary": [],
            "description": [],
            "args": [],
            "returns": [],
            "yields": [],
            "raises": [],
            "user_action": [],
            "screen_name": [],
            "attachment": [],
            "version": [],
            "note": [],
            "example": [],
        }

        current_section: str = "pre"
        example_header_indent: int = 0
        raw_line: str
        # フェーズ1: 見出し行を検出し、見出し出現前(pre)および各セクション行バッファへ振り分け
        for raw_line in doc.splitlines():
            stripped: str = raw_line.strip()
            line_indent: int = len(raw_line) - len(raw_line.lstrip(" "))
            # Example内コードのインデント済み行(args: 等)が見出し誤認されないよう見出し以下のインデント行のみ判定
            if current_section != "example" or (
                stripped and line_indent <= example_header_indent
            ):
                matched_header, remainder = self._match_section_header(stripped)
                if matched_header:
                    current_section = matched_header
                    if current_section == "example":
                        example_header_indent = line_indent
                    if remainder:
                        sections[current_section].append(remainder)
                    continue
            sections[current_section].append(raw_line)

        # フェーズ2: FWS明示見出しが無い場合は見出し前段落(pre)を概要・詳細へフォールバック
        pre_summary, pre_description = self._split_pre_section(sections["pre"])
        summary_text: str = self._join_paragraph_lines(sections["summary"])
        description_text: str = self._join_paragraph_lines(sections["description"])

        if not summary_text:
            summary_text = pre_summary
        if not description_text:
            description_text = pre_description

        # Note セクションは詳細説明の末尾へブロック形式で統合
        note_text: str = self._join_paragraph_lines(sections["note"])
        if note_text:
            note_block: str = f"[Note]\n{note_text}"
            description_text = (
                f"{description_text}\n\n{note_block}"
                if description_text
                else note_block
            )

        # フェーズ3: 引数・戻り値・例外・UserAction等の構造化項目を解析
        return_type, return_desc = self._parse_returns_section(
            sections["returns"], sections["yields"]
        )

        result["summary"] = summary_text
        result["description"] = description_text
        result["args"] = self._parse_args_section(sections["args"])
        result["return_type"] = return_type
        result["return_description"] = return_desc
        result["raises"] = self._parse_bullet_items(sections["raises"])
        result["user_actions"] = self._parse_user_actions_section(
            sections["user_action"]
        )
        result["screen_name"] = self._join_paragraph_lines(sections["screen_name"])
        result["version"] = self._join_paragraph_lines(sections["version"])
        result["example"] = self._format_example_lines(sections["example"])
        return result

    def _format_example_lines(self, lines: list[str]) -> str:
        """
        Summary:
            Example セクションの行群から相対インデントと内部空行を保持したコード文字列を整形します。
        Description:
            前後の空行のみを除去した上で textwrap.dedent を適用し、共通インデントを取り除きます。
        Args:
            lines: list[str] - Exampleセクションの生行リスト。
        Returns:
            str - 整形済み実行例コード文字列。
        """
        trimmed_lines: list[str] = list(lines)
        while trimmed_lines and not trimmed_lines[0].strip():
            trimmed_lines.pop(0)
        while trimmed_lines and not trimmed_lines[-1].strip():
            trimmed_lines.pop()
        if not trimmed_lines:
            return ""
        return textwrap.dedent("\n".join(trimmed_lines))

    def _match_section_header(self, stripped_line: str) -> tuple[str, str]:
        """
        Summary:
            行がセクション見出しであるかを判定し、セクションキーと同行残余テキストを返します。
        Description:
            FWS標準およびGoogleスタイル見出しに対して大文字小文字を区別せず一致判定します。
        Args:
            stripped_line: str - 前後空白除去済みの1行文字列。
        Returns:
            tuple[str, str] - (セクションキー, 同行残余文字列)。不一致時は ("", "")。
        """
        lowered: str = stripped_line.lower()
        header_token: str
        section_key: str
        for header_token, section_key in _SECTION_HEADERS.items():
            if lowered == header_token:
                return section_key, ""
            # "Summary: 概要" のように見出しと同一行に内容が続く場合は残余テキストも切り出す
            if lowered.startswith(f"{header_token} "):
                return section_key, stripped_line[len(header_token) :].strip()
        return "", ""

    def _split_pre_section(self, lines: list[str]) -> tuple[str, str]:
        """
        Summary:
            見出しより前の行群を先頭段落（概要）と2段落目以降（詳細説明）へ分割します。
        Description:
            Googleスタイルおよび1行Docstringを自然に概要と詳細へ振り分けます。
        Args:
            lines: list[str] - 見出し出現前の行リスト。
        Returns:
            tuple[str, str] - (先頭段落文字列, 2段落目以降文字列)。
        """
        paragraphs: list[str] = []
        current_buf: list[str] = []
        line: str
        for line in lines:
            stripped: str = line.strip()
            if not stripped:
                if current_buf:
                    paragraphs.append("\n".join(current_buf))
                    current_buf = []
                continue
            current_buf.append(stripped)
        if current_buf:
            paragraphs.append("\n".join(current_buf))

        if not paragraphs:
            return "", ""
        if len(paragraphs) == 1:
            return paragraphs[0], ""
        return paragraphs[0], "\n\n".join(paragraphs[1:])

    def _join_paragraph_lines(self, lines: list[str]) -> str:
        """
        Summary:
            セクション内のテキスト行群を前後空行を整理して結合します。
        Description:
            各行の余分な先頭インデントを除去して段落構造を維持した文字列を返します。
        Args:
            lines: list[str] - セクション内行リスト。
        Returns:
            str - 整形済みテキスト文字列。
        """
        trimmed: list[str] = [line.strip() for line in lines]
        while trimmed and not trimmed[0]:
            trimmed.pop(0)
        while trimmed and not trimmed[-1]:
            trimmed.pop()
        return "\n".join(trimmed)

    def _merge_indented_items(self, lines: list[str]) -> list[str]:
        """
        Summary:
            インデント計測により複数行にまたがる項目テキストを1項目ずつ結合します。
        Description:
            先頭最小インデント幅を基準項目インデントとし、より深いインデントの継続行を
            直前項目へ結合します。
        Args:
            lines: list[str] - セクション内生行リスト。
        Returns:
            list[str] - 1項目1文字列に結合されたリスト。
        """
        non_empty: list[tuple[int, str]] = []
        raw_line: str
        for raw_line in lines:
            stripped: str = raw_line.strip()
            if not stripped:
                continue
            indent: int = len(raw_line) - len(raw_line.lstrip(" "))
            non_empty.append((indent, stripped))

        if not non_empty:
            return []

        # 非空行の最小インデント幅を項目開始位置とみなし、より深い行を直前項目へ空白結合
        base_indent: int = min(indent for indent, _ in non_empty)
        merged: list[str] = []
        indent_val: int
        text_val: str
        for indent_val, text_val in non_empty:
            if indent_val > base_indent and merged:
                merged[-1] = f"{merged[-1]} {text_val}"
            else:
                merged.append(text_val)
        return merged

    def _parse_args_section(self, lines: list[str]) -> dict[str, tuple[str, str]]:
        """
        Summary:
            Argsセクションから引数名ごとの (型ヒント, 説明文) マップを構築します。
        Description:
            FWS形式・Google型括弧形式・Google標準形式の優先順で各項目を解析します。
        Args:
            lines: list[str] - Argsセクションの行リスト。
        Returns:
            dict[str, tuple[str, str]] - 引数名 -> (型ヒント, 説明文) の辞書。
        """
        args_map: dict[str, tuple[str, str]] = {}
        item: str
        for item in self._merge_indented_items(lines):
            # "name: type - desc" (FWS) -> "name (type): desc" (Google型付き) -> "name: desc" の優先順で解析
            match_fws: re.Match[str] | None = _RE_ARG_FWS.match(item)
            if match_fws is not None:
                args_map[match_fws.group(1)] = (
                    match_fws.group(2).strip(),
                    match_fws.group(3).strip(),
                )
                continue
            match_g_typed: re.Match[str] | None = _RE_ARG_GOOGLE_TYPED.match(item)
            if match_g_typed is not None:
                args_map[match_g_typed.group(1)] = (
                    match_g_typed.group(2).strip(),
                    match_g_typed.group(3).strip(),
                )
                continue
            match_g_plain: re.Match[str] | None = _RE_ARG_GOOGLE_PLAIN.match(item)
            if match_g_plain is not None:
                args_map[match_g_plain.group(1)] = (
                    "",
                    match_g_plain.group(2).strip(),
                )
        return args_map

    def _parse_returns_section(
        self, returns_lines: list[str], yields_lines: list[str]
    ) -> tuple[str, str]:
        """
        Summary:
            Returns / Yields セクションから戻り値型と説明文を抽出します。
        Description:
            FWSの "型 - 説明" 形式と Google の説明文単独形式の両方に対応します。
        Args:
            returns_lines: list[str] - Returnsセクション行リスト。
            yields_lines: list[str] - Yieldsセクション行リスト。
        Returns:
            tuple[str, str] - (戻り値型, 戻り値説明) タプル。
        """
        target_lines: list[str] = returns_lines if returns_lines else yields_lines
        joined: str = " ".join(self._merge_indented_items(target_lines)).strip()
        if not joined:
            return "", ""
        match: re.Match[str] | None = _RE_RETURN_FWS.match(joined)
        if match is not None:
            return match.group(1).strip(), match.group(2).strip()
        return "", joined

    def _parse_bullet_items(self, lines: list[str]) -> tuple[str, ...]:
        """
        Summary:
            Raises等の項目リストをタプルとして抽出します。
        Description:
            継続行を結合した各項目を不変タプルで返却します。
        Args:
            lines: list[str] - 対象セクション行リスト。
        Returns:
            tuple[str, ...] - 抽出項目タプル。
        """
        return tuple(self._merge_indented_items(lines))

    def _parse_user_actions_section(
        self, lines: list[str]
    ) -> tuple[fws_entity_ast_user_action.FwsEntityAstUserAction, ...]:
        """
        Summary:
            UserActionセクションを FwsEntityAstUserAction タプルへ変換します。
        Description:
            "操作トリガー - 期待動作" を分割してEntity化し、区切りがない場合は
            全文をトリガーとして格納します。
        Args:
            lines: list[str] - UserActionセクション行リスト。
        Returns:
            tuple[fws_entity_ast_user_action.FwsEntityAstUserAction, ...] - UserActionタプル。
        """
        actions: list[fws_entity_ast_user_action.FwsEntityAstUserAction] = []
        item: str
        for item in self._merge_indented_items(lines):
            match: re.Match[str] | None = _RE_RETURN_FWS.match(item)
            if match is not None:
                actions.append(
                    fws_entity_ast_user_action.FwsEntityAstUserAction(
                        trigger=match.group(1).strip(),
                        expected_behavior=match.group(2).strip(),
                    )
                )
            else:
                actions.append(
                    fws_entity_ast_user_action.FwsEntityAstUserAction(
                        trigger=item,
                        expected_behavior="",
                    )
                )
        return tuple(actions)
    #endregion
