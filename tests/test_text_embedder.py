import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


PROJECT_DIR = Path(__file__).absolute().parents[1]
TEXT_APP_PATH = PROJECT_DIR / "text_enbedder" / "Enbedder.py"
TEXT_MODEL_PATH = (
    PROJECT_DIR / "text_enbedder" / "universal_sentence_encoder.tflite"
)


class TextEmbedderAppTests(unittest.TestCase):
    def create_app_test(self) -> AppTest:
        app_test = AppTest.from_file(TEXT_APP_PATH, default_timeout=30).run()
        self.assertEqual(list(app_test.exception), [])
        return app_test

    def test_bundled_model_and_dark_theme_are_available(self) -> None:
        self.assertTrue(TEXT_MODEL_PATH.is_file())

        config = (PROJECT_DIR / ".streamlit" / "config.toml").read_text(
            encoding="utf-8"
        )
        self.assertIn('base = "dark"', config)
        self.assertIn('backgroundColor = "#1e1e1e"', config)

    def test_text_embedding_tab_returns_a_vector(self) -> None:
        app_test = self.create_app_test()
        app_test.text_area(key="text1").set_value("Test the AI system").run()
        app_test.button(key="btn1").click().run(timeout=30)

        self.assertEqual(list(app_test.exception), [])
        self.assertTrue(app_test.success)
        self.assertTrue(any("มิติ" in item.value for item in app_test.markdown))

    def test_similarity_tab_returns_a_score(self) -> None:
        app_test = self.create_app_test()
        app_test.text_area(key="text2_1").set_value("I like cats").run()
        app_test.text_area(key="text2_2").set_value("I love cats").run()
        app_test.button(key="btn2").click().run(timeout=30)

        self.assertEqual(list(app_test.exception), [])
        self.assertTrue(
            any(
                "ผลลัพธ์ความคล้ายคลึง" in item.value
                for item in app_test.markdown
            )
        )
        self.assertTrue(app_test.success or app_test.info or app_test.warning)

    def test_sentiment_demo_returns_both_similarity_scores(self) -> None:
        app_test = self.create_app_test()
        app_test.text_area(key="text3").set_value("I am very happy today").run()
        app_test.button(key="btn3").click().run(timeout=30)

        self.assertEqual(list(app_test.exception), [])
        self.assertTrue(
            any("ความเป็นเชิงบวก" in item.value for item in app_test.info)
        )


if __name__ == "__main__":
    unittest.main()
