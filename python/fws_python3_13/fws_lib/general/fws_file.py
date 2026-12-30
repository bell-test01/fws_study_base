"""
Summary:
    fws_lib 共通のファイルシステムユーティリティ。
Description:
    ファイルやディレクトリの操作に関する便利なラッパー関数を提供します。
Attachment:
    なし
Version:
    1.0.0.0
"""
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime
import fnmatch
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Literal, TextIO

from fws_lib.constant import fws_const_lib

EncodingType = Literal[
    "utf-8",
    "utf-8-sig",
    "cp932",
    "shift_jis",
    "euc-jp",
]

#region constants
_INVALID_FILENAME_PATTERN: re.Pattern[str] = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
"""re.Pattern[str] - ファイル名に使用できない制御文字および禁止記号の正規表現パターン"""

_WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
"""frozenset[str] - Windows環境でファイル名として予約されているデバイス名集合"""

_FILE_SIZE_UNITS: tuple[str, ...] = ("B", "KB", "MB", "GB", "TB", "PB")
"""tuple[str, ...] - バイトサイズ整形時に使用する単位表記（1024進法）"""
#endregion


#region Public Functions
def is_exists_path(target_path:str|Path) -> bool:
    """
    Summary:
        指定されたパス（ファイルまたはディレクトリ）が存在するか検証する
    Description:
        指定されたパスが存在する場合、Trueを返す。存在しない場合は False を返す。
    Args:
        target_path: str|Path - 検証対象のパス（文字列またはPathオブジェクト）
    Returns:
        bool - 存在していれば True、存在しない（または権限不足等でアクセス不能な）場合は False
    Example:
        is_exists_path("data/config.json")
        # -> True
    """
    return Path(target_path).exists()

def is_file(target_file_path:str|Path) -> bool:
    """
    Summary:
        指定されたパスがファイルであるか検証する
    Description:
        指定されたパスがファイルである場合、Trueを返す。それ以外は False を返す。
    Args:
        target_file_path: str|Path - 検証対象のパス（文字列またはPathオブジェクト）
    Returns:
        bool - ファイルであれば True、それ以外は False
    Example:
        is_file("data/config.json")
        # -> True
    """
    return Path(target_file_path).is_file()

def is_dir(target_dir_path:str|Path) -> bool:
    """
    Summary:
        指定されたパスがディレクトリであるか検証する
    Description:
        指定されたパスがディレクトリである場合、Trueを返す。それ以外は False を返す。
    Args:
        target_dir_path: str|Path - 検証対象のパス（文字列またはPathオブジェクト）
    Returns:
        bool - ディレクトリであれば True、それ以外は False
    Example:
        is_dir("data")
        # -> True
    """
    return Path(target_dir_path).is_dir()

def get_absolute_path(target_path:str|Path) -> str:
    """
    Summary:
        指定されたパスを絶対パスに変換する
    Description:
        指定された相対パスまたは絶対パスを解決し、絶対パス文字列を返します。
    Args:
        target_path: str|Path - 対象のパス（文字列またはPathオブジェクト）
    Returns:
        str - 絶対パスの文字列
    Example:
        get_absolute_path("data/config.json")
        # -> 'C:\\project\\data\\config.json'
    """
    return str(Path(target_path).resolve())

def get_file_name(target_file_path:str|Path,is_with_extension:bool=True) -> str:
    """
    Summary:
        指定されたパスからファイル名を取得する
    Description:
        対象パスのファイル名部分を抽出します。is_with_extension に応じて拡張子の有無を切り替えます。
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
        is_with_extension: bool - 拡張子を含むかどうか
    Returns:
        str - ファイル名
    Example:
        get_file_name("data/config.json")
        # -> 'config.json'
        get_file_name("data/config.json", is_with_extension=False)
        # -> 'config'
    """
    file_name:str = ""
    if is_with_extension:
        file_name = Path(target_file_path).name
    else:
        file_name = Path(target_file_path).stem

    return file_name

def read_text_all(target_file_path:str|Path,encoding_type:EncodingType="utf-8") -> str:
    """
    Summary:
        指定されたパスのファイルをテキストとして全て読み込む
    Description:
        指定されたパスのファイルを指定エンコーディングで読み込み、全テキストを文字列として返します。
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
        encoding_type: EncodingType - 文字エンコーディング種別（デフォルト: "utf-8"）。
    Returns:
        str - ファイルの内容
    Example:
        read_text_all("data/sample.txt")
        # -> 'hello world'
    """
    return Path(target_file_path).read_text(encoding_type)

