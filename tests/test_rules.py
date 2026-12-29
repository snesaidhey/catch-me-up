"""One test per rule. Run with: python3 -m unittest discover tests"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ask import answer  # noqa: E402
from digest.build import People, build, starting_point  # noqa: E402
from digest.page import page  # noqa: E402
from digest.store import Store  # noqa: E402

CFG = {"judge": "rules", "our_domains": ["us.example", "our-support.example"]}
NOW = dt.datetime(2026, 3, 11, 9, 5, tzinfo=dt.timezone.utc)
WE, THEY = "ana@us.example", "bo@partner.example"


def ago(days, hours=0):
    return (NOW - dt.timedelta(days=days, hours=hours)).isoformat()


def mail(i, frm, to, days, text, subject="Topic", cc=()):
    return {"id": i, "subject": subject, "from": frm, "name": frm.split("@")[0], "to": [to], "cc": list(cc), "at": ago(days), "text": text}


def ticket(*msgs, subject="Quote for ten users", status="Open", number="T-1"):
    ms = [{"id": f"d{n}", "from": f, "name": f.split("@")[0], "to": [t], "cc": [], "at": ago(d), "text": x} for n, (f, t, d, x) in enumerate(msgs)]
    return {"id": number, "number": number, "subject": subject, "status": status, "contact": THEY, "created": ms[0]["at"], "messages": ms}


class Rules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        partners = os.path.join(self.tmp.name, "p.csv")
        with open(partners, "w", encoding="utf-8") as f:
            f.write("partner,match,type\nPartner One,partner.example,domain\nPartner One,partner one,name\n")
        self.people = People(CFG, partners)
        self.store = Store(os.path.join(self.tmp.name, "t.db"))

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def again(self):
        self.tearDown()
        self.setUp()

    def run_it(self, mails=(), tickets=(), tasks=(), now=NOW, cfg=CFG, ask=None):
        src = {"mail": mails if mails is None else list(mails), "desk": tickets if tickets is None else list(tickets),
               "crm": tasks if tasks is None else list(tasks)}
        return build(src, cfg, self.people, self.store, now, ask)

    def one(self, *a, **k):
        d = self.run_it(*a, **k)
        self.assertEqual(len(d["all"]), 1, [x["title"] for x in d["all"]])
        return d["all"][0]

    def test_no_grace_period(self):
        x = self.one([mail("1", THEY, WE, 0, "Can you confirm the date?")])
        self.assertEqual((x["turn"], x["days"], x["section"]), ("us", 0, "waiting"))

    def test_internal_note_does_not_end_the_wait(self):
        x = self.one([mail("1", THEY, WE, 5, "What is the price?"), mail("2", WE, "colleague@us.example", 4, "I will take this")])
        self.assertEqual((x["turn"], x["rule"], x["days"]), ("us", "internal", 5))

    def test_support_address_is_never_a_partner(self):
        x = self.one(tickets=[ticket((THEY, WE, 5, "What is the price?"), ("help@our-support.example", THEY, 1, "It is attached."))])
        self.assertEqual(x["turn"], "them")

    def test_desk_reply_overrides_mailbox(self):
        x = self.one([mail("1", THEY, WE, 2, "Does it work?", "Quote for ten users [#T-1]")],
                     [ticket((THEY, WE, 2, "Does it work?"), (WE, THEY, 1, "Yes."))])
        self.assertEqual((x["turn"], x["rule"]), ("them", "desk"))

    def test_same_request_counts_once(self):
        d = self.run_it([mail("1", THEY, WE, 2, "Please send a quote", "Quote for ten users [#T-1]")],
                        [ticket((THEY, WE, 2, "Please send a quote"))])
        self.assertEqual((len(d["waiting"]), d["waiting"][0]["rule"]), (1, "once"))

    def test_ticket_status_is_ignored(self):
        x = self.one(tickets=[ticket((THEY, WE, 3, "Please send a quote"), status="Waiting on partner")])
        self.assertEqual(x["turn"], "us")

    def test_invite_and_thanks_ask_nothing(self):
        self.assertEqual(self.one([mail("1", THEY, WE, 0, "Join the meeting. Meeting ID below.")])["rule"], "clear")
        self.again()
        self.assertEqual(self.one([mail("1", THEY, WE, 0, "Thanks, received.")])["rule"], "clear")
        self.again()
        self.assertEqual(self.one([mail("1", THEY, WE, 0, "Thanks. Could you send the price?")])["turn"], "us")

    def test_partner_asking_own_colleagues(self):
        self.assertEqual(self.one([mail("1", THEY, "x@partner.example", 0, "Could you review?", cc=[WE])])["rule"], "colleague")

    def test_hold_comes_back_after_two_weeks(self):
        self.assertEqual(self.one([mail("1", THEY, WE, 5, "This is on hold")])["section"], "")
        self.again()
        self.assertEqual(self.one([mail("1", THEY, WE, 20, "This is on hold")])["group"], "Check back")

    def test_chase_ladder(self):
        for days, group in ((2, ""), (3, "Too soon to chase"), (14, "Too soon to chase"), (15, "Chase or close"), (60, "Chase or close"), (61, "Close or revive")):
            self.again()
            self.assertEqual(self.one([mail("1", WE, THEY, days, "Hello")])["group"], group, days)

    def test_tiers(self):
        for days, tier in ((6, "Quote owed"), (7, "Overdue, 7 days"), (14, "Critical, 14 days")):
            self.again()
            self.assertIn(tier, page(self.run_it([mail("1", THEY, WE, days, "What is the price?")])))

    def test_open_threads_survive_the_window(self):
        self.run_it([mail("1", THEY, WE, 29, "What is the price?")])
        d = self.run_it(now=NOW + dt.timedelta(days=40))
        self.assertEqual(d["waiting"][0]["days"], 69)
        d = self.run_it([{**mail("2", WE, THEY, 0, "Here it is"), "at": (NOW + dt.timedelta(days=40)).isoformat()}], now=NOW + dt.timedelta(days=41))
        self.assertEqual(d["waiting"], [])

    def test_reply_on_a_closed_ticket_stays_until_answered(self):
        t = ticket((WE, THEY, 3, "Done."), (THEY, WE, 0, "What about the second site?"), status="Closed")
        self.assertEqual(len(self.run_it(tickets=[t])["waiting"]), 1)
        self.assertEqual(len(self.run_it(tickets=[t], now=NOW + dt.timedelta(days=2))["waiting"]), 1)

    def test_noise_is_dropped(self):
        self.assertEqual(self.run_it([mail("1", THEY, WE, 0, "Away", "Automatic reply: Topic"), mail("2", "noreply@partner.example", WE, 0, "Hi", "News")])["all"], [])

    def test_out_of_office_is_not_the_last_word(self):
        x = self.one(tickets=[ticket((WE, THEY, 5, "Any news?"), (THEY, WE, 1, "I am out of the office"))])
        self.assertEqual((x["turn"], x["days"]), ("them", 5))

    def test_support_tickets_are_not_ours(self):
        self.assertEqual(self.one(tickets=[ticket((THEY, WE, 0, "It crashes?"), subject="Agent stops")])["rule"], "support")

    def test_fixed_starting_point(self):
        nine = NOW.replace(hour=9, minute=0)
        self.assertEqual(starting_point({}, NOW), nine - dt.timedelta(days=1))
        monday = NOW + dt.timedelta(days=5)
        self.assertEqual(starting_point({}, monday).weekday(), 4)
        self.assertEqual(starting_point({"2026-03-09": "2026-03-09T09:04:00+00:00", "2026-03-11": NOW.isoformat()}, NOW), nine - dt.timedelta(days=2))

    def test_second_run_adds_to_the_first(self):
        first = self.run_it([mail("1", THEY, WE, 0, "Thanks, received.")])
        again = self.run_it([mail("1", THEY, WE, 0, "Thanks, received.")], now=NOW + dt.timedelta(hours=3))
        self.assertEqual(len(first["new"]), len(again["new"]))

    def test_due_date_moves_are_counted_not_listed(self):
        t = {"id": "k", "contact": "Bo", "contact_email": THEY, "company": "", "product": "P", "owner": "Ana", "task_status": "Open",
             "lead_status": "Warm", "stage": "S", "due": "2026-03-01", "created": ago(20)}
        self.run_it(tasks=[t], now=NOW - dt.timedelta(days=1))
        d = self.run_it(tasks=[{**t, "due": "2026-04-01"}])
        self.assertEqual((d["due_only"], d["new"]), (1, []))
        d = self.run_it(tasks=[{**t, "lead_status": "Hot"}])
        self.assertIn("lead status from Warm to Hot", d["new"][0]["title"])

    def test_failed_source_is_named_and_loses_nothing(self):
        self.run_it([mail("1", THEY, WE, 1, "What is the price?")], now=NOW - dt.timedelta(hours=20))
        d = self.run_it(None)
        self.assertEqual(len(d["waiting"]), 1)
        self.assertIn("The mailbox was not read", page(d))

    def test_ai_judge_and_its_fallback(self):
        cfg, m = {**CFG, "judge": "ai"}, [mail("1", THEY, WE, 1, "What is the price?")]
        x = self.one(m, cfg=cfg, ask=lambda p: 'Sure: {"kind": "hold", "reason": "Bo asked to wait"}')
        self.assertEqual(x["rule"], "parked")
        for bad in (lambda p: "no json", lambda p: json.dumps({"kind": "made up"})):
            self.again()
            d = self.run_it(m, cfg=cfg, ask=bad)
            self.assertEqual((d["waiting"][0]["kind"], len(d["problems"])), ("quote", 1))

    def test_message_text_cannot_become_code(self):
        h = page(self.run_it([{**mail("1", THEY, WE, 0, "price?", "<script>alert(1)</script>"), "url": "javascript:alert(1)"}]))
        self.assertNotIn("<script>alert", h)
        self.assertNotIn("javascript:", h)

    def test_ask(self):
        self.run_it([mail("1", THEY, WE, 1, "What is the price?")])
        at, items = self.store.latest()
        self.assertIn("Partner One", answer("what's waiting on us?", at, items))
        self.assertIn("price", answer("anything from partner?", at, items))
        self.assertIn("Nothing there", answer("who should we chase?", at, items))


if __name__ == "__main__":
    unittest.main()
