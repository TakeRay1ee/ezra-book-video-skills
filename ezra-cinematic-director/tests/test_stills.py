import copy,json,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'scripts'))
from stills import make,check,read,validate,guides,verify_timed

class Stills(unittest.TestCase):
    def setUp(self):
        self.doc=read(D/'assets/handoff.example.json')
        self.timeline=read(D/'assets/starter/timeline.json')

    def fixture(self):
        self.doc['approval']=dict(status='confirmed',source='in-memory unit test',sha256=validate(self.doc))
        p=make(self.doc,['SH3'],['paint','paint'])
        p['shots'][0]['moment']='船尾与近处信件分离'
        return p

    def test_selection(self):
        for ids in (['invalid'],['SH3','SH3']):
            with self.assertRaises(ValueError):make(self.doc,ids,[])
        p=make(self.doc,['SH4','SH3'],[])
        self.assertEqual(['SH3','SH4'],[s['id'] for s in p['shots']])
        with self.assertRaises(ValueError):check(self.doc,p)

    def test_handoff_continuity(self):
        p=self.fixture()
        check(self.doc,p)
        for field,bad in [('moment',''),('groups',[]),('scene','other'),('action','替换原动作'),('caption_cue','更换出字'),('visible_groups',['G4'])]:
            v=copy.deepcopy(p)
            v['shots'][0][field]=bad
            with self.assertRaises(ValueError):check(self.doc,v)
        self.doc['version']='updated'
        with self.assertRaises(ValueError):check(self.doc,p)

    def test_timed(self):
        p=self.fixture()
        for f in (330,449):
            p['shots'][0]['frame']=f
            check(self.doc,p,self.timeline)
        for f in (329,450,330.1,None):
            p['shots'][0]['frame']=f
            with self.assertRaises(ValueError):check(self.doc,p,self.timeline)

    def test_myth_silent_and_continued(self):
        self.doc['series']='myth'
        self.doc['groups'][1]['id']='G2'
        self.doc['shots'][1]['groups']=['G1','G2','G3']
        self.doc['shots'][2]['groups']=[]
        p=self.fixture()
        check(self.doc,p)
        self.assertTrue(any('mythology-horror' in k for k in p['load_once']))
        with self.assertRaises(ValueError):check(self.doc,p,self.timeline)
        p['shots'][0]['visible_groups']=['G3']
        with self.assertRaises(ValueError):check(self.doc,p)

    def test_optional_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            g=guides('book',['paint','paint','depth'],library=Path(t))
            self.assertEqual(sum(k.endswith('/painterly.md') for k in g['load_once']),1)
            self.assertTrue(any(k.endswith('/paper-cut.md') for k in g['load_once']))
            self.assertFalse(any('threejs' in k or 'screenwriting' in k for k in g['load_once']))

    def test_directed_shot(self):
        p=self.fixture()
        s=read(D/'assets/海港版画分镜.json')
        check(self.doc,p,story=s)
        for key,bad in [('groups',['G4']),('discovery','提前看清信内的图案'),('caption_cue','一开始就出字'),('cut_reason','不再切近')]:
            edited=copy.deepcopy(s)
            edited['shots'][2][key]=bad
            with self.assertRaises(ValueError):check(self.doc,p,story=edited)

    def test_approval_scope(self):
        p=self.fixture()
        for field,value in [('source',''),('sha256','old'),('status','draft')]:
            other=copy.deepcopy(self.doc)
            other['approval'][field]=value
            with self.assertRaises(ValueError):check(other,p)

    def test_stale_scene(self):
        p=self.fixture()
        changed=copy.deepcopy(p)
        changed['scenes'][0]['event']='换了事件'
        with self.assertRaises(ValueError):check(self.doc,changed)

    def test_timed_credit(self):
        boxes=[dict(id='title',text='潮汐来信',box=[205,243,1715,601],opacity=1),
               dict(id='author',text='原创试绘',box=[654,731,1266,875],opacity=1)]
        m=dict(size='1920x1080',frames=[dict(noText=False,frame=300,boxes=boxes)])
        verify_timed(self.timeline,m)
        boxes[0]['text']='错别字'
        with self.assertRaises(ValueError):verify_timed(self.timeline,m)
        boxes[0]['text']='潮汐来信'
        boxes[0]['box']=[1600,41,1824,113]
        with self.assertRaises(ValueError):verify_timed(self.timeline,m)

    def test_style_slot_is_selective(self):
        import subprocess,os
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ('city-symphony','impasto','unrequested'):
                folder=root/'styles'/name
                folder.mkdir(parents=True)
                (folder/'STYLE.md').write_text('guide')
            def plan(*names):
                return subprocess.run([sys.executable,'-B',D/'scripts/stills.py','plan',
                    D/'assets/handoff.example.json','--shot','SH3','--need','paint',
                    *[arg for n in names for arg in ('--style',n)]],
                    env=dict(os.environ,LEMO_LIB=t),capture_output=True,text=True)
            result=plan('city-symphony','impasto','city-symphony','not-installed')
            self.assertEqual(result.returncode,0,result.stderr)
            data=json.loads(result.stdout)
            self.assertEqual({Path(k).parent.name for k in data['load_once'] if k.endswith('/STYLE.md')},
                             {'impasto','city-symphony'})
            self.assertEqual([s['id'] for s in data['shots']],['SH3'])
            self.assertIn('not-installed',str(data['missing']))
            self.assertNotEqual(plan('../escape').returncode,0)
            (root/'styles/escape').symlink_to(root)
            (root/'STYLE.md').write_text('outside')
            self.assertNotEqual(plan('escape').returncode,0)

    def test_explicit_pair_without_library_keeps_local_drawing_guides(self):
        with tempfile.TemporaryDirectory() as t:
            data=guides('book',[],library=Path(t),styles=['impasto','paper-lantern'])
            names={Path(p).name for p in data['load_once']}
            self.assertTrue({'cut-paint.mjs','painterly.md','paper-cut.md'} <= names)
            self.assertEqual(len(data['missing']),2)
            for slug in ('impasto','paper-lantern'):
                self.assertIn('/'+slug+'/STYLE.md',str(data['missing']))
