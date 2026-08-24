from pathlib import Path

import mediapipe as mp


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "models" / "efficientnet_lite0.tflite"
TEST_IMAGE_PATH = PROJECT_DIR / "samples" / "test.jpg"


def classify_image(image_path: Path, max_results: int = 5) -> list[dict]:
    options = mp.tasks.vision.ImageClassifierOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(MODEL_PATH)
        ),
        max_results=max_results,
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
    )

    image = mp.Image.create_from_file(str(image_path))

    with mp.tasks.vision.ImageClassifier.create_from_options(options) as classifier:
        result = classifier.classify(image)

    predictions = []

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
    predictions = classify_image(TEST_IMAGE_PATH)

    for rank, prediction in enumerate(predictions, start=1):
        print(
            f"{rank}. {prediction['label']} "
            f"| score={prediction['score']:.4f} "
            f"| index={prediction['index']}"
        )


if __name__ == "__main__":
    main()