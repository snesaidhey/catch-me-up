"""Ask the latest digest a question, the way the chat bot does. It matches words and reads saved results. No AI.

  python3 ask.py "what's waiting on us?"
  python3 ask.py "who should we chase?"
  python3 ask.py "anything from Tarnwick?"
"""
import json
import os
import sys

from digest.store import Store
from run import ROOT, db_name, path


def answer(q, at, items):
    q = q.lower()
    # Longest name first, so "Northern Example" wins over "Northern"
    named = next((p for p in sorted({x["partner"] for x in items}, key=len, reverse=True)
                  if p.lower() in q or p.lower().split()[0] in q.replace("?", " ").replace("'", " ").split()), None)
    if named:
        hits, head = [x for x in items if x["partner"] == named], f"{named}:"
    elif any(w in q for w in ("chase", "quiet", "follow up", "no reply")):
        hits, head = [x for x in items if x["section"] == "quiet"], "No reply yet:"
    elif any(w in q for w in ("waiting", "owe", "reply", "overdue")):
        hits, head = [x for x in items if x["section"] == "waiting"], "Waiting on us:"
    elif any(w in q for w in ("new", "happened", "moved")):
        hits, head = [x for x in items if x["section"] == "new"], "New since the last digest:"
    else:
        return "Ask what's waiting on us, who to chase, what's new, or name a partner."
    if not hits:
        return f"Nothing there, as of {at[:16].replace('T', ' ')}."
    return f"{head} (as of {at[:16].replace('T', ' ')})\n" + "\n".join(f"- {x['partner']}: {x['title']}. {x['why']}" for x in hits)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    db = os.path.join(path(cfg["output_folder"]), db_name(cfg))
    if not os.path.exists(db):
        sys.exit("No digest yet. Run python3 run.py first.")
    at, items = Store(db).latest()
    print(answer(" ".join(sys.argv[1:]), at, items) if at else "No digest yet. Run python3 run.py first.")
