"""Every rule in one place: the numbers, the wording patterns, and the sentence shown when you click a row."""
import re

# ---------------- numbers ----------------
LOOK_BACK_DAYS = 30        # how far back each run reads messages
FIRST_RUN_DAYS = 120       # the very first run reads further, so older open threads are found once
NEW_TASK_DAYS = 7          # CRM tasks created in this window are listed
OVERDUE_DAYS = 7           # we have owed a reply this long: Overdue
CRITICAL_DAYS = 14         # and this long: Critical
TOO_SOON_DAYS = 3          # an email we sent shows under "Too soon to chase" from this age
CHASE_DAYS = 14            # past this: "Chase or close"
REVIVE_DAYS = 60           # past this: "Close or revive"
START_HOUR = 9             # "new" is measured from this hour, not from the last run

# ---------------- what each row says when clicked ----------------
RULES = {
    "owed": "We owe a reply when the partner wrote last and asked something of us. The ticket's status is ignored.",
    "internal": "Only a message the partner receives counts as a reply. Internal notes do not end the wait.",
    "chased": "A reminder keeps the wait open. The days count from the partner's latest message.",
    "once": "The same request in two places counts once.",
    "form": "A web form that nobody has picked up counts as waiting on us.",
    "slots": "Offering times is a request. A calendar invite is not.",
    "desk": "A reply on the support desk overrides the mailbox.",
    "ours": "When we wrote last and the partner received it, the next move is theirs.",
    "clear": "Invites, thank-yous and acknowledgements ask nothing of us.",
    "colleague": "A partner writing to their own colleagues is not waiting on us, even when we are copied.",
    "parked": "A request to wait parks the thread, then brings it back after 14 days.",
    "soon": "An email we sent 3 to 14 days ago is too soon to chase.",
    "chase": "After 14 days without a reply, an email we sent is ready to chase or close.",
    "revive": "Nothing is dropped for age. After 60 days, close it or revive it.",
    "task": "CRM tasks are listed for information. Their status never decides whose turn it is.",
    "support": "Product support belongs to the support team, so these are never counted as ours to answer.",
    "done": "A closed request needs nothing from either side.",
}

# ---------------- what never reaches the page ----------------
NOISE_SUBJECT = re.compile(
    r"^(automatic reply|auto[- ]?reply|autoreply|respuesta autom|resposta autom|automatische antwort|"
    r"r[ée]ponse automatique|risposta automatica|abwesenheit|out of office|fuera de la oficina|undeliverable|"
    r"delivery status|delivery has failed|mail delivery|returned mail|webinar registration|recall:)", re.I)
MACHINE_SENDER = re.compile(r"^(no-?reply|mailer-daemon|postmaster|donotreply|do-not-reply|notifications?)", re.I)
AUTO_TEXT = re.compile(
    r"out of (the )?office|\bOOO\b|automatic reply|auto[- ]?reply|on (personal |annual |sick )?leave|"
    r"away from (the |my )?(office|desk)|limited access to (my )?email|will return on|back in the office", re.I)

# ---------------- what kind of ticket ----------------
BUSINESS_TICKET = re.compile(r"quot|pric|licen[cs]|demo|trial|download|proposal|purchase|onboard|commercial|\brf[pqi]\b|"
                             r"proof of concept|\bpoc\b|requirement", re.I)

# ---------------- what the partner's last message leaves with us, checked in this order ----------------
CLEARED = [
    ("invite", re.compile(r"join the meeting|meeting id|passcode|calendar invit|blocking (our|your) calendar", re.I)),
    ("thanks", re.compile(r"^(hi|hello|dear)?[\w ,]{0,20}(thanks|thank you|many thanks|noted|received)\b|please ignore", re.I)),
]
ON_HOLD = re.compile(r"on hold|paused|will revert|come back to you|get back to you|waiting for (the |our )?customer|"
                     r"keep you (posted|updated)", re.I)
ASKS = [
    ("chased", re.compile(r"remind|following up|follow up on|any update|still waiting|awaiting your|"
                          r"(have not|haven't) heard|second time|third time", re.I)),
    ("quote", re.compile(r"quot|pricing|\bprice\b|\bcost\b|estimate|proposal|commercials|sizing", re.I)),
    ("schedule", re.compile(r"available|availability|\bslots?\b|reschedul|which (day|time)|either (day|time)", re.I)),
    ("file", re.compile(r"(send|share)( us| me)? (the|an?|your) [\w ]{0,30}(deck|document|datasheet|presentation|file|guide|report)", re.I)),
    ("question", re.compile(r"\?|could you|can you|please (confirm|clarify|advise|let us know|help)", re.I)),
]
KINDS = {  # kind -> (tag on the page, words used in the explanation)
    "chased": ("Chased us", "sent a reminder"),
    "quote": ("Quote owed", "asked for a price"),
    "schedule": ("Schedule", "offered times"),
    "file": ("File owed", "asked for a document"),
    "question": ("Question", "asked a question"),
    "form": ("Not picked up", "filled in a web form"),
    "reply": ("Reply owed", "wrote to us"),
}


def tier(days):
    return "Critical" if days >= CRITICAL_DAYS else "Overdue" if days >= OVERDUE_DAYS else "Owed"
