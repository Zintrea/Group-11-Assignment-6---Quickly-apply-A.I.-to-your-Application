"""Thread-safe image classification backed by one reusable MediaPipe model."""

from functools import lru_cache
from pathlib import Path
from threading import Lock

import cv2
import mediapipe as mp


PROJECT_DIR = Path(__file__).absolute().parents[1]
MODEL_PATH = PROJECT_DIR / "models" / "efficientnet_lite0.tflite"
TEST_IMAGE_PATH = PROJECT_DIR / "samples" / "test.jpg"
MIN_RESULTS = 1
MAX_RESULTS = 10


class ImageClassifierService:
    """Load EfficientNet once and serialize access to the native classifier."""

    def __init__(self, model_path: str | Path = MODEL_PATH) -> None:
        self.model_path = Path(model_path).absolute()
        if not self.model_path.is_file():
            raise FileNotFoundError(f"Model file not found: {self.model_path}")

        options = mp.tasks.vision.ImageClassifierOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(self.model_path)
            ),
            max_results=MAX_RESULTS,
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
        )
        self._classifier = mp.tasks.vision.ImageClassifier.create_from_options(
            options
        )
        self._lock = Lock()

    def classify_path(
        self, image_path: str | Path, max_results: int = 5
    ) -> list[dict[str, str | float | int]]:
        image_path = Path(image_path).absolute()
        if not image_path.is_file():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        image = mp.Image.create_from_file(str(image_path))
        return self._classify(image, max_results)

    def classify_frame(
        self, frame, max_results: int = 3
    ) -> list[dict[str, str | float | int]]:
        """Classify one OpenCV BGR frame."""
        if frame is None or getattr(frame, "size", 0) == 0:
            raise ValueError("Image frame is empty")
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        return self._classify(image, max_results)

    def _classify(
        self, image: mp.Image, max_results: int
    ) -> list[dict[str, str | float | int]]:
        if not MIN_RESULTS <= max_results <= MAX_RESULTS:
            raise ValueError(
                f"max_results must be between {MIN_RESULTS} and {MAX_RESULTS}"
            )

        with self._lock:
            result = self._classifier.classify(image)

        if not result.classifications:
            return []

        predictions: list[dict[str, str | float | int]] = []
        for category in result.classifications[0].categories[:max_results]:
            label = (
                category.display_name
                or category.category_name
                or f"class_{category.index}"
            )
            predictions.append(
                {
                    "label": label,
                    "score": float(category.score),
                    "index": int(category.index),
                }
            )
        return predictions

    def close(self) -> None:
        with self._lock:
            self._classifier.close()


@lru_cache(maxsize=1)
def get_image_service() -> ImageClassifierService:
    return ImageClassifierService()

