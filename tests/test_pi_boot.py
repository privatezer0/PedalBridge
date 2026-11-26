"""Offline appliance regression tests; no host network or device writes."""
import configparser,importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
PI=Path(__file__).resolve().parents[1]/'pi'
def load(name):
 spec=importlib.util.spec_from_file_location(name,PI/(name+'.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
settings=load('image_settings');sys.modules['image_settings']=settings
network=load('network_switch');report=load('boot_report')
class BootSettings(unittest.TestCase):
 def test_enables_network_before_first_boot_preserving_other_state(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'etc').mkdir();(root/'etc/pedalbridge-image-build').touch();p=root/'var/lib/NetworkManager/NetworkManager.state';p.parent.mkdir(parents=True);p.write_text('[main]\nWirelessEnabled=false\n[other]\nKeep=value\n')
   settings.configure_root(root);c=configparser.ConfigParser();c.read(p);self.assertEqual(c['main']['WirelessEnabled'],'true');self.assertEqual(c['main']['NetworkingEnabled'],'true');self.assertEqual(c['other']['Keep'],'value');self.assertEqual(p.stat().st_mode&0o777,0o600)
 def test_refuses_unmarked_root_without_changing_it(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):settings.configure_root(Path(d))
   self.assertEqual(list(Path(d).iterdir()),[])
 def test_removes_resize_request_preserving_boot_identity_and_other_args(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)
   for name in ['kernel_2712.img','bcm2712-rpi-5-b.dtb']:(root/name).touch()
   p=root/'cmdline.txt';p.write_text('console=tty1 root=PARTUUID=12345678-02 rootwait resize resize=custom\n');settings.configure_boot(root)
   self.assertEqual(p.read_text(),'console=tty1 root=PARTUUID=12345678-02 rootwait resize=custom\n')
class NetworkRecovery(unittest.TestCase):
 def test_success_does_not_switch_away_from_home(self):
  run=Mock();self.assertEqual(network.switch('wifi',run),'client');self.assertEqual(run.call_count,1);self.assertEqual(run.call_args.args[0][-1],'pedalbridge-client')
 def test_failed_join_and_timeout_restore_hotspot(self):
  for error in [subprocess.CalledProcessError(1,['nmcli']),subprocess.TimeoutExpired(['nmcli'],40)]:
   run=Mock(side_effect=[error,None]);self.assertEqual(network.switch('wifi',run),'hotspot');self.assertEqual([c.args[0][-1] for c in run.call_args_list],['pedalbridge-client','pedalbridge-ap'])
 def test_invalid_mode_has_no_side_effects(self):
  run=Mock()
  with self.assertRaises(ValueError):network.switch('shell',run)
  run.assert_not_called()
class BootReport(unittest.TestCase):
 def test_report_uses_only_fixed_noncredential_status_commands(self):
  with patch.object(report,'command',side_effect=['enabled','activated','throttled=0x0']) as command:
   data=report.snapshot('complete');self.assertEqual(data['stage'],'complete');self.assertEqual(data['wifiRadio'],'enabled');self.assertFalse(any(k in data for k in ['ssid','password','psk','token','serial']));self.assertEqual(command.call_args_list[1].args[0],['nmcli','-g','GENERAL.STATE','connection','show','pedalbridge-ap'])
 def test_refuses_to_write_to_unmounted_boot_path(self):
  with tempfile.TemporaryDirectory() as d,patch.object(report.os.path,'ismount',return_value=False):
   self.assertFalse(report.write_report(d,{'stage':'failed'}));self.assertEqual(list(Path(d).iterdir()),[])

class AutomaticNetworkRecovery(unittest.TestCase):
 def fake(self,active,saved='pedalbridge-client'):
  return Mock(side_effect=[subprocess.CompletedProcess([],0,active),subprocess.CompletedProcess([],0,saved),subprocess.CompletedProcess([],0,'')])
 def test_boot_prefers_home_even_if_ap_autoconnected_first(self):
  watch=load('network_watch');run=self.fake('pedalbridge-ap')
  self.assertEqual(watch.maintain(True,run),'checked')
  self.assertEqual(run.call_args.args[0],['/usr/local/sbin/pedalbridge-network-switch','wifi'])
 def test_portable_hotspot_clients_are_not_repeatedly_disconnected(self):
  watch=load('network_watch');run=self.fake('pedalbridge-ap')
  self.assertEqual(watch.maintain(False,run),'hotspot');self.assertEqual(run.call_count,1)
 def test_lost_wifi_recovers_with_bounded_saved_home_attempt(self):
  watch=load('network_watch');run=self.fake('--')
  self.assertEqual(watch.maintain(False,run),'checked');self.assertEqual(run.call_args.args[0][-1],'wifi')
  self.assertLessEqual(run.call_args.kwargs['timeout'],85)
 def test_no_saved_home_still_restores_hotspot(self):
  watch=load('network_watch');run=self.fake('--','')
  watch.maintain(True,run);self.assertEqual(run.call_args.args[0][-1],'hotspot')
 def test_healthy_home_and_unrelated_profiles_are_untouched(self):
  watch=load('network_watch')
  for name,expected in [('pedalbridge-client','client'),('OwnerOtherProfile','unmanaged')]:
   run=self.fake(name);self.assertEqual(watch.maintain(True,run),expected);self.assertEqual(run.call_count,1)

if __name__=='__main__':unittest.main()
