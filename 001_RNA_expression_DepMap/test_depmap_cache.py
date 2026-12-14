from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock

from depmap_cache import load_csv, invalidate_preview


class CacheTests(TestCase):
    def test_invalid_download_and_retry(self):
        with TemporaryDirectory(dir=".") as folder:
            path = Path(folder) / "data.csv"
            response = MagicMock()
            blocks = response.__enter__.return_value.iter_content
            blocks.return_value = [b",Gene\nA\n"]
            with self.assertRaises(ValueError):
                load_csv(path, {"Unnamed: 0"}, lambda: response)
            self.assertEqual(list(path.parent.iterdir()), [])
            blocks.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                load_csv(path, {"Unnamed: 0"}, lambda: response)
            self.assertFalse(path.exists())
            blocks.side_effect = None
            blocks.return_value = [b",Gene\nA,1\n"]
            self.assertEqual(load_csv(path, {"Unnamed: 0"}, lambda: response).shape, (1, 2))
            self.assertTrue(path.exists())

    def test_selection(self):
        state = dict(keep_cells_final=["A"], preview_cells=("A",), excel_data=b"A")
        invalidate_preview(state)
        self.assertIn("excel_data", state)
        state["keep_cells_final"] = ["B"]
        invalidate_preview(state)
        self.assertNotIn("excel_data", state)
        self.assertTrue(state["df_to_plot"].empty)
