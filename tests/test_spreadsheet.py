import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from zirak_ai.spreadsheet import parse_model_plan, validate_plan, write_workbook


class SpreadsheetTests(unittest.TestCase):
    def test_validate_rejects_mismatched_rows_and_formula_safe_text(self):
        with self.assertRaises(ValueError):
            validate_plan({
                "title": "Budget",
                "columns": ["Item", "Amount"],
                "rows": [["Rent"]],
            })

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Budget.xlsx"
            write_workbook(path, {
                "title": 'Budget "draft"',
                "columns": ["Item", "Amount"],
                "rows": [["=HYPERLINK(\"https://example.invalid\")", 12.5]],
            })
            with zipfile.ZipFile(path) as workbook:
                workbook.testzip()
                sheet = ET.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
            namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            self.assertEqual(len(sheet.findall(".//x:row", namespace)), 2)
            cells = sheet.findall(".//x:c", namespace)
            self.assertEqual(cells[1].get("t"), "inlineStr")
            self.assertEqual(cells[2].get("t"), "inlineStr")
            self.assertEqual(cells[3].find("x:v", namespace).text, "12.5")

    def test_parse_valid_json_plan(self):
        plan = parse_model_plan(
            '{"title":"Tasks","columns":["Task"],"rows":[["Review"]] }'
        )
        self.assertEqual(plan["title"], "Tasks")
        self.assertEqual(plan["rows"], [["Review"]])


if __name__ == "__main__":
    unittest.main()
