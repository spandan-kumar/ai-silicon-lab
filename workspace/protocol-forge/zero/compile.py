# SPDX-License-Identifier: MIT
"""One program for the stateless, constant-response subproblem on Loom."""
def commands(profile):
    rules=profile['rules']
    _,mask,delay,width=rules[0]
    if any(row[1:]!=rules[0][1:] for row in rules):
        raise ValueError("benchmark program requires a constant response")
    # Idle both outputs, WAIT for high then low (sampled at F+2),
    # drive for width ticks, return to idle, then re-arm.
    words=[0x000600,0x400100,0x400000|((delay-3)<<12),
           0x000600|(mask<<5)|((width-1)<<12),0x000600,0xc00001]
    return [16]+[c for w in words for c in [*((w>>i)&15 for i in range(20,-1,-4)),17]]+[18]
