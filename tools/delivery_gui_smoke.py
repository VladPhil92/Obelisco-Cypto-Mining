"""Graphical acceptance for the actual extracted native analysis candidate."""
from pathlib import Path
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
        verify.invoke()
        assert status.get().startswith("Integridad comprobada:")
        assert not target.exists()
        with patch("tkinter.messagebox.askyesno",return_value=False):
            install.invoke()
        assert status.get()=="Operación cancelada." and not target.exists()
        with patch("tkinter.messagebox.askyesno",return_value=True):
            install.invoke()
        assert status.get().startswith("Instalación verificada:") and target.is_dir()
        with patch("tkinter.messagebox.askyesno",return_value=False):
            remove.invoke()
        assert target.exists() and status.get()=="Operación cancelada."
        (target/"personal.txt").write_bytes(b"user")
        with patch("tkinter.messagebox.askyesno",return_value=True):
            remove.invoke()
        assert status.get().startswith("Operación no completada:")
        assert (target/"personal.txt").read_bytes()==b"user"
        (target/"personal.txt").unlink()
        with patch("tkinter.messagebox.askyesno",return_value=True):
            remove.invoke()
        assert status.get().startswith("Archivos verificados eliminados.") and not target.exists()
    finally:
        root.destroy()
