"""
Summary:
    テンプレート構成からファイルやディレクトリを生成するコアロジックモジュール。
Description:
    GUI/CLI の標準テンプレートや、git_structure.txt などの構造定義ファイルから
    ディレクトリおよび空ファイル群を生成する役割を持ちます。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    2.1.0.0
"""
import fnmatch
from pathlib import Path

from constant import fws_apps_template_generator_const as const


class FwsAppsTemplateGeneratorCore:
    """
    Summary:
        ファイルおよびディレクトリ構成の自動生成を行うコアクラス。
    Description:
        定数に定義されたテンプレート構成（GUI/CLI）、または
        git_structure.txt などのツリー構造ファイルからパスを読み取り、
        指定された出力先ディレクトリに実体（空ファイル/ディレクトリ）を作成します。
    """

    # region Constructor
    def __init__(
        self,
        output_path: str,
        app_name: str = "",
        template_type: str = "gui",
        ignore_file: str | None = None,
    ) -> None:
        """
        Summary:
            クラスの初期化を行います。
        Args:
            output_path: str - 出力先ディレクトリのパス。
            app_name: str - アプリケーション名。
            template_type: str - テンプレートの種類 ("gui" または "cli")。
            ignore_file: str | None - 除外リストファイルのパス。
        Returns:
            None - 戻り値なし。
        """
        self._output_path: Path = Path(output_path).resolve()
        """Path - 出力先ディレクトリのルートパス"""

        self._app_name: str = app_name
        """str - アプリケーション名"""

        self._template_type: str = template_type
        """str - 生成するテンプレートの種類 ("gui" または "cli")"""

        self._exclude_list: list[str] = []
        """list[str] - 除外パターン一覧"""

        # 未指定時はアプリ配下の data/.templateignore をデフォルト参照する
        ignore_path: Path = (
            Path(ignore_file).resolve()
            if ignore_file
            else Path(__file__).resolve().parent.parent / "data" / ".templateignore"
        )
        if ignore_path.is_file():
            for raw_line in ignore_path.read_text(encoding="utf-8").splitlines():
                line: str = raw_line.strip()
                # .gitignore 互換として、空行および '#' 始まりのコメント行は除外パターンに含めない
                if line and not line.startswith("#"):
                    self._exclude_list.append(line)
    # endregion

    # region Public Methods
    def generate_from_template(self) -> None:
        """
        Summary:
            定数 (const) に定義されたテンプレートからファイル構成を生成します。
        Description:
            インスタンス生成時に指定された `_template_type` (gui または cli) に応じて
            展開する構成を切り替え、プレースホルダー `{app_name}` を置換しながら出力します。
        Args:
            None
        Returns:
            None - 戻り値なし。
        """
        self._ensure_output_root()
        if self._template_type == "cli":
            template: list[str] = const.CLI_TEMPLATE_STRUCTURE
        else:
            template = const.GUI_TEMPLATE_STRUCTURE

        print(
            f"Generating {self._template_type} template for {self._app_name} at {self._output_path}"
        )

        for item in template:
            rel_path: str = item.replace("{app_name}", self._app_name)
            full_path: Path = self._output_path / rel_path
            is_dir_entry: bool = rel_path.endswith("/")

            if self._is_excluded(rel_path):
                self._create_parent_dir_if_needed(
                    rel_path_str=rel_path,
                    target_path=full_path,
                    is_dir_entry=is_dir_entry,
                )
                continue

            if is_dir_entry:
                full_path.mkdir(parents=True, exist_ok=True)
                print(f"Created directory: {full_path}")
            else:
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.touch(exist_ok=True)
                print(f"Created file: {full_path}")

    def generate_from_structure_file(self, file_path: str) -> None:
        """
        Summary:
            フラットなパスリスト形式のテキストファイルからファイル構成を生成します。
        Description:
            git_structure.txt などの形式で書かれた相対パス一覧を読み取り、
            ディレクトリおよびファイル構成を生成します。
        Args:
            file_path: str - 読み込む構造定義ファイルのパス。
        Returns:
            None - 戻り値なし。
        """
        structure_file: Path = Path(file_path).resolve()
        if not structure_file.is_file():
            raise FileNotFoundError(f"Structure file not found: {structure_file}")

        # 書き込み前に全行のパストラバーサルを検証し、不正パス時はディレクトリ作成も含めて中断する
        entries: list[tuple[str, Path, bool]] = []
        for raw_line in structure_file.read_text(encoding="utf-8").splitlines():
            line: str = raw_line.strip()
            if not line:
                continue
            is_dir_entry: bool = line.endswith("/")
            current_path: Path = (self._output_path / line).resolve()
            if not current_path.is_relative_to(self._output_path):
                raise ValueError(f"出力先ルート外へのパスは許可されません: {line}")
            rel_path_str: str = current_path.relative_to(self._output_path).as_posix()
            entries.append((rel_path_str, current_path, is_dir_entry))

        self._ensure_output_root()
        print(f"Generating from structure file {structure_file} at {self._output_path}")

        for rel_path_str, current_path, is_dir_entry in entries:
            if self._is_excluded(rel_path_str):
                self._create_parent_dir_if_needed(
                    rel_path_str=rel_path_str,
                    target_path=current_path,
                    is_dir_entry=is_dir_entry,
                )
                continue

            if is_dir_entry:
                current_path.mkdir(parents=True, exist_ok=True)
                print(f"Created directory: {current_path}")
            else:
                current_path.parent.mkdir(parents=True, exist_ok=True)
                current_path.touch(exist_ok=True)
                print(f"Created file: {current_path}")
    # endregion

    # region Private Methods
    def _ensure_output_root(self) -> None:
        """
        Summary:
            出力先ルートディレクトリが存在しない場合に作成します。
        Args:
            None
        Returns:
            None - 戻り値なし。
        """
        if not self._output_path.exists():
            print(f"Creating output root directory: {self._output_path}")
            self._output_path.mkdir(parents=True, exist_ok=True)

    def _create_parent_dir_if_needed(
        self, rel_path_str: str, target_path: Path, is_dir_entry: bool
    ) -> None:
        """
        Summary:
            除外されたファイル行について、親ディレクトリ自体が非除外なら空ディレクトリを作成維持します。
        Args:
            rel_path_str: str - 出力先ルート基準の相対パス（'/'区切り）。
            target_path: Path - 対象エントリのフルパス。
            is_dir_entry: bool - 対象エントリがディレクトリ指定かどうか。
        Returns:
            None - 戻り値なし。
        """
        if is_dir_entry:
            return
        parent_rel: str = Path(rel_path_str).parent.as_posix()
        if parent_rel != "." and not self._is_excluded(parent_rel):
            target_path.parent.mkdir(parents=True, exist_ok=True)
            print(f"Created directory: {target_path.parent}")

    def _is_excluded(self, path_str: str) -> bool:
        """
        Summary:
            除外リストに含まれるパスかどうかを判定します。
        Description:
            設定された除外パターンとパスを比較します。
            パス全体とのパターンマッチ、およびパスの各構成要素とのマッチを行います。
        Args:
            path_str: str - 判定対象の相対パス。
        Returns:
            bool - 除外対象であれば True、そうでなければ False。
        """
        path: Path = Path(path_str)
        # Windows 環境の '\' 区切りを .templateignore の POSIX '/' 記法と揃えて fnmatch 比較する
        path_str_fwd: str = path.as_posix()

        for exclude in self._exclude_list:
            exclude = exclude.strip()
            if not exclude:
                continue

            # 1. フルパス（相対パス）としてのマッチング
            if fnmatch.fnmatch(path_str_fwd, exclude):
                return True

            # 2. パスの各構成要素に対するマッチング（'dir/' 形式のディレクトリ指定を path.parts 内の要素名と一致させるため末尾 '/' を除去する）
            clean_exclude: str = exclude.strip("/")
            for part in path.parts:
                if fnmatch.fnmatch(part, clean_exclude):
                    return True

        return False
    # endregion
