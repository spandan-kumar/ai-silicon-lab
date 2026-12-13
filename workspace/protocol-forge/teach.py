#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Train by driving physical-style pins on one RTL simulator, replay on another."""
import argparse
import hashlib
import json
import random
import subprocess
import tempfile
from pathlib import Path

import arena
from learner.learn import learn_pins


def transfer(teacher,student,p,seed,student_sources=None,transcript=None):
    digest=hashlib.sha256()
    queries=0
    clocks=0
    with tempfile.TemporaryDirectory() as root:
        compile_teacher,image=arena.build(teacher,root)
        commands=compile_teacher(p)
        with subprocess.Popen(['vvp','-i',str(image)],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,text=True) as dut:
            def probe(samples):
                nonlocal queries,clocks
                line=arena.command_line(commands,samples)
                dut.stdin.write(line)
                dut.stdin.flush()
                _,output=arena.decode(dut.stdout.readline(),len(samples))
                if transcript is not None:
                    transcript.append(dict(input=bytes(samples).hex(),output=output.hex()))
                digest.update(bytes(samples)+output)
                queries+=1
                clocks+=len(output)
                return output

            try:
                learned=learn_pins(probe)
                dut.stdin.write('-1\n')
                dut.stdin.flush()
                dut.wait(timeout=5)
                if dut.returncode:
                    raise RuntimeError("teacher simulation failed")
            finally:
                if dut.poll() is None:
                    dut.kill()
        # The student compiler receives only the inferred table. No training
        # transactions are available on this fresh simulation.
        arena.validate(learned)
        rng=random.Random(seed)
        widths=list(range(1,64))*3+[rng.randint(1,4) for _ in range(120)]
        rng.shuffle(widths)
        gaps=[rng.choice([2,2,3,4,5]) for _ in widths]
        # Observe the teacher and pupil on identical previously unseen inputs.
        _,s,teacher_pins=arena.run_case(compile_teacher,image,p,widths,gaps)
        compile_student,image=arena.build(student,root,student_sources)
        result,_,student_pins=arena.run_case(compile_student,image,p,widths,gaps,learned)
        if student_pins!=teacher_pins:
            raise AssertionError('transfer mismatch')
        return dict(teacher=teacher,student=student,queries=queries,training_clocks=clocks,
                    training_sha256=digest.hexdigest(),truth=p,inferred=learned,
                    seed=seed,held_out_pulses=len(widths),ticks=len(s),
                    pins_sha256=result['pins_sha256'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('teacher')
    parser.add_argument('student')
    parser.add_argument('--seed',default=913,type=int)
    a=parser.parse_args()
    if a.teacher=='specimen':
        from specimen.compile import truth
        p=truth()
    else:
        p=arena.profile(random.Random(a.seed))
    print(json.dumps(transfer(a.teacher,a.student,p,a.seed+1)))
