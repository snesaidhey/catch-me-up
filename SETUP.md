# Setup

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

## What differs from the version at work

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
run.py               builds the page
ask.py               answers questions from the saved results
config.json          settings
digest/rules.py      every number, pattern and rule
digest/build.py      three sources into one list, then whose turn it is
digest/judge.py      what the partner's last message asks for
digest/store.py      what it remembers between mornings
digest/page.py       draws the page
digest/style.css     how the page looks
digest/font.woff2    Hanken Grotesk (its own open licence is beside it)
connectors/sample.py reads the sample data
connectors/yours.py  where you plug in your own tools
sample_data/         invented emails, tickets, tasks and partners
tests/               one test per rule
docs/                the demo page, and the pictures in the README
```
