import os
import pathlib
import subprocess
import sys
import tempfile
import zipfile

with tempfile.TemporaryDirectory(prefix="pigexcel-") as directory:
    with zipfile.ZipFile(sys.argv[0]) as z:
        z.extractall(directory)
    sys.exit(subprocess.call(["bash", str(pathlib.Path(directory, "install.sh"))]))
