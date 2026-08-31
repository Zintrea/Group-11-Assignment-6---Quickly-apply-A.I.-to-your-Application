from pathlib import Path
import unittest


PROJECT_DIR = Path(__file__).absolute().parents[1]
LAUNCHER_PATH = PROJECT_DIR / "launcher.ps1"
IMAGE_BATCH_PATH = PROJECT_DIR / "เปิด Image Classifier.bat"
TEXT_BATCH_PATH = PROJECT_DIR / "เปิด Text Embedder.bat"


class UnifiedLauncherTests(unittest.TestCase):
    def test_both_legacy_options_open_the_same_flask_app(self):
        launcher = LAUNCHER_PATH.read_text(encoding="utf-8")

        self.assertIn('[ValidateSet("image", "text")]', launcher)
        self.assertEqual(launcher.count('RunAction = "web"'), 2)
        self.assertEqual(
            launcher.count('BrowserUrl = "http://127.0.0.1:5000"'), 2
        )
        self.assertNotIn("8501", launcher)
        self.assertNotIn("streamlit", launcher.lower())

    def test_both_batch_files_keep_working(self):
        image_batch = IMAGE_BATCH_PATH.read_text(encoding="utf-8")
        text_batch = TEXT_BATCH_PATH.read_text(encoding="utf-8")

        self.assertIn('launcher.ps1" -App image', image_batch)
        self.assertIn('launcher.ps1" -App text', text_batch)
        self.assertIn("Unified Flask AI Lab", image_batch)
        self.assertIn("Unified Flask AI Lab", text_batch)

    def test_runtime_no_longer_has_streamlit_action(self):
        runtime = (PROJECT_DIR / "run.ps1").read_text(encoding="utf-8")
        requirements = (PROJECT_DIR / "requirements.txt").read_text(
            encoding="utf-8"
        )

        self.assertNotIn('"text" {', runtime)
        self.assertNotIn("streamlit", requirements.lower())
        self.assertIn("opencv-contrib-python", requirements)


if __name__ == "__main__":
    unittest.main()
