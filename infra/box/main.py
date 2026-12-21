"""main.py — the mail receiver: POST /receive writes into the Maildir.

Produces: new Maildir messages (tmp/new/cur) for dovecot to serve and
email-notifier to watch, plus a /health liveness answer.
Consumes: the INBOX_SECRET env var (the one secret — set in the stack's
.env file) and raw email bodies POSTed with the matching header.
"""
import os
import email
import mailbox
from fastapi import FastAPI, Request, Header, HTTPException

# Fail fast when the secret is missing — a receiver without it is a
# public mail drop. Set it in the stack's .env file.
SECRET_TOKEN = os.environ["INBOX_SECRET"]
MAILDIR_PATH = "/var/mail/Maildir"

# Ensure the Maildir structure exists (tmp, new, cur)
os.makedirs(os.path.join(MAILDIR_PATH, "new"), exist_ok=True)
os.makedirs(os.path.join(MAILDIR_PATH, "tmp"), exist_ok=True)
os.makedirs(os.path.join(MAILDIR_PATH, "cur"), exist_ok=True)

app = FastAPI()

@app.post("/receive")
async def receive_email(request: Request, x_inbox_secret: str = Header(None)) -> dict:
    """Verify the secret header and write one raw email into the Maildir."""
    # Security check: ensure the request has our secret header
    if x_inbox_secret != SECRET_TOKEN:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Get the raw email bytes
    raw_email = await request.body()
    if not raw_email:
        raise HTTPException(status_code=400, detail="Empty body")

    # Parse the bytes into a Python email object
    msg = email.message_from_bytes(raw_email)

    # Write to the Maildir
    md = mailbox.Maildir(MAILDIR_PATH)
    md.add(msg)

    subject = msg.get("Subject", "No Subject")
    print(f"Received email: {subject}")

    return {"status": "received", "subject": subject}

@app.get("/health")
async def health() -> dict:
    """Liveness answer for the watchdog."""
    return {"status": "ok"}