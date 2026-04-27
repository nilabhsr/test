"""
Email Reader and Summarizer
Reads today's emails from a specified sender and summarizes them using OpenAI.

Setup:
  1. Enable Gmail IMAP in Gmail settings (Settings > See all settings > Forwarding and POP/IMAP)
  2. Create an App Password (https://myaccount.google.com/apppasswords) if 2FA is enabled
  3. Set the environment variables:
       EMAIL_ADDRESS   - your Gmail address
       EMAIL_PASSWORD  - your Gmail app password (or account password if 2FA is off)
       OPENAI_API_KEY  - your OpenAI API key (optional; plain summary used if not set)

Usage:
  python read_mail.py --sender "Vishal"
"""

import argparse
import email
import email.message
import imaplib
import os
import textwrap
from datetime import date
from email.header import decode_header


def decode_mime_words(s: str) -> str:
    parts = decode_header(s)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            decoded.append(part)
    return "".join(decoded)


def get_email_body(msg: email.message.Message) -> str:
    """Extract plain-text body from an email message."""
    body_parts = []
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))
            if content_type == "text/plain" and "attachment" not in disposition:
                charset = part.get_content_charset() or "utf-8"
                body_parts.append(
                    part.get_payload(decode=True).decode(charset, errors="replace")
                )
    else:
        charset = msg.get_content_charset() or "utf-8"
        body_parts.append(
            msg.get_payload(decode=True).decode(charset, errors="replace")
        )
    return "\n".join(body_parts)


def fetch_emails_from_sender(sender_name: str) -> list[dict]:
    """Connect to Gmail via IMAP and return today's emails from sender_name."""
    email_address = os.environ.get("EMAIL_ADDRESS")
    email_password = os.environ.get("EMAIL_PASSWORD")

    if not email_address or not email_password:
        raise EnvironmentError(
            "Please set EMAIL_ADDRESS and EMAIL_PASSWORD environment variables."
        )

    imap_host = "imap.gmail.com"
    today_str = date.today().strftime("%d-%b-%Y")

    mail = imaplib.IMAP4_SSL(imap_host)
    mail.login(email_address, email_password)
    mail.select("inbox")

    # Search for emails received today from the given sender name
    search_criteria = f'(SINCE "{today_str}" FROM "{sender_name}")'
    status, message_ids = mail.search(None, search_criteria)

    emails = []
    if status == "OK":
        for msg_id in message_ids[0].split():
            status, msg_data = mail.fetch(msg_id, "(RFC822)")
            if status != "OK":
                continue
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
            emails.append(
                {
                    "subject": decode_mime_words(msg.get("Subject", "(No Subject)")),
                    "from": decode_mime_words(msg.get("From", "")),
                    "date": msg.get("Date", ""),
                    "body": get_email_body(msg),
                }
            )

    mail.logout()
    return emails


def summarize_with_openai(text: str) -> str:
    """Summarize text using OpenAI's chat completion API."""
    try:
        import openai  # type: ignore
    except ImportError:
        raise ImportError(
            "openai package not installed. Run: pip install openai"
        )

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable is not set.")

    client = openai.OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. Summarize the following email(s) "
                    "concisely, highlighting key points and any action items."
                ),
            },
            {"role": "user", "content": text},
        ],
        max_tokens=512,
        temperature=0.3,
    )
    content = response.choices[0].message.content
    return content.strip() if content else ""


def plain_summary(emails: list[dict]) -> str:
    """Simple fallback summary (no AI) — lists subjects and first 200 chars of body."""
    lines = []
    for i, em in enumerate(emails, 1):
        lines.append(f"Email {i}:")
        lines.append(f"  From   : {em['from']}")
        lines.append(f"  Date   : {em['date']}")
        lines.append(f"  Subject: {em['subject']}")
        snippet = em["body"].strip()[:200].replace("\n", " ")
        lines.append(f"  Snippet: {snippet}...")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Read today's emails from a sender and summarize them."
    )
    parser.add_argument(
        "--sender",
        default="Vishal",
        help="Sender name to filter emails (default: Vishal)",
    )
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Skip AI summarization and show a plain text summary instead.",
    )
    args = parser.parse_args()

    print(f"Fetching today's emails from '{args.sender}'...\n")
    emails = fetch_emails_from_sender(args.sender)

    if not emails:
        print(f"No emails found from '{args.sender}' today.")
        return

    print(f"Found {len(emails)} email(s).\n")

    if args.no_ai or not os.environ.get("OPENAI_API_KEY"):
        print("--- Plain Summary ---\n")
        print(plain_summary(emails))
    else:
        parts = []
        for em in emails:
            parts.append(
                f"Subject: {em['subject']}\n"
                f"From: {em['from']}\n"
                f"Date: {em['date']}\n\n"
                f"{em['body']}\n\n"
                + "-" * 60
                + "\n\n"
            )
        combined = "".join(parts)
        print("--- AI Summary ---\n")
        summary = summarize_with_openai(combined)
        print(textwrap.fill(summary, width=80))


if __name__ == "__main__":
    main()
