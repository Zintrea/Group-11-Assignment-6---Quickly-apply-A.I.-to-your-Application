import unittest

import numpy as np

from services.camera_service import CameraStream


class FakeImageService:
    def classify_frame(self, _frame, max_results=3):
        return [
            {"label": "object", "score": 0.75, "index": 1}
        ][:max_results]


class FakeCapture:
    def __init__(self, opened=True):
        self.opened = opened
        self.released = False

    def isOpened(self):
        return self.opened

    def read(self):
        return True, np.zeros((120, 160, 3), dtype=np.uint8)

    def release(self):
        self.released = True


class CameraStreamTests(unittest.TestCase):
    def test_stream_encodes_annotated_jpeg_and_releases_camera(self):
        capture = FakeCapture()
        stream = CameraStream(
            FakeImageService(), capture_factory=lambda _index: capture
        )
        generator = stream.generate()

        frame = next(generator)
        generator.close()

        self.assertTrue(frame.startswith(b"--frame"))
        self.assertIn(b"Content-Type: image/jpeg", frame)
        self.assertTrue(capture.released)

    def test_unavailable_camera_returns_visible_error_frame(self):
        capture = FakeCapture(opened=False)
        stream = CameraStream(
            FakeImageService(), capture_factory=lambda _index: capture
        )

        frames = list(stream.generate())

        self.assertEqual(len(frames), 1)
        self.assertTrue(frames[0].startswith(b"--frame"))
        self.assertTrue(capture.released)


if __name__ == "__main__":
    unittest.main()

