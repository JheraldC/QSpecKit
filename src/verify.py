import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import offline
from guard import inspect_run
if __name__=='__main__':
    folder,key,run=sys.argv[1:]
    print('Verified',inspect_run(Path(folder),key,run))