def write_text_all(target_file_path:str|Path,text:str,encoding_type:EncodingType="utf-8") -> None:
    """
    Summary:
        指定されたパスにテキストを書き込む
    Description:
        指定されたパスへ指定エンコーディングでテキスト内容を上書き保存します。
    Args:
        target_file_path: str|Path - 対象のファイルパス（文字列またはPathオブジェクト）
        text: str - 書き込む内容
        encoding_type: EncodingType - 文字エンコーディング種別（デフォルト: "utf-8"）。
    Returns:
        None - 戻り値なし。
    Example:
        write_text_all("data/sample.txt", "hello world")
        # -> None (ファイルへテキストを書き込み)
    """
    Path(target_file_path).write_text(text,encoding_type)

def copy_file(source_file_path:str|Path,destination_file_path:str|Path)-> None:
    """
    Summary:
        指定されたパスのファイルをコピーする
    Description:
        メタデータを保持した状態で、指定されたパスのファイルをコピー先へ複製します。
    Args:
        source_file_path: str|Path - コピー元のファイルパス（文字列またはPathオブジェクト）
        destination_file_path: str|Path - コピー先のファイルパス（文字列またはPathオブジェクト）
    Returns:
        None - 戻り値なし。
    Example:
        copy_file("data/src.txt", "data/dst.txt")
        # -> None (src.txt を dst.txt へコピー)
    """
    shutil.copy2(source_file_path, destination_file_path)

def move_file(source_file_path:str|Path,destination_file_path:str|Path)-> None:
    """
    Summary:
        指定されたパスのファイルを移動する
    Description:
        指定されたパスのファイルを移動先パスへ移動します。
    Args:
        source_file_path: str|Path - 移動元のファイルパス（文字列またはPathオブジェクト）
        destination_file_path: str|Path - 移動先のファイルパス（文字列またはPathオブジェクト）
    Returns:
        None - 戻り値なし。
    Example:
        move_file("data/src.txt", "archive/src.txt")
        # -> None (src.txt を archive/src.txt へ移動)
    """
    shutil.move(source_file_path, destination_file_path)

@contextmanager
def open_atomic_write(
    target_path: str | Path,
    encoding: str = fws_const_lib.ENCODING_TYPE_UTF_8,
    newline: str | None = None,
) -> Iterator[TextIO]:
    """
    Summary:
        同一ディレクトリ一時ファイルと os.replace() によるアトミック書き込みコンテキストを提供します。
    Description:
        保存先パスを解決し、親ディレクトリが存在しない場合は自動作成した上で、
        同一ディレクトリに一時ファイル（.<stem>_*.tmp）を作成して yield します。
        with ブロックが正常終了した際は flush()・os.fsync() を実行し、
        クローズ確定後に os.replace() で本番ファイルへ置換することで書き込み途中の破損を防止します。
        例外が発生した場合は一時ファイルを削除し、本来の例外をそのまま再送出します。
    Args:
        target_path: str | Path - 最終的な保存先ファイルパス。
        encoding: str - テキスト出力時の文字コード（デフォルト: fws_const_lib.ENCODING_TYPE_UTF_8）。
        newline: str | None - 改行コード制御（CSV出力時は "" を指定）。デフォルトは None。
    Returns:
        Iterator[TextIO] - 書き込み用の一時ファイルオブジェクト。
    Raises:
        OSError - ディレクトリ作成・一時ファイル書き込み・置換（PermissionError 等を含む）に失敗した場合。
    Example:
        with open_atomic_write("data/config.json") as tmp_file:
            tmp_file.write("{}")
        # -> None (クローズ後に data/config.json へアトミック置換)
    """
    resolved_path: Path = Path(target_path).resolve()
    tmp_path: Path | None = None
    try:
        resolved_path.parent.mkdir(parents=True, exist_ok=True)
        # 同一ファイルシステム上で原子置換(os.replace)を行うため、保存先と同階層に一時ファイルを生成する
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding=encoding,
            newline=newline,
            dir=resolved_path.parent,
            prefix=f".{resolved_path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            yield tmp_file
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        # Windows環境でファイルロック競合を防ぐため、withブロックを抜けてクローズ確定後に置換する
        os.replace(tmp_path, resolved_path)
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise

