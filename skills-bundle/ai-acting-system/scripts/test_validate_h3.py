"""Offline contract checks; no video model or external API is run."""
import copy
import tempfile
import unittest
from pathlib import Path
from validate_h3 import validate

def base(mode="T2VA"):
    unit={"mode":mode,"duration_seconds":4,"shot_count":1,"references":[],
          "dialogue":[{"speaker":"S1","language":"Chinese","text":"早。"}]}
    text=("integrated_multimodal_description: [Shot 1] A medium close-up frames a man by the corridor window. "
          "His eyes settle on his colleague, frame left. The man (S1) says, <d>[Chinese]早。</d> "
          "His lips close as he shifts his weight toward the doorway.\n\n"
          "overall_soundscape: Distant classroom reading and a quiet breath.\n\n"
          "non_diegetic_music: N/A\n")
    if mode!="T2VA":
        unit["illustrative"]=True
        unit["references"]=[{"label":"Picture 1","source":"EXAMPLE-FIRST","role":"first_frame"}]
    if mode=="I2VA":
        text="For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"+text
    if mode=="FL2VA":
        unit["references"].append({"label":"Picture 2","source":"EXAMPLE-LAST","role":"last_frame"})
        text=("How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 4.00-second mark of the target video.\n\n"+text)
    if mode=="L2VA":
        unit["references"][0]["role"]="last_frame"
        text="How the reference pictures align with the target video — <Picture 1> (from [Shot 1]) aligns with the 4.00-second mark of the target video.\n\n"+text
    if mode=="Ref2VA":
        unit["references"][0]["role"]="identity"
        text=("subject_definitions:\n<Subject 1> is the man in <Picture 1>, whose face and glasses provide identity.\n\n"
              "summary:\n[reference generation] <Subject 1> greets an off-screen colleague.\n\n"
              "retention_analysis:\n<Subject 1>: fully_preserved - face and glasses.\n\n"
              +text.replace("integrated_multimodal_description:","detailed_description:").replace("The man (S1)","<Subject 1> (S1)"))
    return unit,text

class ContractTests(unittest.TestCase):
    def test_all_five_modes(self):
        for mode in ["T2VA","I2VA","FL2VA","L2VA","Ref2VA"]:
            with self.subTest(mode=mode):
                u,t=base(mode)
                self.assertEqual(validate(u,t)[0],[])
    def test_exact_chinese_dialogue(self):
        u,t=base()
        self.assertTrue(validate(u,t.replace("早。","早啊。"))[0])
    def test_missing_line_and_wrong_speaker(self):
        u,t=base()
        for changed in [t.replace("<d>[Chinese]早。</d>",""),t.replace("(S1)","(S2)")]:
            self.assertTrue(validate(u,changed)[0])
    def test_field_order_and_duplicate(self):
        u,t=base()
        self.assertTrue(validate(u,t+"\noverall_soundscape: Extra")[0])
    def test_cut_out_of_range(self):
        u,t=base();u["shot_count"]=2
        t=t.replace("\noverall_soundscape:","\n[Shot 2] At 00:04.000, the shot cuts to a door.\noverall_soundscape:")
        self.assertTrue(validate(u,t)[0])
    def test_descending_cut_times(self):
        u,t=base();u["shot_count"]=3
        t=t.replace("\noverall_soundscape:","\n[Shot 2] At 00:02.500, the shot cuts to a door. [Shot 3] At 00:01.500, the shot cuts to a hand.\noverall_soundscape:")
        self.assertTrue(validate(u,t)[0])
    def test_unresolved_ref(self):
        u,t=base("Ref2VA")
        self.assertTrue(validate(u,t.replace("whose face","<Picture 7> whose face"))[0])
    def test_frame_roles(self):
        u,t=base("L2VA");u["references"][0]["role"]="first_frame"
        self.assertTrue(validate(u,t)[0])
    def test_last_time(self):
        u,t=base("FL2VA")
        self.assertTrue(validate(u,t.replace("4.00-second","6.00-second"))[0])
    def test_silent_unit(self):
        u,t=base();u["dialogue"]=[]
        t=t.replace("The man (S1) says, <d>[Chinese]早。</d> ","")
        self.assertEqual(validate(u,t)[0],[])
    def test_no_fake_production_reference(self):
        u,t=base("I2VA");u.pop("illustrative")
        self.assertTrue(validate(u,t)[0])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"first.png";p.touch()
            u["references"][0]["path"]="first.png"
            self.assertEqual(validate(u,t,Path(tmp))[0],[])
    def test_reject_tts_and_generic_sections(self):
        u,t=base()
        for suffix in ["\nNegative Constraints: no crying","\n[whisper]"]:
            self.assertTrue(validate(u,t+suffix)[0])
    def test_no_context_only_or_mixed_format(self):
        u,t=base()
        self.assertTrue(validate(u,t+"同上")[0])
        self.assertTrue(validate(u,t+"\nsubject_definitions: Fake")[0])
    def test_invalid_duration(self):
        u,t=base()
        for x in [True,-1,0,float("nan")]:
            bad=copy.deepcopy(u);bad["duration_seconds"]=x
            self.assertTrue(validate(bad,t)[0])
    def test_genuine_multishot(self):
        u,t=base();u["shot_count"]=2
        t=t.replace("\noverall_soundscape:","\n[Shot 2] At 00:02.500, the shot cuts to the man's left hand resting by his side.\noverall_soundscape:")
        self.assertEqual(validate(u,t)[0],[])
    def test_first_speaker_cannot_start_at_nine(self):
        u,t=base();u["dialogue"][0]["speaker"]="S9"
        self.assertTrue(validate(u,t.replace("(S1)","(S9)"))[0])
    def test_frame_mode_rejects_extra_identity_image(self):
        u,t=base("I2VA")
        u["references"].append({"label":"Picture 2","source":"IDENTITY","role":"identity"})
        self.assertTrue(validate(u,t)[0])
if __name__=="__main__":
    unittest.main()
