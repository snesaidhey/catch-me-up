# Morning Briefing

Reads a team's mailbox, CRM and support desk, and shows who needs a reply today.

I built this at work to keep track of partner requests, and it now goes to my team every weekday morning. The company sells cybersecurity software and works with global system integrators (GSIs), the large IT firms that resell and install its products.

The sample is about partners, but it works for any group you need to reply to, such as customers or suppliers: you give it the list.

This is a cleaned-up public version of the working code. It runs on sample data, and **all of that data is invented**: companies, people, products, dates and messages.

![The briefing page](docs/preview.png)

## Try it

You need Python 3.9 or later. There is nothing to install and no account to create.

```
python3 run.py
```

On Windows, type `python` instead of `python3`.

It builds two mornings in a row, prints each step, and writes the page to `out/digest.html`. Open that file and click a row to see whose turn it is and why.

Then ask it something, the way the team asks the chat bot:

```
python3 ask.py "what's waiting on us?"
python3 ask.py "who should we chase?"
python3 ask.py "anything from Tarnwick?"
```

## The problem

Partner requests arrived in three places: a shared mailbox, a CRM and a support desk. The team had to check each one separately, so a request could easily be missed.

Looking at a ticket's status did not help. A ticket can say "waiting on partner" while the partner is waiting on us, because nobody updates the status when the conversation moves. The only reliable answer is in the messages: who wrote last, and did they ask for something?

## How three sources become one list

1. **Same shape.** Every email and ticket message becomes the same record: who wrote it, who received it, when, and whether the sender is on our side.
2. **Noise out.** Bounces, automatic replies and webinar sign-ups are dropped. Out-of-office replies are skipped, so they never count as the last word.
3. **Emails become conversations.** Emails that share a thread, a subject or a ticket number are grouped.
4. **Conversations join their ticket.** An email that quotes a ticket number, and has a matching subject, joins that ticket. Its messages and the ticket's now sit on one timeline.
5. **Partners get a name.** An address or company name is matched against `partners.csv`. Anything that matches no partner is left out.
6. **Whose turn?** The last message that crossed between the two sides decides it. If we wrote it, it is their turn. If they wrote it and asked for something, it is ours. If they asked for nothing, it is nobody's.
7. **CRM tasks are added for information.** New and changed tasks are listed. Their status never decides whose turn it is.

Step 4 does the most work. With one timeline, a request made by email and on a ticket counts once. A reply on the desk also counts when the mailbox never saw it.

## The rules I set

| Rule | Why |
| --- | --- |
| A request is listed at the first run after it arrives | A one-day delay is a day the partner waits unseen |
| Each run looks back 30 days | Long enough to catch what was missed, short enough to run every morning |
| A reply on the support desk overrides the mailbox | Support often answers without copying the mailbox, so answered requests looked unanswered |
| Meeting invites do not count | They ask nothing of us |
| Our own support addresses are never partners | Otherwise our replies look like new requests |
| Bounces, webinar sign-ups and automatic replies are dropped | They bury the real requests |
| "New" is measured from a fixed 9 AM, not from the last run | A second run on the same day adds to the first instead of starting again |
| A moved due date is not listed as a change | It is not news |
| Emails we sent stay listed until answered, however old | Open threads were disappearing |

## Other rules in the tool

These came out of building and running it.

| Rule | Why |
| --- | --- |
| Only a message the partner receives counts as a reply | A note between colleagues once hid a request we still owed |
| The same request in two places counts once | One request showed as two |
| Ticket status is ignored | It goes stale after a handover |
| Overdue from 7 days, Critical from 14 | The oldest waits come first |
| Our emails move from "too soon" (3 days) to "chase or close" (14) to "close or revive" (60) | Each stage needs a different action |
| "Please wait" parks a thread for 14 days, then brings it back | It is their turn, but it should not be forgotten |
| A partner writing to their own colleagues is not waiting on us | We were only copied |
| Product support tickets are listed but never counted | The support team owns them |
| A source that could not be read is named on the page | A failure must not look like a quiet morning |

Every number and wording pattern is in `digest/rules.py`. There is a test for each main rule: `python3 -m unittest discover tests`.

## Connect your own tools

1. Open `connectors/yours.py` and fill in `read_mail`, `read_tickets` and `read_tasks`. Each one says exactly what to return. `connectors/sample.py` is a working example.
2. List your partners in a copy of `sample_data/partners.csv`.
3. In `config.json`, set `connector` to `yours`, `our_domains` to every domain your side writes from, `partners_file` to your list, and `utc_offset` to your time zone, such as `+05:30`.
4. Run `python3 run.py`.
5. Fill in `send_card` to post the morning message to your chat tool.
6. Schedule it. On Mac or Linux, this runs it at 9 AM on weekdays: `0 9 * * 1-5 cd /path/to/morning-briefing && python3 run.py`

Keep keys in environment variables, never in these files. The `out` folder will hold real messages once you connect real tools. It is ignored by git, so keep it that way.

### Use an AI model to judge the messages

The working tool has an AI model read each conversation. The sample uses wording patterns instead, so that it runs without an account. They are good enough to show the idea, and they will misread some real messages.

To switch, fill in `ask_model` in `connectors/yours.py` and set `judge` to `ai`. The instructions for the model are in `digest/judge.py`. If the model fails, the wording patterns take over and the page says so. Message text is sent to the provider you choose, so check that you are allowed to do that.

## What differs from the working tool

- Connections to the company's mailbox, CRM, support desk and chat are removed. `connectors/yours.py` marks where they go.
- One local SQLite file replaces the cloud database.
- `ask.py` and a printed message replace the chat bot.
- The code is reorganised and shortened. The rules above are the same. Some smaller features are left out, such as linking a ticket to its CRM task.

## Known limits

- A request that reached neither the mailbox nor the support desk is not seen.
- A CRM task or ticket with no partner address or name on it is not matched.
- The wording patterns are English only.
- Days are whole 24-hour periods since the message.

## What is where

```
run.py               builds the digest
ask.py               answers questions from the saved results
config.json          settings
digest/rules.py      every number, pattern and rule
digest/build.py      three sources into one list, then whose turn it is
digest/judge.py      what the partner's last message asks for
digest/store.py      what it remembers between mornings
digest/page.py       draws the page
connectors/sample.py reads the sample data
connectors/yours.py  where you plug in your own tools
sample_data/         invented emails, tickets, tasks and partners
tests/               one test per rule
docs/                the page this code builds, for GitHub Pages
```

## Built with AI

I built this with AI. I set the problem and the rules above, ran it on real mornings and corrected what it got wrong. Claude wrote the code. In the working tool, an AI model also makes the daily judgements.
