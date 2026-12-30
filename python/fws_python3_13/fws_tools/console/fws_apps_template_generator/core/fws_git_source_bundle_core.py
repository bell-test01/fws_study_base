"""
Summary:
    Git管理下のソースコード分割バンドルの出力・初期ワークスペース作成・同期展開を行うコアロジックモジュール。
Description:
    対象ディレクトリから git_structure.txt と分割バンドル（git_source/git_source_*.txt）を生成する機能、
    アプリ用初期ディレクトリ・空ファイルを非上書き作成する機能、および git_structure.txt と
    git_source/ の双方向完全一致検証・一時バックアップ・ロールバック付きの同期展開機能を提供します。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    1.0.0.0
"""
import functools
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, TypedDict

if __package__ == "core":
    # コンソール版直接起動・update_git_structure スキル実行時のトップレベル読込互換
    from constant import fws_apps_template_generator_const as const
else:
    # 他アプリから名前空間パッケージ経由で参照する際の constant/ 名前衝突を回避
    from fws_tools.console.fws_apps_template_generator.constant import (
        fws_apps_template_generator_const as const,
    )


class FwsWorkspaceInitItem(TypedDict):
    """
    Summary:
        初期ワークスペース作成処理における個別パスの結果型定義。
    """

    path: Path
    status: str


class FwsGitSourceSyncResult(TypedDict):
    """
    Summary:
        git_source 同期・展開処理の件数サマリー型定義。
    """

    deleted_files: int
    deleted_dirs: int
    created: int
    updated: int
    skipped: int


