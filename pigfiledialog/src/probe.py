"""Use the public XDG file chooser, not the implementation D-Bus interface."""
from gi.repository import Gio, GLib
import secrets
import sys
def run():
    try:
        conn=Gio.bus_get_sync(Gio.BusType.SESSION,None)
        token="pigfiledialog_"+secrets.token_hex(8)
        sender=conn.get_unique_name()[1:].replace(".","_")
        path="/org/freedesktop/portal/desktop/request/"+sender+"/"+token
        loop=GLib.MainLoop();result={"code":2}
        def response(_conn,_sender,_path,_interface,_signal,args,*_user):
            code,data=args.unpack()
            result["code"]=code;loop.quit()
        sig=conn.signal_subscribe("org.freedesktop.portal.Desktop","org.freedesktop.portal.Request","Response",path,None,Gio.DBusSignalFlags.NONE,response)
        try:
            actual=conn.call_sync("org.freedesktop.portal.Desktop","/org/freedesktop/portal/desktop","org.freedesktop.portal.FileChooser","OpenFile",GLib.Variant("(ssa{sv})",("","Test du portail de fichiers pigOSx",{"handle_token":GLib.Variant("s",token)})),GLib.VariantType.new("(o)"),Gio.DBusCallFlags.NONE,10000,None).unpack()[0]
            if actual!=path:
                conn.signal_unsubscribe(sig)
                sig=conn.signal_subscribe("org.freedesktop.portal.Desktop","org.freedesktop.portal.Request","Response",actual,None,Gio.DBusSignalFlags.NONE,response)
            print("Le portail XDG a accepté la demande. Vérifie que la fenêtre affiche pigFileDialog.")
            loop.run()
            print("Sélection terminée." if result["code"]==0 else "Sélection annulée.")
            return 0 if result["code"] in (0,1) else 1
        finally:conn.signal_unsubscribe(sig)
    except GLib.Error as e:print("Portail indisponible : "+str(e),file=sys.stderr);return 1
