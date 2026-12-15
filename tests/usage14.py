import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'))
from usage import summary,terminal,parse

def raw(i,o,c=0):
    return dict(input_tokens=i,output_tokens=o,cached_input_tokens=c,
                reasoning_output_tokens=0,cache_write_input_tokens=0)
a=raw(16941,7,13952)
b=raw(33920,14,30720)

def row(n,v,h='a',resume=None):
    return dict(seq=n,raw=v,thread_hash=h*64,resumed=n>1 if resume is None else resume)

class Usage(unittest.TestCase):
    def test_windows_resume(self):
        result=summary([row(1,a),row(2,b)])
        self.assertEqual(result['total'],33934)
        self.assertEqual(result['turns'][1]['incremental'],dict(raw(16979,7,16768),total=16986))
        self.assertEqual(result['turns'][1]['raw'],b)
        self.assertEqual(result['cached_input_tokens'],30720)
    def test_new_session(self):
        self.assertEqual(summary([row(1,a),row(2,a,'b',False),row(3,b)])['total'],50882)
    def test_multiple_requests_and_repair(self):
        events=[dict(type='token_count',usage=a),dict(type='item.completed'),
                dict(type='token_count',usage=b),dict(type='turn.completed',usage=b)]
        self.assertEqual(terminal(events),b)
        self.assertIsNone(terminal(events*2))
        self.assertIsNone(terminal(events[:-1]))
        result=summary([row(1,terminal(events)),dict(row(2,raw(34000,20,30720)),attempt=2)])
        self.assertEqual(result['total'],34020)
        self.assertEqual(result['turns'][1]['incremental']['total'],86)
    def test_incomplete(self):
        for v in [None,{},dict(b,input_tokens=True),dict(b,output_tokens=-1),a,dict(b,cached_input_tokens=35000)]:
            self.assertIsNone(summary([row(1,b),row(2,v)])['total'])
        self.assertIsNone(summary([row(1,a),dict(seq=2)])['total'])
        self.assertIsNone(summary([])['total'])
    def test_continuity(self):
        for r in [row(2,b,'b'),row(2,b,resume=False),row(3,b),b]:
            self.assertIsNone(summary([row(1,a),r])['total'])
    def test_claude_parse(self):
        self.assertEqual(parse([dict(type='result',usage=dict(input_tokens=5,output_tokens=2,
            cache_read_input_tokens=4,cache_creation_input_tokens=2))],'claude')['total'],13)
if __name__=='__main__':unittest.main(verbosity=2)
