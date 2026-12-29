"""Draws the digest as one HTML file. No libraries, no network calls."""
import datetime as dt
import html

from . import rules as R

TURN = {"us": ("Our turn", "red"), "them": ("Their turn", "blue"), "none": ("Nobody's turn", "grey")}
TABS = [("waiting", "Waiting on us", "Nothing is waiting on us."), ("new", "What's new", "Nothing has moved since the last digest."),
        ("quiet", "No reply yet", "Nobody owes us a reply.")]
E = html.escape

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#161616);--ink:light-dark(#161616,#f4f4f4);--soft:light-dark(#5a5a5a,#b8b8b8);
--line:light-dark(#e0e0e0,#393939);--fill:light-dark(#f4f4f4,#262626);--blue:light-dark(#0f62fe,#78a9ff);
--redb:light-dark(#ffd7d9,#a2191f);--redt:light-dark(#a2191f,#ffd7d9);--blueb:light-dark(#d0e2ff,#0043ce);--bluet:light-dark(#0043ce,#d0e2ff);--greyb:light-dark(#e0e0e0,#525252)}
*{box-sizing:border-box;min-width:0}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:960px;margin:auto;padding:64px 24px 96px}
h1{font-size:40px;line-height:1.1;margin:0 0 10px;letter-spacing:-.01em}p{margin:0}ul{list-style:none;margin:0;padding:0}
.lead{font-size:20px;max-width:34em;margin-bottom:12px}h2{font-size:22px;line-height:1.3;margin:64px 0 0}h2+.sub{margin-top:8px}h3{font-size:18px;margin:0 0 6px;display:flex;align-items:baseline;gap:8px}h3 small{font-weight:400}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:32px;list-style:none;margin:24px 0 0;padding:0}.steps li{position:relative;border:0;border-top:2px solid var(--blue);padding-top:16px}.steps p{font-size:15px;color:var(--soft)}
.steps li:not(:last-child)::after{content:"";position:absolute;right:-20px;top:-6px;width:8px;height:8px;border:solid var(--blue);border-width:2px 2px 0 0;transform:rotate(45deg)}
.sub,small,.when,.rule{color:var(--soft)}small{display:block;font-size:13px}.sub+.sub{margin-top:4px}
.warn{margin-top:24px;padding:12px 16px;background:var(--fill);border-left:3px solid #f1c21b}
[role=tablist]{display:flex;gap:28px;border-bottom:1px solid var(--line);margin-top:40px}
button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;text-align:start}
button:focus-visible,a:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
[role=tab]{min-height:44px;color:var(--soft);border-bottom:2px solid transparent;margin-bottom:-1px}
[role=tab][aria-selected=true]{color:var(--ink);font-weight:600;border-color:var(--blue)}[role=tab] span{color:var(--soft);font-weight:400;margin-left:4px}
li{border-bottom:1px solid var(--line)}li.group{padding:28px 8px 8px;font-weight:600}li.empty{padding:24px 8px;color:var(--soft)}
.row{width:100%;display:grid;grid-template-columns:200px 1fr auto 10px;gap:20px;align-items:center;padding:16px 8px}.row:hover{background:var(--fill)}
.who b{font-weight:600;font-size:15px}.when{font-size:14px;white-space:nowrap}
.row i{width:8px;height:8px;border:solid var(--soft);border-width:0 1.5px 1.5px 0;transform:translateY(-2px) rotate(45deg)}
.row[aria-expanded=true] i{transform:translateY(2px) rotate(-135deg)}
.tag{display:inline-block;font-size:13px;line-height:24px;padding:0 10px;border-radius:12px;background:var(--greyb);white-space:nowrap}
.red{background:var(--redb);color:var(--redt)}.blue{background:var(--blueb);color:var(--bluet)}
.why{padding:2px 8px 24px 228px;max-width:800px}.why p{margin-top:10px}.rule{font-size:14px}.why a{color:var(--blue)}
@media(max-width:720px){main{padding:36px 16px 64px}h1{font-size:32px}[role=tablist]{gap:14px;font-size:14px}[role=tab]{white-space:nowrap}h2{margin-top:48px}
.steps{grid-template-columns:1fr;gap:22px}.steps li{border-top:0;border-left:2px solid var(--blue);padding:0 0 0 16px}.steps li:not(:last-child)::after{right:auto;left:-6px;top:auto;bottom:-16px;transform:rotate(135deg)}
.row{grid-template-columns:1fr auto 10px;gap:6px 12px}.what{grid-column:1/-1;grid-row:2}.why{padding-left:8px}}
"""
JS = """
{
  const tabs = [...document.querySelectorAll("[role=tab]")];
  const show = tab => tabs.forEach(t => {
    const on = t === tab;
    t.setAttribute("aria-selected", on);
    t.tabIndex = on ? 0 : -1;
    document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
  });
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => show(t));
    t.addEventListener("keydown", e => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!step) return;
      const next = tabs[(i + step + tabs.length) % tabs.length];
      show(next);
      next.focus();
    });
  });
  document.querySelectorAll(".row").forEach(row => row.addEventListener("click", () => {
    const why = document.getElementById(row.getAttribute("aria-controls"));
    why.hidden = !why.hidden;
    row.setAttribute("aria-expanded", !why.hidden);
  }));
}
"""


INTRO = """<p class="lead">Reads a team's mailbox, CRM and support desk, and shows who needs a reply today.</p>
<p class="sub">Built for a cybersecurity software company that works with global system integrators (GSIs), the large IT firms that resell and install its products.</p>
<h2>How it runs</h2>
<ol class="steps">
<li><h3>Read<small>9:00 AM</small></h3><p>A scheduled run collects new messages from the shared mailbox, the CRM and the support desk.</p></li>
<li><h3>Decide</h3><p>Scripts match and sort them. An AI model reads each conversation and judges whose turn it is.</p></li>
<li><h3>Save</h3><p>The day's results go to a database. Open items carry over until someone replies.</p></li>
<li><h3>Deliver<small>9:30 AM</small></h3><p>A chat bot sends each person a card linking to the digest, and answers questions from the saved results.</p></li>
</ol>
<h2>What the team sees</h2>
<p class="sub">This page was built by the code in this repository from sample data. Every name, date and detail is invented. The sample uses wording rules in place of the AI model.</p>
"""


def tag(text, colour):
    return f'<span class="tag {colour}">{E(text)}</span>'


def row(x, n):
    if x["section"] == "waiting":
        t = R.tier(x["days"])
        right = tag(f"{t}, {x['right']}", "red") if t != "Owed" else f'<span class="when">{E(x["right"])}</span>'
    else:
        right = f'<span class="when">{E(x["right"])}</span>'
    turn, colour = TURN[x["turn"]]
    link = f'<p><a href="{E(x["url"])}">Open the original</a></p>' if x["url"].startswith(("https://", "http://")) else ""
    return (f'<li><button class="row" aria-expanded="{str(n == 1).lower()}" aria-controls="why-{n}"><span class="who"><b>{E(x["partner"])}</b>'
            f'<small>{E(x["sources"])}{", new" if x["is_new"] else ""}</small></span><span class="what">{E(x["title"])}</span>{right}<i></i></button>\n'
            f'<div class="why" id="why-{n}"{"" if n == 1 else " hidden"}>{tag(turn, colour)}{" " + tag(x["label"], "") if x["label"] else ""}'
            f'<p>{E(x["why"])}</p><p class="rule">{E(R.RULES[x["rule"]])}</p>{link}</div></li>\n')


def page(d, intro=""):
    now, n, tabs, panels = dt.datetime.fromisoformat(d["now"]), 0, "", ""
    for i, (key, name, empty) in enumerate(TABS):
        body, group = "", ""
        for x in d[key]:
            if x["group"] and key == "quiet" and x["group"] != group:
                group = x["group"]
                body += f'<li class="group">{E(group)}</li>\n'
            n += 1
            body += row(x, n)
        on = i == 0
        tabs += (f'<button role="tab" id="tab-{key}" aria-controls="{key}" aria-selected="{str(on).lower()}"{"" if on else " tabindex=-1"}>'
                 f'{E(name)} <span>{len(d[key])}</span></button>')
        panels += (f'<ul role="tabpanel" id="{key}" aria-labelledby="tab-{key}"{"" if on else " hidden"}>'
                   f'{body or f"<li class=empty>{E(empty)}</li>"}</ul>\n')
    built = f"{now.strftime('%A')} {now.day} {now.strftime('%B')}, {now.strftime('%H:%M')}"
    warn = (f'<p class="warn"><b>Not everything was checked.</b> {E("; ".join(d["problems"]))}. Counts may be too low.</p>' if d["problems"] else "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Morning Briefing</title>
<style>{CSS}</style>
</head>
<body>
<main>
<h1>Morning Briefing</h1>
{intro}<p class="sub">Built {built}. Click a row to see whose turn it is and why.</p>
{warn}
<div role="tablist" aria-label="Digest sections">{tabs}</div>
{panels}</main>
<script>{JS}</script>
</body>
</html>
"""
