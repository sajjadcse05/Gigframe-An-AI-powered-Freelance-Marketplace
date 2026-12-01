import logging
import os
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

# Loaded once per server process (not per request) - loading the model
# takes a second or two, so we keep it in memory rather than reloading
# it every time a gig/job is saved or a recommendation is computed.
_model = None

# all-MiniLM-L6-v2: a small, fast pretrained sentence-embedding model.
# We run it through fastembed (ONNX Runtime) instead of
# sentence-transformers/PyTorch: it produces the same 384-dimension
# vectors, but the install is ~10x smaller, which is what lets the app
# fit on serverless hosting like Vercel.
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# The model files ship inside the project (ai_engine/model/), so nothing
# has to be downloaded at runtime - downloading on Vercel failed, and
# would also slow down the first request.
MODEL_DIR = Path(__file__).resolve().parent / "model" / "all-MiniLM-L6-v2"


def get_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(
            model_name=MODEL_NAME,
            specific_model_path=str(MODEL_DIR),
            cache_dir="/tmp/fastembed" if os.environ.get("VERCEL") else None,
        )
    return _model


def get_embedding(text):
    """
    Converts a piece of text into a fixed-length vector of numbers
    (384 dimensions for this model). Texts with similar MEANING end up
    with similar vectors, even if they share few or no exact words -
    this is what lets us match "React developer" to "frontend engineer"
    without keyword overlap.
    """
    if not text or not text.strip():
        return None
    try:
        vector = next(iter(get_model().embed([text])))
    except Exception:
        # Never let the AI break saving a user/gig/job: store no vector
        # (it is recomputed on the next save) and log the problem.
        logger.exception("Could not compute embedding")
        return None
    return vector.tolist()  # convert numpy array -> plain list, so it can be stored as JSON


def compute_similarity(vector_a, vector_b):
    """
    Cosine similarity: measures the angle between two vectors, ignoring
    their length. Returns a score from -1 to 1, where 1 means "point in
    exactly the same direction" (very similar meaning) and 0 means
    "unrelated." In practice for real sentences this usually ranges
    roughly 0 to 1.
    """
    if vector_a is None or vector_b is None:
        return 0.0
    a = np.asarray(vector_a, dtype=float)
    b = np.asarray(vector_b, dtype=float)
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    if norm == 0:
        return 0.0
    return float(np.dot(a, b) / norm)
