import tempfile
import unittest
import zipfile
from pathlib import Path
from tools.build_analysis import stage, verify_archive, verify_source_members

class DistributionIntegrityTests(unittest.TestCase):
    def test_exact_source_payload_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source"
            source.mkdir()
            stage(source)
            portable=root/"test.pyz"
            def archive():
                with zipfile.ZipFile(portable,"w") as z:
                    for p in source.rglob("*"):
                        if p.is_file() and p.name!="pyproject.toml":
                            z.write(p,p.relative_to(source).as_posix())
            archive()
            verify_archive(portable)
            verify_source_members(portable)
            (source/"obelisco/web_assets/style.css").write_text("body{}",encoding="utf-8")
            archive()
            verify_archive(portable)
            with self.assertRaises(ValueError):
                verify_source_members(portable)
