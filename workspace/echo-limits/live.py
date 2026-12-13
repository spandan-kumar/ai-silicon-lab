"""Drive the black-box callback against clocked Verilog devices, one reset per query."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile
from discover import HERE, guarded
from score import memory, timing


@contextmanager
def rtl_probe(rtl):
    with tempfile.TemporaryDirectory() as tmp:
        sim = Path(tmp)/"sim"
        subprocess.run(["iverilog","-g2012","-s","tb","-o",str(sim),
                        str(HERE/"probe.sv"),str(rtl)], check=True, timeout=30)
        with ThreadPoolExecutor(max_workers=1) as reader, subprocess.Popen(
                ["vvp", str(sim)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as p:
            def probe(bits):
                # A long query can fill both pipes at once. Drain concurrently.
                response = reader.submit(p.stdout.readline)
                p.stdin.write("".join(map(str,bits))+"\n")
                p.stdin.flush()
                line = response.result(timeout=45)
                if not line or len(line)!=len(bits)*2+1:
                    raise RuntimeError("incomplete simulator output")
                try:
                    return bytes.fromhex(line)
                except ValueError as exc:
                    raise RuntimeError("unknown or malformed output") from exc
            try:
                yield probe
            finally:
                p.stdin.close()
                try:
                    code = p.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    p.kill()
                    raise
                if code or p.stdout.read():
                    raise RuntimeError("unexpected simulator exit or output")


def main():
    from verify import saved
    expected = saved("scan")
    for team, devices in (("memory",memory),("timing",timing)):
        with rtl_probe(HERE/team/"adversary.v") as probe:
            record = guarded(probe)
        name = devices.RTL_CASE
        if json.loads(json.dumps(record))!=expected[name]["refined"]:
            raise AssertionError("pin transcript or model mismatch on " + name)
        print(name,record["status"],record.get("states"),
              record["training"]["ticks"],record["validation"]["ticks"])


if __name__ == "__main__":
    main()
