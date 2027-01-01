import unittest
from office_defaults import migrate, APPS
class App:
    def __init__(self,id_,types): self.id=id_;self.types=types
    def get_id(self): return self.id
    def get_supported_types(self): return self.types
class Office(unittest.TestCase):
    def test_migration_once_and_preserve_changes(self):
        apps={};done={};current={};writes=[]
        def assign(app,mime):
            current[mime]=app.get_id();writes.append(mime);return True
        def run():
            migrate(['pigword','pigexcel','pigslides','pigpdf'],done,apps.get,current.get,assign,lambda _:None)
        run()
        self.assertEqual(writes,[])
        mime='application/pdf'
        apps['org.caussens.pigpdf.desktop']=App('org.caussens.pigpdf.desktop',[mime])
        current[mime]='other.desktop'
        run()
        self.assertEqual(current[mime],'org.caussens.pigpdf.desktop')
        current[mime]='chosen.desktop'
        run()
        self.assertEqual(current[mime],'chosen.desktop')
        self.assertEqual(writes,[mime])
    def test_only_advertised_types(self):
        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        app=App('org.caussens.pigexcel.desktop',[mime]);done={};current={}
        def assign(a,m):current[m]=a.get_id();return True
        migrate(['pigexcel'],done,{app.id:app}.get,current.get,assign,lambda _:None)
        self.assertEqual(list(done),[mime])
    def test_failure_does_not_mark(self):
        app=App('org.caussens.pigpdf.desktop',['application/pdf']);done={}
        migrate(['pigpdf'],done,{app.id:app}.get,lambda _:None,lambda a,m:False,lambda _:None)
        self.assertEqual(done,{})
if __name__=='__main__':unittest.main()
