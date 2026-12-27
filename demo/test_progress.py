import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src import gui


class ProgressTest(unittest.TestCase):
    def setUp(self):
        self.app = gui.WebUI(share=False)
        self.upload = SimpleNamespace(name="synthetic.nii.gz")

    @patch.object(gui, "load_pred_volume_to_numpy", return_value=[0, 1, 2])
    @patch.object(gui, "load_ct_to_numpy", return_value=[0, 1, 2])
    @patch.object(gui, "nifti_to_obj")
    @patch.object(gui, "run_model")
    def test_progress_starts_fresh_for_each_run(self, *mocks):
        first = self.app.process(self.upload)
        initial = next(first)
        self.assertEqual(initial[:2], (gui.gr.skip(), gui.gr.skip()))
        self.assertNotEqual(next(first)[2], initial[2])

        second = self.app.process(self.upload)
        self.assertEqual(next(second), initial)
        model, slider, message = list(first)[-1]
        self.assertEqual(model, "./prediction.obj")
        self.assertEqual(slider.maximum, 2)
        self.assertIn("complete", message)
        self.assertNotIn(self.upload.name, message)

    @patch.object(gui, "nifti_to_obj")
    @patch.object(gui, "run_model", side_effect=RuntimeError("internal detail"))
    def test_failure_does_not_forward_server_details(self, run_model, convert):
        updates = self.app.process(self.upload)
        next(updates)
        with self.assertLogs(gui.LOGGER, level="ERROR"):
            _, _, message = next(updates)
        self.assertIn("failed", message)
        self.assertNotIn("internal detail", message)
        with self.assertRaises(gui.gr.Error):
            next(updates)
        convert.assert_not_called()
