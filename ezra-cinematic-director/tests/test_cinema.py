"""Shared production workflow checks. No approvals are written to projects."""
import importlib.util,json,sys,subprocess,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parents[1]
M=D.parent/'ezra-mythology-horror'
G=D.parent/'motion-showreel'
sys.path.insert(0,str(D/'scripts'))
from visual_plan import credit_issue,load,validate,expected_text
from check_visual_story import validate as storyboard
from resolve_book_team import route
from timeline import derive

def module(file):
    spec=importlib.util.spec_from_file_location('test_target',file)
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

cinema=module(G/'scripts/cinema_review.py')

class Cinema(unittest.TestCase):
    def setUp(self):
        self.b=D/'assets/starter'
        self.t=load(self.b/'timeline.json')
    def test_timing(self):
        derive(self.t)
        text=expected_text(self.t)
        for f in (270,300,329,330):
            self.assertEqual(set(text[f]),{'author','title'})
        self.assertNotIn('title',text[269])
        self.assertIn('G3',text[331])
        self.t['lines'][1]['frames'][0]=300
        with self.assertRaises(ValueError): derive(self.t)
    def test_bad_and_good_credits(self):
        full=[dict(id='author',box=[690,735,1230,866],text='原创试绘',opacity=1),
              dict(id='title',box=[193,234,1727,590],text='潮汐来信',opacity=1)]
        badge=[dict(id='author',box=[1635,124,1824,165],text='原创试绘',opacity=1),
               dict(id='title',box=[1610,52,1824,101],text='潮汐来信',opacity=1)]
        for fps in (24,30,60):
            for t in (9,10):
                self.assertIsNone(credit_issue(t*fps,fps,full))
                self.assertTrue(credit_issue(t*fps,fps,badge))
            self.assertIsNone(credit_issue(11*fps,fps,badge))
            self.assertTrue(credit_issue(11*fps,fps,full))
            self.assertTrue(credit_issue(9*fps,fps,full[:1]))
    def test_modern_print_no_people(self):
        p=load(self.b/'visual-plan.json')
        validate(p,self.t,self.b)
        self.assertTrue(all(not s['costumes'] for s in p['shots']))
    def test_directed(self):
        v=load(D/'assets/visual-story.v2.example.json')
        storyboard(v)
        v['shots'][1]['discovery']='待填'
        with self.assertRaisesRegex(ValueError,'discovery'):storyboard(v)
    def test_route(self):
        v=route('ezra-mythology-horror','sample')
        self.assertEqual(v['coordinator'],'ezra-mythology-horror')
        self.assertEqual(len(v['load_once']),3)
        self.assertTrue(all(Path(r['resolved']).is_relative_to(D.parent) for r in v['load_once']))
    def test_myth_short_open(self):
        mod=module(M/'scripts/director/timeline.py')
        t=dict(fps=30,frames=105,shots=[dict(id='A',start=0,end=105)],lines=[dict(id='x',text='门开了',shot='A',frames=[0,10,90,105])])
        self.assertIn('门开了',mod.derive(t).decode())
        t['opening']=self.t['opening']
        with self.assertRaises(ValueError):mod.derive(t)
    def test_sampling(self):
        ids=cinema.samples(self.t,0,600)
        self.assertTrue({269,270,300,315,329,330}.issubset(ids['SH2']))
        self.assertTrue({144,147,150,153,156}.issubset(ids['SH1']))
        self.t['shots'][1]['start']=149
        with self.assertRaises(ValueError):cinema.samples(self.t,0,600)
    def test_missing_frames_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            for file in ['garden.log','image.jpg']:(d/file).write_text('fixture')
            manifest=dict(video='video',timeline='clock',files={k:cinema.digest(d/k) for k in ['garden.log','image.jpg']},
                          shots={'s':[0]},index={'0':'image.jpg'})
            (d/'manifest.json').write_text(json.dumps(manifest))
            r=dict(reviewer='test',normal_speed='fixture',small_screen='fixture',preview_export='fixture',shots=[])
            def save(): (d/'review.json').write_text(json.dumps(r))
            save()
            with self.assertRaises(ValueError): cinema.verify(d,'video','clock')
            r['shots'].append(dict(id='s',frames=[0],story='fixture',art='fixture',motion_cut='fixture',status='PENDING'))
            save()
            with self.assertRaises(ValueError):cinema.verify(d,'video','clock')
            r['shots'][0]['status']='PASS';save()
            cinema.verify(d,'video','clock')
            with self.assertRaises(ValueError):cinema.verify(d,'new video','clock')
            (d/'image.jpg').write_text('changed')
            with self.assertRaises(ValueError):cinema.verify(d,'video','clock')
