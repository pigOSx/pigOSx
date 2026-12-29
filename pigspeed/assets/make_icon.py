#!/usr/bin/env python3
"""pigSpeed Turbo: original motion-focused icon, derived from pigOSx's pig."""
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
    # Dark racing shell and diagonal illumination.
    rounded(10,10,236,236,56)
    bg=cairo.LinearGradient(10,250,245,0);bg.add_color_stop_rgb(0,.035,.055,.12);bg.add_color_stop_rgb(.48,.12,.17,.29);bg.add_color_stop_rgb(1,.24,.14,.33)
    c.set_source(bg);c.fill_preserve();c.set_source_rgba(.75,.72,1,.4);c.set_line_width(2);c.stroke()
    rounded(11,11,234,234,55);c.clip()
    # Strong aerodynamic streaks, tapering to the left; readable even on a dock.
    def streak(x0,y0,x1,y1,w,col):
        dx=x1-x0;dy=y1-y0;ln=math.hypot(dx,dy);nx=-dy/ln;ny=dx/ln
        c.move_to(x0,y0);c.line_to(x1+nx*w,y1+ny*w);c.line_to(x1-nx*w,y1-ny*w);c.close_path()
        g=cairo.LinearGradient(x0,y0,x1,y1);g.add_color_stop_rgba(0,*col,.02);g.add_color_stop_rgba(.62,*col,.64);g.add_color_stop_rgba(1,*col,1)
        c.set_source(g);c.fill()
    for x0,y0,x1,y1,w,col in ((-15,154,136,68,6,(.15,.85,.98)),(-25,193,144,104,8,(.15,.80,1)),(-16,228,147,140,9,(1,.32,.69)),(15,251,170,174,6,(.78,.31,1)),(2,120,99,66,4,(.45,.90,1))):
        streak(x0,y0,x1,y1,w,col)
    # Neon arc front of the speedometer, intentionally not a complete circle.
    c.set_line_cap(1)
    for width,alpha in ((18,.04),(12,.12),(6,1)):
        c.set_line_width(width);c.set_source_rgba(.26,.86,1,alpha);c.arc(146,116,94,PI*1.22,PI*1.87);c.stroke()
        c.set_source_rgba(.92,.37,.91,alpha);c.arc(146,116,94,PI*1.89,PI*2.12);c.stroke()
    # Mask-like shadow behind the pig, tilted as it rushes forward.
    c.save();c.translate(142,116);c.rotate(-.16);c.scale(1.34,1.34);c.translate(-64,-60)
    c.move_to(16,45);q(12,43,4,15);q(2,9,9,9);q(30,8,45,18);q(64,10,83,18);q(98,8,119,9);q(126,9,124,15);q(116,43,112,45)
    c.curve_to(139,88,108,115,64,115);c.curve_to(20,115,-11,88,16,45);c.close_path()
    pigment=cairo.LinearGradient(12,15,113,115);pigment.add_color_stop_rgb(0,1,.80,.90);pigment.add_color_stop_rgb(.53,1,.40,.65);pigment.add_color_stop_rgb(1,.79,.19,.53)
    c.set_source(pigment);c.fill_preserve();c.set_source_rgba(1,.88,.95,.75);c.set_line_width(1.6);c.stroke()
    # Familiar friendly facial details; simplified for small sizes.
    ellipse(43,51,6.6,6.6,(.22,.065,.18));ellipse(85,51,6.6,6.6,(.22,.065,.18))
    rounded(39,67,50,35,17)
    snout=cairo.LinearGradient(39,67,89,102);snout.add_color_stop_rgb(0,1,.91,.94);snout.add_color_stop_rgb(1,1,.62,.77);c.set_source(snout);c.fill()
    rounded(52,76,6.6,17,3.3);rounded(69.4,76,6.6,17,3.3);c.set_source_rgb(.27,.075,.20);c.fill()
    c.restore()
    # Turbo bolt, large solid accent with motion tail.
    c.move_to(187,157);c.line_to(157,201);c.line_to(180,198);c.line_to(169,236);c.line_to(217,180);c.line_to(192,183);c.close_path()
    glow=cairo.LinearGradient(160,236,213,160);glow.add_color_stop_rgb(0,.10,.72,1);glow.add_color_stop_rgb(1,.65,1,1)
    c.set_source(glow);c.fill_preserve();c.set_source_rgba(.65,1,1,.62);c.set_line_width(1.5);c.stroke()
    path.parent.mkdir(parents=True,exist_ok=True);surface.write_to_png(str(path))

if __name__=="__main__":
    root=Path(sys.argv[1] if len(sys.argv)>1 else "icons")
    for size in (32,48,64,128,256):draw(size,root/f"{size}x{size}"/"pigspeed.png")
