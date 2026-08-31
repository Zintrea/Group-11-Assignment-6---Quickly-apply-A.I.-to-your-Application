import io
import unittest

import cv2
import numpy as np

from app import create_app


class FakeImageService:
    def classify_frame(self, frame, max_results=3):
        if frame is None:
            raise ValueError("missing frame")
        return [
            {"label": "Granny Smith", "score": 0.91, "index": 948}
        ][:max_results]


class FakeTextService:
    def embed(self, value):
        if not value:
            raise ValueError("text is required")
        return [0.25, 0.5, 0.75]

    def compare(self, first, second):
        if not first or not second:
            raise ValueError("both texts are required")
        return 0.875

    def sentiment(self, value):
        if not value:
            raise ValueError("text is required")
        return {"label": "positive", "positive": 0.8, "negative": 0.2}


class FakeCameraStream:
    def __init__(self, _image_service):
        pass

    def generate(self):
        yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\nimage\r\n"


def valid_jpeg() -> bytes:
    frame = np.full((24, 32, 3), 120, dtype=np.uint8)
    encoded, image = cv2.imencode(".jpg", frame)
    if not encoded:
        raise RuntimeError("test image encoding failed")
    return image.tobytes()


class UnifiedFlaskAppTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "MAX_CONTENT_LENGTH": 1024 * 1024,
                "IMAGE_SERVICE_FACTORY": FakeImageService,
                "TEXT_SERVICE_FACTORY": FakeTextService,
                "CAMERA_STREAM_FACTORY": FakeCameraStream,
            }
        )
        self.client = self.app.test_client()

    def test_home_is_university_lab_page_with_required_browser_features(self):
        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Image Processing Laboratory", html)
        self.assertIn("Realtime camera", html)
        self.assertIn("เปรียบเทียบคำหรือประโยค", html)
        self.assertIn("Embedding Vector", html)
        self.assertIn("Usage history", html)
        self.assertIn("drag", html.lower())
        self.assertIn("indexeddb", html.lower())
        self.assertIn("static/app.js", html)
        self.assertNotIn("radial-gradient", html)

    def test_home_exposes_status_and_history_controls(self):
        html = self.client.get("/").get_data(as_text=True)

        self.assertIn("global-health", html)
        self.assertIn("clear-history", html)
        self.assertIn("panel-system", html)

    def test_health_reports_both_models(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["model_available"])
        self.assertTrue(response.json["text_model_available"])

    def test_video_feed_uses_mjpeg(self):
        response = self.client.get("/video-feed")

        self.assertEqual(response.status_code, 200)
        self.assertIn("multipart/x-mixed-replace", response.content_type)
        self.assertTrue(response.data.startswith(b"--frame"))

    def test_image_form_renders_predictions_and_preview(self):
        response = self.client.post(
            "/image",
            data={
                "image": (io.BytesIO(valid_jpeg()), "apple.jpg"),
                "max_results": "3",
            },
            content_type="multipart/form-data",
        )
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Granny Smith", html)
        self.assertIn("91.00%", html)
        self.assertIn("data:image/jpeg;base64,", html)

    def test_classify_api_keeps_original_contract(self):
        response = self.client.post(
            "/classify",
            data={
                "image": (io.BytesIO(valid_jpeg()), "apple.jpg"),
                "max_results": "3",
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["filename"], "apple.jpg")
        self.assertEqual(response.json["predictions"][0]["label"], "Granny Smith")

    def test_upload_rejects_invalid_content_even_with_image_extension(self):
        response = self.client.post(
            "/classify",
            data={"image": (io.BytesIO(b"not an image"), "fake.jpg")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("not a valid", response.json["error"])

    def test_upload_rejects_missing_file_and_bad_max_results(self):
        missing = self.client.post("/classify", data={})
        invalid_max = self.client.post(
            "/classify",
            data={
                "image": (io.BytesIO(valid_jpeg()), "apple.jpg"),
                "max_results": "11",
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(missing.status_code, 400)
        self.assertEqual(missing.json["error"], "image field is required")
        self.assertEqual(invalid_max.status_code, 400)
        self.assertIn("between 1 and 10", invalid_max.json["error"])

    def test_request_over_limit_returns_413(self):
        limited_app = create_app(
            {
                "TESTING": True,
                "MAX_CONTENT_LENGTH": 256,
                "IMAGE_SERVICE_FACTORY": FakeImageService,
                "TEXT_SERVICE_FACTORY": FakeTextService,
            }
        )
        response = limited_app.test_client().post(
            "/classify",
            data={"image": (io.BytesIO(b"a" * 2048), "large.jpg")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 413)
        self.assertIn("upload limit", response.json["error"])

    def test_compare_form_renders_similarity(self):
        response = self.client.post(
            "/compare",
            data={"first_text": "I like cats", "second_text": "I love cats"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("87.50%", response.get_data(as_text=True))

    def test_compare_api_returns_json_similarity(self):
        response = self.client.post(
            "/api/compare",
            json={"first_text": "I like cats", "second_text": "I love cats"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["percent"], 87.5)

    def test_embedding_api_returns_vector_dimension_and_sum(self):
        response = self.client.post("/embed", data={"text": "cat"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["dimension"], 3)
        self.assertEqual(response.json["sum"], 1.5)
        self.assertEqual(response.json["vector"], [0.25, 0.5, 0.75])

    def test_sentiment_api_accepts_sentiment_text_form_field(self):
        response = self.client.post(
            "/api/sentiment", data={"sentiment_text": "I am happy"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["label"], "positive")

    def test_sentiment_form_renders_both_scores(self):
        response = self.client.post(
            "/sentiment", data={"sentiment_text": "I am happy"}
        )
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Positive 80.00%", html)
        self.assertIn("Negative 20.00%", html)


if __name__ == "__main__":
    unittest.main()
