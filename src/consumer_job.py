import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import offline
from consumer import consume
from contract import read,dump
if __name__=='__main__':
    folder=Path(sys.argv[1])
    dump(folder/'sample.json',consume(folder,sys.argv[2],read(sys.argv[3])))
