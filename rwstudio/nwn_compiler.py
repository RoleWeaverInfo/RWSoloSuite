"""Compile native scripts in bounded commands on Windows, Linux and macOS."""
from pathlib import Path
import subprocess
import time


# Leave ample room below Windows' CreateProcess command-line limit, including
# quoting, spaces, UTF-16 surrogate pairs and the terminating null character.
MAX_COMMAND_UNITS=16000


def command_units(arguments):
    return len(subprocess.list2cmdline(arguments).encode('utf-16-le'))//2+1


def command_batches(prefix,names,limit=MAX_COMMAND_UNITS):
    base=command_units(prefix);used=base;current=list(prefix);batches=[]
    for name in names:
        extra=command_units([name])  # Quoted argument plus its separating space.
        if base+extra>limit:
            raise ValueError('NWScript compiler paths are too long. Choose shorter application, workspace or game folder paths.')
        if used+extra>limit:
            batches.append(current);current=list(prefix);used=base
        current.append(name);used+=extra
    if len(current)>len(prefix):batches.append(current)
    if not batches:raise ValueError('No NWScript source files were found to compile.')
    return batches


def compile_scripts(compiler,game_root,source,compiled,timeout=240,progress=None):
    source=Path(source).resolve();compiled=Path(compiled).resolve()
    prefix=[str(Path(compiler).resolve()),'-n',str(Path(game_root).resolve()),
            '-i',str(source),'-b',str(compiled)]
    names=[p.name for p in sorted(source.glob('*.nss')) if p.is_file()]
    batches=command_batches(prefix,names)
    deadline=time.monotonic()+timeout;outputs=[];errors=[];processed=0
    for index,command in enumerate(batches,1):
        if progress:progress(f'Compiling scripts: batch {index} of {len(batches)} ({processed}/{len(names)} files processed)')
        remaining=deadline-time.monotonic()
        if remaining<=0:raise subprocess.TimeoutExpired(command,timeout)
        # Basenames and cwd matter: nwnsc on Unix otherwise preserves source
        # path components when constructing output names. Never use a shell.
        result=subprocess.run(command,cwd=source,capture_output=True,text=True,
                              timeout=remaining,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        outputs.append(result.stdout);errors.append(result.stderr)
        if result.returncode:break
        processed+=len(command)-len(prefix)
    return subprocess.CompletedProcess(command,result.returncode,''.join(outputs),''.join(errors))
