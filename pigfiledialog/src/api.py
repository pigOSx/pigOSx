"""Public GTK3 adapter for pigOSx apps. No D-Bus or session configuration required."""
import os
from pathlib import Path
from urllib.parse import urlsplit,unquote_to_bytes
import gi
gi.require_version("Gtk","3.0")
from gi.repository import GLib
if __package__:
    from .dialog import FileDialog
else:
    from dialog import FileDialog

def choose(parent,title,save=False,name="",folder=None,directory=False,multiple=False):
    """Return one local filename, a list for multiple selection, or None on cancel."""
    if save and (directory or multiple):raise ValueError("Options incompatibles")
    options={"modal":True,"local_client":True,"directory":bool(directory),"multiple":bool(multiple),"current_name":str(name or "")}
    if folder is not None:
        p=Path(folder).expanduser().absolute()
        if p.is_dir():options["current_folder"]=list(os.fsencode(p)+b"\0")
    result=[];loop=GLib.MainLoop()
    def done(code,values):
        result.append((code,values))
        if loop.is_running():loop.quit()
    win=FileDialog("save" if save else "open",title,options,done=done,parent=parent)
    win.present()
    if not result:loop.run()
    if not result or result[0][0]!=0:return None
    filenames=[]
    for uri in result[0][1]["uris"].unpack():
        u=urlsplit(uri)
        if u.scheme!="file" or u.netloc not in ("","localhost") or u.query or u.fragment:raise ValueError("Sélection non locale")
        filenames.append(os.fsdecode(unquote_to_bytes(u.path)))
    return filenames if multiple else (filenames[0] if filenames else None)
