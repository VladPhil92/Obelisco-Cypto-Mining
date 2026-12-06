"""Exercise actual installed Tk widgets on graphical CI, without mining."""
import subprocess
import os

def check_launcher(python,root):
    script="""from pathlib import Path
from tempfile import TemporaryDirectory
from obelisco.launcher import create_window
from obelisco.preferences import load
from obelisco.workbench import TASKS,execute
from obelisco.history import History
from obelisco.analysis_cli import initialize
from obelisco.workspace_center import create_window as center_window
from unittest.mock import patch
import time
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
        initialize(workspace)
        key=History(workspace/'results'/'history.sqlite3').add(execute('plan'))
        center,fields,status=center_window(workspace,root)
        try:
            center.update()
            history=center.nametowidget('.panel.actions.history')
            def wait():
                end=time.monotonic()+30
                while history.instate(['disabled']):
                    if time.monotonic()>end:
                        raise TimeoutError('Workspace operation timeout')
                    center.update()
                    time.sleep(.02)
                assert status.get()=='Operación completada.'
            history.invoke()
            wait()
            assert key in center.nametowidget('.panel.reports')['values']
            fields['target'].set(str(Path(d)/'backup.json'))
            with patch('tkinter.messagebox.askyesno',return_value=True):
                center.nametowidget('.panel.actions.backup').invoke()
            wait()
            fields['source'].set(str(Path(d)/'backup.json'))
            fields['target'].set(str(Path(d)/'restored'))
            with patch('tkinter.messagebox.askyesno',return_value=True):
                center.nametowidget('.panel.actions.restore').invoke()
            wait()
            assert History(Path(d)/'restored'/'results'/'history.sqlite3').get(key)==execute('plan')
        finally:
            center.destroy()
        root.nametowidget('.panel.open').invoke()
        assert selection=={'workspace':workspace.resolve(),'initial_task':'evidence'}
        assert len(list((workspace/'experiments').iterdir()))==9
    finally:
        if not selection:
            root.destroy()
"""
    subprocess.run([str(python),"-X","utf8","-I","-c",script],cwd=root,
                   env=dict(os.environ),check=True,timeout=60)