def create_dir(target_dir_path:str|Path,is_create_parents:bool=True,is_exist_ok:bool = True)-> None:
    """
    Summary:
        指定されたパスにディレクトリを作成する
    Description:
        指定されたパスにディレクトリを作成する。
        親ディレクトリが存在しない場合は、親ディレクトリも作成する（is_create_parents=Trueの場合）
        ディレクトリが既に存在する場合、エラーとしない（is_exist_ok=Trueの場合）
    Args:
        target_dir_path: str|Path - ディレクトリパス（文字列またはPathオブジェクト）
        is_create_parents: bool - 親ディレクトリが存在しない場合に作成するかどうか
        is_exist_ok: bool - ディレクトリが既に存在する場合にエラーとしないかどうか
    Returns:
        None - 戻り値なし。
    Example:
        create_dir("output/logs")
        # -> None (ディレクトリ output/logs を作成)
    """
    Path(target_dir_path).mkdir(parents=is_create_parents,exist_ok=is_exist_ok)

def create_empty_file(target_file_path:str|Path)-> None:
    """
    Summary:
        指定されたパスに空のファイルを作成する
    Description:
        指定されたパスに空のファイルを作成する。既に存在する場合は更新します。
    Args:
        target_file_path: str|Path - ファイルパス（文字列またはPathオブジェクト）
    Returns:
        None - 戻り値なし。
    Example:
        create_empty_file("output/ready.flag")
        # -> None (空ファイルを作成)
    """
    Path(target_file_path).touch(exist_ok=True)

def string_to_path(target_path: str | Path) -> Path:
    """
    Summary:
        文字列またはPathオブジェクトを、前後のクォーテーションや空白を除去して安全な Path に変換します。
    Description:
        渡された文字列またはPathオブジェクトの前後の空白およびシングルクォート・ダブルクォートを除去し、Pathオブジェクトへ正規化して返します。
    Args:
        target_path: str | Path - 対象のパス
    Returns:
        Path - 正規化された Path オブジェクト
    Example:
        string_to_path('  "data/config.json"  ')
        # -> Path('data/config.json')
    """
    # 前後の空白、ダブルクォーテーション、シングルクォーテーションを除去
    cleaned_str: str = str(target_path).strip().strip('"\'')
    return Path(cleaned_str)


def search_dirs_by_keyword(
    root_dir: str | Path,
    keyword: str,
    max_depth: int = 1,
) -> list[Path]:
    """
    Summary:
        起点ディレクトリ配下からキーワード（階層区切り・ワイルドカード対応）に一致するディレクトリを指定階層まで探索します。
    Description:
        起点ディレクトリ直下を深さ 1 として max_depth 階層までのディレクトリを対象に、
        区切り文字（\\ または /）で分割したパターン列（ワイルドカード * / ? または部分一致、大文字小文字無視）で検索し、
        昇順ソート済みの Path リストを返却します。
        有効なパターンが空の場合、max_depth が 1 未満の場合、または起点ディレクトリが存在しない場合は空リストを返却します。
    Args:
        root_dir: str | Path - 探索の起点ディレクトリパス。
        keyword: str - 検索キーワード文字列（\\ または / 区切りおよび * / ? ワイルドカード指定可）。
        max_depth: int - 探索する最大階層数（起点直下が 1）。デフォルトは 1。
    Returns:
        list[Path] - 条件に一致したディレクトリの昇順ソート済み Path リスト。
    Example:
        search_dirs_by_keyword("fws_apps", "data", max_depth=2)
        # -> [Path('fws_apps/app_a/data'), Path('fws_apps/app_b/data')]
    """
    # Windows/POSIX双方の区切り文字を統一し、空セグメントを除外して大文字小文字無視で比較する
    patterns: list[str] = [
        part.strip().lower()
        for part in keyword.replace("/", "\\").split("\\")
        if part.strip()
    ]
    root_path: Path = Path(root_dir)
    if not patterns or max_depth < 1 or not root_path.is_dir():
        return []

    matched_dirs: list[Path] = []
    current_dirs: list[Path] = [root_path]
    # 深さ1からmax_depthまで幅優先で走査（権限不足等のアクセス不能ディレクトリはスキップ）
    for _ in range(max_depth):
        next_dirs: list[Path] = []
        for current_dir in current_dirs:
            try:
                entries: Iterator[Path] = current_dir.iterdir()
            except OSError:
                continue
            for entry in entries:
                if entry.is_dir():
                    next_dirs.append(entry)
                    rel_parts: tuple[str, ...] = entry.relative_to(root_path).parts
                    if _matches_dir_patterns(rel_parts, patterns):
                        matched_dirs.append(entry)
        if not next_dirs:
            break
        current_dirs = next_dirs

    return sorted(matched_dirs)


