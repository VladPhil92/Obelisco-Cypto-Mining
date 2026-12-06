import io
import unittest
import zipfile
from tools.build_analysis import verify_wheel_metadata
from obelisco import __version__


class WheelMetadataAuditTests(unittest.TestCase):
    def check(self, entry=None, metadata=None, wheel=None):
        prefix="obelisco_analysis-"+__version__+".dist-info/"
        if entry is None:
            entry="[console_scripts]\nobelisco-console = obelisco.analysis_cli:main\n"
        if metadata is None:
            metadata="Metadata-Version: 2.4\nName: obelisco-analysis\nVersion: "+__version__+"\nRequires-Python: >=3.10\n\n"
        if wheel is None:
            wheel="Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
        with zipfile.ZipFile(io.BytesIO(),"w") as z:
            z.writestr(prefix+"entry_points.txt",entry)
            z.writestr(prefix+"METADATA",metadata)
            z.writestr(prefix+"WHEEL",wheel)
            verify_wheel_metadata(z,prefix)

    def test_expected_metadata(self):
        self.check()

    def test_wrong_or_extra_entrypoints(self):
        for entry in ("[console_scripts]\nobelisco-console=obelisco.cli:main\n",
                      "[console_scripts]\nobelisco-console=obelisco.analysis_cli:main\nextra=other:main\n",
                      "[DEFAULT]\nextra=other:main\n[console_scripts]\nobelisco-console=obelisco.analysis_cli:main\n",
                      "[console_scripts]\nobelisco-console=obelisco.analysis_cli:main\n[gui_scripts]\nextra=other:main\n"):
            with self.subTest(entry=entry),self.assertRaises(ValueError):
                self.check(entry=entry)

    def test_runtime_dependency_and_duplicate_version(self):
        base="Metadata-Version: 2.4\nName: obelisco-analysis\nVersion: "+__version__+"\nRequires-Python: >=3.10\n"
        for extra in ("Requires-Dist: unexpected\n","Version: "+__version__+"\n","Provides-Extra: optional\n"):
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                self.check(metadata=base+extra+"\n")

    def test_wrong_platform_tag(self):
        with self.assertRaises(ValueError):
            self.check(wheel="Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: cp312-cp312-win_amd64\n")
