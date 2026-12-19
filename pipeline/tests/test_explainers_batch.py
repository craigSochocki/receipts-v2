"""The Batch API client, against a fake opener: no network, no key, no spend."""

import io
import json
import urllib.request

from explainers import batch


class FakeOpener:
    """Answers the four Batch API calls in order and keeps what it was sent."""

    def __init__(self, results: bytes) -> None:
        self.results = results
        self.sent: list[urllib.request.Request] = []

    def open(self, request, timeout=None):
        self.sent.append(request)
        url = request.full_url
        if url.endswith("/files"):
            body = {"id": "file-batch-1"}
        elif url.endswith("/batches"):
            body = {"id": "batch-1", "status": "in_progress"}
        elif "/batches/" in url:
            body = {"id": "batch-1", "status": "completed", "output_file_id": "file-out-1"}
        elif url.endswith("/files/file-out-1/content"):
            return io.BytesIO(self.results)
        else:  # pragma: no cover - a wrong address is a test failure, said plainly
            raise AssertionError(url)
        return io.BytesIO(json.dumps(body).encode())


def results_file() -> bytes:
    body = {
        "output_text": '{"plain_english": "x"}',
        "usage": {"input_tokens": 100, "output_tokens": 50},
    }
    row = {"custom_id": "119-s-2", "response": {"status_code": 200, "body": body}, "error": None}
    bad = {"custom_id": "119-hr-4", "response": None, "error": {"code": "oops", "message": "no"}}
    return ("\n".join([json.dumps(row), json.dumps(bad)]) + "\n").encode()


def test_batch_jsonl_is_one_request_per_bill() -> None:
    jsonl = batch.batch_jsonl({"119-s-2": "prompt two", "119-hr-4": "prompt four"})
    lines = jsonl.decode().splitlines()
    rows = [json.loads(line) for line in lines]
    assert [row["custom_id"] for row in rows] == ["119-hr-4", "119-s-2"]
    assert rows[0]["url"] == "/v1/responses"
    assert rows[0]["body"]["model"] == "gpt-6.3-astra"
    assert rows[0]["body"]["input"] == "prompt four"


def test_the_whole_round_trip() -> None:
    opener = FakeOpener(results_file())
    file_id = batch.upload(opener, "key", batch.batch_jsonl({"119-s-2": "p"}))
    assert file_id == "file-batch-1"
    upload_body = opener.sent[0].data
    assert b'name="purpose"' in upload_body and b"batch" in upload_body
    assert opener.sent[0].get_header("Authorization") == "Bearer key"
    record = batch.create_batch(opener, "key", file_id)
    assert json.loads(opener.sent[1].data) == {
        "input_file_id": "file-batch-1",
        "endpoint": "/v1/responses",
        "completion_window": "24h",
    }
    assert record["id"] == "batch-1"
    status = batch.get_batch(opener, "key", "batch-1")
    answers = batch.parse_results(batch.download(opener, "key", status["output_file_id"]))
    assert answers["119-s-2"].text == '{"plain_english": "x"}'
    assert answers["119-s-2"].input_tokens == 100
    assert answers["119-hr-4"].error == "oops: no"


def test_response_text_reads_the_output_list_too() -> None:
    body = {"output": [{"content": [{"type": "output_text", "text": "from the list"}]}]}
    assert batch.response_text(body) == "from the list"
    assert batch.response_text({"output": []}) is None
