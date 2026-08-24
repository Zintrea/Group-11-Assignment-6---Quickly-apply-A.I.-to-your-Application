import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app


class ImageClassifierAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.upload_directory = Path(self.temporary_directory.name)
        self.app = create_app(
            {
                "TESTING": True,
                "UPLOAD_FOLDER": str(self.upload_directory),
                "MAX_CONTENT_LENGTH": 1024 * 1024,
            }
        )
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def assert_upload_directory_is_empty(self) -> None:
        self.assertEqual(list(self.upload_directory.iterdir()), [])

    def test_home_page_is_available(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"AI Image Classifier", response.data)

    def test_stylesheet_protects_dark_hidden_layout_states(self) -> None:
        stylesheet_path = Path(__file__).absolute().parents[1] / "static" / "styles.css"
        stylesheet = stylesheet_path.read_text(encoding="utf-8")

        self.assertIn("color-scheme: dark", stylesheet)
        self.assertIn("[hidden]", stylesheet)
        self.assertIn("display: none !important", stylesheet)
        self.assertIn("align-items: start", stylesheet)

    def test_health_reports_the_bundled_model(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["model_available"])
        self.assertEqual(response.json["model"], "efficientnet_lite0.tflite")

    def test_classify_requires_an_image(self) -> None:
        response = self.client.post("/classify", data={})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"], "image field is required")

    def test_classify_rejects_an_unsupported_extension(self) -> None:
        response = self.client.post(
            "/classify",
            data={"image": (io.BytesIO(b"not-an-image"), "notes.txt")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"], "only JPG and PNG images are allowed")

    def test_classify_rejects_an_empty_image(self) -> None:
        response = self.client.post(
            "/classify",
            data={"image": (io.BytesIO(b""), "empty.jpg")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"], "uploaded image is empty")
        self.assert_upload_directory_is_empty()

    def test_classify_rejects_invalid_max_results(self) -> None:
        response = self.client.post(
            "/classify",
            data={
                "image": (io.BytesIO(b"image"), "test.jpg"),
                "max_results": "11",
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("between 1 and 10", response.json["error"])
        self.assert_upload_directory_is_empty()

    @patch("app.classify_image")
    def test_classify_returns_predictions_and_removes_upload(
        self, mocked_classify_image
    ) -> None:
        mocked_classify_image.return_value = [
            {"label": "Granny Smith", "score": 0.91, "index": 948}
        ]

        response = self.client.post(
            "/classify",
            data={
                "image": (io.BytesIO(b"image-bytes"), "apple.jpg"),
                "max_results": "3",
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["filename"], "apple.jpg")
        self.assertEqual(response.json["predictions"][0]["label"], "Granny Smith")
        self.assertEqual(mocked_classify_image.call_args.kwargs["max_results"], 3)
        self.assert_upload_directory_is_empty()

    @patch("app.classify_image", side_effect=RuntimeError("classifier failed"))
    def test_classify_removes_upload_after_failure(self, _mocked_classifier) -> None:
        with self.assertLogs(self.app.logger, level="ERROR"):
            response = self.client.post(
                "/classify",
                data={"image": (io.BytesIO(b"image-bytes"), "apple.jpg")},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json["error"], "image classification failed")
        self.assert_upload_directory_is_empty()

    def test_classify_rejects_a_request_over_the_size_limit(self) -> None:
        limited_app = create_app(
            {
                "TESTING": True,
                "UPLOAD_FOLDER": str(self.upload_directory),
                "MAX_CONTENT_LENGTH": 256,
            }
        )
        response = limited_app.test_client().post(
            "/classify",
            data={"image": (io.BytesIO(b"a" * 2048), "large.jpg")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 413)
        self.assertIn("upload limit", response.json["error"])
        self.assert_upload_directory_is_empty()


if __name__ == "__main__":
    unittest.main()
