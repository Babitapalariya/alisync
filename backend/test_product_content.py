import json
import unittest

from alisync_app.aliexpress import _parse_product


class ProductContentTests(unittest.TestCase):
    def parse(self, base):
        return _parse_product({"aliexpress_ds_product_get_response": {
            "result": {"ae_item_base_info_dto": base}}})

    def test_description_and_review_summary_survive_serialization(self):
        html = '<p>Supplier description</p><img src="https://example.com/item.jpg">'
        mobile = '{"version":"2.0.0","moduleList":[]}'
        data = json.loads(json.dumps(self.parse({
            "product_id": 123, "detail": html, "mobile_detail": mobile,
            "avg_evaluation_rating": "4.9", "evaluation_count": "353"})))
        self.assertEqual(data["description"], html)
        self.assertEqual(data["description_format"], "html")
        self.assertEqual(data["mobile_description"], mobile)
        self.assertEqual(data["reviews"]["average_rating"], data["avg_rating"])
        self.assertEqual(data["reviews"]["total_count"], data["review_count"])
        self.assertIsNone(data["reviews"]["items"])
        self.assertEqual(data["reviews"]["items_status"], "not_provided_by_upstream")

    def test_missing_content_is_unknown_not_invented(self):
        data = self.parse({"product_id": 123})
        self.assertIsNone(data["description"])
        self.assertIsNone(data["description_format"])
        self.assertIsNone(data["mobile_description"])
        self.assertIsNone(data["reviews"]["total_count"])
        self.assertIsNone(data["reviews"]["items"])

    def test_zero_reviews_is_preserved(self):
        data = self.parse({"product_id": 123, "evaluation_count": 0})
        self.assertEqual(data["review_count"], 0)
        self.assertEqual(data["reviews"]["total_count"], 0)


if __name__ == "__main__":
    unittest.main()
