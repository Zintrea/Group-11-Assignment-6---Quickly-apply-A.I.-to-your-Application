import unittest

from services.image_service import TEST_IMAGE_PATH, get_image_service
from services.text_service import get_text_service


class MediaPipeServiceIntegrationTests(unittest.TestCase):
    def test_image_model_is_reused_and_classifies_sample(self):
        first_service = get_image_service()
        second_service = get_image_service()
        predictions = first_service.classify_path(TEST_IMAGE_PATH, max_results=3)

        self.assertIs(first_service, second_service)
        self.assertEqual(len(predictions), 3)
        self.assertIn("label", predictions[0])
        self.assertIn("score", predictions[0])

    def test_text_model_compares_words_and_sentences(self):
        service = get_text_service()
        word_similarity = service.compare("cat", "kitten")
        sentence_similarity = service.compare("I like cats", "I love cats")
        vector = service.embed("cat")

        self.assertIsInstance(word_similarity, float)
        self.assertIsInstance(sentence_similarity, float)
        self.assertGreater(len(vector), 0)
        self.assertTrue(all(isinstance(value, float) for value in vector))

    def test_sentiment_demo_returns_label_and_both_scores(self):
        result = get_text_service().sentiment("I am very happy today")

        self.assertIn(result["label"], {"positive", "negative"})
        self.assertIsInstance(result["positive"], float)
        self.assertIsInstance(result["negative"], float)


if __name__ == "__main__":
    unittest.main()
