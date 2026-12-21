"""Durable files shared by generation, screen assembly and nightly storage."""

DEFAULT_RUN_DIR = "pipeline/.build/explainers/run"
CACHE = "cache.json"
LEDGER = "ledger.json"
HELD = "held.json"
BATCH_STATE = "batch-state.json"
# The review queue's instructions to the pipeline (guidance, retirements,
# attempts, applied decision ids), written by the nightly's absorb steps.
QUEUE = "queue.json"

# Order affects the bytes of the immutable nightly record.
STATE_FILES = (CACHE, LEDGER, HELD, BATCH_STATE, QUEUE)
