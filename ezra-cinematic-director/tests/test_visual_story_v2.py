import copy,json,sys,unittest
from pathlib import Path
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/"scripts"))
from check_visual_story import validate
from timeline import derive,text_digest

class V2(unittest.TestCase):
    def setUp(self):
        self.s=json.loads((D/"assets/visual-story.v2.example.json").read_text())
        self.t={"fps":30,"frames":270,"shots":[{"id":f"S0{i+1}","start":i*90,"end":(i+1)*90} for i in range(3)],"lines":[{"id":"L01","shot":"S01","frames":[0,10,78,90],"text":"林女士离开了。","mark":{"word":"林女士","color":"#FFDB9F","delay":0.68}}]}
    def test_valid_and_unchanged_text(self):
        self.assertEqual(validate(self.s,self.t),[])
        frozen=copy.deepcopy(self.t);frozen["lines"][0].pop("mark")
        self.assertEqual(derive(frozen),derive(self.t))
        self.assertEqual(text_digest(frozen),text_digest(self.t))
    def test_name_mention_without_person(self):
        self.assertEqual(self.s["shots"][0]["visible_characters"],[])
        self.assertEqual(validate(self.s,self.t),[])
    def test_missing_name_highlight(self):
        self.t["lines"][0].pop("mark")
        with self.assertRaisesRegex(ValueError,"name highlights"):validate(self.s,self.t)
    def test_wrong_color(self):
        self.t["lines"][0]["mark"]["color"]="#FFB9CA"
        with self.assertRaisesRegex(ValueError,"wrong identity color"):validate(self.s,self.t)
    def test_second_line(self):
        self.t["lines"][0]["text"]="她离开了"
        self.t["lines"][0].pop("mark")
        self.t["lines"][0]["second"]={"text":"林女士","start":15,"full":25}
        with self.assertRaisesRegex(ValueError,"name highlights"):validate(self.s,self.t)
        self.t["lines"][0]["second"]["mark"]={"word":"林女士","color":"#FFDB9F","delay":0.68}
        self.assertEqual(validate(self.s,self.t),[])
    def test_nonadjacent_repeat(self):
        self.s["shots"][2]["scene_design"]["composition_id"]="K01"
        with self.assertRaisesRegex(ValueError,"repeated composition"):validate(self.s)
        self.s["shots"][2]["repeat_reason"]="门前重现，此次本人离开"
        self.assertTrue(validate(self.s))
        self.s["shots"][2]["new_information"]=self.s["shots"][0]["new_information"]
        with self.assertRaisesRegex(ValueError,"changed result/information"):validate(self.s)
    def test_characters_need_reason(self):
        self.s["shots"][2].pop("character_necessity")
        with self.assertRaisesRegex(ValueError,"necessary"):validate(self.s)
    def test_layer_and_empty_roster(self):
        self.s["shots"][0]["scene_design"]["foreground"]="无"
        with self.assertRaisesRegex(ValueError,"minimal scene"):validate(self.s)
        self.s["shots"][0]["scene_design"]["minimal_reason"]="特写只看光隙"
        self.assertEqual(validate(self.s),[])
        self.s["people"]=[]; self.s["shots"].pop()
        self.assertEqual(validate(self.s),[])
    def test_all_shots_no_people_allowed(self):
        self.s["shots"].pop(); self.s["people"]=[]
        self.assertEqual(validate(self.s),[])
