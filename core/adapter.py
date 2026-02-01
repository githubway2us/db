import sqlite3


class SQLiteAdapter:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.cur = self.conn.cursor()

    def tables(self):
        self.cur.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        return [r[0] for r in self.cur.fetchall()]

    def table_sql(self, table):
        self.cur.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
            (table,)
        )
        r = self.cur.fetchone()
        return r[0] if r else None

    def columns(self, table):
        self.cur.execute(f"PRAGMA table_info({table})")
        return self.cur.fetchall()

    def execute(self, sql):
        self.cur.execute(sql)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()