# SPDX-License-Identifier: MIT
"""Resettable synchronous pulse targets. No access to learner state or future pins."""

RTL_CASE = "timing-parity"


def _device(mode):
    def probe(samples):
        # Bit zero of each lane is this tick. Fall handlers can schedule
        # future bits. Some devices instead interrupt ongoing responses.
        a = b = width = quiet = gap = bank = 0
        pending = False
        out = bytearray()
        for level in samples:
            if level:
                if not width:
                    gap = quiet
                width += 1
                quiet = 0
            else:
                quiet += 1
                if width:
                    if mode == "debounce":
                        # Require four preceding low samples to arm.
                        if gap >= 4:
                            a |= 0b111 << 6
                    elif mode == "busy":
                        # One outstanding transaction at a time.
                        if not (a or b):
                            if width <= 3:
                                a = 0b1111 << 18
                            else:
                                b = 0b1111 << 6
                    elif mode == "restart":
                        # An edge restarts a monostable with a recovery delay.
                        a = ((1 << 19) - 1) << 5
                    elif mode == "blank":
                        b |= 0b11111 << 7
                    elif mode == "lease":
                        # Idle clocks expire the alternating response bank.
                        if bank:
                            b |= 0b11 << 9
                        else:
                            a |= 0b11 << 9
                        bank ^= 1
                    elif mode == "watchdog":
                        a |= 0b11 << 5
                        pending = True
                    elif mode == "priority":
                        # Two concurrent producers drive a priority mux.
                        if width <= 6:
                            a |= 0xff << 15
                        else:
                            b |= 0xff << 4
                    elif mode == "parity":
                        # Toggle collector: two coincident strobes cancel.
                        a ^= 1 << (31 if width < 25 else 4)
                    elif mode == "train":
                        # Accumulated full-speed traffic fills a 3-entry
                        # credit window. Replenish after 16 consecutive lows.
                        if bank == 3:
                            b |= 0b11 << 5
                        else:
                            bank += 1
                            a |= 0b11 << 5
                    elif mode == "doublet":
                        # A separate second strobe after an idle clock.
                        a |= 0b101 << 5
                    else:
                        raise ValueError(mode)
                    width = 0
                if mode == "lease" and quiet >= 97:
                    bank = 0
                if mode == "train" and quiet >= 16:
                    bank = 0
                if mode == "watchdog" and pending and quiet == 90:
                    b |= 1
                    pending = False
            # Suppression is instantaneous. A masked pulse resumes if its
            # deadline has not passed by the time the priority lane clears.
            va, vb = a & 1, b & 1
            if mode == "blank" and level:
                # Half-duplex reception temporarily disables both outputs.
                va = vb = 0
            if mode == "priority" and va:
                vb = 0
            out.append((va << 1) | (vb << 2))
            a >>= 1
            b >>= 1
        return bytes(out)

    return probe


def cases():
    for mode, word in (
        ("debounce", [(1, 2), (4, 2)]),
        ("busy", [(2, 2), (7, 2)]),
        ("restart", [(1, 5), (1, 2)]),
        ("blank", [(1, 6), (4, 2)]),
        ("lease", [(1, 97), (1, 2)]),
        ("watchdog", [(1, 24)]),
        ("priority", [(1, 2), (9, 2)]),
        ("parity", [(1, 2), (25, 2)]),
        ("train", [(1, 4), (3, 2), (2, 8), (9, 2)]),
        ("doublet", [(1, 2)]),
    ):
        yield "timing-" + mode, _device(mode), word
