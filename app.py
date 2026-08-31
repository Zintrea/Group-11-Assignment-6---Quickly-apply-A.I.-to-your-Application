"""Unified Flask application for realtime vision and text analysis."""

import base64
from pathlib import Path
from threading import Lock
from typing import Any

import cv2
import numpy as np
from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from services.camera_service import CameraStream
from services.image_service import (
    MAX_RESULTS,
    MIN_RESULTS,
    MODEL_PATH as IMAGE_MODEL_PATH,
    get_image_service,
)
from services.text_service import MODEL_PATH as TEXT_MODEL_PATH
from services.text_service import get_text_service


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
DEFAULT_MAX_RESULTS = 5
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class UploadError(ValueError):
    """A user-correctable image upload error."""


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create the unified Flask application."""
    application = Flask(__name__)
    application.config.from_mapping(
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
        IMAGE_SERVICE_FACTORY=get_image_service,
        TEXT_SERVICE_FACTORY=get_text_service,
        CAMERA_STREAM_FACTORY=CameraStream,
    )
    if test_config:
        application.config.update(test_config)

    application.extensions["camera_stream_lock"] = Lock()

    def image_service():
        return application.config["IMAGE_SERVICE_FACTORY"]()

    def text_service():
        return application.config["TEXT_SERVICE_FACTORY"]()

    def camera_stream() -> CameraStream:
        with application.extensions["camera_stream_lock"]:
            stream = application.extensions.get("camera_stream")
            if stream is None:
                stream = application.config["CAMERA_STREAM_FACTORY"](
                    image_service()
                )
                application.extensions["camera_stream"] = stream
            return stream

    def render_page(**context):
        defaults = {
            "max_upload_bytes": application.config["MAX_CONTENT_LENGTH"],
            "max_upload_mb": application.config["MAX_CONTENT_LENGTH"]
            // (1024 * 1024),
            "image_result": None,
            "image_error": None,
            "embedding_result": None,
            "embedding_error": None,
            "comparison_result": None,
            "comparison_error": None,
            "sentiment_result": None,
            "sentiment_error": None,
            "first_text": "I like cats",
            "second_text": "I love cats",
            "sentiment_text": "I am very happy and excited today!",
        }
        defaults.update(context)
        return render_template("index.html", **defaults)

    @application.get("/")
    def index():
        return render_page()

    @application.post("/image")
    def image_form():
        try:
            frame, filename, data_uri = decode_uploaded_image()
            max_results = parse_max_results(
                request.form.get("max_results", DEFAULT_MAX_RESULTS)
            )
            predictions = image_service().classify_frame(
                frame, max_results=max_results
            )
            return render_page(
                image_result={
                    "filename": filename,
                    "data_uri": data_uri,
                    "predictions": predictions,
                }
            )
        except (UploadError, ValueError) as error:
            return render_page(image_error=str(error)), 400
        except RequestEntityTooLarge:
            raise
        except Exception:
            application.logger.exception("Image classification failed")
            return render_page(image_error="image classification failed"), 500

    @application.post("/compare")
    def compare_form():
        first = request.form.get("first_text", "").strip()
        second = request.form.get("second_text", "").strip()
        try:
            similarity = text_service().compare(first, second)
            return render_page(
                first_text=first,
                second_text=second,
                comparison_result={
                    "similarity": similarity,
                    "percent": similarity * 100,
                },
            )
        except ValueError as error:
            return render_page(
                first_text=first,
                second_text=second,
                comparison_error=str(error),
            ), 400
        except Exception:
            application.logger.exception("Text comparison failed")
            return render_page(
                first_text=first,
                second_text=second,
                comparison_error="text comparison failed",
            ), 500

    @application.post("/api/compare")
    def compare_api():
        first, second = read_text_pair()
        try:
            similarity = text_service().compare(first, second)
            return jsonify(
                {
                    "first_text": first,
                    "second_text": second,
                    "similarity": similarity,
                    "percent": similarity * 100,
                }
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        except Exception:
            application.logger.exception("Text comparison API failed")
            return jsonify({"error": "text comparison failed"}), 500

    @application.post("/embed")
    def embed_api():
        value = read_text_value("text")
        try:
            vector = text_service().embed(value)
            return jsonify(
                {
                    "text": value,
                    "dimension": len(vector),
                    "sum": sum(vector),
                    "vector": vector,
                }
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        except Exception:
            application.logger.exception("Text embedding API failed")
            return jsonify({"error": "text embedding failed"}), 500

    @application.post("/sentiment")
    def sentiment_form():
        value = request.form.get("sentiment_text", "").strip()
        try:
            result = text_service().sentiment(value)
            return render_page(
                sentiment_text=value,
                sentiment_result=result,
            )
        except ValueError as error:
            return render_page(
                sentiment_text=value,
                sentiment_error=str(error),
            ), 400
        except Exception:
            application.logger.exception("Sentiment demo failed")
            return render_page(
                sentiment_text=value,
                sentiment_error="sentiment analysis failed",
            ), 500

    @application.post("/api/sentiment")
    def sentiment_api():
        value = read_text_value("text", fallback="sentiment_text")
        try:
            result = text_service().sentiment(value)
            return jsonify({"text": value, **result})
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        except Exception:
            application.logger.exception("Sentiment API failed")
            return jsonify({"error": "sentiment analysis failed"}), 500

    @application.get("/video-feed")
    def video_feed():
        try:
            application.extensions["camera_state"] = "active"
            frames = camera_stream().generate()
        except Exception:
            application.logger.exception("Webcam initialization failed")
            application.extensions["camera_state"] = "unavailable"
            frames = iter(
                [CameraStream._encode_error_frame("Webcam unavailable")]
            )
        return Response(
            frames,
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    @application.get("/health")
    def health():
        image_available = IMAGE_MODEL_PATH.is_file()
        text_available = TEXT_MODEL_PATH.is_file()
        models_available = image_available and text_available
        camera_state = application.extensions.get("camera_state", "idle")
        return jsonify(
            {
                "status": "ok" if models_available else "unavailable",
                "model": IMAGE_MODEL_PATH.name,
                "model_available": image_available,
                "text_model": TEXT_MODEL_PATH.name,
                "text_model_available": text_available,
                "camera": camera_state,
                "components": {
                    "flask": "ok",
                    "image_model": "ok" if image_available else "unavailable",
                    "text_model": "ok" if text_available else "unavailable",
                    "camera": camera_state,
                },
            }
        ), 200 if models_available else 503

    @application.post("/classify")
    def classify_api():
        try:
            frame, filename, _data_uri = decode_uploaded_image()
            max_results = parse_max_results(
                request.form.get("max_results", DEFAULT_MAX_RESULTS)
            )
            predictions = image_service().classify_frame(
                frame, max_results=max_results
            )
            return jsonify(
                {"filename": filename, "predictions": predictions}
            )
        except (UploadError, ValueError) as error:
            return jsonify({"error": str(error)}), 400
        except RequestEntityTooLarge:
            raise
        except Exception:
            application.logger.exception("Image classification failed")
            return jsonify({"error": "image classification failed"}), 500

    @application.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_error: RequestEntityTooLarge):
        max_upload_mb = application.config["MAX_CONTENT_LENGTH"] // (
            1024 * 1024
        )
        message = f"image exceeds the {max_upload_mb} MB upload limit"
        if request.path == "/classify":
            return jsonify({"error": message}), 413
        return render_page(image_error=message), 413

    return application


def parse_max_results(value: str | int) -> int:
    try:
        max_results = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError("max_results must be an integer") from error
    if not MIN_RESULTS <= max_results <= MAX_RESULTS:
        raise ValueError(
            f"max_results must be between {MIN_RESULTS} and {MAX_RESULTS}"
        )
    return max_results


def read_text_value(primary: str, fallback: str | None = None) -> str:
    payload = request.get_json(silent=True) or {}
    if isinstance(payload, dict) and primary in payload:
        return str(payload.get(primary) or "").strip()
    if fallback and isinstance(payload, dict) and fallback in payload:
        return str(payload.get(fallback) or "").strip()
    return request.form.get(
        primary, request.form.get(fallback or primary, "")
    ).strip()


def read_text_pair() -> tuple[str, str]:
    payload = request.get_json(silent=True) or {}
    if isinstance(payload, dict) and payload:
        return (
            str(payload.get("first_text") or "").strip(),
            str(payload.get("second_text") or "").strip(),
        )
    return (
        request.form.get("first_text", "").strip(),
        request.form.get("second_text", "").strip(),
    )


def decode_uploaded_image():
    if "image" not in request.files:
        raise UploadError("image field is required")
    uploaded_image = request.files["image"]
    if not uploaded_image.filename:
        raise UploadError("image filename is required")

    suffix = Path(uploaded_image.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise UploadError("only JPG and PNG images are allowed")

    image_bytes = uploaded_image.read()
    if not image_bytes:
        raise UploadError("uploaded image is empty")

    encoded_array = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(encoded_array, cv2.IMREAD_COLOR)
    if frame is None:
        raise UploadError("uploaded file is not a valid JPG or PNG image")

    mime_type = "image/png" if suffix == ".png" else "image/jpeg"
    data_uri = (
        f"data:{mime_type};base64,"
        f"{base64.b64encode(image_bytes).decode('ascii')}"
    )
    return frame, uploaded_image.filename, data_uri


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
