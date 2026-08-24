"""Flask web application for the MediaPipe image classifier."""

from pathlib import Path
from typing import Any
from uuid import uuid4

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from image_classifier import MAX_RESULTS, MIN_RESULTS, MODEL_PATH, classify_image


PROJECT_DIR = Path(__file__).absolute().parent
UPLOAD_DIR = PROJECT_DIR / "uploads"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
DEFAULT_MAX_RESULTS = 5
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application."""
    application = Flask(__name__)
    application.config.from_mapping(
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
        UPLOAD_FOLDER=str(UPLOAD_DIR),
    )

    if test_config:
        application.config.update(test_config)

    Path(application.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    @application.get("/")
    def index():
        return render_template(
            "index.html",
            default_max_results=DEFAULT_MAX_RESULTS,
            max_upload_bytes=application.config["MAX_CONTENT_LENGTH"],
            max_upload_mb=application.config["MAX_CONTENT_LENGTH"] // (1024 * 1024),
        )

    @application.get("/health")
    def health():
        model_available = MODEL_PATH.is_file()
        payload = {
            "status": "ok" if model_available else "unavailable",
            "model": MODEL_PATH.name,
            "model_available": model_available,
        }
        return jsonify(payload), 200 if model_available else 503

    @application.post("/classify")
    def classify():
        if "image" not in request.files:
            return jsonify({"error": "image field is required"}), 400

        uploaded_image = request.files["image"]

        if not uploaded_image.filename:
            return jsonify({"error": "image filename is required"}), 400

        suffix = Path(uploaded_image.filename).suffix.lower()

        if suffix not in ALLOWED_EXTENSIONS:
            return jsonify({"error": "only JPG and PNG images are allowed"}), 400

        try:
            max_results = int(
                request.form.get("max_results", DEFAULT_MAX_RESULTS)
            )
        except (TypeError, ValueError):
            return jsonify({"error": "max_results must be an integer"}), 400

        if not MIN_RESULTS <= max_results <= MAX_RESULTS:
            return jsonify(
                {
                    "error": (
                        f"max_results must be between {MIN_RESULTS} "
                        f"and {MAX_RESULTS}"
                    )
                }
            ), 400

        upload_dir = Path(application.config["UPLOAD_FOLDER"])
        upload_path = upload_dir / f"{uuid4().hex}{suffix}"

        try:
            uploaded_image.save(upload_path)

            if upload_path.stat().st_size == 0:
                return jsonify({"error": "uploaded image is empty"}), 400

            predictions = classify_image(upload_path, max_results=max_results)
            return jsonify(
                {
                    "filename": uploaded_image.filename,
                    "predictions": predictions,
                }
            ), 200
        except Exception:
            application.logger.exception("Image classification failed")
            return jsonify({"error": "image classification failed"}), 500
        finally:
            upload_path.unlink(missing_ok=True)

    @application.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_error: RequestEntityTooLarge):
        max_upload_mb = application.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return jsonify(
            {"error": f"image exceeds the {max_upload_mb} MB upload limit"}
        ), 413

    return application


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
