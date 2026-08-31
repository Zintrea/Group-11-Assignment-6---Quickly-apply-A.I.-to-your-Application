"""Backward-compatible image classifier API and command-line demo."""

from pathlib import Path

from services.image_service import (
    MODEL_PATH,
    TEST_IMAGE_PATH,
    get_image_service,
)


def classify_image(
    image_path: str | Path,
    max_results: int = 5,
    model_path: str | Path = MODEL_PATH,
) -> list[dict[str, str | float | int]]:
    """Classify one local image while preserving the original public function."""
    requested_model = Path(model_path).absolute()
    if requested_model == MODEL_PATH.absolute():
        service = get_image_service()
    else:
        from services.image_service import ImageClassifierService

        service = ImageClassifierService(requested_model)
    return service.classify_path(image_path, max_results=max_results)


def main() -> None:
    predictions = classify_image(TEST_IMAGE_PATH)
    for rank, prediction in enumerate(predictions, start=1):
        print(
            f"{rank}. {prediction['label']} "
            f"| score={prediction['score']:.4f} "
            f"| index={prediction['index']}"
        )


if __name__ == "__main__":
    main()
