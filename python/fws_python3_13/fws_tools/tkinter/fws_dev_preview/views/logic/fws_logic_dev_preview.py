"""
Summary:
    fws_dev_preview 画面ロジック（Entity -> Model 変換・API仕様整形）Logic モジュール。
Description:
    Business層（AST解析・デモローダ・セッション管理）を統括し、
    左ペインのカテゴリ/モジュール/メンバーツリーModelおよび中央ペインの
    MSDN風1モジュール1ページAPI仕様Modelを構築します。
    Tkinterウィジェットへの依存を一切持ちません。
Attachment:
    docs_fws_dev_preview/implementation_plan.md
Version:
    1.1.0.0
"""

from datetime import datetime
from pathlib import Path
from typing import Any

from fws_tools.tkinter.fws_dev_preview.businesses.business import fws_business_ast_parser
from fws_tools.tkinter.fws_dev_preview.businesses.business import (
    fws_business_demo_loader,
)
from fws_tools.tkinter.fws_dev_preview.businesses.business import fws_business_session
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_attribute
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_class
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_function
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_module
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_ast_parameter
from fws_tools.tkinter.fws_dev_preview.businesses.entity import (
    fws_entity_ast_user_action,
)
from fws_tools.tkinter.fws_dev_preview.businesses.entity import fws_entity_demo_spec
from fws_tools.tkinter.fws_dev_preview.constant import fws_const_dev_preview
from fws_tools.tkinter.fws_dev_preview.views.model import fws_model_catalog_tree_node
from fws_tools.tkinter.fws_dev_preview.views.model import fws_model_component_detail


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
    def load_session(self) -> tuple[int, int, Path, dict[str, Any]]:
        """
        Summary:
            前回終了時のウィンドウサイズ・対象ソースルートおよびセッション辞書全体を読み込みます。
        Description:
            保存済みのソースルートが存在しない場合は既定の fws_lib へフォールバックし、
            ウィンドウ制御バー4項目や既存値維持のため生のセッション辞書も併せて返却します。
        Args:
            なし
        Returns:
            tuple[int, int, Path, dict[str, Any]] -
                (ウィンドウ幅, ウィンドウ高さ, 対象ソースルートパス, セッション辞書)。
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
        return width, height, source_root, session

    def save_session(
        self,
        window_width: int,
        window_height: int,
        source_root: Path,
        topmost: bool,
        alpha: float,
        dark_mode: bool,
        font_size: int,
    ) -> Path:
        """
        Summary:
            現在のウィンドウサイズ・対象ソースルート・ウィンドウ制御バー4項目を保存します。
        Description:
            FwsBusinessSession を介して session.json へ永続化します。
        Args:
            window_width: int - ウィンドウ幅（ピクセル）。
            window_height: int - ウィンドウ高さ（ピクセル）。
            source_root: Path - 現在の対象ソースルートパス。
            topmost: bool - 最前面固定有効フラグ。
            alpha: float - ウィンドウ透過度。
            dark_mode: bool - ダークモード有効フラグ。
            font_size: int - 文字サイズ（pt）。
        Returns:
            Path - 保存先ファイルパス。
        """
        return self._fws_business_session_obj.save_session(
            window_width,
            window_height,
            source_root,
            topmost,
            alpha,
            dark_mode,
            font_size,
        )

    def reload_catalog(
        self, source_root: Path, show_private: bool = False
    ) -> tuple[list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode], Path, int, int]:
        """
        Summary:
            対象ソースルートを再解析し、左ペインのカタログツリーModel一覧を構築します。
        Description:
            AST解析と外部デモ検出を実行して内部キャッシュを更新し、
            build_catalog_tree_nodes 経由でカテゴリ・モジュール・メンバーノードを構築します。
        Args:
            source_root: Path - 解析対象のソースルートディレクトリパス。
            show_private: bool - 非公開メンバー(_)をツリーへ含める場合はTrue。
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

        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] = (
            self.build_catalog_tree_nodes(show_private)
        )
        return nodes, demo_root, len(modules), demo_count

    def build_catalog_tree_nodes(
        self, show_private: bool
    ) -> list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode]:
        """
        Summary:
            キャッシュ済みAST解析結果から左ペイン用の階層ツリーノード一覧を構築します。
        Description:
            AST再解析を行わず、カテゴリ・モジュール・可視クラス・可視メソッド(__init__先頭)・
            可視トップレベル関数の各ノードおよび対応アンカー名を同一規則で生成します。
        Args:
            show_private: bool - 非公開メンバー(_)をツリーへ含める場合はTrue。
        Returns:
            list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] - ツリーノード一覧。
        """
        nodes: list[fws_model_catalog_tree_node.FwsModelCatalogTreeNode] = []
        created_categories: set[str] = set()

        module_id: str
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule
        for module_id, fws_entity_ast_module_obj in self._parsed_modules.items():
            fws_entity_demo_spec_obj: fws_entity_demo_spec.FwsEntityDemoSpec = (
                self._demo_specs[module_id]
            )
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
                            anchor_name="",
                        )
                    )
                parent_id = category_node_id

            prefix: str = "[Demo] " if fws_entity_demo_spec_obj.has_demo else ""
            mod_node_id: str = f"mod:{module_id}"
            nodes.append(
                fws_model_catalog_tree_node.FwsModelCatalogTreeNode(
                    node_id=mod_node_id,
                    parent_id=parent_id,
                    display_text=f"{prefix}{fws_entity_ast_module_obj.module_name}",
                    node_kind="module",
                    module_id=module_id,
                    anchor_name="anchor_mod",
                )
            )

            # クラスノードおよび配下メソッドノード生成（API仕様側と同一の一意サフィックス規則を共有）
            class_counts: dict[str, int] = {}
            fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass
            for fws_entity_ast_class_obj in self._get_visible_classes(
                fws_entity_ast_module_obj, show_private
            ):
                unique_class_key: str = self._allocate_unique_key(
                    class_counts, fws_entity_ast_class_obj.name
                )
                class_node_id: str = f"cls:{module_id}:{unique_class_key}"
                nodes.append(
                    fws_model_catalog_tree_node.FwsModelCatalogTreeNode(
                        node_id=class_node_id,
                        parent_id=mod_node_id,
                        display_text=f"class {fws_entity_ast_class_obj.name}",
                        node_kind="class",
                        module_id=module_id,
                        anchor_name=f"anchor_cls_{unique_class_key}",
                    )
                )

                method_counts: dict[str, int] = {}
                fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction
                for fws_entity_ast_function_obj in self._get_ordered_visible_methods(
                    fws_entity_ast_class_obj, show_private
                ):
                    unique_method_key: str = self._allocate_unique_key(
                        method_counts, fws_entity_ast_function_obj.name
                    )
                    nodes.append(
                        fws_model_catalog_tree_node.FwsModelCatalogTreeNode(
                            node_id=f"mtd:{module_id}:{unique_class_key}:{unique_method_key}",
                            parent_id=class_node_id,
                            display_text=fws_entity_ast_function_obj.name,
                            node_kind="method",
                            module_id=module_id,
                            anchor_name=f"anchor_mtd_{unique_class_key}_{unique_method_key}",
                        )
                    )

            # トップレベル関数ノード生成
            func_counts: dict[str, int] = {}
            for fws_entity_ast_function_obj in self._get_visible_functions(
                fws_entity_ast_module_obj, show_private
            ):
                unique_func_key: str = self._allocate_unique_key(
                    func_counts, fws_entity_ast_function_obj.name
                )
                nodes.append(
                    fws_model_catalog_tree_node.FwsModelCatalogTreeNode(
                        node_id=f"fn:{module_id}:{unique_func_key}",
                        parent_id=mod_node_id,
                        display_text=fws_entity_ast_function_obj.name,
                        node_kind="function",
                        module_id=module_id,
                        anchor_name=f"anchor_fn_{unique_func_key}",
                    )
                )

        return nodes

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
        api_spec_segments: tuple[tuple[str, str, str], ...] = (
            self._build_api_spec_segments(fws_entity_ast_module_obj, show_private)
        )

        return fws_model_component_detail.FwsModelComponentDetail(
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
    def _allocate_unique_key(
        self, seen_counts: dict[str, int], base_key: str
    ) -> str:
        """
        Summary:
            同一スコープ内で重複しない一意な識別キーを採番します。
        Description:
            初出時は元のキー名をそのまま返し、2回目以降は連番サフィックス(_2, _3...)を付与します。
        Args:
            seen_counts: dict[str, int] - スコープ内の出現回数記録辞書。
            base_key: str - 元のメンバー名。
        Returns:
            str - スコープ内で一意な識別キー文字列。
        """
        count: int = seen_counts.get(base_key, 0) + 1
        seen_counts[base_key] = count
        return base_key if count == 1 else f"{base_key}_{count}"

    def _get_visible_classes(
        self,
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule,
        show_private: bool,
    ) -> list[fws_entity_ast_class.FwsEntityAstClass]:
        """
        Summary:
            公開/非公開設定に応じて表示対象クラス一覧を抽出します。
        Description:
            show_private が True の場合は全クラス、False の場合は公開クラスのみを返却します。
        Args:
            fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule - 対象モジュールEntity。
            show_private: bool - 非公開クラスを含める場合はTrue。
        Returns:
            list[fws_entity_ast_class.FwsEntityAstClass] - 可視クラスリスト。
        """
        return [
            fws_entity_ast_class_obj
            for fws_entity_ast_class_obj in fws_entity_ast_module_obj.classes
            if show_private or not fws_entity_ast_class_obj.is_private
        ]

    def _get_ordered_visible_methods(
        self,
        fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass,
        show_private: bool,
    ) -> list[fws_entity_ast_function.FwsEntityAstFunction]:
        """
        Summary:
            可視メソッド一覧を __init__ 先頭・残余定義順で抽出します。
        Description:
            公開/非公開設定に従ってメソッドを抽出し、コンストラクタ(__init__)を先頭に、
            残余メソッドを元の定義順のまま並べて返却します。
        Args:
            fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass - 対象クラスEntity。
            show_private: bool - 非公開メソッドを含める場合はTrue。
        Returns:
            list[fws_entity_ast_function.FwsEntityAstFunction] - 整列済み可視メソッドリスト。
        """
        visible: list[fws_entity_ast_function.FwsEntityAstFunction] = [
            fws_entity_ast_function_obj
            for fws_entity_ast_function_obj in fws_entity_ast_class_obj.methods
            if show_private or not fws_entity_ast_function_obj.is_private
        ]
        init_methods: list[fws_entity_ast_function.FwsEntityAstFunction] = [
            mtd for mtd in visible if mtd.name == "__init__"
        ]
        other_methods: list[fws_entity_ast_function.FwsEntityAstFunction] = [
            mtd for mtd in visible if mtd.name != "__init__"
        ]
        return init_methods + other_methods

    def _get_visible_functions(
        self,
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule,
        show_private: bool,
    ) -> list[fws_entity_ast_function.FwsEntityAstFunction]:
        """
        Summary:
            公開/非公開設定に応じてトップレベル可視関数一覧を抽出します。
        Description:
            show_private が True の場合は全トップレベル関数、False の場合は公開関数のみを返却します。
        Args:
            fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule - 対象モジュールEntity。
            show_private: bool - 非公開関数を含める場合はTrue。
        Returns:
            list[fws_entity_ast_function.FwsEntityAstFunction] - 可視関数リスト。
        """
        return [
            fws_entity_ast_function_obj
            for fws_entity_ast_function_obj in fws_entity_ast_module_obj.functions
            if show_private or not fws_entity_ast_function_obj.is_private
        ]

    def _build_api_spec_segments(
        self,
        fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule,
        show_private: bool,
    ) -> tuple[tuple[str, str, str], ...]:
        """
        Summary:
            モジュール解析EntityからMSDN風のアンカー付きAPI仕様セグメント列を構築します。
        Description:
            モジュール概要、定数、クラス（継承・属性・クラスExample・コンストラクタ・メソッド）、
            トップレベル関数を公開/非公開フィルタに従って1ページへ構造化出力します。
        Args:
            fws_entity_ast_module_obj: fws_entity_ast_module.FwsEntityAstModule - 対象モジュールEntity。
            show_private: bool - 非公開メンバーを表示に含める場合はTrue。
        Returns:
            tuple[tuple[str, str, str], ...] - (文字列, タグ名, アンカー名) のタプル列。
        """
        segments: list[tuple[str, str, str]] = []

        # AST構文エラー時は仕様生成を中断しエラーセグメントのみ返却
        if fws_entity_ast_module_obj.parse_error:
            segments.append(
                (
                    f"[AST解析エラー] {fws_entity_ast_module_obj.parse_error}\n\n",
                    "error",
                    "",
                )
            )
            return tuple(segments)

        segments.append(
            (f"Module: {fws_entity_ast_module_obj.dotted_path}\n", "h1", "anchor_mod")
        )
        if fws_entity_ast_module_obj.version:
            segments.append(
                (f"Version: {fws_entity_ast_module_obj.version}\n", "muted", "")
            )
        if fws_entity_ast_module_obj.screen_name:
            segments.append(
                (f"ScreenName: {fws_entity_ast_module_obj.screen_name}\n", "muted", "")
            )
        if fws_entity_ast_module_obj.summary:
            segments.append((f"{fws_entity_ast_module_obj.summary}\n", "body", ""))
        if fws_entity_ast_module_obj.description:
            segments.append((f"{fws_entity_ast_module_obj.description}\n", "body", ""))
        segments.append(("\n", "body", ""))

        # 定数・モジュール変数
        visible_constants: list[fws_entity_ast_attribute.FwsEntityAstAttribute] = [
            fws_entity_ast_attribute_obj
            for fws_entity_ast_attribute_obj in fws_entity_ast_module_obj.constants
            if show_private or not fws_entity_ast_attribute_obj.is_private
        ]
        if visible_constants:
            segments.append(("■ モジュール定数 / 変数\n", "h1", ""))
            fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute
            for fws_entity_ast_attribute_obj in visible_constants:
                self._append_attribute_segments(
                    segments, fws_entity_ast_attribute_obj, indent="  "
                )
            segments.append(("\n", "body", ""))

        # クラス一覧（ツリー側と同一の重複回避キー規則でアンカーを付与）
        visible_classes: list[fws_entity_ast_class.FwsEntityAstClass] = (
            self._get_visible_classes(fws_entity_ast_module_obj, show_private)
        )
        if visible_classes:
            class_counts: dict[str, int] = {}
            fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass
            for fws_entity_ast_class_obj in visible_classes:
                unique_class_key: str = self._allocate_unique_key(
                    class_counts, fws_entity_ast_class_obj.name
                )
                self._append_class_segments(
                    segments, fws_entity_ast_class_obj, show_private, unique_class_key
                )

        # トップレベル関数一覧
        visible_functions: list[fws_entity_ast_function.FwsEntityAstFunction] = (
            self._get_visible_functions(fws_entity_ast_module_obj, show_private)
        )
        if visible_functions:
            fn_heading: str = "■ 関数一覧\n" if show_private else "■ 公開関数\n"
            segments.append((fn_heading, "h1", ""))
            func_counts: dict[str, int] = {}
            fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction
            for fws_entity_ast_function_obj in visible_functions:
                unique_func_key: str = self._allocate_unique_key(
                    func_counts, fws_entity_ast_function_obj.name
                )
                self._append_function_segments(
                    segments,
                    fws_entity_ast_function_obj,
                    indent="  ",
                    anchor_name=f"anchor_fn_{unique_func_key}",
                )

        # 表示対象メンバーが1件も存在しない場合のフォールバック表示
        if not visible_constants and not visible_classes and not visible_functions:
            segments.append(("（表示対象の公開API定義はありません）\n", "muted", ""))

        return tuple(segments)

    def _append_class_segments(
        self,
        segments: list[tuple[str, str, str]],
        fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass,
        show_private: bool,
        unique_class_key: str,
    ) -> None:
        """
        Summary:
            1クラス分のAPI仕様セグメントを出力リストへ追記します。
        Description:
            クラス宣言・継承元・概要・属性・クラスレベルExample・コンストラクタ・
            メソッド一覧をアンカー付きで整形して追記します。
        Args:
            segments: list[tuple[str, str, str]] - 追記先のセグメントリスト。
            fws_entity_ast_class_obj: fws_entity_ast_class.FwsEntityAstClass - 対象クラスEntity。
            show_private: bool - 非公開メンバーを表示する場合はTrue。
            unique_class_key: str - クラス単位の一意アンカー識別キー。
        Returns:
            None - 戻り値なし。
        """
        bases_str: str = (
            f"({', '.join(fws_entity_ast_class_obj.base_classes)})"
            if fws_entity_ast_class_obj.base_classes
            else ""
        )
        segments.append(
            (
                f"■ class {fws_entity_ast_class_obj.name}{bases_str}",
                "h1",
                f"anchor_cls_{unique_class_key}",
            )
        )
        segments.append((f"  [L{fws_entity_ast_class_obj.line_number}]\n", "muted", ""))

        if fws_entity_ast_class_obj.summary:
            segments.append((f"  {fws_entity_ast_class_obj.summary}\n", "body", ""))
        if fws_entity_ast_class_obj.description:
            desc_line: str
            for desc_line in fws_entity_ast_class_obj.description.splitlines():
                segments.append((f"  {desc_line}\n", "body", ""))

        visible_attrs: list[fws_entity_ast_attribute.FwsEntityAstAttribute] = [
            fws_entity_ast_attribute_obj
            for fws_entity_ast_attribute_obj in fws_entity_ast_class_obj.attributes
            if show_private or not fws_entity_ast_attribute_obj.is_private
        ]
        if visible_attrs:
            segments.append(("  [Attributes]\n", "label", ""))
            fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute
            for fws_entity_ast_attribute_obj in visible_attrs:
                self._append_attribute_segments(
                    segments, fws_entity_ast_attribute_obj, indent="    "
                )

        if fws_entity_ast_class_obj.example:
            self._append_example_segments(
                segments, fws_entity_ast_class_obj.example, label_indent="  "
            )

        ordered_methods: list[fws_entity_ast_function.FwsEntityAstFunction] = (
            self._get_ordered_visible_methods(fws_entity_ast_class_obj, show_private)
        )
        method_counts: dict[str, int] = {}
        init_entries: list[tuple[fws_entity_ast_function.FwsEntityAstFunction, str]] = []
        other_entries: list[tuple[fws_entity_ast_function.FwsEntityAstFunction, str]] = []
        fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction
        for fws_entity_ast_function_obj in ordered_methods:
            unique_method_key: str = self._allocate_unique_key(
                method_counts, fws_entity_ast_function_obj.name
            )
            mtd_anchor: str = f"anchor_mtd_{unique_class_key}_{unique_method_key}"
            if fws_entity_ast_function_obj.name == "__init__":
                init_entries.append((fws_entity_ast_function_obj, mtd_anchor))
            else:
                other_entries.append((fws_entity_ast_function_obj, mtd_anchor))

        if init_entries:
            segments.append(("  [コンストラクタ]\n", "label", ""))
            mtd_anchor_item: str
            for fws_entity_ast_function_obj, mtd_anchor_item in init_entries:
                self._append_function_segments(
                    segments,
                    fws_entity_ast_function_obj,
                    indent="    ",
                    anchor_name=mtd_anchor_item,
                )

        if other_entries:
            methods_heading: str = (
                "  [メソッド一覧]\n" if show_private else "  [公開メソッド]\n"
            )
            segments.append((methods_heading, "label", ""))
            for fws_entity_ast_function_obj, mtd_anchor_item in other_entries:
                self._append_function_segments(
                    segments,
                    fws_entity_ast_function_obj,
                    indent="    ",
                    anchor_name=mtd_anchor_item,
                )

        segments.append(("\n", "body", ""))

    def _append_attribute_segments(
        self,
        segments: list[tuple[str, str, str]],
        fws_entity_ast_attribute_obj: fws_entity_ast_attribute.FwsEntityAstAttribute,
        indent: str,
    ) -> None:
        """
        Summary:
            1属性・定数分のAPI仕様セグメントを出力リストへ追記します。
        Description:
            名前・型ヒント・初期値（長文は省略）・説明文を整形して追記します。
        Args:
            segments: list[tuple[str, str, str]] - 追記先のセグメントリスト。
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
                "",
            )
        )
        if fws_entity_ast_attribute_obj.description:
            segments.append((f" — {fws_entity_ast_attribute_obj.description}", "body", ""))
        segments.append(("\n", "body", ""))

    def _append_function_segments(
        self,
        segments: list[tuple[str, str, str]],
        fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction,
        indent: str,
        anchor_name: str,
    ) -> None:
        """
        Summary:
            1関数・メソッド分のAPI仕様セグメントを出力リストへ追記します。
        Description:
            デコレータ、シグネチャ、概要・詳細、Args、Returns、Raises、
            UserAction、Virtual Events、Example を構造化して追記します。
        Args:
            segments: list[tuple[str, str, str]] - 追記先のセグメントリスト。
            fws_entity_ast_function_obj: fws_entity_ast_function.FwsEntityAstFunction - 対象関数Entity。
            indent: str - 先頭インデント文字列。
            anchor_name: str - シグネチャ見出しへ設定するアンカーマーク名。
        Returns:
            None - 戻り値なし。
        """
        inner_indent: str = f"{indent}  "
        decorator: str
        for decorator in fws_entity_ast_function_obj.decorators:
            segments.append((f"{indent}{decorator}\n", "muted", ""))

        segments.append(
            (
                f"{indent}{fws_entity_ast_function_obj.signature_text}",
                "h2",
                anchor_name,
            )
        )
        segments.append(
            (f"  [L{fws_entity_ast_function_obj.line_number}]\n", "muted", "")
        )

        # シグネチャ・概要・引数・戻り値・例外・UserAction・仮想イベント・実行例を順にタグ付き追記
        if fws_entity_ast_function_obj.summary:
            segments.append(
                (f"{inner_indent}{fws_entity_ast_function_obj.summary}\n", "body", "")
            )
        if fws_entity_ast_function_obj.description:
            desc_line: str
            for desc_line in fws_entity_ast_function_obj.description.splitlines():
                segments.append((f"{inner_indent}{desc_line}\n", "body", ""))

        if fws_entity_ast_function_obj.parameters:
            segments.append((f"{inner_indent}Args:\n", "label", ""))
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
                        "",
                    )
                )
                if fws_entity_ast_parameter_obj.description:
                    segments.append(
                        (f" : {fws_entity_ast_parameter_obj.description}", "body", "")
                    )
                segments.append(("\n", "body", ""))

        if (
            fws_entity_ast_function_obj.return_type
            or fws_entity_ast_function_obj.return_description
        ):
            segments.append((f"{inner_indent}Returns: ", "label", ""))
            if fws_entity_ast_function_obj.return_type:
                segments.append((fws_entity_ast_function_obj.return_type, "sig", ""))
            if fws_entity_ast_function_obj.return_description:
                sep: str = " — " if fws_entity_ast_function_obj.return_type else ""
                segments.append(
                    (f"{sep}{fws_entity_ast_function_obj.return_description}", "body", "")
                )
            segments.append(("\n", "body", ""))

        if fws_entity_ast_function_obj.raises:
            segments.append((f"{inner_indent}Raises:\n", "label", ""))
            raise_item: str
            for raise_item in fws_entity_ast_function_obj.raises:
                segments.append((f"{inner_indent}  - {raise_item}\n", "body", ""))

        if fws_entity_ast_function_obj.user_actions:
            segments.append((f"{inner_indent}UserAction:\n", "label", ""))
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
                segments.append((f"{inner_indent}  - {action_text}\n", "body", ""))

        if fws_entity_ast_function_obj.virtual_events:
            segments.append((f"{inner_indent}Virtual Events: ", "label", ""))
            segments.append(
                (", ".join(fws_entity_ast_function_obj.virtual_events) + "\n", "sig", "")
            )

        if fws_entity_ast_function_obj.example:
            self._append_example_segments(
                segments, fws_entity_ast_function_obj.example, label_indent=inner_indent
            )

        segments.append(("\n", "body", ""))

    def _append_example_segments(
        self,
        segments: list[tuple[str, str, str]],
        example_text: str,
        label_indent: str,
    ) -> None:
        """
        Summary:
            クラスおよび関数・メソッド共通で Example コードブロックを追記します。
        Description:
            見出しラベルに続き、デデント済みコード本体を行頭余白なしで code_block タグ挿入します。
        Args:
            segments: list[tuple[str, str, str]] - 追記先のセグメントリスト。
            example_text: str - デデント済み実行例コード文字列。
            label_indent: str - 見出しラベル用の先頭インデント文字列。
        Returns:
            None - 戻り値なし。
        """
        segments.append((f"{label_indent}Example (実行例と結果):\n", "label", ""))
        segments.append((f"{example_text}\n", "code_block", ""))
    #endregion
