"""PLUG YOUR OWN SYSTEMS IN HERE. Fill in the functions, then set "connector": "yours" in config.json.

Keep keys out of this file. Read them from the environment:
    import os
    token = os.environ["MAIL_TOKEN"]

Every time is a string with a UTC offset, for example "2026-03-10T09:40:00+00:00".
`since` and `until` are datetime objects. sample_data/ holds a working example of each shape.
If a function raises an error, the run tries once more, then carries on and the page says that source was not read.
"""


def read_mail(since, until):
    """Emails to, from or copying the shared mailbox. Include the ones your side sent.

    Return a list of:
      {"id": "unique id", "thread": "thread id, or empty", "subject": "...", "from": "sender@partner.example", "name": "Sender name",
       "to": ["..."], "cc": ["..."], "at": "...", "text": "message text", "url": "optional link"}

    If your support desk adds its ticket number to subjects in another format than [#T-1234], change ticket_numbers()
    in digest/build.py. That number is how an email finds its ticket.
    """
    raise NotImplementedError("connect your mailbox in connectors/yours.py")


def read_tickets(since, until):
    """Support desk tickets with any message in the window. Give each ticket its whole conversation.

    Return a list of:
      {"id": "unique id", "number": "T-1234", "subject": "...", "status": "...", "contact": "person@partner.example",
       "created": "...", "url": "optional link",
       "messages": [{"id": "...", "from": "...", "name": "...", "to": [...], "cc": [...], "at": "...", "text": "...",
                     "channel": "email or web_form"}]}

    Include internal notes with only your own people in "to". The digest needs to see that they are internal.
    """
    raise NotImplementedError("connect your support desk in connectors/yours.py")


def read_tasks(since, until):
    """CRM tasks created or changed in the window.

    Return a list of:
      {"id": "unique id", "contact": "Name", "contact_email": "...", "company": "...", "product": "...", "owner": "Name",
       "task_status": "Open", "lead_status": "Warm", "stage": "...", "due": "2026-03-20", "created": "...", "url": "optional link"}
    """
    raise NotImplementedError("connect your CRM in connectors/yours.py")


def send_card(text):
    """Post the morning message to your chat tool, for example through an incoming webhook."""
    print(text)


def ask_model(prompt):
    """Only for "judge": "ai". Send the prompt to the AI model you use and return its answer as text.
    The prompt contains message text, so check that you may send it to that provider."""
    raise NotImplementedError("connect an AI model in connectors/yours.py, or set \"judge\": \"rules\"")
