"""Draws the digest as one HTML file. No libraries, no network calls. The demo and a real run use the same page."""
import base64
import datetime as dt
import html
import os
import re

from . import rules as R

E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "font.woff2"), "rb") as f:
    FONT = "data:font/woff2;base64," + base64.b64encode(f.read()).decode()
with open(os.path.join(HERE, "style.css"), encoding="utf-8") as f:
    CSS = f.read().replace("font.woff2", FONT)  # inside the page, so the page stays one file
with open(os.path.join(HERE, "..", "docs", "sign.svg"), encoding="utf-8") as f:
    SIGN = f.read().strip()

DOTS = "".join(f'<circle cx="{x}" cy="{y}" r="{2.5 if (x-32)**2 + (y-32)**2 < 380 else 1.9}"/>'
               for x in range(5, 60, 6) for y in range(5, 60, 6) if (x-32)**2 + (y-32)**2 < 780)
SUN = (f'<svg viewBox="0 0 64 64" aria-hidden="true"><g fill="#f0980f">{DOTS}<circle cx="23" cy="29" r="8.5"/><circle cx="41" cy="29" r="8.5"/></g>'
       '<g fill="#161616"><circle cx="24" cy="29" r="5"/><circle cx="42" cy="29" r="5"/></g></svg>')

QUIET = [("Chase or close", "{n} we sent over two weeks ago with no reply. Chase or close."),
         ("Close or revive", "{n} we sent over 60 days ago with no reply. Close or revive."),
         ("Check back", "{c} where the partner asked us to wait, and it has been over two weeks. Ask whether anything has changed."),
         ("Too soon to chase", "{n} we sent 3 to 14 days ago. Too soon to chase.")]


def count(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def day(x):
    return f"{x['sort'].strftime('%B')} {x['sort'].day}"


def title(x):
    ok = x["url"].startswith(("https://", "http://"))
    return f'<b><a href="{E(x["url"])}">{E(x["title"])}</a></b>' if ok else f'<b>{E(x["title"])}</b>'


def asked(x):
    """The line under a request: which ticket, what the partner wrote, and who last wrote from our side."""
    last, text = x["last"], re.sub(r"\s+", " ", x["last"]["text"]).strip()
    ours = [m["name"] for m in x["messages"] if m["ours"]]
    out = f"Ticket {x['number']}. " if x.get("number") else ""
    out += f'{last["name"]} wrote on {day(x)}: "{text[:150]}{"..." if len(text) > 150 else ""}"'
    out += f" Last from our side: {ours[-1]}." if ours else " Nobody from our side has replied."
    if x["rule"] == "internal":
        out += " That was only to colleagues, so the partner has not heard back."
    if x["rule"] == "once":
        out += " It came by email and as a ticket, counted once."
    return out


def table(rows, heads, cells):
    return (f'<table><thead><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr></thead><tbody>'
            + "".join(f'<tr>{cells(x)}</tr>\n' for x in rows) + "</tbody></table>")


def owed(x):
    t = R.tier(x["days"])
    tags = f'<span class="tag red">{t}, {count(x["days"], "day")}</span>' if t != "Owed" else ""
    return (f'<td>{E(x["partner"])}</td><td>{title(x)}<small>{E(asked(x))}</small></td>'
            f'<td class="why">{tags}<span class="tag red">{E(x["label"])}</span></td><td>{day(x)}</td>')


def plain(x):
    new = ' <span class="tag">New</span>' if x["is_new"] else ""
    return f'<td>{E(x["partner"])}</td><td>{title(x)}<small>{E(x["why"])}</small></td><td>{day(x)}{new}</td>'


def fold(rows, line):
    return f'<details><summary>{E(line)}</summary>{table(rows, ("Partner", "What", "Date"), plain)}</details>\n' if rows else ""


def page(d, sample=False):
    now, wait, new, quiet = dt.datetime.fromisoformat(d["now"]), d["waiting"], d["new"], d["quiet"]
    late = [x for x in wait if x["days"] >= R.OVERDUE_DAYS]
    critical = sum(x["days"] >= R.CRITICAL_DAYS for x in late)
    mail = [x for x in new if x["sources"].startswith("Mailbox")]
    tasks = [x for x in new if x["sources"] == "CRM"]
    support = [x for x in new if x["rule"] == "support"]
    desk = [x for x in new if x not in mail + tasks + support]
    warn = (f'<p class="warn"><b>Not everything was checked.</b> {E("; ".join(d["problems"]))}. Counts may be too low.</p>' if d["problems"] else "")
    band = ""
    if late:
        names = "; ".join(f'{E(x["partner"])}: {E(x["title"])} ({count(x["days"], "day")})' for x in late)
        band = (f'<p class="band"><b>Overdue on our side: {count(len(late), "reply") if len(late) == 1 else f"{len(late)} replies"} owed for 7 days or more, '
                f'{critical} of them critical (14 days or more).</b> {names}.</p>')
    tile = lambda name, n, note: f'<div><dt>{name}</dt><dd class="n">{n}</dd><dd class="f">{note}</dd></div>'
    counts = ('<dl class="counts">'
              + tile("Awaiting our reply", len(wait), f"{critical} critical, {len(late) - critical} overdue")
              + tile("New email conversations", sum(x["is_new"] for x in mail), f"{count(len(mail), 'conversation')} had news")
              + tile("New presales tasks", sum(x["is_new"] for x in tasks), f"{len(tasks)} new or changed this week") + "</dl>")
    waiting = table(wait, ("Partner", "What they asked for", "Why it's here", "Waiting since"), owed) if wait else "<p>Nothing is waiting on us.</p>"
    news = (fold(mail, f"{count(len(mail), 'email conversation')} with news, {sum(x['is_new'] for x in mail)} started since the last digest")
            + fold(tasks, f"{count(len(tasks), 'presales task')} created or changed in the past 7 days")
            + fold(desk, f"{count(len(desk), 'ticket')} asking for a quote, trial, demo or licence")
            + fold(support, f"{count(len(support), 'product support ticket')}, handled by the support team")) or "<p>Nothing has moved since the last digest.</p>"
    silent = ""
    for group, line in QUIET:
        rows = [x for x in quiet if x["group"] == group]
        silent += fold(rows, line.format(n=count(len(rows), "email"), c=count(len(rows), "conversation")))
    strip = ('<p class="sample"><span>This is a demo. Every company, person and message is made up.</span>'
             '<a href="https://github.com/SneSaidHey/catch-me-up">Back to GitHub</a></p>') if sample else ""
    made = f'<p class="made"><a href="https://github.com/SneSaidHey" aria-label="Sneha on GitHub">{SIGN}</a></p>' if sample else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catch Me Up</title>
<style>{CSS}</style>
</head>
<body>
{strip}<main class="page">
<header>{SUN}<div><h1>Catch Me Up</h1><p class="soft">Built {now.strftime('%A')} {now.day} {now.strftime('%B')} at {now.strftime('%H:%M')}.</p></div></header>
{warn}{band}
{counts}
<h2>Waiting on us today</h2>
{waiting}
<h2>What's new</h2>
{news}
<h2>No reply yet</h2>
{silent or "<p>Nobody owes us a reply.</p>"}
<p class="foot soft small">Messages are read for the past {R.LOOK_BACK_DAYS} days, plus older threads that are still open. New means since 9 AM on the last working run.
A reply is Overdue from {R.OVERDUE_DAYS} days and Critical from {R.CRITICAL_DAYS}, and stays here until someone writes back to the partner.</p>
{made}</main>
</body>
</html>
"""
