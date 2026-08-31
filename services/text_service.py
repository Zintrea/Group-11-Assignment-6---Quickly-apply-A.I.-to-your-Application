"""Text similarity and sentiment-demo logic without a UI dependency."""

from functools import lru_cache
from pathlib import Path
from threading import Lock

from mediapipe.tasks import python
from mediapipe.tasks.python import text


PROJECT_DIR = Path(__file__).absolute().parents[1]
MODEL_PATH = PROJECT_DIR / "text_enbedder" / "universal_sentence_encoder.tflite"
POSITIVE_ANCHOR = (
    "This is very good, happy, excellent, wonderful, positive, "
    "impressive, fun."
)
NEGATIVE_ANCHOR = (
    "This is very bad, sad, angry, terrible, negative, scary, "
    "depressed, worst."
)


class TextEmbedderService:
    """Load Universal Sentence Encoder once and expose simple operations."""

    def __init__(self, model_path: str | Path = MODEL_PATH) -> None:
        self.model_path = Path(model_path).absolute()
        if not self.model_path.is_file():
            raise FileNotFoundError(f"Model file not found: {self.model_path}")

        base_options = python.BaseOptions(model_asset_path=str(self.model_path))
        options = text.TextEmbedderOptions(base_options=base_options)
        self._embedder = text.TextEmbedder.create_from_options(options)
        self._lock = Lock()

        with self._lock:
            self._positive_embedding = self._embedder.embed(
                POSITIVE_ANCHOR
            ).embeddings[0]
            self._negative_embedding = self._embedder.embed(
                NEGATIVE_ANCHOR
            ).embeddings[0]

    def compare(self, first: str, second: str) -> float:
        first = self._require_text(first, "first text")
        second = self._require_text(second, "second text")
        with self._lock:
            first_embedding = self._embedder.embed(first).embeddings[0]
            second_embedding = self._embedder.embed(second).embeddings[0]
            return float(
                text.TextEmbedder.cosine_similarity(
                    first_embedding, second_embedding
                )
            )

    def embed(self, value: str) -> list[float]:
        """Return one text embedding as plain JSON-friendly floats."""
        value = self._require_text(value, "text")
        with self._lock:
            embedding = self._embedder.embed(value).embeddings[0]
            vector = getattr(embedding, "float_embedding", None)
            if vector is None:
                vector = getattr(embedding, "embedding", None)
            if vector is None:
                raise RuntimeError("text embedding vector is unavailable")
            return [float(item) for item in vector]

    def sentiment(self, value: str) -> dict[str, str | float]:
        value = self._require_text(value, "text")
        with self._lock:
            input_embedding = self._embedder.embed(value).embeddings[0]
            positive = float(
                text.TextEmbedder.cosine_similarity(
                    input_embedding, self._positive_embedding
                )
            )
            negative = float(
                text.TextEmbedder.cosine_similarity(
                    input_embedding, self._negative_embedding
                )
            )
        return {
            "label": "positive" if positive > negative else "negative",
            "positive": positive,
            "negative": negative,
        }

    @staticmethod
    def _require_text(value: str, field_name: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError(f"{field_name} is required")
        return value

    def close(self) -> None:
        with self._lock:
            self._embedder.close()


@lru_cache(maxsize=1)
def get_text_service() -> TextEmbedderService:
    return TextEmbedderService()
