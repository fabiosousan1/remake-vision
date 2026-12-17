import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'ponte-windows'))
from publico_n1 import public_payload,result_id
class Publico(unittest.TestCase):
    def test_status_safe(self):
        raw={'output':r'C:\Users\cliente\editado.mp4','log':'private.log','folder':'private','items':[{'output':'/home/a.mp4','error':'Traceback C:\\Users\\cliente'}]}
        clean=public_payload(raw)
        self.assertEqual(clean['output'],result_id(raw['output']))
        self.assertNotIn('folder',clean);self.assertNotIn('log',clean)
        self.assertNotIn('Users',str(clean));self.assertNotIn('/home',str(clean))
    def test_validation_kept(self):
        self.assertEqual(public_payload({'error':'Selecione um vídeo MP4.'})['error'],'Selecione um vídeo MP4.')
if __name__=='__main__':unittest.main()
