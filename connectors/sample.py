"""Reads the invented files in sample_data/. It shows the exact shape the digest expects from a real connector."""
import json
import os
from datetime import datetime

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_data")


def _load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def _between(at, since, until):
    return since <= datetime.fromisoformat(at) <= until


def read_mail(since, until):
    return [m for m in _load("mail.json") if _between(m["at"], since, until)]


def read_tickets(since, until):
    out = []
    for t in _load("tickets.json"):
        seen = [m for m in t["messages"] if datetime.fromisoformat(m["at"]) <= until]
        if any(_between(m["at"], since, until) for m in seen):
            out.append({**t, "messages": seen})
    return out


def read_tasks(since, until):
    out = []
    for t in _load("tasks.json"):
        if datetime.fromisoformat(t["created"]) > until:
            continue
        t = dict(t)
        for c in t.pop("changes", []):  # replay the changes made by this point in time
            if datetime.fromisoformat(c["at"]) <= until:
                t[c["field"]] = c["value"]
        out.append(t)
    return out


def send_card(text):
    print("\n  The chat card would say:\n    " + text.replace("\n", "\n    "))


def ask_model(prompt):
    raise NotImplementedError("the sample has no AI model; use \"judge\": \"rules\"")
