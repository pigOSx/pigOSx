#!/usr/bin/env python3
"""Pixel-safe pigSpeed signature mark, derived from the pigOSx pig silhouette."""
import cairo, math, sys
from pathlib import Path
PI=math.pi

def draw(size,path):
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,size)
    c=cairo.Context(surface); c.scale(size/256,size/256)
    def rounded(x,y,w,h,r):
        for cx,cy,a in ((x+w-r,y+r,-PI/2),(x+w-r,y+h-r,0),(x+r,y+h-r,PI/2),(x+r,y+r,PI)):
            c.arc(cx,cy,r,a,a+PI/2)
        c.close_path()
    def ellipse(x,y,rx,ry,rgb):
        c.save();c.translate(x,y);c.scale(rx,ry);c.arc(0,0,1,0,2*PI);c.restore()
        c.set_source_rgb(*rgb);c.fill()
    def q(qx,qy,x,y):
        x0,y0=c.get_current_point()
        c.curve_to(x0+(qx-x0)*2/3,y0+(qy-y0)*2/3,x+(qx-x)*2/3,y+(qy-y)*2/3,x,y)
    # Rich graphite shell, crisp enough at 24 px.
    rounded(10,10,236,236,58)
    g=cairo.LinearGradient(24,18,240,247);g.add_color_stop_rgb(0,.14,.21,.32);g.add_color_stop_rgb(1,.035,.065,.13)
    c.set_source(g);c.fill_preserve();c.set_source_rgba(.55,.65,.82,.38);c.set_line_width(2);c.stroke()
    # Speed halo: luminous teal / violet arc, underneath the pig.
    c.set_line_cap(1)
    for width,alpha in ((16,.055),(11,.16),(6,1)):
        c.set_line_width(width)
        c.set_source_rgba(.20,.86,.92,alpha)
        c.arc(128,126,97,PI*.83,PI*1.50);c.stroke()
        c.set_source_rgba(.78,.32,.94,alpha)
        c.arc(128,126,97,PI*1.52,PI*1.88);c.stroke()
    # Official pigOSx silhouette with its recognizable ear and groin geometry.
    c.save();c.translate(41,49);c.scale(1.36,1.36)
    c.move_to(16,45);q(12,43,4,15);q(2,9,9,9);q(30,8,45,18);q(64,10,83,18);q(98,8,119,9);q(126,9,124,15);q(116,43,112,45)
    c.curve_to(139,88,108,115,64,115);c.curve_to(20,115,-11,88,16,45);c.close_path()
    pigment=cairo.LinearGradient(5,5,120,115);pigment.add_color_stop_rgb(0,1,.72,.84);pigment.add_color_stop_rgb(.54,.94,.39,.63);pigment.add_color_stop_rgb(1,.77,.24,.52)
    c.set_source(pigment);c.fill_preserve();c.set_source_rgba(1,.76,.88,.4);c.set_line_width(.9);c.stroke()
    ellipse(43,51,6.6,6.6,(.22,.075,.19));ellipse(85,51,6.6,6.6,(.22,.075,.19))
    rounded(39,67,50,35,17)
    snout=cairo.LinearGradient(39,67,89,102);snout.add_color_stop_rgb(0,1,.87,.91);snout.add_color_stop_rgb(1,1,.63,.77)
    c.set_source(snout);c.fill()
    rounded(52,76,6.6,17,3.3);rounded(69.4,76,6.6,17,3.3);c.set_source_rgb(.27,.075,.20);c.fill()
    c.restore()
    # Lower electric speed line, an unmistakable lightning motif.
    c.set_source_rgb(.18,.88,.94)
    c.move_to(135,191);c.line_to(116,216);c.line_to(131,216);c.line_to(121,234);c.line_to(150,205);c.line_to(134,205);c.close_path();c.fill()
    c.set_line_width(3);c.set_source_rgba(.18,.88,.94,.70)
    for x1,x2,y in ((74,104,214),(83,105,222),(155,182,214)):
        c.move_to(x1,y);c.line_to(x2,y);c.stroke()
    path.parent.mkdir(parents=True,exist_ok=True);surface.write_to_png(str(path))

if __name__=="__main__":
    root=Path(sys.argv[1] if len(sys.argv)>1 else "icons")
    for size in (32,48,64,128,256):
        draw(size,root/f"{size}x{size}"/"pigspeed.png")
