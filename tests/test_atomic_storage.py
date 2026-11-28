import errno
import io
import json
import os
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from rwstudio.storage import write_json


def windows_lock(code):
    error=PermissionError(errno.EACCES,'Simulated Windows file lock')
    error.winerror=code
    return error


class AtomicStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.path=self.root/'status.json'
        write_json(self.path,{'status':'previous'})
        self.previous=self.path.read_bytes()

    def test_transient_windows_locks_retry_complete_document_without_removing_old_file(self):
        replace=os.replace
        for code in (5,32,33):
            with self.subTest(code=code):
                self.path.write_bytes(self.previous);attempts=[]
                def locked(source,target):
                    attempts.append(source)
                    self.assertEqual(Path(source).parent,self.path.parent)
                    self.assertEqual(json.loads(Path(source).read_text(encoding='utf8')),{'status':'complete','name':'雪'})
                    self.assertEqual(self.path.read_bytes(),self.previous)
                    if len(attempts)<3:raise windows_lock(code)
                    return replace(source,target)
                with patch('rwstudio.storage.os.replace',side_effect=locked),patch('rwstudio.storage.time.sleep') as sleep:
                    write_json(self.path,{'status':'complete','name':'雪'})
                self.assertEqual(len(attempts),3);self.assertEqual(sleep.call_count,2)
                self.assertEqual(json.loads(self.path.read_text(encoding='utf8'))['status'],'complete')
                self.assertEqual(list(self.root.iterdir()),[self.path])

    def test_persistent_denial_is_bounded_preserves_old_file_and_cleans_own_temp(self):
        # A staging file left by another/older writer must never be reused.
        other=self.path.with_suffix('.json.tmp');other.write_text('unrelated writer')
        with patch('rwstudio.storage.os.replace',side_effect=windows_lock(5)) as replace,patch('rwstudio.storage.time.sleep') as sleep:
            with self.assertRaises(PermissionError):write_json(self.path,{'status':'complete'})
        self.assertEqual(replace.call_count,6);self.assertEqual(sleep.call_count,5)
        self.assertAlmostEqual(sum(c.args[0] for c in sleep.call_args_list),1.55)
        self.assertEqual(self.path.read_bytes(),self.previous)
        self.assertEqual(other.read_text(),'unrelated writer')
        self.assertEqual(set(self.root.iterdir()),{self.path,other})

    def test_unrelated_errors_and_serialization_failures_do_not_retry_or_damage_old_file(self):
        for error in (OSError(errno.ENOSPC,'Disk full'),PermissionError(errno.EACCES,'Permission denied')):
            with self.subTest(error=error),patch('rwstudio.storage.os.replace',side_effect=error) as replace,patch('rwstudio.storage.time.sleep') as sleep:
                with self.assertRaises(OSError):write_json(self.path,{'status':'complete'})
                self.assertEqual(replace.call_count,1);sleep.assert_not_called()
                self.assertEqual(self.path.read_bytes(),self.previous)
                self.assertEqual(list(self.root.iterdir()),[self.path])
        with self.assertRaises(TypeError):write_json(self.path,{'bad':object()})
        self.assertEqual(self.path.read_bytes(),self.previous)
        self.assertEqual(list(self.root.iterdir()),[self.path])

    def test_concurrent_writers_have_distinct_complete_temporary_files(self):
        replace=os.replace;barrier=threading.Barrier(2);lock=threading.Lock();staged={}
        def synchronized(source,target):
            with lock:
                first=source not in staged
                if first:staged[source]=json.loads(Path(source).read_text(encoding='utf8'))
            if first:barrier.wait(timeout=5)
            return replace(source,target)
        values=[{'writer':i,'payload':str(i)*10000} for i in range(2)]
        with patch('rwstudio.storage.os.replace',side_effect=synchronized),ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(write_json,self.path,v) for v in values]
            for future in futures:future.result(timeout=10)
        self.assertEqual(len(staged),2);self.assertCountEqual(list(staged.values()),values)
        self.assertIn(json.loads(self.path.read_text(encoding='utf8')),values)
        self.assertEqual(list(self.root.iterdir()),[self.path])

    @unittest.skipUnless(os.name=='nt','Windows sharing semantics required')
    def test_real_windows_reader_lock_releases_and_write_completes(self):
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        create=kernel.CreateFileW;create.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE];create.restype=wintypes.HANDLE
        close=kernel.CloseHandle;close.argtypes=[wintypes.HANDLE];close.restype=wintypes.BOOL
        # Read and write sharing allowed, delete/rename sharing deliberately denied.
        handle=create(str(self.path),0x80000000,3,None,3,128,None)
        self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
        blocked=threading.Event();replace=os.replace
        def observed(source,target):
            try:return replace(source,target)
            except OSError as exc:
                if getattr(exc,'winerror',None) in (5,32,33):blocked.set()
                raise
        with patch('rwstudio.storage.os.replace',side_effect=observed),ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(write_json,self.path,{'status':'complete'})
            try:
                self.assertTrue(blocked.wait(timeout=3),'The real Windows file handle should block replacement')
                self.assertEqual(self.path.read_bytes(),self.previous)
            finally:close(handle)
            future.result(timeout=5)
        self.assertEqual(json.loads(self.path.read_text(encoding='utf8')),{'status':'complete'})

    def test_module_analysis_completes_after_status_file_lock(self):
        from rwstudio.module_analyser import ModuleAnalyser
        from test_module_analyser import fixture
        manager=ModuleAnalyser(self.root/'analysis');ident=manager.begin('example.mod')
        original=fixture();manager.copy_stream(ident,io.BytesIO(original),len(original))
        replace=os.replace;blocked=False
        def lock_status_once(source,target):
            nonlocal blocked
            if Path(target).name=='status.json' and not blocked:
                blocked=True;raise windows_lock(5)
            return replace(source,target)
        with patch('rwstudio.storage.os.replace',side_effect=lock_status_once),patch('rwstudio.storage.time.sleep'):
            manager.run(ident,{})
        self.assertTrue(blocked);self.assertEqual(manager.status(ident)['status'],'complete')
        restored=ModuleAnalyser(self.root/'analysis')
        self.assertEqual(restored.status(ident)['status'],'complete')
        self.assertEqual((manager.folder(ident)/'input.mod').read_bytes(),original)
        self.assertTrue((manager.folder(ident)/'report.json').is_file())


if __name__=='__main__':unittest.main()
