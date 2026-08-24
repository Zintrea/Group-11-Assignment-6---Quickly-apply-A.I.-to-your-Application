"""Reusable MediaPipe image-classification service and command-line demo."""

from pathlib import Path

import mediapipe as mp


PROJECT_DIR = Path(__file__).absolute().parent
MODEL_PATH = PROJECT_DIR / "models" / "efficientnet_lite0.tflite"
TEST_IMAGE_PATH = PROJECT_DIR / "samples" / "test.jpg"
MIN_RESULTS = 1
MAX_RESULTS = 10


def classify_image(
    image_path: str | Path,
    max_results: int = 5,
    model_path: str | Path = MODEL_PATH,
) -> list[dict[str, str | float | int]]:
    """Return the highest-scoring ImageNet categories for one local image."""
    image_path = Path(image_path).absolute()
    model_path = Path(model_path).absolute()

    if not MIN_RESULTS <= max_results <= MAX_RESULTS:
        raise ValueError(
            f"max_results must be between {MIN_RESULTS} and {MAX_RESULTS}"
        )
    if not model_path.is_file():
        raise FileNotFoundError(f"Model file not found: {model_path}")
    if not image_path.is_file():
        raise FileNotFoundError(f"Image file not found: {image_path}")

    options = mp.tasks.vision.ImageClassifierOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        max_results=max_results,
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
    )
    image = mp.Image.create_from_file(str(image_path))

    with mp.tasks.vision.ImageClassifier.create_from_options(options) as classifier:
        result = classifier.classify(image)

    if not result.classifications:
        return []

    predictions: list[dict[str, str | float | int]] = []

    for category in result.classifications[0].categories:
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


def main() -> None:
    """Classify the bundled sample image and print a ranked result list."""
    predictions = classify_image(TEST_IMAGE_PATH)

    for rank, prediction in enumerate(predictions, start=1):
        print(
            f"{rank}. {prediction['label']} "
            f"| score={prediction['score']:.4f} "
            f"| index={prediction['index']}"
        )


if __name__ == "__main__":
    main()
