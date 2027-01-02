import ast
from pathlib import Path
from unittest import TestCase, main
from types import SimpleNamespace
import tempfile
from unittest.mock import Mock
class TestDirect(TestCase):
    def setUp(self):
        src=ast.parse((Path(__file__).resolve().parents[1]/'payload/pigpdf.py').read_text())
        cls=next(n for n in src.body if isinstance(n,ast.ClassDef) and n.name=='App')
        methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ('do_open','open_direct')]
        self.mock=Mock(return_value=SimpleNamespace(poll=lambda:None))
        namespace={'Path':Path,'core':SimpleNamespace(engine=lambda:'/usr/bin/pdfcraft'),
          'start_editor':self.mock,'desktop_theme':lambda:'champagne',
          'GLib':SimpleNamespace(timeout_add=lambda _,fn:fn())}
        mod=ast.Module(body=methods,type_ignores=[])
        exec(compile(mod,'direct','exec'),namespace)
        self.obj=SimpleNamespace(window=Mock(),hold=Mock(),release=Mock(),fallback=Mock(),prepare_engine=Mock())
        self.obj.open_direct=lambda paths: namespace['open_direct'](self.obj,paths)
        self.open_=lambda files:namespace['do_open'](self.obj,files,len(files),'')
    def test_file_goes_to_edit_without_atelier(self):
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            self.open_([SimpleNamespace(get_path=lambda:f.name)])
            self.mock.assert_called_once_with('edit',[f.name],'champagne')
        self.obj.window.assert_not_called()
        self.obj.release.assert_called_once()
    def test_no_files_uses_atelier(self):
        self.open_([])
        self.obj.window.assert_called_once()
        self.mock.assert_not_called()
if __name__=='__main__':main()
