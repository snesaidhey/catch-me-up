"""What the digest remembers between mornings. The working tool uses a cloud database; this uses one SQLite file."""
import json
import sqlite3

TABLES = """
create table if not exists runs(day text primary key, first_run text, last_run text, waiting int, problems text);
create table if not exists items(day text, position int, section text, partner text, title text, turn text, label text,
                                 days int, why text);
create table if not exists open_threads(id text primary key, source text, body text);
create table if not exists task_snapshots(day text, id text, body text, primary key(day, id));
create table if not exists judgements(run_at text, item text, partner text, title text, turn text, rule text, kind text, reason text);
"""


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript(TABLES)

    def run_days(self):
        return dict(self.db.execute("select day, first_run from runs"))

    def open_threads(self, source):
        return [json.loads(b) for (b,) in self.db.execute("select body from open_threads where source=?", (source,))]

    def tasks_before(self, day):
        """Every CRM task as it stood at the last earlier morning, or {} if there was none."""
        d = self.db.execute("select max(day) from task_snapshots where day<?", (day,)).fetchone()[0]
        return {i: json.loads(b) for i, b in self.db.execute("select id, body from task_snapshots where day=?", (d,))} if d else {}

    def save(self, digest, open_mail, open_tickets, tasks):
        day, at = digest["day"], digest["now"]
        with self.db:  # all or nothing
            self.db.execute("insert into runs values(?,?,?,?,?) on conflict(day) do update set last_run=excluded.last_run, "
                            "waiting=excluded.waiting, problems=excluded.problems",
                            (day, at, at, len(digest["waiting"]), "; ".join(digest["problems"])))
            self.db.execute("delete from items where day=?", (day,))
            n = 0
            for section in ("waiting", "new", "quiet"):
                for x in digest[section]:
                    n += 1
                    self.db.execute("insert into items values(?,?,?,?,?,?,?,?,?)", (day, n, section, x["partner"], x["title"],
                                    x["turn"], x["label"], x["days"], x["why"]))
            for source, rows in (("mail", open_mail), ("desk", open_tickets)):
                if rows is None:  # that source was not read: keep what we had
                    continue
                self.db.execute("delete from open_threads where source=?", (source,))
                self.db.executemany("insert or replace into open_threads values(?,?,?)",
                                    [(f"{source}:{r['id']}", source, json.dumps(r)) for r in rows])
            if tasks is not None:  # the first run of the day is the one tomorrow compares with
                self.db.executemany("insert or ignore into task_snapshots values(?,?,?)",
                                    [(day, t["id"], json.dumps(t)) for t in tasks])
            self.db.executemany("insert into judgements values(?,?,?,?,?,?,?,?)",
                                [(at, x["key"], x["partner"], x["title"], x["turn"], x["rule"], x["kind"], x["reason"])
                                 for x in digest["all"]])

    def latest(self):
        row = self.db.execute("select day, last_run from runs order by day desc limit 1").fetchone()
        if not row:
            return None, []
        cols = ("section", "partner", "title", "turn", "label", "days", "why")
        got = self.db.execute(f"select {','.join(cols)} from items where day=? order by position", (row[0],))
        return row[1], [dict(zip(cols, r)) for r in got]
