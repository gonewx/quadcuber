from copy import deepcopy
import importlib.util
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location("ring_preview",Path(__file__).with_name("build-preview.py"))
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class SourceAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = app.sections(Path(sys.argv.pop(1)).read_text())

    def test_exact_author_order_and_counts(self):
        groups, frames = app.audit_positions(self.source)
        self.assertEqual([len(g) for g in groups.values()], [73, 87, 87])
        self.assertEqual([f["movingCount"] for f in frames], [0,87,87,174,348,348])
        self.assertEqual([f["sourceRoots"] for f in frames], [988]*6)
        self.assertEqual([f["visibleRoots"] for f in frames], [940]*6)
        self.assertEqual(frames[-1]["openingEachHalfMm"], 6.625)

    def test_fixed_f_cannot_move_by_an_accidental_wrong_binding(self):
        blocks = deepcopy(self.source)
        root = [k for k in blocks if k.endswith("r-lower-only.ldr")][0]
        i = blocks[root].index("0 // F lower") + 1
        a = blocks[root][i].split(); a[3] = "33.125"; blocks[root][i] = " ".join(a)
        with self.assertRaisesRegex(ValueError, "F:lower"):
            app.audit_positions(blocks)

    def test_wrong_sign_and_source_identity_rejected(self):
        src = deepcopy(self.source)
        root = [k for k in src if k.endswith("r-upper-only.ldr")][0]
        i = src[root].index("0 // R upper") + 1
        a = src[root][i].split(); a[3] = "33.125"; src[root][i] = " ".join(a)
        with self.assertRaisesRegex(ValueError, "R:upper"):
            app.audit_positions(src)
        with self.assertRaisesRegex(ValueError, "source identities"):
            app.audit_positions(dict(reversed(list(self.source.items()))))


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
