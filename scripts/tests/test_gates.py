"""Offline contract tests. All reviewers and scores here are fixtures."""
import contextlib,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import gates

class GateFlow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.folder=self.root/'.design-review'
        self.brief={k:k for k in gates.FIELDS}
        self.brief.update(媒介="deck",验收项={"G2":"保持蓝色"})
        for name in ["sample.png","file.pptx","test.txt","direction-approved.md"]:
            (self.root/name).write_bytes(b"fixture")
        self.files=["--artifact",self.root/"file.pptx","--render",self.root/"sample.png","--proof",self.root/"test.txt"]

    def call(self,action,*args,code=0):
        with patch.object(sys,"argv",["gates",action,str(self.root),*map(str,args)]),contextlib.redirect_stdout(io.StringIO()):
            try:gates.main()
            except SystemExit as e:self.assertEqual(e.code,code)
            else:self.assertEqual(code,0)
        return gates.read(self.folder/"state.json")

    def init(self):
        gates.write(self.root/'input.json',self.brief)
        self.call('init',self.root/'input.json')

    def report(self,role='designer',score=9,fail=False,agent=None):
        state=gates.read(self.folder/'state.json')
        r=dict(role=role,phase=state['phase'],agent=agent or role+str(state['round']),rev=state['rev'],round=state['round'],reason='fixture',fix='fixture',
               checks={f'G{i}':{'pass':not(fail and i==3),'evidence':'fixture','fix':'fixture'} for i in range(1,6)},
               scores={key:score for key in gates.WEIGHTS})
        path=self.root/(role+'.json')
        gates.write(path,r)
        return path

    def test_profiles(self):
        for med in gates.PROFILES:
            self.brief['媒介']=med
            self.root=self.root/med
            self.root.mkdir()
            self.folder=self.root/'.design-review'
            self.init()
            design=(self.root/'DESIGN.md').read_text(encoding='utf8')
            self.assertIn(gates.PROFILES[med][1],design)
            self.assertIn("保持蓝色",design)
            self.assertIn("90/100",design)
            self.assertIn("场景 20%",design)

    def test_existing_project_and_required_proof(self):
        design=self.root/'DESIGN.md'
        design.write_bytes(b'EXISTING')
        self.init()
        self.assertEqual(design.read_bytes(),b'EXISTING')
        with self.assertRaises(ValueError):self.call('seal',*self.files[:-2])
        (self.root/'direction-approved.md').unlink()
        with self.assertRaises(ValueError):self.call('seal',*self.files)
        self.call('seal','--phase','sample',*self.files[:-2])
        self.assertEqual(self.call('review',self.report())['status'],'SAMPLE_OK')
        self.call('status',code=2)

    def test_high_score_veto_old_report(self):
        self.init()
        self.call('seal',*self.files)
        review=self.report(score=10,fail=True)
        self.call('review',review)
        r=self.call('review',self.report('client',10),code=2)
        self.assertEqual(r['fixes'][0][0],'G3')
        with self.assertRaises(ValueError):self.call('seal',*self.files)
        (self.root/'test.txt').write_bytes(b'more evidence')
        self.call('seal',*self.files)
        with self.assertRaises(ValueError):self.call('review',review)

    def test_new_director_and_reopen(self):
        self.init()
        for i in range(2):
            (self.root/'file.pptx').write_bytes(str(i).encode())
            self.call('seal',*self.files)
            self.call('review',self.report())
            self.assertEqual(self.call('review',self.report('client'))['status'],'FINAL_REVIEW')
            self.call('status',code=2)
            with self.assertRaises(ValueError):self.call('review',self.report('director',agent='designer1'))
            if i==0:self.assertEqual(self.call('review',self.report('director',8),code=2)['status'],'REWORK')
        self.call('review',self.report('director'))
        self.assertEqual(self.call('status')['status'],'ACCEPTED')
        (self.root/'file.pptx').write_bytes(b'changed')
        with self.assertRaises(ValueError):self.call('status')

    def test_low_score_plateau(self):
        self.init()
        for i in range(3):
            (self.root/'file.pptx').write_bytes(str(i).encode())
            self.call('seal',*self.files)
            self.call('review',self.report(score=8))
            r=self.call('review',self.report('client'),code=2)
        self.assertEqual(r['status'],'RETHINK')
        (self.root/'file.pptx').write_bytes(b'rebuilt')
        with self.assertRaises(ValueError):self.call('seal',*self.files)
        self.call('seal',*self.files,'--rethink','new composition')

    def test_bad_contract_and_review(self):
        self.brief['及格线']=105
        with self.assertRaises(ValueError):self.init()
        self.brief['及格线']=93
        self.init()
        self.call('seal',*self.files)
        path=self.report()
        data=gates.read(path)
        data['checks']['G4']['evidence']=''
        gates.write(path,data)
        with self.assertRaises(ValueError):self.call('review',path)
        self.call('review',self.report())
        self.assertEqual(self.call('review',self.report('client'),code=2)['status'],'REWORK')

if __name__=='__main__':unittest.main()
