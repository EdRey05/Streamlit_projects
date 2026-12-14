from unittest import TestCase
import pandas as pd
from km_inputs import prepare_cohort, usable_groups


class CohortTests(TestCase):
    def test_reversed_labels(self):
        for labels in [["dead", "0"], ["1", "0"], [1, 0]]:
            source = pd.DataFrame({"t": [1, 2], "e": labels})
            data, unknown, invalid = prepare_cohort(source, "t", "e", labels[:1], labels[1:])
            self.assertEqual(data.e.tolist(), [0, 1])
            self.assertEqual(source.e.tolist(), labels)
            self.assertEqual(unknown + invalid, 0)

    def test_multiple_labels_and_exclusions(self):
        source = pd.DataFrame({"t": [0, 1, 2, None, -1, 4, 5, float("inf")],
                               "e": ["a", "b", "c", "a", "b", None, "0", "c"]})
        data, unknown, invalid = prepare_cohort(source, "t", "e", ["a"], ["b", "c"])
        self.assertEqual(data.e.tolist(), [0, 1, 1])
        self.assertEqual((unknown, invalid), (2, 3))
        with self.assertRaises(ValueError):
            prepare_cohort(source, "t", "e", ["b"], ["b", "c"])

    def test_empty_group_and_optional_missing_value(self):
        group = pd.DataFrame({"t": [1, None], "e": [0, 1], "other": [None, None]})
        usable, skipped = usable_groups({"a": group, "b": group.iloc[1:]}, "t", "e")
        self.assertEqual((list(usable), len(usable["a"]), skipped), (["a"], 1, 1))
