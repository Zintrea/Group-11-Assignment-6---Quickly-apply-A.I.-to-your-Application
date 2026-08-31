"""Server-side webcam capture and MJPEG encoding for Flask."""

import os
from threading import Lock
from typing import Callable, Iterator

import cv2
import numpy as np

from services.image_service import ImageClassifierService


MJPEG_BOUNDARY = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"


class CameraStream:
    """Provide one serialized server-webcam stream with annotated predictions."""

    def __init__(
        self,
        image_service: ImageClassifierService,
        camera_index: int = 0,
        capture_factory: Callable[[int], object] | None = None,
    ) -> None:
        self.image_service = image_service
        self.camera_index = camera_index
        self.capture_factory = capture_factory or self._open_camera
        self._stream_lock = Lock()

    @staticmethod
    def _open_camera(index: int):
        backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        return cv2.VideoCapture(index, backend)

    def generate(self) -> Iterator[bytes]:
        """Yield multipart JPEG frames until the browser disconnects."""
        if not self._stream_lock.acquire(blocking=False):
            yield self._encode_error_frame("Camera is already in use")
            return

        capture = None
        try:
            capture = self.capture_factory(self.camera_index)
            if not capture.isOpened():
                yield self._encode_error_frame("Unable to open webcam")
                return

            while True:
                available, frame = capture.read()
                if not available:
                    yield self._encode_error_frame("Unable to read webcam frame")
                    return

                try:
                    predictions = self.image_service.classify_frame(
                        frame, max_results=3
                    )
                    self._draw_predictions(frame, predictions)
                except Exception:
                    self._draw_message(frame, "Classification unavailable")

                yield self._encode_frame(frame)
        finally:
            if capture is not None:
                capture.release()
            self._stream_lock.release()

    @staticmethod
    def _draw_predictions(frame, predictions) -> None:
        overlay_height = max(74, 42 + 30 * len(predictions))
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (frame.shape[1], overlay_height), (20, 20, 20), -1)
        cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)
        cv2.putText(
            frame,
            "REALTIME TOP 3",
            (18, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            (78, 201, 176),
            2,
            cv2.LINE_AA,
        )
        for rank, prediction in enumerate(predictions, start=1):
            label = str(prediction["label"])
            score = float(prediction["score"]) * 100
            cv2.putText(
                frame,
                f"{rank}. {label}  {score:.1f}%",
                (18, 28 + rank * 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.56,
                (245, 245, 245),
                1,
                cv2.LINE_AA,
            )

    @staticmethod
    def _draw_message(frame, message: str) -> None:
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 58), (25, 25, 25), -1)
        cv2.putText(
            frame,
            message,
            (18, 36),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            (90, 120, 255),
            2,
            cv2.LINE_AA,
        )

    @classmethod
    def _encode_error_frame(cls, message: str) -> bytes:
        frame = np.full((360, 640, 3), 24, dtype=np.uint8)
        cls._draw_message(frame, message)
        return cls._encode_frame(frame)

    @staticmethod
    def _encode_frame(frame) -> bytes:
        encoded, jpeg = cv2.imencode(".jpg", frame)
        if not encoded:
            raise RuntimeError("Unable to encode webcam frame")
        return MJPEG_BOUNDARY + jpeg.tobytes() + b"\r\n"
