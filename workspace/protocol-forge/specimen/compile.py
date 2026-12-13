# SPDX-License-Identifier: MIT
# The specimen has no program. One no-op to exercise the bench handshake.
def commands(_):
    return [0]


def truth():
    # Used only for evaluation, after the learner has produced its image.
    return {"cuts":[5,12,47],"rules":[
        [0,1,25,1],[1,2,18,4],[0,3,11,7],[0,1,4,10],
        [1,2,26,10],[0,3,19,13],[1,1,12,16],[0,2,5,19]]}
