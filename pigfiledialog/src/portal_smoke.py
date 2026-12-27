"""Private D-Bus session: exercise caller validation and the exact portal contract."""
import os
import tempfile
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gio, GLib, Gtk
from portal import Portal, FRONT, OBJECT, IFACE, REQUEST
from smoke import spin

def connect():
    return Gio.DBusConnection.new_for_address_sync(os.environ["DBUS_SESSION_BUS_ADDRESS"],
        Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)

def request_name(conn,name):
    return conn.call_sync("org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus","RequestName",
        GLib.Variant("(su)",(name,4)),GLib.VariantType.new("(u)"),Gio.DBusCallFlags.NONE,4000,None).unpack()[0]

def call(conn,target,path,iface,method,args,answer):
    def finished(c,res):
        try:answer.append(c.call_finish(res).unpack())
        except GLib.Error as e:answer.append(e)
    conn.call(target,path,iface,method,args,None,Gio.DBusCallFlags.NONE,10000,None,finished)

def run():
    assert Gtk.init_check()[0]
    with tempfile.TemporaryDirectory() as d:
        os.environ["XDG_CONFIG_HOME"]=d
        p=Path(d)/"test.txt";p.write_text("test")
        front=connect();back=connect();untrusted=connect()
        assert request_name(front,FRONT)==1
        backend=Portal(back)
        target=back.get_unique_name()
        handle="/org/freedesktop/portal/desktop/request/test/first"
        opts={"current_folder":GLib.Variant("ay",list(os.fsencode(d)+b"\0")),"filters":GLib.Variant("a(sa(us))",[("Texte",[(0,"*.txt")])]),"choices":GLib.Variant("a(ssa(ss)s)",[("readonly","Lecture seule",[],"true")])}
        args=GLib.Variant("(osssa{sv})",(handle,"org.example.Test","","Test D-Bus",opts))
        denied=[];call(untrusted,target,OBJECT,IFACE,"OpenFile",args,denied)
        spin(lambda:bool(denied))
        assert isinstance(denied[0],GLib.Error),"Direct access was not blocked"
        answer=[];call(front,target,OBJECT,IFACE,"OpenFile",args,answer)
        spin(lambda:handle in backend.requests and backend.requests[handle]["dialog"] is not None)
        win=backend.requests[handle]["dialog"];win.finish_open([p])
        spin(lambda:bool(answer));assert answer[0][0]==0
        assert answer[0][1]["uris"]==[p.as_uri()]
        assert answer[0][1]["choices"]==[("readonly","true")]
        assert answer[0][1]["current_filter"]==("Texte",[(0,"*.txt")])
        handle2="/org/freedesktop/portal/desktop/request/test/second"
        answer=[];call(front,target,OBJECT,IFACE,"SaveFile",GLib.Variant("(osssa{sv})",(handle2,"org.example.Test","","Save",opts)),answer)
        spin(lambda:handle2 in backend.requests and backend.requests[handle2]["dialog"] is not None)
        close=[];call(front,target,handle2,REQUEST,"Close",GLib.Variant("()",()),close)
        spin(lambda:bool(close) and bool(answer));assert close[0]==() and answer[0][0]==2
        assert not backend.requests
        backend.teardown()
        for c in (front,back,untrusted):c.close_sync(None)
        print("D-Bus : appel autorisé, accès direct refusé, filtre, choix, URI et fermeture de demande OK.")
    return 0
if __name__=="__main__":raise SystemExit(run())
