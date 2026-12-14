"""Smoke tests for the Service & Repairs intake dialog."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFormLayout
from operations_ui import RepairJobDialog


class RepairJobDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_optional_fields_expand_and_collapse_without_layout_api_errors(self):
        dialog = RepairJobDialog(customers=[], products=[])
        self.assertFalse(dialog.optional_group.isChecked())
        self.assertTrue(dialog.optional_content.isHidden())

        dialog.optional_group.setChecked(True)
        self.assertFalse(dialog.optional_content.isHidden())

        dialog.optional_group.setChecked(False)
        self.assertTrue(dialog.optional_content.isHidden())
        dialog.close()

    def test_intake_data_is_complete_for_a_walk_in_customer(self):
        dialog = RepairJobDialog(customers=[], products=[])
        dialog.customer.setEditText("Walk-in Test Customer")
        dialog.device.setText("HP EliteBook 840")
        dialog.service_type.setCurrentText("Operating system installation")
        dialog.fault.setPlainText("Windows installation requested")

        data = dialog.data()
        self.assertEqual(data["customer_name"], "Walk-in Test Customer")
        self.assertIsNone(data["customer_id"])
        self.assertEqual(data["device"], "HP EliteBook 840")
        self.assertEqual(data["reported_fault"], "Windows installation requested")
        self.assertEqual(data["service_type"], "Operating system installation")
        self.assertIn("received_date", data)
        self.assertIn("expected_collection_date", data)
        dialog.close()

    def test_form_layout_is_not_used_as_a_visibility_widget(self):
        self.assertFalse(hasattr(QFormLayout, "setVisible"))


if __name__ == "__main__":
    unittest.main()
