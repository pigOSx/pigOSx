#!/usr/bin/python3
import cairo,math
from pathlib import Path
out=Path(__file__).with_name("pigaspiro.png")
s=cairo.ImageSurface(cairo.FORMAT_ARGB32,512,512);c=cairo.Context(s)
c.scale(512,512)
def disk(x,y,r,col):
 c.set_source_rgba(*col);c.arc(x,y,r,0,2*math.pi);c.fill()
disk(.5,.53,.45,(.04,.10,.17,.22))
g=cairo.LinearGradient(.1,.1,.9,.9)
for i,col in [(0,(.94,.97,.99)),(.25,(.29,.48,.58)),(.52,(.075,.13,.2)),(.82,(.11,.34,.47)),(1,(.68,.88,.92))]:g.add_color_stop_rgb(i,*col)
c.set_source(g);c.arc(.5,.48,.43,0,2*math.pi);c.fill()
disk(.5,.48,.393,(.04,.10,.17,1))
g=cairo.RadialGradient(.38,.34,.03,.5,.5,.40);g.add_color_stop_rgb(0,.27,.54,.73);g.add_color_stop_rgb(1,.035,.075,.15)
c.set_source(g);c.arc(.5,.48,.365,0,2*math.pi);c.fill()
c.save();c.translate(.5,.48)
for k in range(7):
 c.save();c.rotate(k*2*math.pi/7);c.move_to(.04,-.05);c.curve_to(.14,-.17,.30,-.13,.30,-.035);c.curve_to(.23,-.025,.10,.03,.06,.085);c.close_path();c.set_source_rgba(.20,.80,.97,.78);c.fill();c.restore()
c.restore();disk(.5,.48,.135,(.01,.12,.19,1));disk(.5,.48,.12,(.33,.86,.96,1));disk(.5,.48,.10,(.02,.16,.25,1))
c.save();c.translate(.5,.48);c.scale(1,.65);c.set_source_rgb(.81,.94,.98);c.arc(0,0,.076,0,2*math.pi);c.fill();c.restore()
disk(.473,.48,.017,(.05,.17,.24,1));disk(.527,.48,.017,(.05,.17,.24,1))
s.write_to_png(str(out))
