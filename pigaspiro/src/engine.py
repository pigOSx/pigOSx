"""Conservative, user-only cleanup engine. Linux, no shell and no privilege escalation."""
import ctypes
import errno
import hashlib
import os
import pwd
import re
import secrets
import stat
import struct
import time
import zlib
from dataclasses import dataclass, field
from pathlib import Path

VERSION = "0.1.0"
DAY = 86400
MAX_FILE = 16 * 1024 * 1024
MAX_ITEMS = 80000
NOFOLLOW_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
NOFOLLOW_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOATIME
THUMB_NAME = re.compile(r"[a-f0-9]{32}\.png\Z")
FONT_NAME = re.compile(r"[a-f0-9]{32}-(le|be)(32|64)\.cache-([789])\Z")
THUMB_DIRS = [( ".cache", "thumbnails", name) for name in ("normal", "large", "x-large", "xx-large")]
RULES = {p:"thumb" for p in THUMB_DIRS} | {(".cache","fontconfig"):"font"}
LABELS = {"thumb":"Miniatures d’images", "font":"Caches de polices"}
# These locations are never eligible for cleanup in this version.
OBSERVE = {
    "Caches des navigateurs": [(".cache","mozilla","firefox"), (".cache","vivaldi"), (".cache","chromium"), (".cache","google-chrome")],
    "Caches graphiques": [(".cache","mesa_shader_cache"), (".cache","mesa_shader_cache_db")],
    "Caches de développement": [(".cache","pip"), (".cache","uv")],
}
class Unsafe(Exception): pass

@dataclass(frozen=True)
class Candidate:
    dirs: tuple
    name: str
    kind: str
    fingerprint: tuple
    allocated: int
    directory_id: tuple

@dataclass
class Scan:
    found: list = field(default_factory=list)
    protected: int = 0
    observed: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    limit: bool = False
    @property
    def total(self): return sum(c.allocated for c in self.found)

@dataclass
class Result:
    removed: int = 0
    bytes: int = 0
    skipped: int = 0
    warnings: list = field(default_factory=list)
    cancelled: bool = False

def secure_dir(s, uid, device=None):
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != uid or s.st_mode & 0o022:
        raise Unsafe("Dossier non privé, non détenu ou non régulier")
    if device is not None and s.st_dev != device:
        raise Unsafe("Autre système de fichiers")

def fingerprint(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_atime_ns, s.st_nlink, s.st_uid, s.st_mode, s.st_blocks)

def after_move(s):
    # Rename itself can update ctime. All other identity and content indicators remain required.
    f = fingerprint(s)
    return f[:4] + f[5:]

def expected_after_move(f): return f[:4] + f[5:]

def read_exact(fd, length):
    data = b""
    while len(data) < length:
        chunk = os.read(fd, length-len(data))
        if not chunk: return None
        data += chunk
    return data

def recognized_thumbnail(fd, name, size):
    if not THUMB_NAME.fullmatch(name) or not 45 <= size <= MAX_FILE:
        return False
    os.lseek(fd,0,os.SEEK_SET)
    if read_exact(fd,8) != b"\x89PNG\r\n\x1a\n": return False
    seen_uri = False
    seen_idat = False
    first = True
    consumed = 8
    for _ in range(4096):
        head = read_exact(fd,8)
        if not head: return False
        length, typ = struct.unpack(">I4s",head)
        if length > MAX_FILE or consumed+12+length > size: return False
        body = read_exact(fd,length)
        crc = read_exact(fd,4)
        if body is None or crc is None or zlib.crc32(typ+body) != struct.unpack(">I",crc)[0]: return False
        consumed += 12+length
        if first:
            if typ != b"IHDR" or length != 13: return False
            w,h=struct.unpack(">II",body[:8])
            if not (0<w<=4096 and 0<h<=4096): return False
            first=False
        elif typ == b"tEXt" and body.startswith(b"Thumb::URI\0"):
            uri = body[len(b"Thumb::URI\0"):]
            if not (1<=len(uri)<=8192 and re.match(rb"[a-zA-Z][a-zA-Z0-9+.-]*:",uri)): return False
            if hashlib.md5(uri,usedforsecurity=False).hexdigest()+".png" != name: return False
            seen_uri=True
        elif typ == b"IDAT": seen_idat=True
        elif typ == b"IEND": return length==0 and seen_idat and seen_uri and consumed==size
    return False

