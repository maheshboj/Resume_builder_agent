"""Gmail Toolkit integration for fetching Hirist Job Alert emails."""
import base64
import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple

from bs4 import BeautifulSoup
from langchain_google_community import GmailToolkit
from langchain_google_community._utils import get_google_credentials
from langchain_google_community.gmail.utils import build_gmail_service


DEFAULT_GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
DEFAULT_HIRIST_QUERY = 'from:(info@hirist.com OR info@hirist.tech) subject:"Job Alert" newer_than:3m'


def decode_subject(subject: str) -> str:
    """Decodes MIME-encoded email subject headers."""
    parts = decode_header(subject or "")
    return "".join(
        text.decode(enc or "utf-8", errors="replace") if isinstance(text, bytes) else text
        for text, enc in parts
    )


def get_gmail_api_resource(
    token_file: str = "token.json",
    client_secrets_file: str = "credentials.json",
    scopes: Optional[List[str]] = None,
):
    """Authenticates and returns the Gmail API resource."""
    credentials = get_google_credentials(
        scopes=scopes or DEFAULT_GMAIL_SCOPES,
        token_file=token_file,
        client_secrets_file=client_secrets_file,
    )
    return build_gmail_service(credentials=credentials)


def get_email_date_and_body(api_resource: Any, message_id: str) -> Tuple[Any, str]:
    """Fetches parsed Date and full text body (HTML or plain text) in one API call."""
    msg = api_resource.users().messages().get(userId="me", id=message_id, format="raw").execute()
    email_msg = email.message_from_bytes(base64.urlsafe_b64decode(msg["raw"]))

    raw_date = email_msg.get("Date")
    email_date = parsedate_to_datetime(raw_date) if raw_date else None

    html_body, plain_body = "", ""
    if email_msg.is_multipart():
        for part in email_msg.walk():
            ctype = part.get_content_type()
            cdispo = str(part.get("Content-Disposition"))
            if "attachment" in cdispo:
                continue
            if ctype == "text/html" and not html_body:
                html_body = part.get_payload(decode=True).decode("utf-8", errors="replace")
            elif ctype == "text/plain" and not plain_body:
                plain_body = part.get_payload(decode=True).decode("utf-8", errors="replace")
    else:
        payload = email_msg.get_payload(decode=True).decode("utf-8", errors="replace")
        if email_msg.get_content_type() == "text/html":
            html_body = payload
        else:
            plain_body = payload

    if html_body:
        soup = BeautifulSoup(html_body, "html.parser")
        body = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())
    else:
        body = plain_body

    return email_date, body


def fetch_hirist_job_alerts(
    query: str = DEFAULT_HIRIST_QUERY,
    max_results: int = 500,
    limit: Optional[int] = None,
    token_file: str = "token.json",
    client_secrets_file: str = "credentials.json",
) -> List[Dict[str, Any]]:
    """Fetches Job Alert emails from Gmail using GmailToolkit and extracts date & body."""
    api_resource = get_gmail_api_resource(
        token_file=token_file,
        client_secrets_file=client_secrets_file,
    )
    toolkit = GmailToolkit(api_resource=api_resource)
    search_tool = {tool.name: tool for tool in toolkit.get_tools()}["search_gmail"]

    all_emails = search_tool.invoke({
        "query": query,
        "resource": "messages",
        "max_results": max_results,
    })

    matched = [
        mail for mail in all_emails
        if decode_subject(mail.get("subject", "")).lstrip().startswith("Job Alert")
    ]

    if limit is not None:
        matched = matched[:limit]

    results: List[Dict[str, Any]] = []
    for mail in matched:
        email_date, body = get_email_date_and_body(api_resource, mail["id"])
        results.append({
            "id": mail["id"],
            "date": email_date,
            "sender": mail.get("sender", ""),
            "subject": decode_subject(mail.get("subject", "")),
            "body": body,
        })

    return results


def fetch_latest_job_alert_text(
    query: str = DEFAULT_HIRIST_QUERY,
    limit: int = 1,
    token_file: str = "token.json",
    client_secrets_file: str = "credentials.json",
) -> str:
    """Returns formatted text from the latest Hirist Job Alert email(s) for LangGraph."""
    alerts = fetch_hirist_job_alerts(
        query=query,
        limit=limit,
        token_file=token_file,
        client_secrets_file=client_secrets_file,
    )
    if not alerts:
        return ""

    sections = []
    for idx, alert in enumerate(alerts, 1):
        sections.append(
            f"### Job Alert #{idx}\n"
            f"Date: {alert['date']}\n"
            f"From: {alert['sender']}\n"
            f"Subject: {alert['subject']}\n\n"
            f"{alert['body']}"
        )
    return "\n\n---\n\n".join(sections)
