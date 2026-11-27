"""Only existing native IR keys can be assigned, preserving complete block data."""
import pathlib,sys,unittest,types
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
import test_advanced_features as advanced_tests
from pedalbridge.qc_engine import ir_features as ir
from pyquadcortex.protocol.proto import Preset_pb2 as bp
class IRTests(unittest.TestCase):
 def engine(self):
  b=advanced_tests.AdvancedTests().engine();m=b.preset.chains[0].models[0];m.Clear();m.hash=29001;m.column=0
  for i in range(24):
   p=m.params.add()
   for n in range(8):
    if i in (2,10,22,23):p.param_values.add(string_value='old-'+str(i))
    else:p.param_values.add(float_value=n/10)
  b.catalog=[dict(id=29001)];b.q.list_irs=lambda timeout:[types.SimpleNamespace(key='synthetic-native-key',name='Synthetic IR')];b.refresh();return b
 def test_native_key_and_name_replace_only_chosen_ir_slot(self):
  b=self.engine();before=bp.Model();before.CopyFrom(b.preset.chains[0].models[0]);ir.command(b,dict(action='irAssign',row=0,col=0,slot=1,key='synthetic-native-key',name='Synthetic IR',context=dict(model=29001)))
  after=b.preset.chains[0].models[0];self.assertEqual([v.string_value for v in after.params[10].param_values],['synthetic-native-key']*8);self.assertEqual(after.params[2],before.params[2]);self.assertEqual(after.params[0],before.params[0]);self.assertEqual(len(b.calls),1)
 def test_unknown_reference_or_non_loader_rejects_before_write(self):
  b=self.engine()
  with self.assertRaises(ValueError):ir.command(b,dict(action='irAssign',row=0,col=0,slot=0,key='/arbitrary/file',name='Synthetic IR',context=dict(model=29001)))
  self.assertEqual(b.calls,[])
