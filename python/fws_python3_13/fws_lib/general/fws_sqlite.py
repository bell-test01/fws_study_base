"""
Summary:
    SQLite データベース操作モジュール。
Description:
    SQLite の接続管理、トランザクション制御、および基本CRUD処理を行います。
Attachment:
    なし
Version:
    2.5.0.1
"""
#region imports
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Self
#endregion

#region Type
# SQLiteが直接扱える値の型 (None, int/bool, float, str, bytes)
type SqliteValue = int | float | str | bytes | None
"""
Summary:
    SQLiteが直接扱える値の型
Description:
    SQLiteが直接扱える値の型を定義します。
    None, int, float, str, bytes
"""

# パラメータ全体の型 (タプル・リストなどのSequence、または名前付き辞書Mapping)
type SqliteParams = Sequence[SqliteValue] | Mapping[str, SqliteValue]
"""
Summary:
    SQLiteのパラメータ全体の型
Description:
    SQLiteのパラメータ全体の型を定義します。
    タプル・リストなどのSequence、または名前付き辞書Mapping
"""
#endregion

#region classes
class FwsSqlite:
    """
    Summary:
        SQLiteデータベースの操作を提供するクラス。
    Description:
        SQLite接続の生成・アタッチ・トランザクション制御・各種クエリ実行および安全なクローズ処理を提供します。
    Example:
        with FwsSqlite(":memory:") as fws_sqlite_obj:
            fws_sqlite_obj.execute_non_query("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
            fws_sqlite_obj.execute_non_query("INSERT INTO items (name) VALUES (?)", ("apple",))
            row = fws_sqlite_obj.execute_fetch_one("SELECT name FROM items WHERE id = ?", (1,))
            row["name"]
        # -> 'apple'
    """

    #region Constructor
    def __init__(
        self,
        main_db_path: str | Path,
        attache_db_paths: dict[str, str | Path] | None = None,
        timeout: float = 10.0,
        enable_wal: bool = False,
    ) -> None:
        """
        Summary:
            FwsSqliteのコンストラクタ。
        Description:
            メインDBへのコネクションを作成し、必要に応じてアタッチDBを接続します。
        Args:
            main_db_path: str | Path - メインDBのパス（インメモリDBは ":memory:"）。
            attache_db_paths: dict[str, str | Path] | None - アタッチDBのエイリアス名とDBパスの辞書。
            timeout: float - ロック解除待ちのタイムアウト秒数（デフォルト: 10.0）。
            enable_wal: bool - Trueの場合、WALモードを有効にする（インメモリDBでは無視、デフォルト: False）。
        Returns:
            None - 戻り値なし。
        Example:
            fws_sqlite_obj = FwsSqlite(":memory:", enable_wal=False)
        """
        self._enable_wal: bool = enable_wal
        """bool - WALモード有効化フラグ"""
        self._connection_obj: sqlite3.Connection | None = self._create_connection(
            str(main_db_path),
            timeout,
        )
        """sqlite3.Connection | None - SQLiteコネクションオブジェクト"""

        if attache_db_paths is not None:
            self._attach_database(attache_db_paths)

    def _create_connection(self, db_path: str, timeout: float) -> sqlite3.Connection:
        """
        Summary:
            コネクションを作成し返却します。
        Description:
            ファイルDBの場合は親ディレクトリを自動作成した上で接続し、row_factoryにsqlite3.Rowを設定します。
            enable_walが有効かつインメモリDBでない場合はWALモードを有効化します。
        Args:
            db_path: str - メインDBのファイルパス。
            timeout: float - ロック解除待ちのタイムアウト秒数。
        Returns:
            sqlite3.Connection - 作成されたコネクションオブジェクト。
        """
        # インメモリDBはディレクトリ作成不可・WAL非対応のため、ファイルDBのみ前処理とWAL有効化を行う
        if db_path != ":memory:":
            Path(db_path).resolve().parent.mkdir(parents=True, exist_ok=True)

        conn: sqlite3.Connection = sqlite3.connect(db_path, timeout=timeout)
        # 列名での辞書ライクなアクセスを可能にするため Row ファクトリを設定
        conn.row_factory = sqlite3.Row

        if self._enable_wal and db_path != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL")

        return conn

    def _attach_database(self, attache_db_paths: dict[str, str | Path]) -> None:
        """
        Summary:
            アタッチ対象DBをアタッチします。
        Description:
            指定されたエイリアス名とDBパスの組に対して ATTACH DATABASE を実行します。
        Args:
            attache_db_paths: dict[str, str | Path] - アタッチ対象DBのエイリアス名とDBパスの辞書。
        Returns:
            None - 戻り値なし。
        """
        # 別DBファイルを別名スキーマとして同一コネクションへ統合し、DB間JOIN等を実行可能にする
        sql_text: str = "ATTACH DATABASE ? AS ?"
        for schema_name, db_path in attache_db_paths.items():
            self.execute_non_query(sql_text, (str(db_path), schema_name))
    #endregion

    #region ContextManager
    def __enter__(self) -> Self:
        """
        Summary:
            コンテキストマネージャーのエントリーポイント。
        Description:
            コンテキストマネージャーの開始時に呼び出され、selfを返却します。
        Args:
            なし
        Returns:
            Self - 自身のインスタンス。
        Example:
            with FwsSqlite(":memory:") as fws_sqlite_obj:
                isinstance(fws_sqlite_obj, FwsSqlite)
            # -> True
        """
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        """
        Summary:
            コンテキストマネージャーのエンドポイント。
        Description:
            終了時に正常終了ならコミット、例外発生時ならロールバックを行い、
            finally節で確実にDBコネクションをクローズします。
        Args:
            exc_type: type[BaseException] | None - 発生した例外の型。
            exc_val: BaseException | None - 発生した例外インスタンス。
            exc_tb: Any - 例外トレースバック。
        Returns:
            None - 戻り値なし。
        Example:
            with FwsSqlite(":memory:") as fws_sqlite_obj:
                fws_sqlite_obj.execute_non_query("CREATE TABLE items (id INTEGER)")
            # -> None (ブロック終了時に自動コミットおよびクローズ)
        """
        # 正常終了時のみコミット・例外時はロールバックし、成否に関わらずコネクションを解放
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()
        finally:
            self.close()
    #endregion

    #region Public Methods
    def commit(self) -> None:
        """
        Summary:
            現在のトランザクションをコミットします。
        Description:
            コネクションが有効な場合のみコミットを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_sqlite_obj.commit()
            # -> None (トランザクションを確定)
        """
        if self._connection_obj is not None:
            self._connection_obj.commit()

    def rollback(self) -> None:
        """
        Summary:
            現在のトランザクションをロールバックします。
        Description:
            コネクションが有効な場合のみロールバックを実行します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_sqlite_obj.rollback()
            # -> None (未確定の変更を取り消し)
        """
        if self._connection_obj is not None:
            self._connection_obj.rollback()

    def close(self) -> None:
        """
        Summary:
            データベース接続をクローズします。
        Description:
            コネクションが開いている場合のみクローズし、参照をNoneにリセットして二重クローズを防止します。
        Args:
            なし
        Returns:
            None - 戻り値なし。
        Example:
            fws_sqlite_obj.close()
            # -> None (データベース接続を解放)
        """
        if self._connection_obj is not None:
            self._connection_obj.close()
            # 参照を破棄して二重クローズおよびクローズ済み操作を検知できるようにする
            self._connection_obj = None

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """
        Summary:
            ブロック単位のトランザクション制御を行うコンテキストマネージャーです。
        Description:
            正常終了時は自動コミットし、例外送出時は自動ロールバックした上で例外を再送出します。
        Args:
            なし
        Returns:
            Iterator[sqlite3.Connection] - トランザクション対象のコネクションイテレータ。
        Example:
            with fws_sqlite_obj.transaction():
                fws_sqlite_obj.execute_non_query("INSERT INTO items (name) VALUES (?)", ("banana",))
            # -> None (正常終了時に自動コミット)
        """
        conn: sqlite3.Connection = self._get_connection()
        # ブロック単位でアトミック性を保証し、例外時はロールバック後に呼び出し元へ再送出
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def execute_non_query(
        self,
        sql_text: str,
        params: SqliteParams | None = None,
    ) -> int:
        """
        Summary:
            SQL(insert, update, delete, create, attach等)を実行し、影響を受けた行数を返却します。
        Description:
            単一の非クエリSQL文を実行します。
        Args:
            sql_text: str - 実行するSQL文。
            params: SqliteParams | None - SQL文のパラメータ（デフォルト: None）。
        Returns:
            int - 影響を受けた行数。
        Example:
            fws_sqlite_obj.execute_non_query(
                "INSERT INTO items (name) VALUES (?)",
                ("apple",),
            )
            # -> 1
        """
        target_params: SqliteParams = params if params is not None else ()
        return self._get_connection().execute(sql_text, target_params).rowcount

    def execute_many(
        self,
        sql_text: str,
        param_list: Iterable[SqliteParams],
    ) -> int:
        """
        Summary:
            複数のパラメータセットに対して同じSQL文を一括実行します。
        Description:
            executemany を用いて一括更新・一括挿入を実行し、影響を受けた行数を返却します。
        Args:
            sql_text: str - 実行するSQL文。
            param_list: Iterable[SqliteParams] - 各実行回に対応するパラメータのイテラブル。
        Returns:
            int - 影響を受けた行数。
        Example:
            fws_sqlite_obj.execute_many(
                "INSERT INTO items (name) VALUES (?)",
                [("apple",), ("banana",)],
            )
            # -> 2
        """
        return self._get_connection().executemany(sql_text, param_list).rowcount

    def execute_fetch_one(
        self,
        sql_text: str,
        params: SqliteParams | None = None,
    ) -> sqlite3.Row | None:
        """
        Summary:
            SQLを実行し、先頭1行を返却します。
        Description:
            SELECT文を実行して先頭1行の sqlite3.Row を取得します。該当行がない場合は None を返却します。
        Args:
            sql_text: str - 実行するSQL文。
            params: SqliteParams | None - SQL文のパラメータ（デフォルト: None）。
        Returns:
            sqlite3.Row | None - 先頭1行のRowオブジェクト。該当行がない場合は None。
        Example:
            row = fws_sqlite_obj.execute_fetch_one(
                "SELECT id, name FROM items WHERE id = ?",
                (1,),
            )
            dict(row) if row else None
            # -> {'id': 1, 'name': 'apple'}
        """
        target_params: SqliteParams = params if params is not None else ()
        return self._get_connection().execute(sql_text, target_params).fetchone()

    def execute_scalar(
        self,
        sql_text: str,
        params: SqliteParams | None = None,
        default: Any = None,
    ) -> Any:
        """
        Summary:
            SQLを実行し、結果の1列目の1行目を返却します。
        Description:
            先頭1行・1列目の値を返却します。該当行が存在しない場合は default を安全に返却します。
        Args:
            sql_text: str - 実行するSQL文。
            params: SqliteParams | None - SQL文のパラメータ（デフォルト: None）。
            default: Any - 該当行が存在しない場合に返却する既定値（デフォルト: None）。
        Returns:
            Any - 結果の1列目の1行目の値。該当行がない場合は default。
        Example:
            fws_sqlite_obj.execute_scalar("SELECT COUNT(*) FROM items", default=0)
            # -> 2
        """
        row: sqlite3.Row | None = self.execute_fetch_one(sql_text, params)
        if row is None:
            return default
        return row[0]

    def execute_fetch_all(
        self,
        sql_text: str,
        params: SqliteParams | None = None,
    ) -> list[sqlite3.Row]:
        """
        Summary:
            SQLを実行し、結果の全行を返却します。
        Description:
            SELECT文を実行し、すべての結果を sqlite3.Row のリストとして返却します。
        Args:
            sql_text: str - 実行するSQL文。
            params: SqliteParams | None - SQL文のパラメータ（デフォルト: None）。
        Returns:
            list[sqlite3.Row] - 取得結果のRowリスト。該当行がない場合は空リスト。
        Example:
            rows = fws_sqlite_obj.execute_fetch_all("SELECT name FROM items ORDER BY id")
            [row["name"] for row in rows]
            # -> ['apple', 'banana']
        """
        target_params: SqliteParams = params if params is not None else ()
        return self._get_connection().execute(sql_text, target_params).fetchall()

    def execute_script(self, sql_text: str) -> None:
        """
        Summary:
            SQLスクリプトを実行します。
        Description:
            複数のSQL文を含むスクリプトを一括実行します。
        Args:
            sql_text: str - 実行するSQLスクリプト。
        Returns:
            None - 戻り値なし。
        Example:
            fws_sqlite_obj.execute_script(
                "CREATE TABLE logs (id INTEGER PRIMARY KEY, msg TEXT);"
                "INSERT INTO logs (msg) VALUES ('init');"
            )
            # -> None
        """
        self._get_connection().executescript(sql_text)
    #endregion

    #region Private Methods
    def _get_connection(self) -> sqlite3.Connection:
        """
        Summary:
            有効なSQLiteコネクションを取得します。
        Description:
            クローズ済み状態で操作が行われた場合は sqlite3.ProgrammingError を送出します。
        Args:
            なし
        Returns:
            sqlite3.Connection - 有効なコネクションオブジェクト。
        """
        if self._connection_obj is None:
            raise sqlite3.ProgrammingError("Cannot operate on a closed database.")
        return self._connection_obj
    #endregion
#endregion
