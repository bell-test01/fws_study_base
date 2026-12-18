"""
Summary:
    Git管理下のソースコードを分割バンドル形式で出力・展開するコアロジックモジュール。
Description:
    対象ディレクトリから git_structure.txt と分割バンドル（git_source/git_source_*.txt）を生成し、
    バンドルからの整合性検証付き差分展開および未管理ローカルファイルの警告を行います。
Attachment:
    docs_fws_apps_template_generator/final_specification.md
Version:
    2.1.0.0
"""
import hashlib
import re
import subprocess
from pathlib import Path

from constant import fws_apps_template_generator_const as const


class FwsGitSourceBundleCore:
    """
    Summary:
        ソースコード分割バンドルの生成および展開を行うコアクラス。
    Description:
        可逆行頭エスケープ・LF正規化SHA-256検証・サイズ上限によるパート分割を用いて、
        無損失でのソースコード出力および安全なローカル環境への差分反映を行います。
    """

    # region Constructor
    def __init__(self) -> None:
        """
        Summary:
            バンドルヘッダ解析用の正規表現パターンを初期化します。
        Args:
            None
        Returns:
            None - 戻り値なし。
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
    # endregion

    # region Public Methods
    def export_git_source(
        self,
        target_dir: str,
        max_part_kb: int = const.GIT_SOURCE_DEFAULT_MAX_KB,
    ) -> dict[str, int]:
        """
        Summary:
            対象ディレクトリから git_structure.txt と git_source/ を生成します。
        Description:
            Git管理ファイルおよび未追跡非無視ファイルを収集し、除外設定・バイナリ判定で
            フィルタリングした上で、サイズ上限に応じて分割バンドルファイルを出力します。
        Args:
            target_dir: str - エクスポート対象のルートディレクトリパス。
            max_part_kb: int - 1パートあたりの上限サイズ（KB）。
        Returns:
            dict[str, int] - 収録ファイル数（"files"）と出力パート数（"parts"）。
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

    def import_git_source(
        self,
        source_path: str,
        output_dir: str,
        structure_file: str | None = None,
    ) -> dict[str, int]:
        """
        Summary:
            git_source バンドルを検証した上で対象ディレクトリへ差分展開します。
        Description:
            書き込み前に全入力ファイルをパースしてメタ整合性・SHA-256・パストラバーサル・
            構造ファイル突合を検証し、問題がなければ差分のみ作成／上書きして未管理ファイルを警告します。
        Args:
            source_path: str - バンドルフォルダまたは単一バンドルファイルのパス。
            output_dir: str - 展開先のルートディレクトリパス。
            structure_file: str | None - 突合検証に使用する git_structure.txt のパス。
        Returns:
            dict[str, int] - 結果件数（"created", "updated", "skipped", "warnings"）。
        """
        input_files, is_dir_source = self._resolve_input_files(source_path)
        out_root: Path = Path(output_dir).resolve()

        # 1. 事前検証フェーズ（全件パース＆整合性検証完了まで1ファイルも書き込まない）
        parsed_files: dict[str, str] = self._parse_and_validate_bundles(
            input_files=input_files,
            out_root=out_root,
            single_meta_per_file=is_dir_source,
        )
        if structure_file:
            self._validate_against_structure_file(structure_file, parsed_files)

        # 2. 反映フェーズ（LF正規化SHA-256比較による差分上書き）
        out_root.mkdir(parents=True, exist_ok=True)
        created_count: int = 0
        updated_count: int = 0
        skipped_count: int = 0

        for rel_path, expected_content in parsed_files.items():
            dest_path: Path = out_root / rel_path
            if dest_path.exists():
                if dest_path.is_dir():
                    raise ValueError(
                        f"展開先パスがディレクトリと衝突しています: {dest_path}"
                    )
                # OS間の改行コード差異（CRLF/LF）による不要な上書きを防ぐため、LF正規化後のSHA-256で同一性を判定する
                existing_normalized: str | None = self._read_normalized_utf8_text(dest_path)
                expected_sha: str = self._compute_sha256_lf(expected_content)
                if (
                    existing_normalized is not None
                    and self._compute_sha256_lf(existing_normalized) == expected_sha
                ):
                    skipped_count += 1
                    print(f"[SKIP] {rel_path}")
                    continue

                dest_path.write_text(expected_content, encoding="utf-8", newline="\n")
                updated_count += 1
                print(f"[UPDATE] {rel_path}")
            else:
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                dest_path.write_text(expected_content, encoding="utf-8", newline="\n")
                created_count += 1
                print(f"[CREATE] {rel_path}")

        # 3. 未管理ローカルファイル警告フェーズ（自動削除せず一覧通知のみ）
        unmanaged_files: list[str] = self._find_unmanaged_local_files(
            out_root=out_root,
            managed_paths=set(parsed_files.keys()),
        )
        if unmanaged_files:
            print("[WARN] 最新構成に含まれないローカルファイルが残っています（未削除）:")
            for unmanaged_rel in unmanaged_files:
                print(f"  - {unmanaged_rel}")

        print(
            f"Import summary: created={created_count}, updated={updated_count}, "
            f"skipped={skipped_count}, warnings={len(unmanaged_files)}"
        )
        return {
            "created": created_count,
            "updated": updated_count,
            "skipped": skipped_count,
            "warnings": len(unmanaged_files),
        }
    # endregion

    # region Private Methods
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

    def _resolve_input_files(self, source_path: str) -> tuple[list[Path], bool]:
        """
        Summary:
            展開元指定（ファイルまたはフォルダ）から読み込み対象ファイル一覧と入力種別を解決します。
        Args:
            source_path: str - 展開元パス。
        Returns:
            tuple[list[Path], bool] - (バンドルファイル一覧, フォルダ指定かどうか)。
        """
        src: Path = Path(source_path).resolve()
        if not src.exists():
            raise FileNotFoundError(f"展開元が見つかりません: {src}")
        if src.is_file():
            return [src], False
        if src.is_dir():
            files: list[Path] = sorted(
                p
                for p in src.glob(
                    f"{const.GIT_SOURCE_FILE_PREFIX}*{const.GIT_SOURCE_FILE_EXT}"
                )
                if p.is_file()
            )
            if not files:
                raise FileNotFoundError(
                    f"展開元フォルダ内にバンドルファイルが見つかりません: {src}"
                )
            return files, True
        raise FileNotFoundError(f"展開元が不正なパスです: {src}")

    def _parse_and_validate_bundles(
        self, input_files: list[Path], out_root: Path, single_meta_per_file: bool
    ) -> dict[str, str]:
        """
        Summary:
            全バンドルファイルをパースし、メタ整合性・構文・ハッシュ・安全パスを検証します。
        Args:
            input_files: list[Path] - バンドルファイル一覧。
            out_root: Path - 展開先ルートパス（トラバーサル検査用）。
            single_meta_per_file: bool - 1ファイルにつき META 行を1回のみ許可するかどうか。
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
                        if single_meta_per_file and file_meta_count >= 1:
                            raise ValueError(
                                f"パートファイル内に複数の META 行が存在します ({bundle_path.name}:{line_no})"
                            )
                        # 単一ファイル結合時、直前 META セクションの files 件数と実ブロック数の一致を確定する
                        if (
                            current_declared_files is not None
                            and current_section_actual_files != current_declared_files
                        ):
                            raise ValueError(
                                f"META の files 件数が実ブロック数と一致しません "
                                f"({bundle_path.name}, part={current_section_part_label}): "
                                f"declared={current_declared_files}, actual={current_section_actual_files}"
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
        self, structure_file: str, parsed_files: dict[str, str]
    ) -> None:
        """
        Summary:
            git_structure.txt に記載された全パスがバンドル内に存在するかを突合検証します。
        Args:
            structure_file: str - 構造定義ファイルのパス。
            parsed_files: dict[str, str] - バンドルから抽出されたファイル辞書。
        Returns:
            None - 戻り値なし。
        """
        struct_path: Path = Path(structure_file).resolve()
        if not struct_path.is_file():
            raise FileNotFoundError(f"構造定義ファイルが見つかりません: {struct_path}")

        required_paths: list[str] = []
        raw_text: str = self._normalize_lf(struct_path.read_bytes().decode("utf-8"))
        for line in raw_text.split("\n"):
            cleaned: str = line.strip()
            if cleaned and not cleaned.endswith("/"):
                required_paths.append(cleaned)

        missing: list[str] = sorted(
            path for path in required_paths if path not in parsed_files
        )
        if missing:
            raise ValueError(
                f"構造定義ファイルにあるパスがバンドル内に不足しています: {missing}"
            )

    def _find_unmanaged_local_files(
        self, out_root: Path, managed_paths: set[str]
    ) -> list[str]:
        """
        Summary:
            展開先配下に存在する除外対象外の未管理テキストファイル一覧を抽出します。
        Args:
            out_root: Path - 展開先ルートディレクトリ。
            managed_paths: set[str] - 今回バンドルに含まれていた相対パス集合。
        Returns:
            list[str] - ソート済みの未管理ローカルファイル相対パス一覧。
        """
        unmanaged: list[str] = []
        for item in out_root.rglob("*"):
            if not item.is_file():
                continue
            rel_path: str = item.relative_to(out_root).as_posix()
            if rel_path in managed_paths:
                continue
            if self._is_excluded_rel_path(rel_path):
                continue
            # バイナリファイルおよびUTF-8デコード不可ファイルは警告対象外
            if self._read_normalized_utf8_text(item) is None:
                continue
            unmanaged.append(rel_path)
        return sorted(unmanaged)
    # endregion
