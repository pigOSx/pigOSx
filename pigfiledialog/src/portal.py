"""XDG desktop portal FileChooser backend. Only the trusted frontend may call it."""
import sys
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gio, GLib, Gtk
from dialog import FileDialog
import core

BUS="org.freedesktop.impl.portal.desktop.pigfiledialog"
FRONT="org.freedesktop.portal.Desktop"
OBJECT="/org/freedesktop/portal/desktop"
IFACE="org.freedesktop.impl.portal.FileChooser"
REQUEST="org.freedesktop.impl.portal.Request"
METHOD_ARGS="""
<arg type="o" direction="in" name="handle"/>
<arg type="s" direction="in" name="app_id"/>
<arg type="s" direction="in" name="parent_window"/>
<arg type="s" direction="in" name="title"/>
<arg type="a{sv}" direction="in" name="options"/>
<arg type="u" direction="out" name="response"/>
<arg type="a{sv}" direction="out" name="results"/>
"""
XML='<node><interface name="'+IFACE+'">'+''.join('<method name="'+name+'">'+METHOD_ARGS+'</method>' for name in ("OpenFile","SaveFile","SaveFiles"))+'<property name="version" type="u" access="read"/></interface></node>'
REQ_XML='<node><interface name="'+REQUEST+'"><method name="Close"/></interface></node>'
NODE=Gio.DBusNodeInfo.new_for_xml(XML)
REQ_NODE=Gio.DBusNodeInfo.new_for_xml(REQ_XML)

class Portal:
    def __init__(self,connection):
        self.conn=connection;self.requests={}
        self.registration=connection.register_object(OBJECT,NODE.interfaces[0],self.handle,self.property,None)

    def property(self,conn,sender,path,iface,prop):
        if prop=="version":return GLib.Variant("u",3)
        return None

    def trusted(self,sender):
        try:
            result=self.conn.call_sync("org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus","GetNameOwner",GLib.Variant("(s)",(FRONT,)),GLib.VariantType.new("(s)"),Gio.DBusCallFlags.NONE,2000,None)
            return result.unpack()[0]==sender
        except GLib.Error:return False

    def handle(self,conn,sender,path,iface,method,parameters,invocation):
        if not self.trusted(sender):
            invocation.return_dbus_error("org.freedesktop.DBus.Error.AccessDenied","Only the desktop portal frontend may open a chooser");return
        handle,app_id,parent,title,opts=parameters.unpack()
        if not handle.startswith("/org/freedesktop/portal/desktop/request/") or handle in self.requests or len(self.requests)>=32:
            invocation.return_value(GLib.Variant("(ua{sv})",(2,{})));return
        if not Gtk.init_check()[0]:
            invocation.return_value(GLib.Variant("(ua{sv})",(2,{})));return
        req={"sender":sender,"invocation":invocation,"dialog":None,"registration":0}
        self.requests[handle]=req
        def close(_conn,caller,_path,_iface,_method,_params,close_inv):
            if caller!=sender:
                close_inv.return_dbus_error("org.freedesktop.DBus.Error.AccessDenied","Request owner only");return
            close_inv.return_value(GLib.Variant("()",()))
            active=self.requests.get(handle)
            if active and active["dialog"]:active["dialog"].complete(2,{})
            elif active:self.finish(handle,2,{})
        try:
            req["registration"]=conn.register_object(handle,REQ_NODE.interfaces[0],close,None,None)
            req["dialog"]=FileDialog({"OpenFile":"open","SaveFile":"save","SaveFiles":"savefiles"}[method],title,opts,app_id,parent,lambda code,data:self.finish(handle,code,data))
            req["dialog"].present()
        except Exception as exc:
            print("pigFileDialog : échec d'une demande de sélection : "+type(exc).__name__,file=sys.stderr)
            dialog=req.get("dialog")
            if dialog:dialog.complete(2,{})
            else:self.finish(handle,2,{})

    def finish(self,handle,code,results):
        req=self.requests.pop(handle,None)
        if not req:return
        if req["registration"]:self.conn.unregister_object(req["registration"])
        req["invocation"].return_value(GLib.Variant("(ua{sv})",(code,results)))

    def teardown(self):
        for req in list(self.requests.values()):
            if req["dialog"]:req["dialog"].complete(2,{})
        self.conn.unregister_object(self.registration)

def serve():
    if not Gtk.init_check()[0]:
        print("pigFileDialog : session graphique inaccessible.",file=sys.stderr);return 1
    loop=GLib.MainLoop();holder={}
    def acquired(connection,*_):holder["portal"]=Portal(connection)
    def lost(*_):loop.quit()
    owner=Gio.bus_own_name(Gio.BusType.SESSION,BUS,Gio.BusNameOwnerFlags.NONE,acquired,None,lost)
    try:loop.run()
    finally:
        if "portal" in holder:holder["portal"].teardown()
        Gio.bus_unown_name(owner)
    return 0
