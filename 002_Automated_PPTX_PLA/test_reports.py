from io import BytesIO
import pandas as pd  # Load before temporarily patching sys.modules.
from unittest import TestCase
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

from PIL import Image
from pptx import Presentation

ui = MagicMock()
ui.session_state = {}
ui.columns.side_effect = lambda sizes, **kwargs: [MagicMock() for _ in sizes]
with patch.dict("sys.modules", streamlit=ui, streamlit_option_menu=MagicMock()):
    import app


def upload(count, root="Data"):
    stream = BytesIO()
    stream.name = "renamed.zip"
    image = BytesIO()
    Image.new("RGB", (8, 8)).save(image, "JPEG")
    with ZipFile(stream, "w") as archive:
        rows = ["Image used,Cell quantified,Particle count threshold,Particle count maxima"]
        for i in range(count):
            rows.append(f"MAX_A.tif,{i}_1.roi,4,5")
            for kind, tag in (("Fluorescence", 2), ("T_Particles", 1), ("FM_Particles", 1)):
                archive.writestr(f"{root}/Run/Cropped cells/{kind}/A/{i}_{tag}.jpg", image.getvalue())
        archive.writestr(f"{root}/Run/Quantification/Results.csv", "\n".join(rows))
    return stream


class ReportTests(TestCase):
    def test_decks(self):
        ui.button.return_value = True
        for mode, count, expected in [("Both", 21, 2), ("Thresholding only", 1, 1),
                                      ("Find Maxima only", 1, 1)]:
            ui.radio.return_value = mode
            ui.file_uploader.return_value = upload(count)
            app.load_first_page()
            self.assertEqual(len(ui.session_state["decks"]), expected)
            for data in ui.session_state["decks"].values():
                deck = Presentation(BytesIO(data))
                self.assertEqual(len(deck.slides), len(Presentation(app.TEMPLATE).slides) + (count + 19) // 20)
        ui.file_uploader.return_value = upload(1, "nested/Data")
        app.load_first_page()
        self.assertNotIn("decks", ui.session_state)
        ui.error.assert_called()
