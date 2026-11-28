import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rwstudio.nwn_compiler import command_batches,command_units,compile_scripts,MAX_COMMAND_UNITS


class CompilerBatchTests(unittest.TestCase):
    def test_large_command_is_partitioned_without_dropping_or_reordering_scripts(self):
        prefix=['C:\\Role Weaver\\nwnsc.exe','-n','C:\\Game files\\','-i','C:\\雪🌲\\source','-b','C:\\Output folder\\']
        names=[f'rwc_m{i:05d}.nss' for i in range(3000)]
        self.assertGreater(command_units(prefix+names),32767)
        batches=command_batches(prefix,names)
        self.assertGreater(len(batches),1)
        self.assertEqual([name for batch in batches for name in batch[len(prefix):]],names)
        for batch in batches:
            self.assertEqual(batch[:len(prefix)],prefix)
            actual=len(subprocess.list2cmdline(batch).encode('utf-16-le'))//2+1
            self.assertLessEqual(actual,MAX_COMMAND_UNITS)
        # Exact boundary includes quoting and the terminating null character.
        limit=command_units(prefix+['one.nss'])
        self.assertEqual(command_batches(prefix,['one.nss','two.nss'],limit),[prefix+['one.nss'],prefix+['two.nss']])

    def test_empty_input_and_single_oversized_command_fail_before_launch(self):
        with self.assertRaisesRegex(ValueError,'No NWScript'):command_batches(['compiler'],[])
        with self.assertRaisesRegex(ValueError,'paths are too long'):command_batches(['compiler'*50],['one.nss'],100)

    def test_compile_batches_share_include_paths_and_collect_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source files';source.mkdir();out=root/'compiled';out.mkdir()
            names=[f'rwc_m{i:05d}.nss' for i in range(2600)]
            for name in reversed(names):(source/name).write_text('void main(){}')
            seen=[];updates=[]
            def compiler(args,**kw):
                self.assertEqual(kw['cwd'],source.resolve());self.assertNotIn('shell',kw)
                self.assertEqual(args[args.index('-i')+1],str(source.resolve()))
                self.assertEqual(args[args.index('-b')+1],str(out.resolve()))
                self.assertGreater(kw['timeout'],0);self.assertLessEqual(kw['timeout'],120)
                self.assertLessEqual(command_units(args),MAX_COMMAND_UNITS)
                seen.extend(args[7:]);index=len(updates)
                return subprocess.CompletedProcess(args,0,f'batch {index}\n',f'warning {index}\n')
            with patch('rwstudio.nwn_compiler.subprocess.run',side_effect=compiler) as run:
                result=compile_scripts(root/'compiler',root/'game',source,out,timeout=120,progress=updates.append)
            self.assertEqual(seen,names);self.assertGreater(run.call_count,1)
            self.assertEqual(len(updates),run.call_count)
            self.assertEqual(result.returncode,0)
            for index in range(1,run.call_count+1):
                self.assertIn(f'batch {index}\n',result.stdout);self.assertIn(f'warning {index}\n',result.stderr)
                self.assertIn(f'batch {index} of {run.call_count}',updates[index-1])

    def test_compiler_failure_stops_later_batches_and_keeps_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir();out=root/'compiled';out.mkdir()
            for name in ('one.nss','two.nss','three.nss'):(source/name).write_text('void main(){}')
            split=lambda prefix,names:[prefix+[name] for name in names]
            responses=[subprocess.CompletedProcess([],0,'first output\n','first warning\n'),subprocess.CompletedProcess([],1,'second output\n','syntax error\n')]
            with patch('rwstudio.nwn_compiler.command_batches',side_effect=split),patch('rwstudio.nwn_compiler.subprocess.run',side_effect=responses) as run:
                result=compile_scripts(root/'compiler',root/'game',source,out)
            self.assertEqual(run.call_count,2);self.assertEqual(result.returncode,1)
            self.assertIn('first output',result.stdout);self.assertIn('syntax error',result.stderr)

    def test_timeout_budget_is_shared_by_all_batches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir()
            for name in ('one.nss','two.nss'):(source/name).write_text('void main(){}')
            split=lambda prefix,names:[prefix+[name] for name in names]
            with patch('rwstudio.nwn_compiler.command_batches',side_effect=split),patch('rwstudio.nwn_compiler.time.monotonic',side_effect=[0,0,11]),patch('rwstudio.nwn_compiler.subprocess.run',return_value=subprocess.CompletedProcess([],0,'','')) as run:
                with self.assertRaises(subprocess.TimeoutExpired):compile_scripts(root/'compiler',root/'game',source,root/'compiled',timeout=10)
            self.assertEqual(run.call_count,1)

    def test_native_compiler_accepts_multiple_batches_with_shared_includes(self):
        from rwstudio.server import defaults
        cfg=defaults()
        if not Path(cfg['compiler']).is_file() or not cfg['game_root']:self.skipTest('Installed NWN/compiler required')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir();out=root/'compiled';out.mkdir()
            (source/'rw_test_inc.nss').write_text('int FixtureValue(){return 42;}')
            names=[f'rw_test{i:03d}' for i in range(6)]
            for name in names:(source/(name+'.nss')).write_text('#include "rw_test_inc"\nvoid main(){int number=FixtureValue();}')
            def split(prefix,files):return command_batches(prefix,files,limit=command_units(prefix)+40)
            updates=[]
            with patch('rwstudio.nwn_compiler.command_batches',side_effect=split):
                result=compile_scripts(cfg['compiler'],cfg['game_root'],source,out,timeout=60,progress=updates.append)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertGreater(len(updates),1)
            for name in names:self.assertTrue((out/(name+'.ncs')).read_bytes().startswith(b'NCS V1.0'))


if __name__=='__main__':unittest.main()
