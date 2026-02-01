import sqlite3
from .adapter import SQLiteAdapter


class SchemaManager:
    def ensure_table(self, src: SQLiteAdapter, dst: SQLiteAdapter, table: str):
        if table in dst.tables():
            return

        create_sql = src.table_sql(table)
        if not create_sql:
            raise ValueError(f"ไม่พบโครงสร้างตาราง '{table}' ในฐานข้อมูลต้นทาง")

        try:
            dst.execute(create_sql)
            dst.commit()
        except sqlite3.OperationalError as e:
            if "already exists" in str(e).lower():
                pass
            else:
                raise

    def ensure_columns(self, src: SQLiteAdapter, dst: SQLiteAdapter, table: str):
        try:
            dst_cols = {c[1]: c for c in dst.columns(table)}
        except sqlite3.OperationalError:
            dst_cols = {}

        src_cols = src.columns(table)

        for col in src_cols:
            cid, name, col_type, notnull, default, pk = col

            if name in dst_cols:
                continue

            sql = f'ALTER TABLE "{table}" ADD COLUMN "{name}" {col_type}'

            if notnull:
                if default is None:
                    # SQLite ไม่อนุญาต NOT NULL + no default ถ้ามีข้อมูลอยู่
                    # ทางเลือกปลอดภัย: ใส่ DEFAULT NULL ก่อน
                    sql += " DEFAULT NULL"
                else:
                    sql += " NOT NULL"
                    if isinstance(default, str):
                        escaped = default.replace("'", "''")
                        sql += f" DEFAULT '{escaped}'"
                    elif default is not None:
                        sql += f" DEFAULT {default}"

            elif default is not None:
                if isinstance(default, str):
                    escaped = default.replace("'", "''")
                    sql += f" DEFAULT '{escaped}'"
                else:
                    sql += f" DEFAULT {default}"

            try:
                dst.execute(sql)
                dst.commit()
            except sqlite3.OperationalError as e:
                raise RuntimeError(f"ไม่สามารถเพิ่มคอลัมน์ '{name}' ใน '{table}': {e}")