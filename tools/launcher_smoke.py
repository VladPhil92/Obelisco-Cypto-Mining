"""Exercise actual installed Tk widgets on graphical CI, without mining."""
import subprocess
import os

def check_launcher(python,root):
    script="""from pathlib import Path
from tempfile import TemporaryDirectory
from obelisco.launcher import create_window
from obelisco.preferences import load
from obelisco.workbench import TASKS
with TemporaryDirectory() as d:
    workspace=Path(d)/'workspace'
    root,selection=create_window(workspace)
    try:
        root.update()
        assert not workspace.exists()
        root.nametowidget('.panel.diagnose').invoke()
        root.update()
        assert 'Validación física: pendiente.' in root.nametowidget('.panel.diagnostic').get('1.0','end')
        assert not workspace.exists()
        root.nametowidget('.panel.module').set(TASKS['evidence'][0])
        root.nametowidget('.panel.save').invoke()
        assert load(workspace)['initial_module']=='evidence'
        root.nametowidget('.panel.open').invoke()
        assert selection=={'workspace':workspace.resolve(),'initial_task':'evidence'}
        assert len(list((workspace/'experiments').iterdir()))==9
    finally:
        if not selection:
            root.destroy()
"""
    subprocess.run([str(python),"-X","utf8","-I","-c",script],cwd=root,
                   env=dict(os.environ),check=True,timeout=60)
