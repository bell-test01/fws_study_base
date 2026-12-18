"""
Summary:
    fws_dev_preview 画面ロジック（Entity -> Model 変換・API仕様整形）Logic モジュール。
Description:
    Business層（AST解析・デモローダ・セッション管理）を統括し、
    左ペインのカテゴリツリーModelおよび右ペインのJSDoc風API仕様Modelを構築します。
    Tkinterウィジェットへの依存を一切持ちません。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.1
"""

from datetime import datetime
from pathlib import Path
from typing import Any

from fws_apps.tkinter.fws_dev_preview.businesses.business import fws_business_ast_parser
from fws_apps.tkinter.fws_dev_preview.businesses.business import (
    fws_business_demo_loader,
)
from fws_apps.tkinter.fws_dev_preview.businesses.business import fws_business_session
from fws_apps.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_attribute
from fws_apps.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_class
from fws_apps.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_function
from fws_apps.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_module
from fws_apps.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_parameter
from fws_apps.tkinter.fws_dev_preview.businesses.entity import (
    fws_entity_ast_user_action,
)
from fws_apps.tkinter.fws_dev_preview.businesses.entity import fws_entity_demo_spec
from fws_apps.tkinter.fws_dev_preview.constant import fws_const_dev_preview
from fws_apps.tkinter.fws_dev_preview.views.model import fws_model_catalog_tree_node
from fws_apps.tkinter.fws_dev_preview.views.model import fws_model_component_detail