def find_first_dir_by_path_segments(
    root_dir: str | Path,
    segment_keywords: Sequence[str],
) -> Path | None:
    """
    Summary:
        階層ごとのキーワード配列に従い、各階層で最初に一致したディレクトリを辿って最終パスを返却します。
    Description:
        segment_keywords の各要素を前後空白除去・小文字化して階層パターンとし、
        root_dir を起点に os.scandir で各階層を先頭から走査して最初に一致した1ディレクトリへ降下します。
        ソートや他候補へのバックトラックは行わず、途中の階層で一致なしまたはアクセス失敗（OSError）となった場合、
        もしくは segment_keywords が空または空文字セグメントを含む場合は即座に None を返却します。
    Args:
        root_dir: str | Path - 探索の起点ディレクトリパス。
        segment_keywords: Sequence[str] - 上位階層から順に指定するディレクトリ名検索パターン列。
    Returns:
        Path | None - 最終階層で一致したディレクトリの Path。見つからない場合は None。
    Example:
        find_first_dir_by_path_segments("fws_apps", ["app_a", "data"])
        # -> Path('fws_apps/app_a/data')
    """
    # 各階層パターンを前後空白除去・小文字化し、空配列または空セグメントを含む場合は無効として即終了する
    patterns: list[str] = [part.strip().lower() for part in segment_keywords]
    if not patterns or any(not pattern for pattern in patterns):
        return None

    current_dir: Path = Path(root_dir)
    # ソートやバックトラックは行わず、os.scandir で各階層先頭一致1件へ即降下して高速化する
    for pattern in patterns:
        matched_dir: Path | None = None
        try:
            with os.scandir(current_dir) as entries:
                for entry in entries:
                    if (
                        # シンボリックリンク経由のループを防止
                        entry.is_dir(follow_symlinks=False)
                        and _matches_dir_segment(entry.name.lower(), pattern)
                    ):
                        matched_dir = Path(entry.path)
                        break
        except OSError:
            return None

        if matched_dir is None:
            return None
        current_dir = matched_dir

    return current_dir


def copy_file_with_timestamp(source_file_path: str | Path, dest_dir: str | Path) -> Path:
    """
    Summary:
        ファイルをタイムスタンプ付きのファイル名で指定ディレクトリへコピーします。
    Description:
        コピー先ディレクトリが存在しない場合は親階層を含めて自動作成し、
        現在日時のミリ秒付きタイムスタンプ（YYYYMMDD_HHMMSS_mmm）をファイル名末尾へ付与して
        メタデータを保持したままファイルをコピーします。
    Args:
        source_file_path: str | Path - コピー元のファイルパス。
        dest_dir: str | Path - コピー先のディレクトリパス。
    Returns:
        Path - 作成されたコピー先ファイルの Path オブジェクト。
    Example:
        copy_file_with_timestamp("data/config.json", "backup")
        # -> Path('backup/config_20260401_120000_123.json')
    """
    dest_dir_path: Path = Path(dest_dir)
    dest_dir_path.mkdir(parents=True, exist_ok=True)

    # ミリ秒精度のタイムスタンプを生成して同秒内の連続コピー衝突を低減
    now: datetime = datetime.now()
    timestamp: str = f"{now:%Y%m%d_%H%M%S}_{now.microsecond // 1000:03d}"

    source_path: Path = Path(source_file_path)
    dest_path: Path = dest_dir_path / f"{source_path.stem}_{timestamp}{source_path.suffix}"
    shutil.copy2(source_path, dest_path)
    return dest_path


def sanitize_filename(name: str, replacement: str = "_") -> str:
    """
    Summary:
        ファイル名として使用できない文字や予約語を安全な文字列へ無害化します。
    Description:
        Windows/OSで禁止されている記号および制御文字を replacement に置換し、
        前後の空白・ドットを除去します。空になった場合は "untitled" を返却し、
        Windows予約デバイス名（CON, PRN, AUX, NUL, COM1-9, LPT1-9）に該当する場合は
        ベース名先頭へ replacement を付与します。
    Args:
        name: str - サニタイズ対象の元ファイル名文字列。
        replacement: str - 禁止文字置換および予約語回避用の文字。デフォルトは "_"。
    Returns:
        str - 無害化された安全なファイル名文字列。
    Example:
        sanitize_filename("report:2026/04.txt")
        # -> 'report_2026_04.txt'
        sanitize_filename("CON.txt")
        # -> '_CON.txt'
    """
    cleaned: str = _INVALID_FILENAME_PATTERN.sub(replacement, name).strip(" .")
    if not cleaned:
        return "untitled"

    stem, dot, ext = cleaned.partition(".")
    # Windowsは拡張子や末尾空白を除いたベース名も予約語として解釈するため大文字化して判定
    if stem.rstrip(" ").upper() in _WINDOWS_RESERVED_NAMES:
        stem = f"{replacement}{stem}"
    return f"{stem}{dot}{ext}"


