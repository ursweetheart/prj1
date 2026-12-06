"""MIN_SCORE separates the evaluation set (assistant-off-topic-guard): every correct match at or above it, every
off-topic or injection-style question below. Runs eval_assistant.py on the live knowledge base."""
import subprocess
import sys

import pytest

from pipeline.assistant import retrieve


def test_min_score_separates_the_evaluation_set():
    try:
        retrieve("kiểm tra", 1)
    except Exception as e:  # no text embedder here
        pytest.skip(f"embeddings unavailable: {e}")
    r = subprocess.run([sys.executable, "eval_assistant.py"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-1500:]
