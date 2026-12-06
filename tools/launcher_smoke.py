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
from obelisco.dashboard import create_window as dashboard_window
from obelisco.treasury_gui import create_window as treasury_window
from obelisco.treasury_dashboard import example as treasury_example
from unittest.mock import patch
import time
import json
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
        dashboard,values,dstatus,external=dashboard_window(root)
        try:
            button=dashboard.nametowidget('panel.actions.refresh')
            button.invoke()
            end=time.monotonic()+20
            while button.instate(['disabled']):
                if time.monotonic()>end:
                    raise TimeoutError('Dashboard refresh timeout')
                dashboard.update()
                time.sleep(.02)
            assert dstatus.get()=='Diagnóstico actualizado.'
            assert values['power'].get()=='No disponible'
            assert not workspace.exists()
            meter=Path(d)/'meter.json'
            meter.write_text(json.dumps({'schema':1,'source':'operator_declared_external_meter',
                'scope':'whole_system_wall','started_at_utc':'2026-12-06T12:00:00Z',
                'ended_at_utc':'2026-12-06T12:10:00Z','energy_wh':5,
                'temperature_c':None,'temperature_location':None}),encoding='utf-8')
            with patch('tkinter.filedialog.askopenfilename',return_value=str(meter)):
                dashboard.nametowidget('panel.actions.import').invoke()
            end=time.monotonic()+20
            while button.instate(['disabled']):
                if time.monotonic()>end:
                    raise TimeoutError('Dashboard import timeout')
                dashboard.update()
                time.sleep(.02)
            assert dstatus.get()=='Diagnóstico actualizado.'
            assert '30.00 W' in external.get()
            assert values['power'].get()=='No disponible'
        finally:
            dashboard.destroy()
        with patch('obelisco.treasury_gui.launch') as open_treasury:
            root.nametowidget('.panel.treasury').invoke()
            open_treasury.assert_called_once_with(root)
        treasury,trees,tstatus=treasury_window(root)
        try:
            treasury.update()
            assert tstatus.get().startswith('SIN DATOS')
            treasury.nametowidget('panel.actions.example').invoke()
            assert tstatus.get().startswith('DEMOSTRACIÓN')
            dossier=Path(d)/'treasury-dashboard.local.json'
            dossier.write_text(json.dumps(treasury_example()),encoding='utf-8')
            original=dossier.read_bytes()
            with patch('tkinter.filedialog.askopenfilename',return_value=str(dossier)):
                treasury.nametowidget('panel.actions.import').invoke()
            assert tstatus.get().startswith('DEMOSTRACIÓN')
            assert dossier.read_bytes()==original
            rows=[trees['Economía'].item(i,'values') for i in trees['Economía'].get_children()]
            assert any(row[0]=='Excedente valorado' and row[1].startswith('490.00 COP') for row in rows)
            with patch('tkinter.filedialog.askopenfilename',return_value=''):
                treasury.nametowidget('panel.actions.import').invoke()
            assert tstatus.get().startswith('DEMOSTRACIÓN')
            dossier.write_text('{}',encoding='utf-8')
            with patch('tkinter.filedialog.askopenfilename',return_value=str(dossier)):
                treasury.nametowidget('panel.actions.import').invoke()
            assert tstatus.get().startswith('IMPORTACIÓN RECHAZADA')
            assert len(trees['Economía'].get_children())==1
            treasury.nametowidget('panel.actions.example').invoke()
            treasury.nametowidget('panel.actions.clear').invoke()
            assert tstatus.get().startswith('SIN DATOS')
            assert not workspace.exists()
        finally:
            treasury.destroy()
        root.nametowidget('.panel.module').set(TASKS['evidence'][0])
        root.nametowidget('.panel.save').invoke()
        assert load(workspace)['initial_module']=='evidence'
        initialize(workspace)
        expected=execute('plan')
        key=History(workspace/'results'/'history.sqlite3').add(expected)
        center,fields,status=center_window(workspace,root)
        try:
            center.update()
            history=center.nametowidget('panel.actions.history')
            def wait():
                end=time.monotonic()+30
                while history.instate(['disabled']):
                    if time.monotonic()>end:
                        raise TimeoutError('Workspace operation timeout')
                    center.update()
                    time.sleep(.02)
                return status.get()
            def passed():
                assert wait()=='Operación completada.', center.nametowidget('panel.result').get('1.0','end')
            history.invoke()
            passed()
            assert key in center.nametowidget('panel.reports')['values']
            fields['key'].set(key)
            fields['target'].set(str(Path(d)/'report.json'))
            with patch('tkinter.messagebox.askyesno',return_value=False):
                center.nametowidget('panel.actions.export').invoke()
            assert status.get()=='Operación cancelada.' and not (Path(d)/'report.json').exists()
            with patch('tkinter.messagebox.askyesno',return_value=True):
                center.nametowidget('panel.actions.export').invoke()
            passed()
            assert json.loads((Path(d)/'report.json').read_text(encoding='utf-8'))==expected
            fields['target'].set(str(Path(d)/'backup.json'))
            with patch('tkinter.messagebox.askyesno',return_value=True):
                center.nametowidget('panel.actions.backup').invoke()
            passed()
            fields['source'].set(str(Path(d)/'backup.json'))
            center.nametowidget('panel.actions.inspect').invoke()
            passed()
            fields['target'].set(str(Path(d)/'restored'))
            with patch('tkinter.messagebox.askyesno',return_value=True):
                center.nametowidget('panel.actions.restore').invoke()
            passed()
            assert History(Path(d)/'restored'/'results'/'history.sqlite3').get(key)==expected
            with patch('tkinter.messagebox.askyesno',return_value=True):
                center.nametowidget('panel.actions.restore').invoke()
            assert wait().startswith('Operación no completada.')
            assert History(Path(d)/'restored'/'results'/'history.sqlite3').get(key)==expected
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
