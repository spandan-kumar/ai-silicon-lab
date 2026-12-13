#!/usr/bin/env python3
"""Export a training transcript from a simulation-only device to Loom Echo."""
import json
from pathlib import Path
import sys
from teach import transfer
from specimen.compile import truth

records=[]
summary=transfer('specimen','ribbon',truth(),914,transcript=records)
Path(sys.argv[1]).write_text(json.dumps(records,separators=(',',':'))+'\n')
print(summary['queries'],summary['training_sha256'])
