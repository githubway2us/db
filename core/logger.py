class MigrationLogger:
    def __init__(self, file="migration.log"):
        self.file = open(file, "a", encoding="utf-8")

    def info(self, msg):
        self.file.write(f"[INFO] {msg}\n")
        self.file.flush()

    def success(self, table):
        self.file.write(f"[OK] {table}\n")
        self.file.flush()

    def error(self, table, err):
        self.file.write(f"[ERROR] {table} : {err}\n")
        self.file.flush()

    def close(self):
        if not self.file.closed:
            self.file.close()