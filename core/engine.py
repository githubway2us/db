from .adapter import SQLiteAdapter
from .schema import SchemaManager
from .logger import MigrationLogger


class MigrationEngine:
    def __init__(self, src_db, dst_db, logger: MigrationLogger):
        self.src = SQLiteAdapter(src_db)
        self.dst = SQLiteAdapter(dst_db)
        self.schema = SchemaManager()
        self.log = logger

    def migrate_table(self, table, mode="replace", dry_run=False):
        try:
            self.schema.ensure_table(self.src, self.dst, table)
            self.schema.ensure_columns(self.src, self.dst, table)

            if dry_run:
                self.log.info(f"[DRY RUN] เตรียมย้ายตาราง: {table}")
                return

            self.dst.execute("BEGIN TRANSACTION")

            if mode == "replace":
                self.dst.execute(f"DELETE FROM \"{table}\"")
                self.log.info(f"[REPLACE] ลบข้อมูลเก่าใน {table}")

            # Copy ข้อมูลจริง (คนละ connection → ต้อง fetch + insert)
            self.src.cur.execute(f'SELECT * FROM "{table}"')
            rows = self.src.cur.fetchall()

            if rows:
                columns_info = self.src.columns(table)
                column_names = [col[1] for col in columns_info]
                columns_str = ', '.join(f'"{c}"' for c in column_names)
                placeholders = ', '.join(['?'] * len(column_names))

                insert_sql = f'INSERT INTO "{table}" ({columns_str}) VALUES ({placeholders})'
                self.dst.cur.executemany(insert_sql, rows)
                self.log.info(f"ย้ายข้อมูลสำเร็จ {len(rows):,} แถว → {table}")

            self.dst.commit()
            self.log.success(table)

        except Exception as e:
            self.dst.rollback()
            self.log.error(table, str(e))
            raise

    def close(self):
        self.src.close()
        self.dst.close()
        self.log.info("ปิดการเชื่อมต่อฐานข้อมูลทั้งหมด")