class FwsLogicDevPreview:
    """
    Summary:
        プレビュー画面の表示モデル構築およびセッション仲介を行うLogicクラス。
    Description:
        Business層から取得した解析Entityをキャッシュ保持し、
        UI表示要件に合わせた ViewModel への変換とログ整形を担当します。
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            下位Business層およびキャッシュ状態を初期化します。
        Description:
            AST解析・デモローダ・セッション管理の各Businessインスタンスを生成します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        """
        self._fws_business_ast_parser_obj: fws_business_ast_parser.FwsBusinessAstParser = (
            fws_business_ast_parser.FwsBusinessAstParser()
        )
        """fws_business_ast_parser.FwsBusinessAstParser - AST解析エンジンインスタンス"""
        self._fws_business_demo_loader_obj: fws_business_demo_loader.FwsBusinessDemoLoader = (
            fws_business_demo_loader.FwsBusinessDemoLoader()
        )
        """fws_business_demo_loader.FwsBusinessDemoLoader - デモローダインスタンス"""
        self._fws_business_session_obj: fws_business_session.FwsBusinessSession = (
            fws_business_session.FwsBusinessSession()
        )
        """fws_business_session.FwsBusinessSession - セッション管理インスタンス"""
        self._parsed_modules: dict[str, fws_entity_ast_module.FwsEntityAstModule] = {}
        """dict[str, FwsEntityAstModule] - モジュールID別のAST解析結果キャッシュ"""
        self._demo_specs: dict[str, fws_entity_demo_spec.FwsEntityDemoSpec] = {}
        """dict[str, FwsEntityDemoSpec] - モジュールID別のデモ解決結果キャッシュ"""
    #endregion

    #region Public Methods
    def load_session(self) -> tuple[int, int, Path]:
        """
        Summary:
            前回終了時のウィンドウサイズと対象ソースルートを読み込みます。
        Description:
            保存済みのソースルートが存在しない場合は既定の fws_lib へフォールバックします。
        Args:
            なし
        Returns:
            tuple[int, int, Path] - (ウィンドウ幅, ウィンドウ高さ, 対象ソースルートパス)。
        """
        session: dict[str, Any] = self._fws_business_session_obj.load_session()
        width: int = int(session["window_width"])
        height: int = int(session["window_height"])
        candidate_root: Path = Path(str(session["last_source_root"]))
        # 前回保存パスが削除・移動等で無効な場合は既定の fws_lib へフォールバック
        source_root: Path = (
            candidate_root
            if candidate_root.is_dir()
            else fws_const_dev_preview.DEFAULT_SOURCE_ROOT
        )
        return width, height, source_root

    def save_session(
        self, window_width: int, window_height: int, source_root: Path
    ) -> Path:
        """
        Summary:
            現在のウィンドウサイズと対象ソースルートを保存します。
        Description:
            FwsBusinessSession を介して session.json へ永続化します。
        Args:
            window_width: int - ウィンドウ幅（ピクセル）。
            window_height: int - ウィンドウ高さ（ピクセル）。
            source_root: Path - 現在の対象ソースルートパス。
        Returns:
            Path - 保存先ファイルパス。
        """
        return self._fws_business_session_obj.save_session(
            window_width, window_height, source_root
        )

    def reload_catalog(
        self, source_root: Path
    ) -> tuple[list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode], Path, int, int]:
        """
        Summary:
            対象ソースルートを再解析し、左ペインのカテゴリツリーModel一覧を構築します。
        Description:
            AST解析と外部デモ検出を実行して内部キャッシュを更新し、
            カテゴリ階層とモジュールノードの一覧を返却します。
        Args:
            source_root: Path - 解析対象のソースルートディレクトリパス。
        Returns:
            tuple[list[FwsModelCatalogTreeNode], Path, int, int] -
                (ツリーノード一覧, 解決されたデモルートパス, 総モジュール数, デモあり件数)。
        """
        resolved_source_root: Path = source_root.resolve()
        demo_root: Path = self._fws_business_demo_loader_obj.resolve_demo_root(
            resolved_source_root
        )
        modules: list[fws_entity_ast_module.FwsEntityAstModule] = (
            self._fws_business_ast_parser_obj.parse_directory(resolved_source_root)
        )

        # 再解析時にモジュール・デモの内部キャッシュをリセット
        self._parsed_modules = {}
        self._demo_specs = {}

        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] = []
        created_categories: set[str] = set()
        demo_count: int = 0

        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule
        for fws_entity_ast_module_obj in modules:
            fws_entity_demo_spec_obj: fws_entity_demo_spec.FwsEntityDemoSpec = (
                self._fws_business_demo_loader_obj.load_demo_spec(
                    fws_entity_ast_module_obj, demo_root
                )
            )
            self._parsed_modules[fws_entity_ast_module_obj.module_id] = (
                fws_entity_ast_module_obj
            )
            self._demo_specs[fws_entity_ast_module_obj.module_id] = (
                fws_entity_demo_spec_obj
            )
            if fws_entity_demo_spec_obj.has_demo:
                demo_count += 1

            parent_id: str = ""
            path_parts: list[str] = []
            part: str
            # 親パスから順にカテゴリ階層を辿り、未作成の中間カテゴリノードを重複なく生成
            for part in fws_entity_ast_module_obj.category_parts:
                path_parts.append(part)
                category_key: str = "/".join(path_parts)
                category_node_id: str = f"cat:{category_key}"
                if category_node_id not in created_categories:
                    created_categories.add(category_node_id)
                    nodes.append(
                        fws_model_catalog_tree_node.FwsModelCatalogTreeNode(
                            node_id=category_node_id,
                            parent_id=parent_id,
                            display_text=part,
                            node_kind="category",
                            module_id="",
                        )
                    )
                parent_id = category_node_id

            prefix: str = "[Demo] " if fws_entity_demo_spec_obj.has_demo else ""
            nodes.append(
                fws_model_catalog_tree_node.FwsModelCatalogTreeNode(
                    node_id=f"mod:{fws_entity_ast_module_obj.module_id}",
                    parent_id=parent_id,
                    display_text=f"{prefix}{fws_entity_ast_module_obj.module_name}",
                    node_kind="module",
                    module_id=fws_entity_ast_module_obj.module_id,
                )
            )

        return nodes, demo_root, len(modules), demo_count

    def build_component_detail(
        self, module_id: str, show_private: bool
    ) -> fws_model_component_detail.FwsModelComponentDetail:
        """
        Summary:
            指定モジュールIDの解析結果とデモ仕様から右ペイン表示用Modelを構築します。
        Description:
            ヘッダ情報、記述ソースコード（デモ自動抽出または本体ソース）、
            およびJSDoc風タグ装飾付きAPI仕様セグメントを生成します。
        Args:
            module_id: str - 表示対象のモジュールID。
            show_private: bool - アンダースコア始まりの非公開メンバーを含める場合はTrue。
        Returns:
            fws_model_component_detail.FwsModelComponentDetail - 右ペイン表示用ViewModel。
        """
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule = (
            self._parsed_modules[module_id]
        )
        fws_entity_demo_spec_obj: fws_entity_demo_spec.FwsEntityDemoSpec = (
            self._demo_specs[module_id]
        )

        badge: str = "[Demo] " if fws_entity_demo_spec_obj.has_demo else ""
        screen_suffix: str = (
            f" ({fws_entity_ast_module_obj.screen_name})"
            if fws_entity_ast_module_obj.screen_name
            else ""
        )
        title_text: str = f"{badge}{fws_entity_ast_module_obj.module_name}{screen_suffix}"

        version_suffix: str = (
            f"  |  Version: {fws_entity_ast_module_obj.version}"
            if fws_entity_ast_module_obj.version
            else ""
        )
        module_path_text: str = (
            f"Module: {fws_entity_ast_module_obj.dotted_path}  |  "
            f"File: {fws_entity_ast_module_obj.relative_path.as_posix()}{version_suffix}"
        )

        # 概要と詳細の両方がある場合は改行連結し、未記載時はプレースホルダ文言を補完
        summary_lines: list[str] = []
        if fws_entity_ast_module_obj.summary:
            summary_lines.append(fws_entity_ast_module_obj.summary)
        if fws_entity_ast_module_obj.description:
            summary_lines.append(fws_entity_ast_module_obj.description)
        summary_text: str = (
            "\n".join(summary_lines) if summary_lines else "（モジュールDocstring未記載）"
        )

        code_frame_title: str = (
            "記述ソースコード（デモ自動抽出）"
            if fws_entity_demo_spec_obj.has_demo
            else "記述ソースコード（本体ソース／デモ未定義）"
        )
        api_spec_segments: tuple[tuple[str, str], ...] = self._build_api_spec_segments(
            fws_entity_ast_module_obj, show_private
        )

        return fws_model_component_detail.FwsModelComponentDetail(
            module_id=fws_entity_ast_module_obj.module_id,
            title_text=title_text,
            module_path_text=module_path_text,
            summary_text=summary_text,
            code_frame_title=code_frame_title,
            source_code_text=fws_entity_demo_spec_obj.extracted_code,
            api_spec_segments=api_spec_segments,
            has_demo=fws_entity_demo_spec_obj.has_demo,
            demo_file_path=fws_entity_demo_spec_obj.demo_file_path,
            demo_entry_name=fws_entity_demo_spec_obj.entry_function_name,
            stage_notice_text=fws_entity_demo_spec_obj.status_message,
        )

    def format_event_log_line(self, source: str, detail: str) -> str:
        """
        Summary:
            画面下部の簡易イベントログへ出力する1行テキストを整形します。
        Description:
            現在時刻・発生元・詳細メッセージを統一フォーマットへ変換します。
        Args:
            source: str - イベント発生元の識別名。
            detail: str - イベント内容の詳細文字列。
        Returns:
            str - タイムスタンプ付きのログ文字列。
        """
        timestamp: str = datetime.now().strftime("%H:%M:%S")
        return f"[{timestamp}] [{source}] {detail}"
    #endregion

    #region Private Methods
    def _build_api_spec_segments(
        self,
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule,
        show_private: bool,
    ) -> tuple[tuple[str, str], ...]:
        """
        Summary:
            モジュール解析EntityからJSDoc風のタグ装飾付きAPI仕様セグメント列を構築します。
        Description:
            モジュール概要、定数、クラス（継承・属性・メソッド）、トップレベル関数を
            公開/非公開フィルタに従って構造化出力します。
        Args:
            fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule - 対象モジュールEntity。
            show_private: bool - 非公開メンバーを表示に含める場合はTrue。
        Returns:
            tuple[tuple[str, str], ...] - (文字列, タグ名) のタプル列。
        """
        segments: list[tuple[str, str]] = []

        # AST構文エラー時は仕様生成を中断しエラーセグメントのみ返却
        if fws_entity_ast_module_obj.parse_error:
            segments.append(
                (f"[AST解析エラー] {fws_entity_ast_module_obj.parse_error}\n\n", "error")
            )
            return tuple(segments)

        segments.append((f"Module: {fws_entity_ast_module_obj.dotted_path}\n", "h1"))
        if fws_entity_ast_module_obj.version:
            segments.append((f"Version: {fws_entity_ast_module_obj.version}\n", "muted"))
        if fws_entity_ast_module_obj.screen_name:
            segments.append(
                (f"ScreenName: {fws_entity_ast_module_obj.screen_name}\n", "muted")
            )
        if fws_entity_ast_module_obj.summary:
            segments.append((f"{fws_entity_ast_module_obj.summary}\n", "body"))
        if fws_entity_ast_module_obj.description:
            segments.append((f"{fws_entity_ast_module_obj.description}\n", "body"))
        segments.append(("\n", "body"))

        # 定数・モジュール変数
        visible_constants: list[fws_entity_ast_attribute.FwsEntityAstAttribute] = [
            fws_entity_ast_attribute_obj
            for fws_entity_ast_attribute_obj in fws_entity_ast_module_obj.constants
            if show_private or not fws_entity_ast_attribute_obj.is_private
        ]
        if visible_constants:
            segments.append(("■ モジュール定数 / 変数\n", "h1"))
            fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute
            for fws_entity_ast_attribute_obj in visible_constants:
                self._append_attribute_segments(
                    segments, fws_entity_ast_attribute_obj, indent="  "
                )
            segments.append(("\n", "body"))

        # クラス一覧
        visible_classes: list[fws_entity_ast_class.FwsEntityAstClass] = [
            fws_entity_ast_class_obj
            for fws_entity_ast_class_obj in fws_entity_ast_module_obj.classes
            if show_private or not fws_entity_ast_class_obj.is_private
        ]
        if visible_classes:
            fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass
            for fws_entity_ast_class_obj in visible_classes:
                self._append_class_segments(
                    segments, fws_entity_ast_class_obj, show_private
                )

        # トップレベル関数一覧
        visible_functions: list[fws_entity_ast_function.FwsEntityAstFunction] = [
            fws_entity_ast_function_obj
            for fws_entity_ast_function_obj in fws_entity_ast_module_obj.functions
            if show_private or not fws_entity_ast_function_obj.is_private
        ]
        if visible_functions:
            segments.append(("■ トップレベル関数\n", "h1"))
            fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction
            for fws_entity_ast_function_obj in visible_functions:
                self._append_function_segments(
                    segments, fws_entity_ast_function_obj, indent="  "
                )

        # 表示対象メンバーが1件も存在しない場合のフォールバック表示
        if not visible_constants and not visible_classes and not visible_functions:
            segments.append(("（表示対象の公開API定義はありません）\n", "muted"))

        return tuple(segments)

    def _append_class_segments(
        self,
        segments: list[tuple[str, str]],
        fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass,
        show_private: bool,
    ) -> None:
        """
        Summary:
            1クラス分のAPI仕様セグメントを出力リストへ追記します。
        Description:
            クラス宣言・継承元・概要・属性・メソッド一覧を整形して追記します。
        Args:
            segments: list[tuple[str, str]] - 追記先のセグメントリスト。
            fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass - 対象クラスEntity。
            show_private: bool - 非公開メンバーを表示する場合はTrue。
        Returns:
            None - 戻り値なし。
        """
        bases_str: str = (
            f"({', '.join(fws_entity_ast_class_obj.base_classes)})"
            if fws_entity_ast_class_obj.base_classes
            else ""
        )
        segments.append((f"■ class {fws_entity_ast_class_obj.name}{bases_str}", "h1"))
        segments.append((f"  [L{fws_entity_ast_class_obj.line_number}]\n", "muted"))

        if fws_entity_ast_class_obj.summary:
            segments.append((f"  {fws_entity_ast_class_obj.summary}\n", "body"))
        if fws_entity_ast_class_obj.description:
            segments.append((f"  {fws_entity_ast_class_obj.description}\n", "body"))

        visible_attrs: list[fws_entity_ast_attribute.FwsEntityAstAttribute] = [
            fws_entity_ast_attribute_obj
            for fws_entity_ast_attribute_obj in fws_entity_ast_class_obj.attributes
            if show_private or not fws_entity_ast_attribute_obj.is_private
        ]
        if visible_attrs:
            segments.append(("  [Attributes]\n", "label"))
            fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute
            for fws_entity_ast_attribute_obj in visible_attrs:
                self._append_attribute_segments(
                    segments, fws_entity_ast_attribute_obj, indent="    "
                )

        visible_methods: list[fws_entity_ast_function.FwsEntityAstFunction] = [
            fws_entity_ast_function_obj
            for fws_entity_ast_function_obj in fws_entity_ast_class_obj.methods
            if show_private or not fws_entity_ast_function_obj.is_private
        ]
        if visible_methods:
            segments.append(("  [Methods]\n", "label"))
            fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction
            for fws_entity_ast_function_obj in visible_methods:
                self._append_function_segments(
                    segments, fws_entity_ast_function_obj, indent="    "
                )

        segments.append(("\n", "body"))

    def _append_attribute_segments(
        self,
        segments: list[tuple[str, str]],
        fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute,
        indent: str,
    ) -> None:
        """
        Summary:
            1属性・定数分のAPI仕様セグメントを出力リストへ追記します。
        Description:
            名前・型ヒント・初期値（長文は省略）・説明文を整形して追記します。
        Args:
            segments: list[tuple[str, str]] - 追記先のセグメントリスト。
            fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute - 対象属性Entity。
            indent: str - 先頭インデント文字列。
        Returns:
            None - 戻り値なし。
        """
        type_part: str = (
            f": {fws_entity_ast_attribute_obj.type_hint}"
            if fws_entity_ast_attribute_obj.type_hint
            else ""
        )
        default_preview: str = fws_entity_ast_attribute_obj.default_value
        # 長大な初期値リテラルで仕様欄の視認性が崩れないよう60文字で省略表示
        if len(default_preview) > 60:
            default_preview = f"{default_preview[:57]}..."
        default_part: str = f" = {default_preview}" if default_preview else ""
        segments.append(
            (
                f"{indent}• {fws_entity_ast_attribute_obj.name}{type_part}{default_part}",
                "sig",
            )
        )
        if fws_entity_ast_attribute_obj.description:
            segments.append((f" — {fws_entity_ast_attribute_obj.description}", "body"))
        segments.append(("\n", "body"))

    def _append_function_segments(
        self,
        segments: list[tuple[str, str]],
        fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction,
        indent: str,
    ) -> None:
        """
        Summary:
            1関数・メソッド分のAPI仕様セグメントを出力リストへ追記します。
        Description:
            デコレータ、シグネチャ、概要・詳細、Args、Returns、Raises、
            UserAction、Virtual Events を構造化して追記します。
        Args:
            segments: list[tuple[str, str]] - 追記先のセグメントリスト。
            fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction - 対象関数Entity。
            indent: str - 先頭インデント文字列。
        Returns:
            None - 戻り値なし。
        """
        inner_indent: str = f"{indent}  "
        decorator: str
        for decorator in fws_entity_ast_function_obj.decorators:
            segments.append((f"{indent}{decorator}\n", "muted"))

        segments.append((f"{indent}{fws_entity_ast_function_obj.signature_text}", "h2"))
        segments.append((f"  [L{fws_entity_ast_function_obj.line_number}]\n", "muted"))

        # シグネチャ・概要・引数・戻り値・例外・UserAction・仮想イベントを順にタグ付き追記
        if fws_entity_ast_function_obj.summary:
            segments.append((f"{inner_indent}{fws_entity_ast_function_obj.summary}\n", "body"))
        if fws_entity_ast_function_obj.description:
            desc_line: str
            for desc_line in fws_entity_ast_function_obj.description.splitlines():
                segments.append((f"{inner_indent}{desc_line}\n", "body"))

        if fws_entity_ast_function_obj.parameters:
            segments.append((f"{inner_indent}Args:\n", "label"))
            fws_entity_ast_parameter_obj: fws_entity_ast_parameter.FwsEntityAstParameter
            for fws_entity_ast_parameter_obj in fws_entity_ast_function_obj.parameters:
                type_text: str = (
                    f": {fws_entity_ast_parameter_obj.type_hint}"
                    if fws_entity_ast_parameter_obj.type_hint
                    else ""
                )
                default_text: str = (
                    f" = {fws_entity_ast_parameter_obj.default_value}"
                    if fws_entity_ast_parameter_obj.default_value
                    else ""
                )
                segments.append(
                    (
                        f"{inner_indent}  - {fws_entity_ast_parameter_obj.name}"
                        f"{type_text}{default_text}",
                        "sig",
                    )
                )
                if fws_entity_ast_parameter_obj.description:
                    segments.append(
                        (f" : {fws_entity_ast_parameter_obj.description}", "body")
                    )
                segments.append(("\n", "body"))

        if (
            fws_entity_ast_function_obj.return_type
            or fws_entity_ast_function_obj.return_description
        ):
            segments.append((f"{inner_indent}Returns: ", "label"))
            if fws_entity_ast_function_obj.return_type:
                segments.append((fws_entity_ast_function_obj.return_type, "sig"))
            if fws_entity_ast_function_obj.return_description:
                sep: str = " — " if fws_entity_ast_function_obj.return_type else ""
                segments.append(
                    (f"{sep}{fws_entity_ast_function_obj.return_description}", "body")
                )
            segments.append(("\n", "body"))

        if fws_entity_ast_function_obj.raises:
            segments.append((f"{inner_indent}Raises:\n", "label"))
            raise_item: str
            for raise_item in fws_entity_ast_function_obj.raises:
                segments.append((f"{inner_indent}  - {raise_item}\n", "body"))

        if fws_entity_ast_function_obj.user_actions:
            segments.append((f"{inner_indent}UserAction:\n", "label"))
            fws_entity_ast_user_action_obj: fws_entity_ast_user_action.FwsEntityAstUserAction
            for (
                fws_entity_ast_user_action_obj
            ) in fws_entity_ast_function_obj.user_actions:
                action_text: str = (
                    f"{fws_entity_ast_user_action_obj.trigger} -> "
                    f"{fws_entity_ast_user_action_obj.expected_behavior}"
                    if fws_entity_ast_user_action_obj.expected_behavior
                    else fws_entity_ast_user_action_obj.trigger
                )
                segments.append((f"{inner_indent}  - {action_text}\n", "body"))

        if fws_entity_ast_function_obj.virtual_events:
            segments.append((f"{inner_indent}Virtual Events: ", "label"))
            segments.append(
                (", ".join(fws_entity_ast_function_obj.virtual_events) + "\n", "sig")
            )

        segments.append(("\n", "body"))
    #endregion