class FwsGitSourceBundleCore:
    """
    Summary:
        ソースコード分割バンドルの生成・初期ワークスペース作成・同期展開を行うコアクラス。
    Description:
        可逆行頭エスケープ・LF正規化SHA-256検証・サイズ上限によるパート分割を用いて、
        無損失でのソースコード出力およびバックアップ・ロールバック付きの安全な同期展開を行います。
    Example:
        fws_git_source_bundle_core_obj = FwsGitSourceBundleCore()
        # -> <FwsGitSourceBundleCore object>
    """

    #region Constructor
    def __init__(self) -> None:
        """
        Summary:
            バンドルヘッダ解析用の正規表現パターンを初期化します。
        Args:
            None
        Returns:
            None - 戻り値なし。
        Example:
            fws_git_source_bundle_core_obj = FwsGitSourceBundleCore()
        """
        self._meta_pattern: re.Pattern[str] = re.compile(
            rf'^{re.escape(const.BUNDLE_META_PREFIX)}app="([^"]*)" part="(\d+)/(\d+)" files="(\d+)"{re.escape(const.BUNDLE_MARKER_SUFFIX)}$'
        )
        """re.Pattern[str] - バンドルメタ行を解析する正規表現"""

        self._begin_pattern: re.Pattern[str] = re.compile(
            rf'^{re.escape(const.BUNDLE_FILE_BEGIN_PREFIX)}path="([^"]+)" sha256="([0-9a-fA-F]{{64}})" eof_nl="([01])"{re.escape(const.BUNDLE_MARKER_SUFFIX)}$'
        )
        """re.Pattern[str] - ファイル開始行を解析する正規表現"""

        self._end_pattern: re.Pattern[str] = re.compile(
            rf'^{re.escape(const.BUNDLE_FILE_END_PREFIX)}path="([^"]+)"{re.escape(const.BUNDLE_MARKER_SUFFIX)}$'
        )
        """re.Pattern[str] - ファイル終了行を解析する正規表現"""
    #endregion

    #region Public Methods
    def export_git_source(
        self,
        target_dir: str | Path,
        max_part_kb: int = const.GIT_SOURCE_DEFAULT_MAX_KB,
    ) -> dict[str, int]:
        """
        Summary:
            対象ディレクトリから git_structure.txt と git_source/ を生成します。
        Description:
            Git管理ファイルおよび未追跡非無視ファイルを収集し、除外設定・バイナリ判定で
            フィルタリングした上で、サイズ上限に応じて分割バンドルファイルを出力します。
        Args:
            target_dir: str | Path - エクスポート対象のルートディレクトリパス。
            max_part_kb: int - 1パートあたりの上限サイズ（KB）。
        Returns:
            dict[str, int] - 収録ファイル数（"files"）と出力パート数（"parts"）。
        Example:
            result = fws_git_source_bundle_core_obj.export_git_source("./target_app")
            # -> {'files': 5, 'parts': 1}
        """
        target_path: Path = Path(target_dir).resolve()
        if not target_path.is_dir():
            raise FileNotFoundError(f"対象ディレクトリが存在しません: {target_path}")
        if max_part_kb <= 0:
            raise ValueError(f"max_part_kb は 1 以上を指定してください: {max_part_kb}")

        # 1. Git追跡対象および未追跡（.gitignore除外外）のファイル一覧を収集
        candidate_rels: list[str] = self._collect_git_files(target_path)

        # 2. 除外ルールとUTF-8テキスト判定を通過したファイルのみをブロック化
        exported_rel_paths: list[str] = []
        file_blocks: list[str] = []
        for rel_path in candidate_rels:
            full_path: Path = target_path / rel_path
            if not full_path.is_file():
                continue
            if self._is_excluded_rel_path(rel_path):
                continue

            normalized_text: str | None = self._read_normalized_utf8_text(full_path)
            if normalized_text is None:
                continue

            exported_rel_paths.append(rel_path)
            file_blocks.append(self._build_file_block(rel_path, normalized_text))

        # 3. git_structure.txt を書き出し
        structure_path: Path = target_path / const.GIT_STRUCTURE_FILENAME
        structure_content: str = (
            "\n".join(exported_rel_paths) + "\n" if exported_rel_paths else ""
        )
        structure_path.write_text(structure_content, encoding="utf-8", newline="\n")

        # 4. 上限サイズに基づきパート分割し、git_source/ へ出力＋旧パートファイルを掃除
        parts: list[list[str]] = self._split_blocks_into_parts(
            app_name=target_path.name,
            file_blocks=file_blocks,
            max_bytes=max_part_kb * 1024,
        )
        total_parts: int = len(parts)
        git_source_dir: Path = target_path / const.GIT_SOURCE_DIRNAME
        written_names: set[str] = set()
        if total_parts > 0:
            git_source_dir.mkdir(parents=True, exist_ok=True)
            pad_width: int = max(2, len(str(total_parts)))
            for index, part_blocks in enumerate(parts, start=1):
                part_filename: str = (
                    f"{const.GIT_SOURCE_FILE_PREFIX}{index:0{pad_width}d}{const.GIT_SOURCE_FILE_EXT}"
                )
                written_names.add(part_filename)
                meta_line: str = self._build_meta_line(
                    app_name=target_path.name,
                    part_index=index,
                    total_parts=total_parts,
                    file_count=len(part_blocks),
                )
                part_content: str = meta_line + "".join(part_blocks)
                (git_source_dir / part_filename).write_text(
                    part_content, encoding="utf-8", newline="\n"
                )

        # 前回出力からパート数が減った場合や0件時に残存する余剰ファイルを削除（0件時に空ディレクトリは作らない）
        if git_source_dir.is_dir():
            for existing_file in git_source_dir.glob(
                f"{const.GIT_SOURCE_FILE_PREFIX}*{const.GIT_SOURCE_FILE_EXT}"
            ):
                if existing_file.is_file() and existing_file.name not in written_names:
                    existing_file.unlink()

        print(f"Exported {len(exported_rel_paths)} files into {total_parts} part(s).")
        print(f"  structure: {structure_path}")
        for name in sorted(written_names):
            print(f"  part: {git_source_dir / name}")

        return {"files": len(exported_rel_paths), "parts": total_parts}

    def init_app_workspace(self, target_dir: str | Path) -> list[FwsWorkspaceInitItem]:
        """
        Summary:
            対象アプリの初期ディレクトリおよび空の同期用ファイルを非上書き作成します。
        Description:
            対象ルート、git_structure.txt、git_source/、git_source/git_source_01.txt の順で
            存在確認を行い、未存在の項目のみ作成して各パスの作成・スキップ結果を返します。
        Args:
            target_dir: str | Path - 初期化対象のアプリケーションディレクトリパス。
        Returns:
            list[FwsWorkspaceInitItem] - 各対象パスの作成結果（"Created" / "Skipped"）一覧。
        Raises:
            FileExistsError: ディレクトリ作成予定パスに同名ファイルが存在する場合。
            IsADirectoryError: ファイル作成予定パスに同名ディレクトリが存在する場合。
        Example:
            items = fws_git_source_bundle_core_obj.init_app_workspace("./fws_apps/console/fws_sample")
            # -> [{'path': Path('.../fws_sample'), 'status': 'Created'}, ...]
        """
        target_path: Path = Path(target_dir).resolve()
        structure_path: Path = target_path / const.GIT_STRUCTURE_FILENAME
        git_source_dir: Path = target_path / const.GIT_SOURCE_DIRNAME
        initial_bundle_path: Path = git_source_dir / const.GIT_SOURCE_INITIAL_FILENAME

        return [
            {"path": target_path, "status": self._ensure_directory(target_path)},
            {"path": structure_path, "status": self._ensure_empty_file(structure_path)},
            {"path": git_source_dir, "status": self._ensure_directory(git_source_dir)},
            {
                "path": initial_bundle_path,
                "status": self._ensure_empty_file(initial_bundle_path),
            },
        ]

    def sync_app_from_git_source(
        self,
        target_dir: str | Path,
        backup_root_dir: str | Path,
    ) -> FwsGitSourceSyncResult:
        """
        Summary:
            git_structure.txt と git_source/ を検証し、対象アプリへ安全に同期・展開します。
        Description:
            事前検証でバンドル整合性と双方向完全一致を確認した後、一時バックアップを作成して
            不要ファイル・空ディレクトリ削除および差分展開を行います。失敗時はバックアップから復元します。
        Args:
            target_dir: str | Path - 同期対象のアプリケーションディレクトリパス。
            backup_root_dir: str | Path - ロールバック用一時バックアップを格納するルートディレクトリパス。
        Returns:
            FwsGitSourceSyncResult - 削除・作成・更新・スキップ件数のサマリー。
        Raises:
            FileNotFoundError: 対象ディレクトリ・構造定義ファイル・バンドルが存在しない場合。
            ValueError: バンドル構文・SHA-256・双方向突合・衝突チェックに失敗した場合。
            RuntimeError: 同期処理中に失敗しロールバックを実施した、またはロールバックにも失敗した場合。
        Example:
            result = fws_git_source_bundle_core_obj.sync_app_from_git_source(
                "./fws_apps/console/fws_sample",
                "./output/tmp",
            )
            # -> {'deleted_files': 1, 'deleted_dirs': 1, 'created': 2, 'updated': 1, 'skipped': 3}
        """
        target_path: Path = Path(target_dir).resolve()

        # Step 1: 書き込み前に全入力ファイルと構造定義ファイルの双方向完全一致を検証
        validated_bundle: dict[str, str] = self._validate_and_load_bundle(target_path)

        # Step 2: 自己同期時の無限再帰を避けつつロールバック用一時バックアップを作成
        backup_dir: Path = self._create_backup(target_path, backup_root_dir)

        # Step 3〜4: 同期反映を実行し、失敗・中断時は新規作成物除去＋退避バックアップ復元を行う
        created_files: list[Path] = []
        created_dirs: list[Path] = []
        try:
            sync_result: FwsGitSourceSyncResult = self._apply_sync(
                target_path=target_path,
                validated_bundle=validated_bundle,
                created_files=created_files,
                created_dirs=created_dirs,
            )
        except BaseException as sync_err:
            try:
                self._rollback_from_backup(
                    target_path=target_path,
                    backup_dir=backup_dir,
                    created_files=created_files,
                    created_dirs=created_dirs,
                )
            except Exception as rb_err:
                # 手動復旧できるようロールバック失敗時はバックアップディレクトリを残す
                raise RuntimeError(
                    "同期に失敗し、ロールバックにも失敗しました。"
                    f"手動復旧用バックアップ: {backup_dir} (原因: {rb_err})"
                ) from rb_err
            self._remove_backup_dir(backup_dir)
            if isinstance(sync_err, Exception):
                raise RuntimeError(
                    f"同期に失敗したためロールバックしました: {sync_err}"
                ) from sync_err
            print("同期が中断されたためロールバックしました。", file=sys.stderr)
            raise

        self._remove_backup_dir(backup_dir)
        return sync_result
    #endregion

    #region Private Methods
    def _ensure_directory(self, dir_path: Path) -> str:
        """
        Summary:
            ディレクトリを非上書きで作成し、結果ステータスを返します。
        Args:
            dir_path: Path - 作成対象ディレクトリパス。
        Returns:
            str - "Created" または "Skipped"。
        """
        if dir_path.exists():
            if not dir_path.is_dir():
                raise FileExistsError(
                    f"ディレクトリ作成先と同名のファイルが存在します: {dir_path}"
                )
            return "Skipped"
        dir_path.mkdir(parents=True, exist_ok=False)
        return "Created"

    def _ensure_empty_file(self, file_path: Path) -> str:
        """
        Summary:
            空の UTF-8 ファイルを非上書きで作成し、結果ステータスを返します。
        Args:
            file_path: Path - 作成対象ファイルパス。
        Returns:
            str - "Created" または "Skipped"。
        """
        if file_path.exists():
            if file_path.is_dir():
                raise IsADirectoryError(
                    f"ファイル作成先と同名のディレクトリが存在します: {file_path}"
                )
            return "Skipped"
        file_path.write_text("", encoding="utf-8", newline="\n")
        return "Created"

    def _validate_and_load_bundle(self, target_path: Path) -> dict[str, str]:
        """
        Summary:
            対象ディレクトリの git_structure.txt と git_source/ を検証して読み込みます。
        Args:
            target_path: Path - 解決済みの同期対象ディレクトリパス。
        Returns:
            dict[str, str] - 相対パスをキー、復元後 LF 正規化テキストを値とする辞書。
        """
        if not target_path.is_dir():
            raise FileNotFoundError(f"対象ディレクトリが存在しません: {target_path}")

        structure_path: Path = target_path / const.GIT_STRUCTURE_FILENAME
        if not structure_path.is_file():
            raise FileNotFoundError(
                f"構造定義ファイルが見つかりません: {structure_path}"
            )

        git_source_dir: Path = target_path / const.GIT_SOURCE_DIRNAME
        if not git_source_dir.is_dir():
            raise FileNotFoundError(
                f"git_source ディレクトリが見つかりません: {git_source_dir}"
            )

        input_files: list[Path] = self._resolve_input_files(git_source_dir)
        parsed_files: dict[str, str] = self._parse_and_validate_bundles(
            input_files=input_files,
            out_root=target_path,
        )
        self._validate_against_structure_file(structure_path, parsed_files)
        for rel_path in parsed_files:
            if self._is_sync_protected_rel_path(rel_path):
                raise ValueError(
                    f"保護対象パスがバンドルに含まれているため同期できません: {rel_path}"
                )
        return parsed_files

    def _create_backup(
        self, target_path: Path, backup_root_dir: str | Path
    ) -> Path:
        """
        Summary:
            対象ディレクトリ全体を一時バックアップ先へ退避コピーします。
        Args:
            target_path: Path - 退避元の同期対象ディレクトリパス。
            backup_root_dir: str | Path - バックアップ親ディレクトリパス。
        Returns:
            Path - 作成されたバックアップディレクトリパス。
        """
        resolved_backup_root: Path = Path(backup_root_dir).resolve()
        # 同期対象の非保護領域に退避先を置くと Phase 3b/3c で自己削除されるため事前拒否する
        if resolved_backup_root.is_relative_to(target_path) and (
            resolved_backup_root == target_path
            or not self._is_sync_protected_dir(resolved_backup_root, target_path)
        ):
            raise ValueError(
                "同期対象の非保護領域を一時バックアップ先には指定できません: "
                f"{resolved_backup_root}"
            )
        resolved_backup_root.mkdir(parents=True, exist_ok=True)
        timestamp: str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        backup_dir: Path = resolved_backup_root / f"{timestamp}_{target_path.name}"
        shutil.copytree(
            target_path,
            backup_dir,
            ignore=functools.partial(self._ignore_backup_root, resolved_backup_root),
        )
        return backup_dir

    def _ignore_backup_root(
        self,
        resolved_backup_root: Path,
        current_dir: str,
        names: list[str],
    ) -> set[str]:
        """
        Summary:
            copytree 時にバックアップルート自身を除外して無限再帰を防ぎます。
        Args:
            resolved_backup_root: Path - 除外対象のバックアップルート絶対パス。
            current_dir: str - copytree が現在走査中のディレクトリパス。
            names: list[str] - 現在ディレクトリ直下のエントリ名一覧。
        Returns:
            set[str] - 除外するエントリ名の集合。
        """
        current_path: Path = Path(current_dir)
        return {
            name
            for name in names
            if (current_path / name).resolve() == resolved_backup_root
        }

    def _apply_sync(
        self,
        target_path: Path,
        validated_bundle: dict[str, str],
        created_files: list[Path],
        created_dirs: list[Path],
    ) -> FwsGitSourceSyncResult:
        """
        Summary:
            保護領域を維持しつつ不要物削除とバンドル差分展開を実行します。
        Args:
            target_path: Path - 同期対象ディレクトリパス。
            validated_bundle: dict[str, str] - 検証済みバンドル内容辞書。
            created_files: list[Path] - ロールバック用に新規作成ファイルを追記するリスト。
            created_dirs: list[Path] - ロールバック用に新規作成ディレクトリを追記するリスト。
        Returns:
            FwsGitSourceSyncResult - 削除・作成・更新・スキップ件数サマリー。
        """
        deleted_files: int = 0
        deleted_dirs: int = 0
        created_count: int = 0
        updated_count: int = 0
        skipped_count: int = 0

        # Phase 3a: 保護ディレクトリ外にある __pycache__ 等の掃除対象ディレクトリを削除
        for dirpath, dirnames, _ in os.walk(target_path, topdown=True):
            current_dir: Path = Path(dirpath)
            next_dirnames: list[str] = []
            for name in dirnames:
                if self._is_sync_protected_dir_name(name):
                    # 保護ディレクトリ配下は掃除対象外のため降下しない
                    continue
                if name in const.SYNC_CLEANUP_DIRNAMES:
                    shutil.rmtree(
                        current_dir / name, onexc=self._handle_remove_readonly
                    )
                    deleted_dirs += 1
                    continue
                next_dirnames.append(name)
            dirnames[:] = next_dirnames

        # Phase 3b: 管理外かつ非保護・UTF-8テキストの残存ファイルを削除
        for dirpath, dirnames, filenames in os.walk(target_path, topdown=True):
            current_dir = Path(dirpath)
            # 保護ディレクトリ配下は削除対象外のため降下しない
            dirnames[:] = [
                name
                for name in sorted(dirnames)
                if not self._is_sync_protected_dir_name(name)
            ]
            for filename in sorted(filenames):
                item: Path = current_dir / filename
                rel_path: str = item.relative_to(target_path).as_posix()
                if rel_path in validated_bundle:
                    continue
                if self._is_sync_protected_rel_path(rel_path):
                    continue
                if self._read_normalized_utf8_text(item) is None:
                    continue
                item.unlink()
                deleted_files += 1

        # Phase 3c: 空になった非保護サブディレクトリを深い順に削除
        candidate_dirs: list[Path] = []
        for dirpath, dirnames, _ in os.walk(target_path, topdown=True):
            current_dir = Path(dirpath)
            # 保護ディレクトリ配下は削除対象外のため降下しない
            next_dirnames = [
                name
                for name in dirnames
                if not self._is_sync_protected_dir_name(name)
            ]
            dirnames[:] = next_dirnames
            for name in next_dirnames:
                candidate_dirs.append(current_dir / name)
        candidate_dirs.sort(key=self._get_path_depth, reverse=True)
        for dir_path in candidate_dirs:
            if not any(dir_path.iterdir()):
                dir_path.rmdir()
                deleted_dirs += 1

        # Phase 3d: LF正規化 SHA-256 比較による差分展開
        for rel_path, expected_content in validated_bundle.items():
            dest_path: Path = target_path / rel_path
            if dest_path.exists():
                if dest_path.is_dir():
                    raise ValueError(
                        f"展開先パスがディレクトリと衝突しています: {dest_path}"
                    )
                # OS間の改行コード差異（CRLF/LF）による不要な上書きを防ぐため LF SHA-256 で比較
                existing_normalized: str | None = self._read_normalized_utf8_text(
                    dest_path
                )
                expected_sha: str = self._compute_sha256_lf(expected_content)
                if (
                    existing_normalized is not None
                    and self._compute_sha256_lf(existing_normalized) == expected_sha
                ):
                    skipped_count += 1
                    continue
                dest_path.write_text(expected_content, encoding="utf-8", newline="\n")
                updated_count += 1
            else:
                # ロールバック時に新規作成階層のみ正確に撤去できるよう上から順に記録する
                missing_parents: list[Path] = []
                parent: Path = dest_path.parent
                while parent != target_path and not parent.exists():
                    missing_parents.append(parent)
                    parent = parent.parent
                for new_dir in reversed(missing_parents):
                    new_dir.mkdir()
                    created_dirs.append(new_dir)

                created_files.append(dest_path)
                dest_path.write_text(expected_content, encoding="utf-8", newline="\n")
                created_count += 1

        return FwsGitSourceSyncResult(
            deleted_files=deleted_files,
            deleted_dirs=deleted_dirs,
            created=created_count,
            updated=updated_count,
            skipped=skipped_count,
        )

    def _rollback_from_backup(
        self,
        target_path: Path,
        backup_dir: Path,
        created_files: list[Path],
        created_dirs: list[Path],
    ) -> None:
        """
        Summary:
            同期中に新規作成したファイル・ディレクトリを除去し、バックアップから復元します。
        Args:
            target_path: Path - 復元先ディレクトリパス。
            backup_dir: Path - 復元元バックアップディレクトリパス。
            created_files: list[Path] - 同期中に新規作成したファイル一覧。
            created_dirs: list[Path] - 同期中に新規作成したディレクトリ一覧（作成順）。
        Returns:
            None - 戻り値なし。
        """
        for file_path in created_files:
            if file_path.is_file():
                file_path.unlink()
        for dir_path in reversed(created_dirs):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                dir_path.rmdir()
        shutil.copytree(backup_dir, target_path, dirs_exist_ok=True)

    def _remove_backup_dir(self, backup_dir: Path) -> None:
        """
        Summary:
            一時バックアップディレクトリを削除します。削除失敗時は元例外を隠蔽せず警告出力にとどめます。
        Args:
            backup_dir: Path - 削除対象の一時バックアップディレクトリパス。
        Returns:
            None - 戻り値なし。
        """
        try:
            shutil.rmtree(backup_dir, onexc=self._handle_remove_readonly)
        except OSError as rm_err:
            print(
                f"[WARN] 一時バックアップの削除に失敗しました。手動削除してください: {backup_dir} ({rm_err})",
                file=sys.stderr,
            )

    def _is_sync_protected_dir_name(self, dir_name: str) -> bool:
        """
        Summary:
            単一のディレクトリ名が同期保護対象かどうかを判定します。
        Args:
            dir_name: str - ディレクトリ名。
        Returns:
            bool - 保護対象なら True。
        """
        return dir_name in const.SYNC_PROTECTED_DIRNAMES or dir_name.startswith(
            const.SYNC_PROTECTED_DIR_PREFIXES
        )

    def _is_sync_protected_dir(self, dir_path: Path, target_path: Path) -> bool:
        """
        Summary:
            対象ディレクトリ自体または親階層に同期保護ディレクトリが含まれるかを判定します。
        Args:
            dir_path: Path - 判定対象ディレクトリパス。
            target_path: Path - 同期ルートディレクトリパス。
        Returns:
            bool - 保護対象なら True。
        """
        rel_parts: tuple[str, ...] = dir_path.relative_to(target_path).parts
        return any(self._is_sync_protected_dir_name(part) for part in rel_parts)

    def _is_sync_protected_rel_path(self, rel_path: str) -> bool:
        """
        Summary:
            相対ファイルパスが同期削除から保護される対象かどうかを判定します。
        Args:
            rel_path: str - '/'区切りの相対パス。
        Returns:
            bool - 保護対象なら True。
        """
        parts: tuple[str, ...] = Path(rel_path).parts
        if not parts:
            return True
        if any(self._is_sync_protected_dir_name(dir_name) for dir_name in parts[:-1]):
            return True
        if rel_path in const.SYNC_PROTECTED_REL_PATHS:
            return True
        file_name: str = parts[-1]
        if file_name in const.SYNC_PROTECTED_FILENAMES:
            return True
        return Path(file_name).suffix.lower() in const.GIT_SOURCE_BINARY_EXTS

    def _get_path_depth(self, path: Path) -> int:
        """
        Summary:
            パスの階層深さ（parts 長）を返します。
        Args:
            path: Path - 対象パス。
        Returns:
            int - パス要素数。
        """
        return len(path.parts)

    def _handle_remove_readonly(
        self,
        func: Callable[[str], Any],
        path: str,
        exc: BaseException,
    ) -> None:
        """
        Summary:
            Windows の読み取り専用属性による削除失敗時に属性解除して再実行します。
        Args:
            func: Callable[[str], Any] - 失敗した削除関数。
            path: str - 削除対象パス。
            exc: BaseException - 発生した例外。
        Returns:
            None - 戻り値なし。
        """
        del exc
        os.chmod(path, stat.S_IWRITE)
        func(path)

    def _collect_git_files(self, target_path: Path) -> list[str]:
        """
        Summary:
            対象ディレクトリ配下のGit追跡済みおよび未追跡非無視ファイル一覧を取得します。
        Args:
            target_path: Path - 対象ルートディレクトリ。
        Returns:
            list[str] - ソート済みの相対パス一覧（'/'区切り）。
        """
        tracked_out: bytes = subprocess.check_output(
            ["git", "-c", "core.quotepath=false", "ls-files"],
            cwd=str(target_path),
        )
        others_out: bytes = subprocess.check_output(
            [
                "git",
                "-c",
                "core.quotepath=false",
                "ls-files",
                "--others",
                "--exclude-standard",
            ],
            cwd=str(target_path),
        )
        rel_set: set[str] = set()
        for raw_out in (tracked_out, others_out):
            for line in raw_out.decode("utf-8").splitlines():
                cleaned: str = line.strip()
                if cleaned:
                    rel_set.add(cleaned)
        return sorted(rel_set)

    def _is_excluded_rel_path(self, rel_path: str) -> bool:
        """
        Summary:
            相対パスがソースバンドル除外ルールに該当するかを判定します。
        Args:
            rel_path: str - '/'区切りの相対パス。
        Returns:
            bool - 除外対象なら True。
        """
        parts: tuple[str, ...] = Path(rel_path).parts
        if not parts:
            return True

        # 親ディレクトリ名・接頭辞による除外
        for dir_name in parts[:-1]:
            if dir_name in const.GIT_SOURCE_EXCLUDED_DIRNAMES:
                return True
            if dir_name.startswith(const.GIT_SOURCE_EXCLUDED_DIR_PREFIXES):
                return True

        # ファイル名・拡張子による除外
        file_name: str = parts[-1]
        if file_name in const.GIT_SOURCE_EXCLUDED_FILENAMES:
            return True
        if Path(file_name).suffix.lower() in const.GIT_SOURCE_BINARY_EXTS:
            return True

        return False

    def _read_normalized_utf8_text(self, file_path: Path) -> str | None:
        """
        Summary:
            ファイルをバイナリ判定付きでUTF-8読み込みし、LF正規化文字列を返します。
        Args:
            file_path: Path - 読み込み対象ファイルパス。
        Returns:
            str | None - バイナリまたはUTF-8デコード不可の場合は None。
        """
        raw_bytes: bytes = file_path.read_bytes()
        if b"\x00" in raw_bytes[:8192]:
            return None
        try:
            decoded: str = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return None
        return self._normalize_lf(decoded)

    def _normalize_lf(self, text: str) -> str:
        """
        Summary:
            文字列中の改行コードをすべて LF に正規化します。
        Args:
            text: str - 正規化前の文字列。
        Returns:
            str - LF 正規化後の文字列。
        """
        return text.replace("\r\n", "\n").replace("\r", "\n")

    def _compute_sha256_lf(self, normalized_text: str) -> str:
        """
        Summary:
            LF正規化済みテキストの UTF-8 バイト列に対する SHA-256 を算出します。
        Args:
            normalized_text: str - LF正規化済みテキスト。
        Returns:
            str - 16進小文字の SHA-256 ハッシュ文字列。
        """
        return hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()

    def _escape_line(self, line: str) -> str:
        """
        Summary:
            バンドルマーカー行との衝突を防ぐための可逆行頭エスケープを行います。
        Args:
            line: str - 元の1行文字列。
        Returns:
            str - エスケープ後の1行文字列。
        """
        # 既に '\' が付いている '<<<FWS_' 行も重ねて '\' を付与し、復元時に先頭1文字だけ剥がしても元の '\' と区別できるようにする
        if line.lstrip("\\").startswith(const.BUNDLE_MARKER_PREFIX):
            return "\\" + line
        return line

    def _unescape_line(self, line: str) -> str:
        """
        Summary:
            エクスポート時に付与された行頭エスケープを可逆復元します。
        Args:
            line: str - エスケープ済み1行文字列。
        Returns:
            str - 復元後の1行文字列。
        """
        # 先頭の '\' を除いた本体がマーカー接頭辞で始まる行のみ、エスケープ用に付加した先頭1文字だけを除去して無損失復元する
        if line.startswith("\\") and line.lstrip("\\").startswith(
            const.BUNDLE_MARKER_PREFIX
        ):
            return line[1:]
        return line

    def _build_meta_line(
        self, app_name: str, part_index: int, total_parts: int, file_count: int
    ) -> str:
        """
        Summary:
            パート先頭の META ヘッダ行（末尾改行付き）を構築します。
        Args:
            app_name: str - アプリケーション名。
            part_index: int - パート番号（1始まり）。
            total_parts: int - 総パート数。
            file_count: int - 当該パートに含まれるファイル数。
        Returns:
            str - META ヘッダ行文字列。
        """
        return (
            f'{const.BUNDLE_META_PREFIX}app="{app_name}" '
            f'part="{part_index}/{total_parts}" files="{file_count}"'
            f"{const.BUNDLE_MARKER_SUFFIX}\n"
        )

    def _build_file_block(self, rel_path: str, normalized_text: str) -> str:
        """
        Summary:
            1ファイル分の BEGIN〜END ブロック文字列を構築します。
        Args:
            rel_path: str - '/'区切りの相対パス。
            normalized_text: str - LF正規化済みのファイル内容。
        Returns:
            str - エスケープ済みファイルブロック文字列。
        """
        sha256_hex: str = self._compute_sha256_lf(normalized_text)
        eof_nl: str = "1" if normalized_text.endswith("\n") else "0"

        # 末尾改行有無を無損失で復元するため、0バイトは0行、末尾\nありは末尾要素を除いて行分割する
        if normalized_text == "":
            raw_lines: list[str] = []
        elif eof_nl == "1":
            raw_lines = normalized_text[:-1].split("\n")
        else:
            raw_lines = normalized_text.split("\n")

        escaped_body: str = "".join(
            f"{self._escape_line(line)}\n" for line in raw_lines
        )
        begin_line: str = (
            f'{const.BUNDLE_FILE_BEGIN_PREFIX}path="{rel_path}" '
            f'sha256="{sha256_hex}" eof_nl="{eof_nl}"'
            f"{const.BUNDLE_MARKER_SUFFIX}\n"
        )
        end_line: str = (
            f'{const.BUNDLE_FILE_END_PREFIX}path="{rel_path}"'
            f"{const.BUNDLE_MARKER_SUFFIX}\n"
        )
        return begin_line + escaped_body + end_line

    def _split_blocks_into_parts(
        self, app_name: str, file_blocks: list[str], max_bytes: int
    ) -> list[list[str]]:
        """
        Summary:
            ファイルブロック群を上限バイト数以内のパート単位へ分割します。
        Args:
            app_name: str - アプリケーション名（メタ行サイズ見積用）。
            file_blocks: list[str] - ファイルブロック文字列一覧。
            max_bytes: int - 1パートの最大バイト数。
        Returns:
            list[list[str]] - パートごとのファイルブロック群。
        """
        if not file_blocks:
            return []

        # total_parts 確定前の分割判定用として、余裕を持たせたメタ行バイト数を見積もる
        reserved_meta_bytes: int = len(
            self._build_meta_line(app_name, 999, 999, 9999).encode("utf-8")
        )
        parts: list[list[str]] = []
        current_part: list[str] = []
        current_bytes: int = reserved_meta_bytes

        for block in file_blocks:
            block_bytes: int = len(block.encode("utf-8"))
            if current_part and (current_bytes + block_bytes > max_bytes):
                parts.append(current_part)
                current_part = [block]
                current_bytes = reserved_meta_bytes + block_bytes
            else:
                current_part.append(block)
                current_bytes += block_bytes

        if current_part:
            parts.append(current_part)
        return parts

    def _resolve_input_files(self, source_dir: Path) -> list[Path]:
        """
        Summary:
            git_source ディレクトリ内のバンドルファイル一覧を解決します。
        Args:
            source_dir: Path - 解決済みの git_source ディレクトリパス。
        Returns:
            list[Path] - ソート済みのバンドルファイル一覧。
        """
        files: list[Path] = sorted(
            p
            for p in source_dir.glob(
                f"{const.GIT_SOURCE_FILE_PREFIX}*{const.GIT_SOURCE_FILE_EXT}"
            )
            if p.is_file()
        )
        if not files:
            raise FileNotFoundError(
                f"展開元フォルダ内にバンドルファイルが見つかりません: {source_dir}"
            )
        return files

    def _parse_and_validate_bundles(
        self, input_files: list[Path], out_root: Path
    ) -> dict[str, str]:
        """
        Summary:
            全バンドルファイルをパースし、メタ整合性・構文・ハッシュ・安全パスを検証します。
        Args:
            input_files: list[Path] - バンドルファイル一覧。
            out_root: Path - 展開先ルートパス（トラバーサル検査用）。
        Returns:
            dict[str, str] - 相対パスをキー、復元後コンテンツを値とする辞書。
        """
        metas: list[tuple[str, int, int, str]] = []
        parsed_files: dict[str, str] = {}

        for bundle_path in input_files:
            try:
                raw_text: str = bundle_path.read_bytes().decode("utf-8")
            except UnicodeDecodeError as e:
                raise ValueError(
                    f"バンドルファイルをUTF-8として読み込めません: {bundle_path}"
                ) from e

            lines: list[str] = self._normalize_lf(raw_text).split("\n")
            current_path: str | None = None
            current_sha256: str = ""
            current_eof_nl: str = "0"
            body_lines: list[str] = []

            file_meta_count: int = 0
            current_declared_files: int | None = None
            current_section_actual_files: int = 0
            current_section_part_label: str = ""

            for line_no, line in enumerate(lines, start=1):
                if current_path is None:
                    # ブロック外は空行・META行・BEGIN行のみを許容
                    if line == "":
                        continue
                    meta_match: re.Match[str] | None = self._meta_pattern.match(line)
                    if meta_match:
                        if file_meta_count >= 1:
                            raise ValueError(
                                f"パートファイル内に複数の META 行が存在します ({bundle_path.name}:{line_no})"
                            )
                        file_meta_count += 1
                        current_declared_files = int(meta_match.group(4))
                        current_section_actual_files = 0
                        current_section_part_label = (
                            f"{meta_match.group(2)}/{meta_match.group(3)}"
                        )
                        metas.append(
                            (
                                meta_match.group(1),
                                int(meta_match.group(2)),
                                int(meta_match.group(3)),
                                bundle_path.name,
                            )
                        )
                        continue
                    begin_match: re.Match[str] | None = self._begin_pattern.match(line)
                    if begin_match:
                        if current_declared_files is None:
                            raise ValueError(
                                f"META 行より前に FILE_BEGIN が存在します ({bundle_path.name}:{line_no}): "
                                f"{begin_match.group(1)}"
                            )
                        rel_path: str = begin_match.group(1)
                        self._validate_rel_path(rel_path, out_root)
                        if rel_path in parsed_files:
                            raise ValueError(
                                f"同一ファイルパスが重複定義されています: {rel_path}"
                            )
                        current_path = rel_path
                        current_sha256 = begin_match.group(2).lower()
                        current_eof_nl = begin_match.group(3)
                        body_lines = []
                        continue
                    raise ValueError(
                        f"ブロック外に不正な行があります ({bundle_path.name}:{line_no}): {line}"
                    )
                else:
                    # ブロック内では対応する END 行の検出まで本文行を蓄積
                    end_match: re.Match[str] | None = self._end_pattern.match(line)
                    if end_match:
                        end_path: str = end_match.group(1)
                        if end_path != current_path:
                            raise ValueError(
                                f"FILE_END の path が一致しません ({bundle_path.name}:{line_no}): "
                                f"expected={current_path}, actual={end_path}"
                            )
                        restored: str = self._restore_file_content(
                            body_lines, current_eof_nl
                        )
                        actual_sha: str = self._compute_sha256_lf(restored)
                        if actual_sha != current_sha256:
                            raise ValueError(
                                f"SHA-256 整合性検証に失敗しました ({current_path}): "
                                f"expected={current_sha256}, actual={actual_sha}"
                            )
                        parsed_files[current_path] = restored
                        current_section_actual_files += 1
                        current_path = None
                        continue

                    # ブロック内で無エスケープの META/BEGIN 行が現れた場合は END 欠落として検知
                    if self._begin_pattern.match(line) or self._meta_pattern.match(
                        line
                    ):
                        raise ValueError(
                            f"FILE_END が欠落しています ({bundle_path.name}:{line_no}): {current_path}"
                        )
                    body_lines.append(line)

            if current_path is not None:
                raise ValueError(
                    f"ファイル終端までに FILE_END が見つかりません ({bundle_path.name}): {current_path}"
                )
            if (
                current_declared_files is not None
                and current_section_actual_files != current_declared_files
            ):
                raise ValueError(
                    f"META の files 件数が実ブロック数と一致しません "
                    f"({bundle_path.name}, part={current_section_part_label}): "
                    f"declared={current_declared_files}, actual={current_section_actual_files}"
                )

        self._validate_bundle_metas(metas)
        if not parsed_files:
            raise ValueError("バンドル内に展開可能なファイルが含まれていません。")
        return parsed_files

    def _validate_bundle_metas(self, metas: list[tuple[str, int, int, str]]) -> None:
        """
        Summary:
            収集した META 行群の app 名一致・総パート数一致・連番欠番を検証します。
        Args:
            metas: list[tuple[str, int, int, str]] - (app, part_idx, total_parts, source_name) の一覧。
        Returns:
            None - 戻り値なし。
        """
        if not metas:
            raise ValueError("バンドルメタ行 (<<<FWS_BUNDLE_META ... >>>) が見つかりません。")

        base_app: str = metas[0][0]
        base_total: int = metas[0][2]
        if base_total <= 0:
            raise ValueError(f"総パート数が不正です: {base_total}")

        seen_parts: dict[int, str] = {}
        for app_name, part_idx, total_parts, source_name in metas:
            if app_name != base_app:
                raise ValueError(
                    f"バンドルの app 名が一致しません ({source_name}): "
                    f"expected={base_app}, actual={app_name}"
                )
            if total_parts != base_total:
                raise ValueError(
                    f"バンドルの総パート数が一致しません ({source_name}): "
                    f"expected={base_total}, actual={total_parts}"
                )
            if part_idx < 1 or part_idx > base_total:
                raise ValueError(
                    f"パート番号が範囲外です ({source_name}): {part_idx}/{base_total}"
                )
            if part_idx in seen_parts:
                raise ValueError(
                    f"パート番号が重複しています: part={part_idx}/{base_total} "
                    f"({seen_parts[part_idx]} と {source_name})"
                )
            seen_parts[part_idx] = source_name

        missing_parts: list[int] = [
            idx for idx in range(1, base_total + 1) if idx not in seen_parts
        ]
        if missing_parts:
            raise ValueError(
                f"パートが欠番しています (総数 {base_total}): 欠番={missing_parts}"
            )

    def _validate_rel_path(self, rel_path: str, out_root: Path) -> None:
        """
        Summary:
            展開先パスのパストラバーサルおよび不正形式を検証します。
        Args:
            rel_path: str - バンドル記載の相対パス。
            out_root: Path - 展開先ルートディレクトリ。
        Returns:
            None - 戻り値なし。
        """
        if "\\" in rel_path or rel_path.startswith("/") or ":" in rel_path:
            raise ValueError(f"不正な相対パスが指定されています: {rel_path}")
        segments: list[str] = rel_path.split("/")
        if any(seg in ("", ".", "..") for seg in segments):
            raise ValueError(f"不正なパスセグメントが含まれています: {rel_path}")

        resolved_target: Path = (out_root / rel_path).resolve()
        if not resolved_target.is_relative_to(out_root):
            raise ValueError(f"展開先ルート外へのパスは許可されません: {rel_path}")

    def _restore_file_content(self, body_lines: list[str], eof_nl: str) -> str:
        """
        Summary:
            エスケープ済み本文行リストと末尾改行フラグから元のファイル文字列を復元します。
        Args:
            body_lines: list[str] - ブロック内の本文行リスト。
            eof_nl: str - 末尾改行フラグ（"1" または "0"）。
        Returns:
            str - 復元後の LF 正規化ファイル内容。
        """
        if not body_lines and eof_nl == "0":
            return ""
        unescaped: list[str] = [self._unescape_line(line) for line in body_lines]
        joined: str = "\n".join(unescaped)
        return joined + "\n" if eof_nl == "1" else joined

    def _validate_against_structure_file(
        self, structure_path: Path, parsed_files: dict[str, str]
    ) -> None:
        """
        Summary:
            git_structure.txt とバンドル内パスの双方向完全一致を突合検証します。
        Args:
            structure_path: Path - 解決済みの構造定義ファイルパス。
            parsed_files: dict[str, str] - バンドルから抽出されたファイル辞書。
        Returns:
            None - 戻り値なし。
        """
        required_set: set[str] = set()
        raw_text: str = self._normalize_lf(structure_path.read_bytes().decode("utf-8"))
        for line in raw_text.split("\n"):
            cleaned: str = line.strip()
            if cleaned and not cleaned.endswith("/"):
                required_set.add(cleaned)

        missing: list[str] = sorted(
            path for path in required_set if path not in parsed_files
        )
        extra: list[str] = sorted(
            path for path in parsed_files if path not in required_set
        )
        if missing or extra:
            details: list[str] = []
            if missing:
                details.append(f"不足={missing}")
            if extra:
                details.append(f"余剰={extra}")
            raise ValueError(
                f"構造定義ファイルとバンドルの内容が一致しません ({', '.join(details)})"
            )
    #endregion
