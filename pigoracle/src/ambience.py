"""An optional GStreamer background loop, stopped with the window."""
from pathlib import Path
class Ambience:
    def __init__(self, path, on_error):
        self.player = None
        self.error = on_error
        self.active = False
        self.failure = None
        try:
            import gi
            gi.require_version("Gst","1.0")
            from gi.repository import Gst
            self.Gst = Gst
            Gst.init(None)
            if not Path(path).is_file(): raise RuntimeError("Piste sonore indisponible.")
            self.player=Gst.ElementFactory.make("playbin","oracle-ambience")
            if self.player is None: raise RuntimeError("Lecteur sonore indisponible.")
            self.player.set_property("uri",Path(path).resolve().as_uri())
            self.player.set_property("volume",0.30)
            self.bus=self.player.get_bus();self.bus.add_signal_watch();self.bus.connect("message",self.on_message)
        except (ImportError, ValueError, RuntimeError) as e:
            self.failure=str(e)
    def on_message(self,bus,msg):
        if msg.type==self.Gst.MessageType.EOS and self.active:
            if not self.player.seek_simple(self.Gst.Format.TIME,self.Gst.SeekFlags.FLUSH|self.Gst.SeekFlags.KEY_UNIT,0):
                self.player.set_state(self.Gst.State.NULL);self.player.set_state(self.Gst.State.PLAYING)
        elif msg.type==self.Gst.MessageType.ERROR:
            self.stop();self.failure="Lecture audio impossible sur cet appareil.";self.error(self.failure)
    def play(self):
        if not self.player or self.failure:return False
        self.active=True
        if self.player.set_state(self.Gst.State.PLAYING)==self.Gst.StateChangeReturn.FAILURE:
            self.stop();return False
        return True
    def stop(self):
        self.active=False
        if self.player:self.player.set_state(self.Gst.State.NULL)
