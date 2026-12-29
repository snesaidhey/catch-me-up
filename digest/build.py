"""Turns three sources into one list, then decides whose turn each item is."""
import csv
import datetime as dt
import re

from . import rules as R
from .judge import OURS, judge


# ---------------- small helpers ----------------
def when(s):
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError(f"time without a UTC offset: {s}")
    return t


def day_name(t):
    return f"{t.strftime('%B')} {t.day}"


def domain(email):
    return (email or "").lower().split("@")[-1].strip(" >")


def clean(subject):
    s = re.sub(r"^((re|fw|fwd)\s*:\s*|\[external\]\s*)+", "", subject or "", flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"\[#[\w-]+\]", "", s)).strip()


def ticket_numbers(subject):
    """Ticket numbers quoted in an email subject, written like [#T-1234]."""
    return re.findall(r"\[#([\w-]+)\]", subject or "")


def same_subject(a, b):
    a, b = (set(re.findall(r"[a-z0-9]{3,}", clean(x).lower())) for x in (a, b))
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= 0.6


class People:
    """Who is us, and which partner an address or company name belongs to."""

    def __init__(self, cfg, partners_path):
        self.ours_domains = [d.lower() for d in cfg["our_domains"]]
        self.domains, self.names = {}, []
        with open(partners_path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["type"] == "domain":
                    self.domains[r["match"].lower()] = r["partner"]
                else:
                    self.names.append((r["match"].lower(), r["partner"]))

    @staticmethod
    def _under(d, parent):
        return d == parent or d.endswith("." + parent)

    def ours(self, email):
        return any(self._under(domain(email), o) for o in self.ours_domains)

    def partner(self, email="", company=""):
        d = domain(email)
        hit = max((k for k in self.domains if self._under(d, k)), key=len, default=None)
        if hit:
            return self.domains[hit]
        return next((p for k, p in self.names if (company or "").lower().startswith(k)), "")


def starting_point(run_days, now):
    """"New" is measured from 9 AM on the last earlier day the digest ran, so two runs on one day share a starting
    point and a skipped day is covered. With no earlier run: 9 AM on the previous working day."""
    earlier = sorted(d for d in run_days if d < now.date().isoformat())
    if earlier:
        day = dt.date.fromisoformat(earlier[-1])
        return min(dt.datetime.combine(day, dt.time(R.START_HOUR), now.tzinfo), when(run_days[earlier[-1]]))
    back = {0: 3, 6: 2}.get(now.weekday(), 1)  # Monday looks back to Friday
    return dt.datetime.combine(now.date() - dt.timedelta(days=back), dt.time(R.START_HOUR), now.tzinfo)


# ---------------- step 1: every message in one shape ----------------
def message(m, people, source):
    everyone = list(m.get("to") or []) + list(m.get("cc") or [])
    ours = people.ours(m["from"])
    outside = [a for a in everyone if not people.ours(a)]
    return {"id": m["id"], "at": m["at"], "from": m["from"], "name": m.get("name") or m["from"].split("@")[0],
            "text": re.sub(r"\s+", " ", m.get("text") or "").strip(), "source": source, "ours": ours,
            "internal": ours and not outside,                     # our side only: a note, not a reply
            "to_us": any(people.ours(a) for a in m.get("to") or []),
            "form": m.get("channel") == "web_form",
            "parties": [m["from"]] + everyone}


def is_noise(m, subject=""):
    local = m["from"].split("@")[0]
    return bool(R.NOISE_SUBJECT.match(clean(subject)) or R.MACHINE_SENDER.match(local) or R.AUTO_TEXT.search((m.get("text") or "")[:200]))


# ---------------- step 2: emails into conversations, then conversations onto their ticket ----------------
def conversations(mail, people):
    """Emails that share a thread, a subject or a quoted ticket number are one conversation."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x

    kept = [m for m in mail if not is_noise(m, m.get("subject"))]
    for m in kept:
        keys = ["s:" + clean(m.get("subject")).lower()] + ["t:" + n for n in ticket_numbers(m.get("subject"))]
        keys += ["h:" + m["thread"]] if m.get("thread") else []
        for k in keys[1:]:
            parent[find(k)] = find(keys[0])
    groups = {}
    for m in kept:
        groups.setdefault(find("s:" + clean(m.get("subject")).lower()), []).append(m)
    out = []
    for key, ms in groups.items():
        ms.sort(key=lambda m: when(m["at"]))
        out.append({"key": "mail:" + key[2:], "title": clean(ms[0].get("subject")), "raw_mail": ms, "raw_ticket": None,
                    "numbers": sorted({n for m in ms for n in ticket_numbers(m.get("subject"))}), "status": "", "number": "",
                    "business": True, "created": ms[0]["at"], "contact": "",
                    "messages": [message(m, people, "mail") for m in ms]})
    return out


def one_list(mail, tickets, people):
    """The step that makes three sources one list. An email that quotes a ticket number joins that ticket, so its
    messages and the ticket's sit on one timeline. That gives two rules for free: the request counts once, and a reply
    on the desk counts even when the shared mailbox never saw it."""
    items = conversations(mail, people)
    for t in tickets:
        if R.NOISE_SUBJECT.match(clean(t["subject"])):
            continue
        msgs = [message(m, people, "desk") for m in t["messages"] if not is_noise(m)]
        home = next((x for x in items if not x["raw_ticket"] and t["number"] in x["numbers"]
                     and same_subject(x["title"], t["subject"])), None)
        if not home:
            home = {"title": clean(t["subject"]), "raw_mail": [], "numbers": [], "messages": [],
                    "business": bool(R.BUSINESS_TICKET.search(t["subject"]))}
            items.append(home)
        home.update(key="desk:" + t["id"], raw_ticket=t, status=t["status"], number=t["number"], created=t["created"],
                    contact=t.get("contact", ""))
        home["messages"] = sorted(home["messages"] + msgs, key=lambda m: when(m["at"]))
    for x in items:
        ext = [a for m in x["messages"] for a in m["parties"] if not people.ours(a)] + [x["contact"]]
        x["partner"] = next((p for p in map(people.partner, ext) if p), "")
        real = [m for m in x["messages"] if not m["internal"]]
        x["last"] = real[-1] if real else None
    return [x for x in items if x["partner"] and x["last"]]


# ---------------- step 3: whose turn is it ----------------
def decide(x, now, since, judge_it):
    """Adds turn (us, them, none), rule, kind, reason, days, section and the sentence shown when the row is clicked."""
    last, who = x["last"], x["last"]["name"]
    at = when(last["at"]).astimezone(now.tzinfo)
    x.update(days=(now - at).days, kind="", reason="", label="", group="")
    fresh = any(when(m["at"]) >= since for m in x["messages"] if not m["internal"]) or when(x["created"]) >= since
    in_mail, on_desk = bool(x["raw_mail"]), bool(x["raw_ticket"])

    def set_(turn, rule, why, section=None, **more):
        x.update(turn=turn, rule=rule, why=why, section=section or ("new" if fresh else ""), **more)

    if not x["business"]:
        return set_("none", "support", f"A product support ticket from {x['partner']}. The support team is handling it.")
    if x["status"].lower() in ("closed", "resolved") and (last["ours"] or not (fresh or x["was_open"])):
        return set_("none", "done", "The ticket is closed and nobody has written since.")

    if last["ours"]:
        mail_only = [m for m in x["messages"] if m["source"] == "mail" and not m["internal"]]
        if on_desk and mail_only and not mail_only[-1]["ours"] and last["source"] == "desk":
            return set_("them", "desk", f"The mailbox shows {mail_only[-1]['name']} writing last. {who} answered on "
                        f"ticket {x['number']} on {day_name(at)}, without copying the mailbox.")
        why = f"{who} wrote last on {day_name(at)} and {x['partner']} has not replied."
        if x["days"] > R.REVIVE_DAYS:
            return set_("them", "revive", why, "quiet", group="Close or revive")
        if x["days"] > R.CHASE_DAYS:
            return set_("them", "chase", why, "quiet", group="Chase or close")
        if x["days"] >= R.TOO_SOON_DAYS:
            return set_("them", "soon", why, "quiet", group="Too soon to chase")
        return set_("them", "ours", why)

    if last["form"]:
        v = {"kind": "form", "reason": ""}
    elif not last["to_us"]:
        return set_("them", "colleague", f"{who} wrote to people at {x['partner']} and copied us. The question is for them.")
    else:
        v = judge_it(x)
    x.update(kind=v["kind"], reason=v["reason"])
    if v["kind"] == "invite":
        return set_("none", "clear", f"{who} wrote last, but an invite needs no written answer.")
    if v["kind"] == "thanks":
        return set_("none", "clear", f"{who} wrote last, to acknowledge our message. Nothing is asked of us.")
    if v["kind"] == "hold":
        back = x["days"] >= R.CHASE_DAYS
        return set_("them", "parked", f"{who} asked us to wait on {day_name(at)}." +
                    (" Two weeks have passed, so ask whether anything has changed." if back else ""),
                    "quiet" if back else None, group="Check back")

    label, words = R.KINDS[v["kind"]]
    why = v["reason"] or f"{who} {words} on {day_name(at)}. No reply has reached them since."
    notes = [m for m in x["messages"] if m["internal"] and when(m["at"]) > at]
    mirrored = {m["source"] for m in x["messages"] if not m["ours"]} == {"mail", "desk"}
    rule = {"chased": "chased", "form": "form", "schedule": "slots"}.get(v["kind"], "owed")
    if notes:
        rule, why = "internal", why + f" {notes[-1]['name']} wrote on {day_name(when(notes[-1]['at']))}, but only to colleagues."
    elif mirrored:
        rule, why = "once", why + f" It came by email and on ticket {x['number']}."
    set_("us", rule, why, "waiting", label=label)


# ---------------- CRM tasks ----------------
TRACKED = {"task_status": "task status", "lead_status": "lead status", "stage": "stage", "owner": "owner"}


def crm_rows(tasks, before, people, now, since):
    """New tasks this week, and older ones that really changed. A moved due date is counted, not listed."""
    rows, moved = [], 0
    for t in tasks:
        p = people.partner(t.get("contact_email"), t.get("company"))
        if not p:
            continue
        made, old = when(t["created"]), before.get(t["id"])
        row = {"key": "crm:" + t["id"], "partner": p, "turn": "none", "rule": "task", "kind": "", "reason": "", "label": "",
               "group": "", "section": "new", "sources": "CRM", "days": (now - made).days, "sort": made, "url": t.get("url", ""),
               "right": day_name(made.astimezone(now.tzinfo))}
        changes = [f"{n} from {old.get(k) or 'blank'} to {t.get(k) or 'blank'}" for k, n in TRACKED.items()
                   if old and old.get(k) != t.get(k)]
        if (now.date() - made.astimezone(now.tzinfo).date()).days <= R.NEW_TASK_DAYS:
            row.update(title=f"{t['contact']} asked about {t['product']}", is_new=made >= since,
                       why=f"A CRM task owned by {t['owner']}, {t['task_status'].lower()}. It shows work, not an unanswered message.")
        elif changes:
            row.update(title=f"{t['contact']}, {t['product']}: {'; '.join(changes)}", is_new=False, sort=now, right="Changed",
                       why=f"This older task changed since the last digest. {t['owner']} owns it.")
        else:
            moved += bool(old and old.get("due") != t.get("due"))
            continue
        rows.append(row)
    return rows, moved


# ---------------- the whole morning ----------------
def build(sources, cfg, people, store, now, ask_model=None, say=lambda *_: None):
    """sources: {"mail": [...] or None, "desk": ..., "crm": ...}. None means that source could not be read."""
    today, problems = now.date().isoformat(), []
    since = starting_point(store.run_days(), now)
    for k, name in (("mail", "The mailbox"), ("desk", "The support desk"), ("crm", "The CRM")):
        if sources[k] is None:
            problems.append(f"{name} was not read")

    def with_open(kind, fetched):  # open threads from earlier mornings, updated with whatever is new
        kept = {r["id"]: r for r in store.open_threads(kind)}
        kept.update({r["id"]: r for r in fetched or []})
        return list(kept.values())

    was_open = {r["id"] for r in store.open_threads("desk")}
    mail, tickets = with_open("mail", sources["mail"]), with_open("desk", sources["desk"])
    items = one_list(mail, tickets, people)
    say(f"{len(mail)} emails and {len(tickets)} tickets became {len(items)} items")
    for x in items:
        x["was_open"] = (x["raw_ticket"] or {}).get("id") in was_open  # a reply after closing stays until answered
        decide(x, now, since, lambda i: judge(i, cfg["judge"], ask_model, problems))
        ids = {"mail": bool(x["raw_mail"]), "desk": bool(x["raw_ticket"])}
        x["sources"] = {(1, 0): "Mailbox", (0, 1): "Support desk", (1, 1): "Mailbox and desk"}[(ids["mail"], ids["desk"])]
        x["sort"], x["is_new"] = when(x["last"]["at"]), when(x["created"]) >= since
        x["url"] = (x["raw_ticket"] or {}).get("url") or x["raw_mail"][-1:] and x["raw_mail"][-1].get("url") or ""
        x["right"] = (f"{x['days'] or 'Under a'} day{'s' * (x['days'] > 1)}" if x["section"] in ("waiting", "quiet")
                      else day_name(when(x["last"]["at"]).astimezone(now.tzinfo)))
    rows, moved = crm_rows(sources["crm"] or [], store.tasks_before(today), people, now, since)
    everything = items + rows
    order = ["Chase or close", "Close or revive", "Check back", "Too soon to chase"]
    digest = {
        "day": today, "now": now.isoformat(), "since": since.isoformat(), "problems": problems, "due_only": moved, "all": everything,
        "waiting": sorted((x for x in items if x["section"] == "waiting"), key=lambda x: x["sort"]),
        "new": sorted((x for x in everything if x["section"] == "new"), key=lambda x: x["sort"], reverse=True),
        "quiet": sorted((x for x in items if x["section"] == "quiet"), key=lambda x: (order.index(x["group"]), x["sort"])),
    }
    # Carry forward everything still open, whatever its age. It leaves only when the conversation itself moves on.
    still = [x for x in items if x["turn"] == "us" or x["rule"] in ("parked", "soon", "chase", "revive", "ours", "desk")]
    store.save(digest,
               None if sources["mail"] is None else [m for x in still for m in x["raw_mail"]],
               None if sources["desk"] is None else [x["raw_ticket"] for x in still if x["raw_ticket"]],
               sources["crm"])
    return digest
