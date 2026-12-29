"""撮影プロセスをモックに置き換え、2種類の引数と plate の選択を検査。"""
from pathlib import Path
from unittest.mock import patch
import json
import runpy
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'inside23'))
from polish import original


def test_entry():
    dest = here.parents[1]/'assets/v6_retake_assets/forearm35'
    rows = []
    for selection in ('579,591,639,655,675,676,685,687,688,689,690,694,706','578-706'):
        args = ['forearm35A', selection, 'final']
        with patch.object(original, 'OUT', dest/'dry'), \
             patch.object(sys, 'argv', [str(here/'run.py'), *args]), \
             patch.dict(original.os.environ, {'MARS_SERIAL_LOCK':str(dest/'cycles.lock')}), \
             patch.object(original.subprocess, 'Popen') as mock:
            process = mock.return_value.__enter__.return_value
            process.stdout = ()
            process.wait.return_value = 0
            runpy.run_path(str(here/'run.py'),run_name='__main__')
            mock.assert_called_once()
            command = mock.call_args[0][0]
            plate = command[command.index('-P')+1]
            assert plate == here/'plate.py'
            start = command.index('--')+1
            assert command[start:start+4] == [dest/'dry'/args[0],selection,'final','1234']
            rows.append(dict(take=args[0],selection=selection,mode=args[2],
                             plate=plate.name,stages='1234'))
    (dest/'dry.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    test_entry()
