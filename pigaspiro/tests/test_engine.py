import os
import hashlib
import struct
import tempfile
import time
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import engine

def chunk(typ,data):
    return struct.pack(">I",len(data))+typ+data+struct.pack(">I",zlib.crc32(typ+data))

class Safety(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.home=Path(self.tmp.name)
        self.thumb=self.home/".cache/thumbnails/normal";self.thumb.mkdir(parents=True)
        self.font=self.home/".cache/fontconfig";self.font.mkdir()
        self.cleaner=engine.Cleaner(self.home)
    def tearDown(self):self.tmp.cleanup()
    def old(self,p,days=100):
        t=time.time()-days*engine.DAY;os.utime(p,(t,t));return p
    def png(self,uri=b"file:///home/test/image.jpg",days=100):
        name=hashlib.md5(uri,usedforsecurity=False).hexdigest()+".png"
        p=self.thumb/name
        p.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"tEXt",b"Thumb::URI\0"+uri)+chunk(b"IDAT",zlib.compress(b"\0\xff\xff\xff"))+chunk(b"IEND",b""))
        return self.old(p,days)
    def font_cache(self,days=100):
        p=self.font/("a"*32+"-le64.cache-9")
        p.write_bytes(struct.pack("<IIQ",0xfc02fc04,9,64)+bytes(48))
        return self.old(p,days)
    def scan(self,age=30):return self.cleaner.scan(age,observe=False)
    def test_only_identified_cache(self):
        p=self.png();f=self.font_cache();personal=self.home/"ancien.pdf";personal.write_text("important")
        fake=self.thumb/("b"*32+".png");fake.write_bytes(b"not png")
        unknown=self.thumb/"photo.png";unknown.write_bytes(p.read_bytes());self.old(unknown);self.old(p)
        r=self.scan();self.assertEqual({c.kind for c in r.found},{"thumb","font"})
        result=self.cleaner.clean(r.found)
        self.assertEqual(result.removed,2);self.assertEqual(result.skipped,0)
        self.assertFalse(p.exists());self.assertFalse(f.exists())
        self.assertTrue(personal.exists());self.assertTrue(fake.exists());self.assertTrue(unknown.exists())
    def test_recent_excluded(self):
        self.png(days=1);self.font_cache(days=15)
        self.assertEqual(self.scan(7).found,[])
    def test_hardlink_excluded(self):
        p=self.png();link=self.home/"important";os.link(p,link)
        self.assertEqual(self.scan().found,[]);self.assertTrue(link.exists())
    def test_symlink_excluded(self):
        p=self.png();target=self.home/"important";p.rename(target);p.symlink_to(target)
        self.assertEqual(self.scan().found,[]);self.assertTrue(target.exists())
    def test_directory_link_excluded(self):
        p=self.png();dest=self.home/"outside";self.thumb.rename(dest);self.thumb.symlink_to(dest,target_is_directory=True)
        self.assertEqual(self.scan().found,[]);self.assertTrue((dest/p.name).exists())
    def test_changed_since_scan_excluded(self):
        p=self.png();r=self.scan();p.write_bytes(b"critical");self.old(p)
        result=self.cleaner.clean(r.found);self.assertEqual(result.skipped,1);self.assertEqual(p.read_bytes(),b"critical")
    def test_deleted_since_scan(self):
        p=self.png();r=self.scan();p.unlink()
        self.assertEqual(self.cleaner.clean(r.found).skipped,1)
    def test_replaced_directory_excluded(self):
        p=self.png();r=self.scan();dest=self.home/"old";self.thumb.rename(dest);self.thumb.mkdir();new=self.png()
        self.assertEqual(self.cleaner.clean(r.found).skipped,1);self.assertTrue(new.exists());self.assertTrue((dest/p.name).exists())
    def test_replacement_during_move_restored(self):
        p=self.png();r=self.scan();original=engine.rename_noreplace;fired=False
        def race(srcfd,src,dstfd,dst):
            nonlocal fired
            if not fired:
                fired=True;p.unlink();p.write_bytes(b"dont delete me")
            return original(srcfd,src,dstfd,dst)
        with patch.object(engine,"rename_noreplace",race):result=self.cleaner.clean(r.found)
        self.assertEqual(result.removed,0);self.assertEqual(result.skipped,1);self.assertEqual(p.read_bytes(),b"dont delete me")
    def test_recovery_collision_preserves_both(self):
        p=self.png();r=self.scan();original=engine.rename_noreplace;fired=False
        def race(srcfd,src,dstfd,dst):
            nonlocal fired
            if not fired:
                fired=True;p.unlink();p.write_bytes(b"unexpected first")
                original(srcfd,src,dstfd,dst);p.write_bytes(b"new second");return
            return original(srcfd,src,dstfd,dst)
        with patch.object(engine,"rename_noreplace",race):result=self.cleaner.clean(r.found)
        self.assertEqual(result.removed,0);self.assertEqual(p.read_bytes(),b"new second")
        self.assertEqual(len(result.warnings),1)
        preserved=list((self.home/".cache").glob(".pigaspiro-securite-*/*"))
        self.assertEqual(len(preserved),1);self.assertEqual(preserved[0].read_bytes(),b"unexpected first")
    def test_writable_directory_excluded(self):
        self.png();self.thumb.chmod(0o777)
        self.assertEqual(self.scan().found,[])
    def test_cancelled(self):
        p=self.png();r=self.scan()
        result=self.cleaner.clean(r.found,cancel=lambda:True)
        self.assertTrue(result.cancelled);self.assertTrue(p.exists())
    def test_browser_cache_observation_only(self):
        p=self.home/".cache/mozilla/firefox/important";p.parent.mkdir(parents=True);p.write_bytes(b"protect")
        r=self.cleaner.scan();self.assertGreater(r.observed["Caches des navigateurs"][0],0);self.assertFalse(r.found);self.assertTrue(p.exists())
    def test_wrong_thumbnail_uri(self):
        p=self.png();other=self.thumb/("c"*32+".png");p.rename(other)
        self.assertFalse(self.scan().found);self.assertTrue(other.exists())
    def test_root_refused(self):
        with patch("engine.os.getuid",return_value=0):
            with self.assertRaises(engine.Unsafe):engine.Cleaner(self.home)
    def test_traversal_rejected(self):
        p=self.png();c=self.scan().found[0]
        bad=engine.Candidate((".cache",".."),p.name,"thumb",c.fingerprint,c.allocated,c.directory_id)
        self.assertEqual(self.cleaner.clean([bad]).skipped,1);self.assertTrue(p.exists())
    def test_scan_readonly(self):
        p=self.png();before=p.stat();self.scan();after=p.stat();self.assertEqual(before.st_atime_ns,after.st_atime_ns);self.assertEqual(before.st_mtime_ns,after.st_mtime_ns)