def recognized_font(fd,name,size):
    m=FONT_NAME.fullmatch(name)
    if not m or not 32 <= size <= MAX_FILE: return False
    os.lseek(fd,0,os.SEEK_SET)
    head=read_exact(fd,16)
    if head is None: return False
    endian="<" if m[1]=="le" else ">"
    magic,version=struct.unpack(endian+"II",head[:8])
    stored=struct.unpack(endian+("Q" if m[2]=="64" else "I"),head[8:16] if m[2]=="64" else head[8:12])[0]
    return magic==0xFC02FC04 and version==int(m[3]) and stored==size

def recognized(fd,name,kind,size):
    return recognized_thumbnail(fd,name,size) if kind=="thumb" else recognized_font(fd,name,size) if kind=="font" else False

def eligible(s,uid,device,now,age,kind):
    minimum=30 if kind=="font" else 7
    return (
        stat.S_ISREG(s.st_mode) and s.st_uid==uid and s.st_dev==device and
        s.st_nlink==1 and not s.st_mode & 0o7133 and 0<s.st_size<=MAX_FILE and
        max(s.st_mtime,s.st_atime) <= now-max(age,minimum)*DAY
    )

def rename_noreplace(srcfd,src,dstfd,dst):
    # Linux atomic no-overwrite recovery. If unavailable, keep the staged file.
    libc=ctypes.CDLL(None,use_errno=True)
    fn=getattr(libc,"renameat2",None)
    if fn is None: raise OSError(errno.ENOSYS,"renameat2 indisponible")
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    fn.restype=ctypes.c_int
    if fn(srcfd,os.fsencode(src),dstfd,os.fsencode(dst),1)!=0:
        n=ctypes.get_errno()
        raise OSError(n,os.strerror(n))

