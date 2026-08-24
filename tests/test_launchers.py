"""Tests for the Windows one-click application launchers."""

from pathlib import Path
import unittest


PROJECT_DIR = Path(__file__).resolve().parents[1]
LAUNCHER_PATH = PROJECT_DIR / "launcher.ps1"
IMAGE_BATCH_PATH = PROJECT_DIR / "เปิด Image Classifier.bat"
TEXT_BATCH_PATH = PROJECT_DIR / "เปิด Text Embedder.bat"


class OneClickLauncherTests(unittest.TestCase):
    def test_shared_launcher_supports_both_applications(self):
        launcher = LAUNCHER_PATH.read_text(encoding="utf-8")

        self.assertIn('[ValidateSet("image", "text")]', launcher)
        self.assertIn('RunAction = "web"', launcher)
        self.assertIn('RunAction = "text"', launcher)
        self.assertIn("http://127.0.0.1:5000/health", launcher)
        self.assertIn("http://127.0.0.1:8501/_stcore/health", launcher)
        self.assertIn('RequiredPackages = @("flask", "mediapipe")', launcher)
        self.assertIn('RequiredPackages = @("mediapipe", "streamlit")', launcher)
        self.assertIn('Invoke-TaskRunScript -Action "setup"', launcher)
        self.assertIn("Start-Process $BrowserUrl", launcher)

    def test_image_batch_file_calls_shared_launcher(self):
        batch_file = IMAGE_BATCH_PATH.read_text(encoding="utf-8")

        self.assertIn('launcher.ps1" -App image', batch_file)
        self.assertIn("if not", batch_file.lower())
        self.assertIn("pause", batch_file.lower())

    def test_text_batch_file_calls_shared_launcher(self):
        batch_file = TEXT_BATCH_PATH.read_text(encoding="utf-8")

        self.assertIn('launcher.ps1" -App text', batch_file)
        self.assertIn("if not", batch_file.lower())
        self.assertIn("pause", batch_file.lower())


if __name__ == "__main__":
    unittest.main()
