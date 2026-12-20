"""OpenAI's Batch API, the generation step's only road to the model.

Craig's cost call, Dec 19, 2026: generation runs through the Batch API (half the
per-token price for work returned within 24 hours) because explainers are made at
pipeline time, never while a visitor waits. One batch file carries one prompt per
bill, keyed by bill key as the custom_id; the answers come back in a second file
in the same order of keys.

Addresses from OpenAI's API reference, read Dec 19, 2026: POST /v1/files with
purpose "batch" uploads the batch file; POST /v1/batches starts it (endpoint
/v1/responses, completion_window 24h); GET /v1/batches/{id} reports it; GET
/v1/files/{id}/content downloads the output file, one JSON line per request,
each carrying its custom_id and the response body. The key rides in the
Authorization header, never in an address.
"""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from hashlib import sha256

API = "https://api.openai.com/v1"
API_KEY_VARIABLE = "OPENAI_API_KEY"
MODEL = "gpt-6.3-astra"  # the bake-off's winner (BAKEOFF-VERDICT.md, Dec 19, 2026)
MAX_OUTPUT_TOKENS = 8192  # the bake-off's setting; thinking tokens count against it
ENDPOINT = "/v1/responses"
TIMEOUT = 300  # seconds; the H.R. 1-class prompts are tens of thousands of tokens
USER_AGENT = "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)"


@dataclass(frozen=True)
class Answer:
    """One bill's answer from a finished batch: its text, or why there is none."""

    text: str | None
    error: str | None
    input_tokens: int
    output_tokens: int


def batch_jsonl(prompts: dict[str, str]) -> bytes:
    """The batch file: one request line per bill, in bill-key order."""
    lines = []
    for custom_id in sorted(prompts):
        request = {
            "custom_id": custom_id,
            "method": "POST",
            "url": ENDPOINT,
            "body": {
                "model": MODEL,
                "input": prompts[custom_id],
                "max_output_tokens": MAX_OUTPUT_TOKENS,
            },
        }
        lines.append(json.dumps(request))
    return ("\n".join(lines) + "\n").encode()


def _request(opener, method: str, url: str, api_key: str, body: bytes | None, content_type: str):
    headers = {"Authorization": f"Bearer {api_key}", "User-Agent": USER_AGENT}
    if body is not None:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")[:500]
        raise SystemExit(f"{method} {url}: OpenAI refused it ({error.code}: {detail})") from error


def upload(opener, api_key: str, jsonl: bytes) -> str:
    """Upload the batch file and return its file id."""
    boundary = f"receipts-{sha256(jsonl).hexdigest()[:24]}"
    body = b"".join(
        [
            f"--{boundary}\r\n".encode(),
            b'Content-Disposition: form-data; name="purpose"\r\n\r\nbatch\r\n',
            f"--{boundary}\r\n".encode(),
            b'Content-Disposition: form-data; name="file"; filename="explainers.jsonl"\r\n',
            b"Content-Type: application/jsonl\r\n\r\n",
            jsonl,
            f"\r\n--{boundary}--\r\n".encode(),
        ]
    )
    sent = _request(
        opener, "POST", f"{API}/files", api_key, body, f"multipart/form-data; boundary={boundary}"
    )
    return str(json.loads(sent)["id"])


def create_batch(opener, api_key: str, file_id: str) -> dict:
    """Start the batch over an uploaded file; the answer is the batch record."""
    body = json.dumps(
        {"input_file_id": file_id, "endpoint": ENDPOINT, "completion_window": "24h"}
    ).encode()
    return json.loads(_request(opener, "POST", f"{API}/batches", api_key, body, "application/json"))


def get_batch(opener, api_key: str, batch_id: str) -> dict:
    """A batch's record: status, and on completion its output and error file ids."""
    return json.loads(_request(opener, "GET", f"{API}/batches/{batch_id}", api_key, None, ""))


def download(opener, api_key: str, file_id: str) -> bytes:
    """A file's contents, as bytes."""
    return _request(opener, "GET", f"{API}/files/{file_id}/content", api_key, None, "")


def response_text(body: dict) -> str | None:
    """The text a Responses answer carries, or None when it carries none."""
    if isinstance(body.get("output_text"), str):
        return body["output_text"]
    for item in body.get("output") or []:
        for part in item.get("content") or []:
            if part.get("type") == "output_text" and isinstance(part.get("text"), str):
                return part["text"]
    return None


def parse_results(data: bytes) -> dict[str, Answer]:
    """A finished batch's output file, by bill key."""
    answers: dict[str, Answer] = {}
    for line in data.decode().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        error = row.get("error")
        response = row.get("response") or {}
        body = response.get("body") or {}
        usage = body.get("usage") or {}
        if error:
            note = f"{error.get('code')}: {error.get('message')}"
        elif response.get("status_code") != 200:
            note = f"HTTP {response.get('status_code')}"
        else:
            note = None
        answers[row["custom_id"]] = Answer(
            text=None if note else response_text(body),
            error=note,
            input_tokens=int(usage.get("input_tokens") or 0),
            output_tokens=int(usage.get("output_tokens") or 0),
        )
    return answers
