[![Morning Briefing](docs/banner.svg)](https://sneharaj13.github.io/morning-briefing/)

## The problem

Say you look after one group of accounts. For my team it's global system integrators, the big IT firms that sell and install our software. For you it might be key customers, resellers or suppliers.

Presales logs them in the CRM. Support talks to them on tickets. Sales emails them. Every team updates its own tool, and nobody sees the whole account. So your day starts with opening everything, just to find out who's waiting on you.

![Updates from different teams, scattered, then sorted into three lists](docs/clutter.svg)

## How it works

![Teams carry on as usual, the sun reads all of it at 9:00, and you get one page at 9:30](docs/how.svg)

It pulls the last 30 days from all three tools and puts everything about the same request together. Then it checks who wrote last and whether they asked for something. It ignores ticket status, because that goes stale.

## Demo

[![The page, with made-up companies](docs/demo.png)](https://sneharaj13.github.io/morning-briefing/)

**[Open the demo](https://sneharaj13.github.io/morning-briefing/)**. It has the same layout my team gets, and this repo's code built it. The companies are made up.

## The tech

```mermaid
flowchart LR
  M[Shared inbox] --> C[Connectors]
  D[Support desk] --> C
  R[CRM] --> C
  C --> G[Match and group]
  G --> J[Whose turn is it?]
  J --> S[(SQLite)]
  S --> P[HTML page]
  S --> A[Chat message and questions]
```

| Part | In this repo | At work |
| --- | --- | --- |
| Reading | Sample JSON files, with an empty connector for your tools | Live mailbox, support desk and CRM |
| Deciding | Keyword rules, or plug in an AI model | An AI model |
| Memory | SQLite, five tables | Cloud database |
| Page | One HTML file, no JavaScript libraries | The same layout, served from a cloud function |
| Sending | Prints the message, and `ask.py` answers questions | Chat bot, weekdays at 9:30 |

A few details, if you're reading the code:

- **Matching.** An email joins a ticket when it quotes the ticket number and at least 60% of the subject words overlap. After that they're one timeline.
- **AI with a safety net.** The model has to answer in JSON with one of nine labels. If it fails or answers with something else, the keyword rules take over, so no request disappears.
- **Memory.** Each run saves in one transaction. Open threads carry over, and every decision is stored with the rule behind it.
- **Failures show.** If a tool can't be read, it tries again, carries on without it, and says so at the top of the page.

Python 3.9+, standard library only. 23 tests.

## What it got wrong

It took a few goes. It said we owed people a reply when support had already answered them. It missed someone because two of us had emailed each other about them and it counted that as a reply. It listed one request twice.

Each of those is a rule now. They're all in [RULES.md](RULES.md).

## Run it yourself

```
git clone https://github.com/sneharaj13/morning-briefing
cd morning-briefing
python3 run.py
python3 ask.py "who should we chase?"
```

The page lands in `out/digest.html`. To use your own inbox, CRM and support desk, follow [SETUP.md](SETUP.md).

---

[![Made by Sneha (and some AI)](docs/sign.svg)](https://github.com/sneharaj13 "Or.. Sneh-AI :p")

I decided the rules and fixed what it got wrong. AI wrote the code.
