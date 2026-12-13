#!/usr/bin/env python3
"""Repeatable CMOS5L estimates for any flat or hierarchical RTL top.
Uses functional cell models. No timing, placement or sign-off claims.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request

PDK='e73adb4045731ddec21634146d536380057f6a26'
LIB='https://raw.githubusercontent.com/IHP-GmbH/IHP-Open-PDK/'+PDK+'/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/'
ASSETS={
    'typ.lib': ('lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib','34163f3e7de9f854afac57332ba06f1739b78e7ac35660a8a5ddd39c570124ad'),
    'udp.v': ('verilog/sg13cmos5l_udp.v','5491a3edf7468792b5222e7abe057e0583a407c01b2086d4fd44a55b6cf88055'),
    'stdcell.v': ('verilog/sg13cmos5l_stdcell.v','485945f1b167daa68354548f46c95bdbff7d931516fc5b4edd47f2e2cd555735'),
}


def fetch(cache):
    cache.mkdir(exist_ok=True,parents=True)
    for name,(suffix,digest) in ASSETS.items():
        path=cache/name
        if path.exists():
            data=path.read_bytes()
        else:
            with urllib.request.urlopen(LIB+suffix,timeout=45) as response:
                data=response.read()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError('bad cell library hash for '+name)
        if not path.exists():
            path.write_bytes(data)


def synth(top,files,out,cache):
    if not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',top):
        raise ValueError('invalid module name')
    fetch(cache)
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        shutil.copyfile(cache/'typ.lib',tmp/'typ.lib')
        for i,src in enumerate(files):
            shutil.copyfile(src,tmp/f'src{i:03d}.v')
        script=f"""read_verilog -sv src*.v
synth -top {top} -flatten -noabc
dfflibmap -liberty typ.lib
abc -liberty typ.lib
clean
stat -liberty typ.lib
write_verilog -noattr -noexpr mapped.v
"""
        (tmp/'map.ys').write_text(script)
        run=subprocess.run(['yosys','map.ys'],cwd=tmp,capture_output=True,text=True,timeout=240)
        log=run.stdout+run.stderr
        (out/'map.log').write_text(log)
        run.check_returncode()
        area=re.search(r'Chip area for module .*?:\s*([0-9.]+)',log)
        if not area:
            raise ValueError('no mapped area in Yosys report')
        raw=(tmp/'mapped.v').read_bytes()
        (out/'cells.v').write_bytes((cache/'udp.v').read_bytes()+b'\n'+
              (cache/'stdcell.v').read_bytes()+b'\n'+raw)
        result={'top':top,'area_um2':float(area.group(1)),'pdk':PDK,
                'yosys':subprocess.check_output(['yosys','-V'],text=True).strip(),
                'netlist_sha256':hashlib.sha256(raw).hexdigest(),
                'sources':[hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files],
                'warnings':[line for line in log.splitlines() if line.startswith('Warning:')]}
        (out/'map.json').write_text(json.dumps(result,indent=2)+'\n')
        return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--top',required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--cache',type=Path,default=Path('.aisl/ihp'))
    cli.add_argument('files',nargs='+',type=Path)
    args=cli.parse_args()
    print(json.dumps(synth(args.top,args.files,args.out,args.cache)))