def make_unique_path(target_path: str | Path) -> Path:
    """
    Summary:
        既存ファイルと重複しない一意なファイルパスを生成して返却します。
    Description:
        target_path が存在しない場合はそのまま Path として返却し、
        既に存在する場合はファイル名末尾へ連番（_1, _2, ...）を付与して未存在パスを探索します。
    Args:
        target_path: str | Path - 基準となるファイルパス。
    Returns:
        Path - 既存エントリと重複しない Path オブジェクト。
    Example:
        make_unique_path("output/result.csv")
        # -> Path('output/result_1.csv')
    """
    path: Path = Path(target_path)
    if not path.exists():
        return path

    index: int = 1
    while True:
        candidate: Path = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
        index += 1


def format_file_size(size_bytes: int) -> str:
    """
    Summary:
        バイト数を人間が読みやすい単位付き文字列（B / KB / MB 等）へ整形します。
    Description:
        1024進法で適切な単位へ換算し、バイト単位は整数表記、KB以上は小数第1位表記で返却します。
        負の値が渡された場合は ValueError を送出します。
    Args:
        size_bytes: int - 整形対象のファイルサイズ（バイト数、0以上）。
    Returns:
        str - 単位付きサイズ文字列（例: "512 B", "1.5 KB", "2.0 MB"）。
    Raises:
        ValueError: size_bytes が負の値の場合。
    Example:
        format_file_size(1536)
        # -> '1.5 KB'
    """
    if size_bytes < 0:
        raise ValueError(f"size_bytes には0以上の整数を指定してください: {size_bytes}")

    size: float = float(size_bytes)
    for unit in _FILE_SIZE_UNITS[:-1]:
        if size < 1024.0:
            if unit == "B":
                return f"{size_bytes} B"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} {_FILE_SIZE_UNITS[-1]}"

#endregion


#region Private Functions
def _matches_dir_segment(dir_name_lower: str, segment_pattern: str) -> bool:
    """
    Summary:
        単一ディレクトリ名がセグメントパターンに一致するか判定します。
    Description:
        パターンにワイルドカード（* または ?）が含まれる場合は fnmatchcase で一致判定を行い、
        含まれない場合は小文字化済みの部分一致で判定します。
    Args:
        dir_name_lower: str - 小文字化済みのディレクトリ名。
        segment_pattern: str - 小文字化済みのパターン文字列。
    Returns:
        bool - 一致する場合は True、一致しない場合は False。
    """
    if "*" in segment_pattern or "?" in segment_pattern:
        return fnmatch.fnmatchcase(dir_name_lower, segment_pattern)
    return segment_pattern in dir_name_lower


def _matches_dir_patterns(rel_parts: tuple[str, ...], patterns: list[str]) -> bool:
    """
    Summary:
        起点からの相対ディレクトリパス列が階層パターン列に一致するか判定します。
    Description:
        対象ディレクトリ名（rel_parts[-1]）が最終パターン（patterns[-1]）に一致し、
        かつ親階層パス列（rel_parts[:-1]）に patterns[:-1] が出現順序通り含まれるかを判定します。
    Args:
        rel_parts: tuple[str, ...] - 起点ディレクトリからの相対パスパーツ列。
        patterns: list[str] - 小文字化済みの階層パターン文字列リスト。
    Returns:
        bool - 条件に一致する場合は True、一致しない場合は False。
    """
    # 最終セグメントは対象ディレクトリ名自身と一致必須
    if not _matches_dir_segment(rel_parts[-1].lower(), patterns[-1]):
        return False

    parent_patterns: list[str] = patterns[:-1]
    if not parent_patterns:
        return True

    # 親階層の途中スキップを許容しつつ、指定パターンが出現順序通りに含まれるかを部分列判定
    pattern_idx: int = 0
    for part in rel_parts[:-1]:
        if _matches_dir_segment(part.lower(), parent_patterns[pattern_idx]):
            pattern_idx += 1
            if pattern_idx == len(parent_patterns):
                return True
    return False
#endregion

