"""
Summary:
    デモモジュール対応付け・コード自動抽出 Business モジュール。
Description:
    対象モジュールに対応する外部デモファイル（*_demo.py）を検出し、
    ASTを用いてモジュール先頭Docstringを除いた実コードを自動抽出します。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

import ast
from pathlib import Path

from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_module
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_demo_spec
from fws_tools.tkinter.fws_dev_preview.constant import fws_const_dev_preview


class FwsBusinessDemoLoader:
    """
    Summary:
        外部デモモジュールの解決および記述ソースコード自動抽出を担うBusinessクラス。
    Description:
        GUIに依存せず、ソースルートに対するデモディレクトリの解決と
        デモコード抽出を行います。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            デモローダを初期化します。
        Description:
            ステートレスなデモ解決器として初期化を行います。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        pass
    #endregion

    #region Public Methods
    def resolve_demo_root(self, source_root: Path) -> Path:
        """
        Summary:
            対象ソースルートに対応する既定のデモルートディレクトリパスを解決します。
        Description:
            source_root / "demos" の規則でパスを生成します。
        Args:
            source_root: Path - 対象ソースルートディレクトリパス。
        Returns:
            Path - 解決されたデモルートディレクトリパス。
        """
        resolved_root: Path = source_root.resolve()
        return resolved_root / "demos"

    def load_demo_spec(
        self,
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule,
        demo_root: Path,
    ) -> fws_entity_demo_spec.FwsEntityDemoSpec:
        """
        Summary:
            対象モジュールに対応するデモ仕様Entityを生成します。
        Description:
            相対階層をミラーリングした *_demo.py の存在を確認し、存在時はASTで
            先頭Docstringを除いた実コードを抽出します。未定義時は本体ソースを返却します。
        Args:
            fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule - 解析済みモジュールEntity。
            demo_root: Path - デモルートディレクトリパス。
        Returns:
            fws_entity_demo_spec.FwsEntityDemoSpec - デモ検出結果と抽出コードEntity。
        """
        entry_name: str = fws_const_dev_preview.DEFAULT_DEMO_ENTRY_NAME
        # 対象モジュールの相対階層を demo_root 配下にミラーリングして *_demo.py のパスを解決
        demo_file_path: Path = (
            demo_root
            / fws_entity_ast_module_obj.relative_path.parent
            / f"{fws_entity_ast_module_obj.relative_path.stem}_demo.py"
        )

        # デモ未配置・解析失敗・契約関数未定義時は本体ソースをコード表示へフォールバック
        if not demo_file_path.is_file():
            return fws_entity_demo_spec.FwsEntityDemoSpec(
                has_demo=False,
                demo_file_path=None,
                entry_function_name=entry_name,
                extracted_code=fws_entity_ast_module_obj.source_code,
                status_message=(
                    f"このモジュールにはデモが定義されていません"
                    f"（{demo_file_path.name} 未配置）"
                ),
            )

        try:
            raw_source: str = demo_file_path.read_text(encoding="utf-8")
            extracted_code, has_entry = self._extract_code_and_check_entry(
                raw_source, demo_file_path, entry_name
            )
        except Exception as err:
            return fws_entity_demo_spec.FwsEntityDemoSpec(
                has_demo=False,
                demo_file_path=demo_file_path,
                entry_function_name=entry_name,
                extracted_code=fws_entity_ast_module_obj.source_code,
                status_message=f"デモファイルの解析に失敗しました: {err}",
            )

        if not has_entry:
            return fws_entity_demo_spec.FwsEntityDemoSpec(
                has_demo=False,
                demo_file_path=demo_file_path,
                entry_function_name=entry_name,
                extracted_code=fws_entity_ast_module_obj.source_code,
                status_message=(
                    f"デモファイルに契約関数 {entry_name}(parent, log_callback) が定義されていません。"
                ),
            )

        return fws_entity_demo_spec.FwsEntityDemoSpec(
            has_demo=True,
            demo_file_path=demo_file_path,
            entry_function_name=entry_name,
            extracted_code=extracted_code,
            status_message="",
        )
    #endregion

    #region Private Methods
    def _extract_code_and_check_entry(
        self, raw_source: str, demo_file_path: Path, entry_name: str
    ) -> tuple[str, bool]:
        """
        Summary:
            デモソースをAST解析し、先頭モジュールDocstring除外コードと契約関数有無を返します。
        Description:
            node.body[0] が文字列定数式である場合はその終了行の次行から抽出し、
            先頭空行をトリムします。あわせてトップレベル関数に entry_name が存在するか確認します。
        Args:
            raw_source: str - デモモジュールのソース全文。
            demo_file_path: Path - ASTファイル名情報用のパス。
            entry_name: str - 契約エントリー関数名。
        Returns:
            tuple[str, bool] - (抽出コード文字列, 契約関数存在フラグ)。
        """
        tree: ast.Module = ast.parse(raw_source, filename=str(demo_file_path))
        has_entry: bool = any(
            isinstance(stmt, ast.FunctionDef) and stmt.name == entry_name
            for stmt in tree.body
        )

        lines: list[str] = raw_source.splitlines()
        start_index: int = 0
        # ファイル先頭がモジュールDocstringの場合は終了行の次行から実コードのみを切り出す
        if (
            tree.body
            and isinstance(tree.body[0], ast.Expr)
            and isinstance(tree.body[0].value, ast.Constant)
            and isinstance(tree.body[0].value.value, str)
            and tree.body[0].end_lineno is not None
        ):
            start_index = tree.body[0].end_lineno

        extracted_lines: list[str] = lines[start_index:]
        # Docstring除去直後の先頭空行をトリムしてコード表示の冒頭余白を抑制
        while extracted_lines and not extracted_lines[0].strip():
            extracted_lines.pop(0)
        return "\n".join(extracted_lines), has_entry
    #endregion
