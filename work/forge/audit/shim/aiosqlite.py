"""Minimal stand-in for aiosqlite (not installed offline): same API surface Forge uses, backed by stdlib sqlite3."""
import sqlite3
Row = sqlite3.Row
class _Cursor:
    def __init__(self, cur): self._c = cur
    async def fetchone(self): return self._c.fetchone()
    async def fetchall(self): return self._c.fetchall()
class _Awaitable:
    def __init__(self, fn): self._fn = fn
    def __await__(self): return self._run().__await__()
    async def _run(self): return self._fn()
class _Conn:
    def __init__(self, path): self._path = path; self._db = None
    @property
    def row_factory(self): return self._db.row_factory
    @row_factory.setter
    def row_factory(self, v): self._db.row_factory = v
    async def __aenter__(self): self._db = sqlite3.connect(self._path); return self
    async def __aexit__(self, *a): self._db.close()
    def execute(self, sql, params=()):
        return _Awaitable(lambda: _Cursor(self._db.execute(sql, params)))
    async def commit(self): self._db.commit()
def connect(path): return _Conn(path)
