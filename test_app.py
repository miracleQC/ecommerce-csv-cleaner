import json
import unittest
import xml.etree.ElementTree as ET

from streamlit.testing.v1 import AppTest

from app import DEMO, clean, export, read_catalog


class CatalogTests(unittest.TestCase):
    def test_demo(self):
        df, sep = read_catalog(DEMO.encode())
        result, removed, report = clean(df, columns=["Kategoria"])
        self.assertEqual((len(result), len(removed), report["Uzupełnione"].sum()), (6, 2, 2))
        self.assertEqual(result.isna().sum().sum(), 2)
        self.assertEqual(result.iloc[0, 0], "0001")
        self.assertEqual(sep, ";")

    def test_exports(self):
        data = 'SKU,Opis & cechy,Cena\n001,"Żółć, <A> & B",\n001,NA,0\n'
        df, sep = read_catalog(data.encode("cp1250"), "cp1250")
        result, _, _ = clean(df)
        self.assertEqual(len(result), 2)
        self.assertEqual(read_catalog(export(result, "CSV", sep))[0].values.tolist(), df.values.tolist())
        records = json.loads(export(result, "JSON", sep))
        self.assertIsNone(records[0]["Cena"])
        self.assertEqual(records[1]["Opis & cechy"], "NA")
        xml = ET.fromstring(export(result, "XML", sep))
        self.assertEqual(xml[0][1].text, "Żółć, <A> & B")

    def test_invalid(self):
        for data in (b"", b"a;a\n1;2", b"a;b\n1;2;3", b"sku\n"):
            with self.assertRaises(ValueError):
                read_catalog(data, sep=";")

    def test_ui(self):
        ui = AppTest.from_file("app.py").run(timeout=15)
        self.assertFalse(ui.exception)
        self.assertEqual([m.value for m in ui.metric], ["6", "2", "2", "2"])
        ui.checkbox[1].uncheck().run()
        self.assertEqual(ui.metric[0].value, "8")
        for fmt in ("XML", "JSON"):
            ui.radio[0].set_value(fmt).run()
            self.assertFalse(ui.exception)


if __name__ == "__main__":
    unittest.main()
