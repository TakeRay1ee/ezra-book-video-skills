import copy,json,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/"scripts"))
from resolve_book_team import route,NAMES
from check_visual_story import validate
class Team(unittest.TestCase):
    def test_routes_are_disjoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for n in NAMES:
                (root/n).mkdir()
                (root/n/'SKILL.md').write_text('# Test')
            for entry in NAMES:
                for stage in ('pitch','script','scenes','storyboard'):
                    result=route(entry,stage,[root])
                    self.assertEqual([x['skill'] for x in result['load_once']],['ezra-screenwriting'])
                self.assertEqual(route(entry,'research',[root])['coordinator'],'ezra-content-research')
            (root/'ezra-screenwriting/SKILL.md').unlink()
            (root/'ezra-content-research/SKILL.md').unlink()
            self.assertFalse(route('ezra-cinematic-director','script',[root])['ready'])
            for stage in ('sample','production','review'):
                result=route('ezra-cinematic-director',stage,[root])
                self.assertTrue(result['ready'])
                self.assertEqual([x['skill'] for x in result['load_once']],['ezra-cinematic-director','motion-showreel'])
            with self.assertRaises(ValueError):
                route('ezra-cinematic-director','script',[root],True)
class Story(unittest.TestCase):
    def setUp(self): self.s=json.loads((D/"assets/visual-story.example.json").read_text())
    def test_no_characters_required_for_environment(self):
        self.assertEqual(validate(self.s),[])
        plan={"project_id":self.s["project_id"],"costumes":[{"id":"W01","character":"C01"}],"shots":[{"id":"S01","costumes":[]},{"id":"S02","costumes":[]},{"id":"S03","costumes":["W01"]}]}
        timeline={"shots":[{"id":r["id"]} for r in self.s["shots"]]}
        self.assertEqual(validate(self.s,timeline,plan),[])
        plan["shots"][0]["costumes"]=["W01"]
        with self.assertRaises(ValueError):validate(self.s,timeline,plan)
    def test_character_and_source_rules(self):
        self.s["shots"][2]["visible_characters"]=[]
        with self.assertRaises(ValueError):validate(self.s)
        self.s["shots"][2]["visible_characters"]=["C01"];self.s["shots"][0]["source_ids"]=[]
        with self.assertRaises(ValueError):validate(self.s)
    def test_repeat_and_hold(self):
        self.s["shots"][1]["signature"]=self.s["shots"][0]["signature"]
        with self.assertRaises(ValueError):validate(self.s)
        self.s["shots"][1]["repeat_reason"]="Same frame object changes meaning"
        self.assertTrue(validate(self.s))
        self.s["shots"][1]["motion"]="hold"
        with self.assertRaises(ValueError):validate(self.s)
        self.s["shots"][1]["hold_reason"]="Narrative hesitation"
        self.assertTrue(validate(self.s))
if __name__=="__main__":unittest.main()

class Installation(unittest.TestCase):
    def test_harness_discovery_skips_unselected_hosts(self):
        import os,shutil,subprocess
        with tempfile.TemporaryDirectory() as t:
            home=Path(t)
            script=home/'isolated/director/scripts/resolve_book_team.py'
            script.parent.mkdir(parents=True)
            shutil.copyfile(D/'scripts/resolve_book_team.py',script)
            def run():
                return subprocess.run([sys.executable,'-B',script,'--entry','ezra-cinematic-director','--stage','script'],
                    env={'HOME':t,'PATH':os.environ['PATH']},capture_output=True,text=True)
            for host in ('.claude','.dsh'):
                folder=home/host/'skills/ezra-screenwriting'
                folder.mkdir(parents=True)
                (folder/'SKILL.md').write_text('# fixture')
                result=run()
                if host=='.claude':
                    self.assertEqual(result.returncode,2)
                else:
                    self.assertEqual(result.returncode,0)
                    self.assertIn('/.dsh/skills/',result.stdout)