class Cleaner:
    def __init__(self,home=None,now=None):
        self.uid=os.getuid()
        if self.uid==0 or os.geteuid()!=self.uid: raise Unsafe("pigAspiro ne se lance jamais en administrateur")
        self.home=Path(home if home is not None else pwd.getpwuid(self.uid).pw_dir)
        if not self.home.is_absolute() or ".." in self.home.parts or self.home==Path("/"):
            raise Unsafe("Dossier personnel non valide")
        self.now=now or time.time

    def home_fd(self):
        fd=os.open("/",NOFOLLOW_DIR)
        try:
            for part in self.home.parts[1:]:
                nxt=os.open(part,NOFOLLOW_DIR,dir_fd=fd)
                os.close(fd);fd=nxt
            secure_dir(os.fstat(fd),self.uid)
            return fd
        except BaseException:
            os.close(fd);raise

    def scope(self,dirs):
        fd=self.home_fd()
        dev=os.fstat(fd).st_dev
        try:
            for part in dirs:
                if not part or part in (".","..") or "/" in part: raise Unsafe("Chemin inconnu")
                nxt=os.open(part,NOFOLLOW_DIR,dir_fd=fd)
                try: secure_dir(os.fstat(nxt),self.uid,dev)
                except BaseException: os.close(nxt);raise
                os.close(fd);fd=nxt
            return fd
        except BaseException:
            os.close(fd);raise

    def candidate(self,fd,dirs,name,kind,age):
        if not (THUMB_NAME.fullmatch(name) if kind=="thumb" else FONT_NAME.fullmatch(name)):
            return None
        st=os.stat(name,dir_fd=fd,follow_symlinks=False)
        directory=os.fstat(fd)
        if not eligible(st,self.uid,directory.st_dev,self.now(),age,kind): return None
        f=os.open(name,NOFOLLOW_FILE,dir_fd=fd)
        try:
            if fingerprint(os.fstat(f))!=fingerprint(st): return None
            if not recognized(f,name,kind,st.st_size): return None
            if fingerprint(os.fstat(f))!=fingerprint(st): return None
            return Candidate(dirs,name,kind,fingerprint(st),st.st_blocks*512,(directory.st_dev,directory.st_ino))
        finally: os.close(f)

    def usage(self,paths,cancel,max_entries=25000):
        # Read-only observation, bounded, no content read, symlinks/mounts ignored.
        total=0;count=0;limited=False
        def walk(fd,depth):
            nonlocal total,count,limited
            if depth>16: limited=True;return
            with os.scandir(fd) as entries:
                for e in entries:
                    if cancel() or count>=max_entries: limited=True;return
                    count+=1
                    try:
                        s=e.stat(follow_symlinks=False)
                        device=os.fstat(fd).st_dev
                        if s.st_uid!=self.uid or s.st_dev!=device: continue
                        if stat.S_ISREG(s.st_mode) and s.st_nlink==1: total+=s.st_blocks*512
                        elif stat.S_ISDIR(s.st_mode):
                            child=os.open(e.name,NOFOLLOW_DIR,dir_fd=fd)
                            try:
                                secure_dir(os.fstat(child),self.uid,device)
                                walk(child,depth+1)
                            finally: os.close(child)
                    except (OSError,Unsafe): continue
        for path in paths:
            if cancel() or count>=max_entries: limited=True;break
            try: fd=self.scope(path)
            except (OSError,Unsafe): continue
            try: walk(fd,0)
            except OSError: limited=True
            finally: os.close(fd)
        return total,limited

    def scan(self,age=30,cancel=lambda:False,progress=lambda _n:None,observe=True):
        if not isinstance(age,int) or not 7<=age<=365: raise ValueError("Ancienneté invalide")
        out=Scan(); count=0
        for dirs,kind in RULES.items():
            if cancel(): break
            try: fd=self.scope(dirs)
            except FileNotFoundError: continue
            except (OSError,Unsafe):
                out.warnings.append("Un dossier de cache non sûr a été ignoré.");continue
            try:
                with os.scandir(fd) as entries:
                    for e in entries:
                        if cancel() or count>=MAX_ITEMS:
                            out.limit=count>=MAX_ITEMS;break
                        count+=1
                        try:
                            c=self.candidate(fd,dirs,e.name,kind,age)
                            if c is None: out.protected+=1
                            else: out.found.append(c)
                        except (OSError,Unsafe): out.protected+=1
                        if count%100==0: progress(count)
            except OSError: out.warnings.append("Un dossier a été partiellement ignoré.")
            finally: os.close(fd)
            if out.limit: break
        if observe and not cancel():
            for label,paths in OBSERVE.items():
                if cancel(): break
                out.observed[label]=self.usage(paths,cancel)
        progress(count)
        return out

    def clean(self,candidates,age=30,cancel=lambda:False,progress=lambda _n,_r:None):
        if not isinstance(age,int) or not 7<=age<=365: raise ValueError("Ancienneté invalide")
        result=Result()
        if not candidates: return result
        cache=self.scope((".cache",)); stage=None
        stage_name=".pigaspiro-securite-"+secrets.token_hex(12)
        retained=False
        try:
            os.mkdir(stage_name,0o700,dir_fd=cache)
            stage=os.open(stage_name,NOFOLLOW_DIR,dir_fd=cache)
            secure_dir(os.fstat(stage),self.uid,os.fstat(cache).st_dev)
            for i,c in enumerate(candidates):
                if cancel(): result.cancelled=True;break
                fd=None;name=None;moved=False;deleted=False
                try:
                    if not isinstance(c,Candidate) or RULES.get(c.dirs)!=c.kind or not isinstance(c.name,str) or "/" in c.name:
                        raise Unsafe("Candidat non autorisé")
                    fd=self.scope(c.dirs)
                    # Verify every candidate AGAIN; no new candidate can be added during cleanup.
                    fresh=self.candidate(fd,c.dirs,c.name,c.kind,age)
                    if fresh!=c: raise Unsafe("Le fichier a changé")
                    if (os.fstat(fd).st_dev,os.fstat(fd).st_ino)!=c.directory_id: raise Unsafe("Dossier remplacé")
                    name=secrets.token_hex(16)
                    rename_noreplace(fd,c.name,stage,name)
                    moved=True
                    s=os.stat(name,dir_fd=stage,follow_symlinks=False)
                    if after_move(s)!=expected_after_move(c.fingerprint): raise Unsafe("Identité modifiée")
                    f=os.open(name,NOFOLLOW_FILE,dir_fd=stage)
                    try:
                        if after_move(os.fstat(f))!=expected_after_move(c.fingerprint) or not recognized(f,c.name,c.kind,s.st_size):
                            raise Unsafe("Contenu modifié")
                        if after_move(os.fstat(f))!=expected_after_move(c.fingerprint) or after_move(os.stat(name,dir_fd=stage,follow_symlinks=False))!=expected_after_move(c.fingerprint):
                            raise Unsafe("Modification concurrente")
                        os.unlink(name,dir_fd=stage)
                        deleted=True;result.removed+=1;result.bytes+=c.allocated
                    finally: os.close(f)
                except (OSError,Unsafe,TypeError,AttributeError):
                    result.skipped+=1
                    if moved and not deleted:
                        try: rename_noreplace(stage,name,fd,c.name)
                        except OSError:
                            retained=True
                            result.warnings.append("Fichier changé conservé dans : "+str(self.home/".cache"/stage_name/name)+" (aucun écrasement).")
                finally:
                    if fd is not None: os.close(fd)
                progress(i+1,result)
        finally:
            if stage is not None: os.close(stage)
            if not retained:
                try: os.rmdir(stage_name,dir_fd=cache)
                except OSError: pass
            os.close(cache)
        return result
