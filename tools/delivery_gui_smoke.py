"""Graphical acceptance for the actual extracted native analysis candidate."""
from pathlib import Path
from threading import Event
import time
from tools import delivery_gui
from unittest.mock import patch
from tools.delivery_gui import create_window
from obelisco import __version__

def check(source,parent,inventory,digest):
    root,values,status=create_window()
    target=Path(parent)/("Obelisco-"+__version__)
    try:
        root.update_idletasks()
        for k,v in {"source":source,"parent":parent,"inventory":inventory,"digest":digest}.items():
            values[k].set(str(v))
        verify=root.nametowidget(".panel.actions.verify")
        install=root.nametowidget(".panel.actions.install")
        remove=root.nametowidget(".panel.actions.remove")
        def wait():
            end=time.monotonic()+90
            while verify.instate(["disabled"]):
                if time.monotonic()>end:
                    raise TimeoutError("Graphical delivery did not finish.")
                root.update()
                time.sleep(.02)
            root.update()
        # Hold the explicit verification briefly to prove the Tk loop remains responsive.
        original=delivery_gui.perform
        entered,release,heartbeat=Event(),Event(),Event()
        def delayed(*args,**kwargs):
            entered.set()
            if not release.wait(10):
                raise TimeoutError("Test gate timed out.")
            return original(*args,**kwargs)
        with patch("tools.delivery_gui.perform",side_effect=delayed):
            try:
                verify.invoke()
                assert entered.wait(5)
                assert verify.instate(["disabled"]) and install.instate(["disabled"])
                root.after(1,heartbeat.set)
                end=time.monotonic()+3
                while not heartbeat.is_set() and time.monotonic()<end:
                    root.update()
                    time.sleep(.01)
                assert heartbeat.is_set()
                assert not target.exists()
            finally:
                release.set()
            wait()
        assert status.get().startswith("Integridad comprobada:")
        assert not target.exists()
        with patch("tkinter.messagebox.askyesno",return_value=False):
            install.invoke()
        wait()
        assert status.get()=="Operación cancelada." and not target.exists()
        with patch("tkinter.messagebox.askyesno",return_value=True):
            install.invoke()
        wait()
        assert status.get().startswith("Instalación verificada:") and target.is_dir()
        with patch("tkinter.messagebox.askyesno",return_value=False):
            remove.invoke()
        wait()
        assert target.exists() and status.get()=="Operación cancelada."
        (target/"personal.txt").write_bytes(b"user")
        with patch("tkinter.messagebox.askyesno",return_value=True):
            remove.invoke()
        wait()
        assert status.get().startswith("Operación no completada:")
        assert (target/"personal.txt").read_bytes()==b"user"
        (target/"personal.txt").unlink()
        with patch("tkinter.messagebox.askyesno",return_value=True):
            remove.invoke()
        wait()
        assert status.get().startswith("Archivos verificados eliminados.") and not target.exists()
    finally:
        root.destroy()
