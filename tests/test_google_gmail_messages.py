import unittest
from unittest.mock import patch

from fastapi import HTTPException

from backend.integrations.google import gmail_messages


class FakeRequest:
    def __init__(self, result):
        self.result = result

    def execute(self):
        return self.result


class FakeMessages:
    def __init__(self):
        self.requested = []

    def list(self, **kwargs):
        self.requested.append(("list", kwargs))
        return FakeRequest({
            "resultSizeEstimate": 7,
            "messages": [{"id": "message-1"}],
        })

    def get(self, **kwargs):
        self.requested.append(("get", kwargs))
        return FakeRequest({
            "id": "message-1",
            "snippet": "A short generated preview of the email.",
            "internalDate": "1798228800000",
            "payload": {
                "headers": [
                    {"name": "From", "value": "Ada Lovelace <ada@example.com>"},
                    {"name": "Subject", "value": "A thoughtful update"},
                    {"name": "Date", "value": "Thu, 25 Dec 2026 12:00:00 +0000"},
                ]
            },
        })


class FakeUsers:
    def __init__(self, messages):
        self._messages = messages

    def messages(self):
        return self._messages


class FakeGmailService:
    def __init__(self, messages):
        self._users = FakeUsers(messages)

    def users(self):
        return self._users


class GmailMessagesTests(unittest.TestCase):
    @patch("backend.integrations.google._authorized_credentials", return_value=object())
    @patch("backend.integrations.google.build")
    def test_returns_unread_count_and_header_snippet_only(self, build, _credentials):
        messages = FakeMessages()
        build.return_value = FakeGmailService(messages)

        result = gmail_messages(limit=8)

        self.assertEqual(result["unread"], 7)
        self.assertEqual(len(result["messages"]), 1)
        message = result["messages"][0]
        self.assertEqual(message["sender"], "Ada Lovelace")
        self.assertEqual(message["subject"], "A thoughtful update")
        self.assertEqual(message["snippet"], "A short generated preview of the email.")
        self.assertNotIn("body", message)
        self.assertEqual(messages.requested[0][1]["labelIds"], ["INBOX", "UNREAD"])
        self.assertEqual(messages.requested[1][1]["format"], "metadata")
        self.assertEqual(
            messages.requested[1][1]["metadataHeaders"],
            ["From", "Subject", "Date"],
        )

    def test_rejects_excessive_message_limit(self):
        with self.assertRaises(HTTPException) as raised:
            gmail_messages(limit=13)
        self.assertEqual(raised.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
