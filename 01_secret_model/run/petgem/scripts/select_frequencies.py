#!/usr/bin/env python3
"""
MT bundle with the frequencies up to a maximum.

    python3 scripts/select_frequencies.py <input.h5> <output.h5> <fmax in Hz>
"""
import shutil
import sys

import h5py


def main():
    src, dst, fmax = sys.argv[1], sys.argv[2], float(sys.argv[3])
    shutil.copyfile(src, dst)
    with h5py.File(dst, "r+") as h:
        keep = h["mt/freq"][:, 0] <= fmax
        for name in ["mt/freq"] + ["observed/" + c for c in h["observed"]]:
            v, attrs = h[name][...][keep], dict(h[name].attrs)
            del h[name]
            d = h.create_dataset(name, data=v)
            for k, a in attrs.items():
                d.attrs[k] = a
        print(f"{dst}: {h['mt/freq'][:, 0].tolist()} Hz")


if __name__ == "__main__":
    main()
