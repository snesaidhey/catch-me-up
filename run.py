"""Build the digest.

  python3 run.py                 the sample: two mornings in a row, on invented data
  python3 run.py --config FILE   a real run with your own connector
"""
import argparse
import datetime as dt
import importlib
import json
import os
import sys

from digest import rules as R
from digest.build import People, build
from digest.page import page
from digest.store import Store

ROOT = os.path.dirname(os.path.abspath(__file__))
SAMPLE_MORNINGS = ["2026-03-10T09:05:00+00:00", "2026-03-11T09:05:00+00:00"]
NAMES = {"mail": "shared mailbox", "desk": "support desk", "crm": "CRM"}


def path(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def db_name(cfg):
    """The sample has its own memory, so invented rows never mix with real ones."""
    return "sample.db" if cfg["connector"] == "sample" else "digest.db"


def read(fn, name, since, until):
    """Two tries, then carry on without that source. The page says it was not read."""
    for attempt in (1, 2):
        try:
            return fn(since, until)
        except Exception as e:
            if attempt == 2:
                print(f"  could not read the {name}: {e}")
    return None


def card(d, url):
    names = list(dict.fromkeys(x["partner"] for x in d["waiting"]))
    if not names:
        text = "Good morning. Nothing is waiting on us today."
    else:
        listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        text = f"Good morning. {listed} {'is' if len(names) == 1 else 'are'} waiting on a reply from us."
    if d["problems"]:
        text += " Not everything was checked this morning."
    return text + (f"\n{url}" if url else "")


def morning(cfg, connector, store, now, out, sample=False):
    print(f"\n{now.strftime('%A')} {now.day} {now.strftime('%B')}, {now.strftime('%H:%M')}")
    since = now - dt.timedelta(days=R.LOOK_BACK_DAYS if store.run_days() else R.FIRST_RUN_DAYS)
    print("  1. Read")
    sources = {k: read(getattr(connector, f), NAMES[k], since, now)
               for k, f in (("mail", "read_mail"), ("desk", "read_tickets"), ("crm", "read_tasks"))}
    for k, v in sources.items():
        if v is not None:
            print(f"     {NAMES[k]}: {len(v)}")
    if sources["mail"] is None and sources["desk"] is None:
        sys.exit("Neither the mailbox nor the support desk could be read, so no digest was built.")
    print("  2. Decide")
    people = People(cfg, path(cfg["partners_file"]))
    d = build(sources, cfg, people, store, now, connector.ask_model, say=lambda t: print("     " + t))
    print(f"     {len(d['waiting'])} waiting on us, {len(d['new'])} new, {len(d['quiet'])} with no reply yet")
    print("  3. Save")
    print(f"     results, open threads and every decision are in {db_name(cfg)}")
    with open(os.path.join(out, "digest.html"), "w", encoding="utf-8") as f:
        f.write(page(d, sample))
    print("  4. Deliver")
    print(f"     page: {os.path.join(out, 'digest.html')}")
    return d


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--config", default=os.path.join(ROOT, "config.json"))
    with open(a.parse_args().config, encoding="utf-8") as f:
        cfg = json.load(f)
    connector = importlib.import_module("connectors." + cfg["connector"])
    out = path(cfg["output_folder"])
    os.makedirs(out, exist_ok=True)
    db = os.path.join(out, db_name(cfg))
    if cfg["connector"] == "sample":
        if os.path.exists(db):  # the sample always starts from a clean memory
            os.remove(db)
        store = Store(db)
        for m in SAMPLE_MORNINGS:
            d = morning(cfg, connector, store, dt.datetime.fromisoformat(m), out, sample=True)
    else:
        store = Store(db)
        d = morning(cfg, connector, store, dt.datetime.now(dt.datetime.fromisoformat("2000-01-01T00:00:00" + cfg["utc_offset"]).tzinfo), out)
    store.db.close()
    connector.send_card(card(d, cfg["page_url"]))


if __name__ == "__main__":
    main()
