import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import types

from vietfintab import mapping, serialization, html_export
from vietfintab.evaluation import collect_html_files, remove_text_from_html

ROOT = Path(__file__).resolve().parents[1]


def original_functions(name, imports):
    text = (ROOT / 'legacy/workspace/sample-4-5-26 copy' / name).read_text()
    tree = ast.parse(text)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    namespace = dict(imports)
    exec(compile(ast.Module(body=functions, type_ignores=[]), name, 'exec'), namespace)
    return namespace


class CoreTests(unittest.TestCase):
    def test_original_annotation_exports(self):
        import html
        old_md = original_functions('convert_to_markdown.py', {})
        old_html = original_functions('convert_labels_json_to_html.py', {'html': html})
        files = sorted((ROOT / 'data/sample/labels').glob('*.json'))
        self.assertTrue(files)
        for path in files:
            data = json.loads(path.read_text())
            if not data.get('cells'):
                continue
            with self.subTest(path=path.name):
                self.assertEqual(serialization.json_to_md_pretty(data), old_md['json_to_md_pretty'](data))
                self.assertEqual(html_export.json_to_html(data), old_html['json_to_html'](data))

    def test_mapping_and_merged_cell(self):
        import math
        old = original_functions('match.py', {'math': math})
        rows = [{'bbox': [0, 0, 20, 10]}, {'bbox': [0, 10, 20, 20]}]
        cols = [{'bbox': [0, 0, 10, 20]}, {'bbox': [10, 0, 20, 20]}]
        spans = [{'bbox': [0, 0, 20, 10], 'row_nums': [0], 'column_nums': [0, 1]}]
        cells = mapping.build_cells(rows, cols, spans)
        self.assertEqual(cells, old['build_cells'](rows, cols, spans))
        self.assertEqual(len(cells), 3)
        items = [{'bbox': [1, 1, 4, 4], 'text': 'Tiền'}, {'bbox': [30, 30, 40, 40], 'text': '100'}]
        actual = mapping.match_text_to_cells(copy.deepcopy(cells), items)
        self.assertEqual(actual, old['match_text_to_cells'](copy.deepcopy(cells), items))
        # Preserve the original zero-IoU behavior for reproducibility.
        self.assertIn('100', actual[0]['text'])
        md = serialization.json_to_md_pretty({'cells': actual})
        self.assertIn('{span=1A rs=1 cs=2}', md)
        self.assertIn('{ref=1A}', md)

    def test_pairing_rejects_ambiguous_stems(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / 'x.md').write_text('<table></table>')
            (folder / 'x.html').write_text('<table></table>')
            with self.assertRaises(ValueError):
                collect_html_files(folder)

    def test_structure_text_removal(self):
        self.assertEqual(remove_text_from_html('<td rowspan="2"><b>100</b></td>'), '<td rowspan="2"></td>')

    def test_pipeline_outputs_and_failure_report(self):
        from vietfintab.pipeline import extract_batch
        ocr = types.ModuleType('vncv.ocr')
        ocr.extract_text = lambda *a, **k: [{'box': [[1, 1], [9, 1], [9, 9], [1, 9]], 'text': '123'}]
        objects = [{'label': 'table row', 'bbox': [0, 0, 10, 10]},
                   {'label': 'table column', 'bbox': [0, 0, 10, 10]}]
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            inputs = root / 'inputs'
            inputs.mkdir()
            (inputs / 'a.png').touch()
            (inputs / 'b.png').touch()
            checkpoint = root / 'model.pth'
            checkpoint.touch()
            with patch.dict('sys.modules', {'vncv': types.ModuleType('vncv'), 'vncv.ocr': ocr}), \
                 patch('vietfintab.pipeline.table_structure_rec', side_effect=[objects, ValueError('bad image')]):
                with self.assertRaises(SystemExit):
                    extract_batch(inputs, root / 'out', checkpoint)
            report = json.loads((root / 'out/run.json').read_text())
            self.assertEqual(report['succeeded'], ['a.png'])
            self.assertEqual(report['failed'][0]['image'], 'b.png')
            self.assertFalse(report['llm_enabled'])
            raw_cells = json.loads((root / 'out/a/tatr_cells.json').read_text())
            mapped = json.loads((root / 'out/a/mapped_cells.json').read_text())
            self.assertNotIn('text', raw_cells['cells'][0])
            self.assertEqual(mapped['cells'][0]['text'], '123')
            with self.assertRaises(FileExistsError):
                extract_batch(inputs, root / 'out', checkpoint)


if __name__ == '__main__':
    unittest.main()
