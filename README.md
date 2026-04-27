# Email Reader & Summarizer

A Python script that reads today's emails from a specified sender (default: **Vishal**) using IMAP and summarises them — optionally with OpenAI.

## Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.10+ | Uses built-in `imaplib` / `email` modules |
| Gmail account | IMAP must be enabled (Settings → See all settings → Forwarding and POP/IMAP) |
| Gmail App Password | Required when 2-Step Verification is on — create one at <https://myaccount.google.com/apppasswords> |
| OpenAI API key *(optional)* | Enables AI-powered summarisation; skipped if not provided |

## Setup

```bash
# 1. Clone / download the repo
git clone https://github.com/nilabhsr/test.git
cd test

# 2. Install dependencies (only needed for AI summarisation)
pip install -r requirements.txt

# 3. Export credentials
export EMAIL_ADDRESS="you@gmail.com"
export EMAIL_PASSWORD="your-app-password"
export OPENAI_API_KEY="sk-..."   # optional
```

## Usage

```bash
# Read & summarise today's emails from Vishal (AI summary if OPENAI_API_KEY is set)
python read_mail.py

# Specify a different sender name
python read_mail.py --sender "John"

# Force plain-text summary (no AI)
python read_mail.py --sender "Vishal" --no-ai
```

## How it works

1. Connects to Gmail over IMAP (SSL).
2. Searches the inbox for messages received **today** whose `From` field contains the given sender name.
3. Extracts the plain-text body of each matching email.
4. If `OPENAI_API_KEY` is set, sends all emails to **GPT-4o-mini** for a concise summary with action items; otherwise prints a plain-text snippet summary.
