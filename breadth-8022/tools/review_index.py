"""Package stable review references for use in the standalone offline catalog."""
import argparse
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / 'fixtures'
REVIEW = BASE.parents[1] / 'reviews/breadth-8022/readback-review'


def by_topic():
    return json.loads((FIXTURES/'readbacks.json').read_text(encoding='utf8'))


def build():
    data = {}
    for line in (REVIEW / 'readbacks.jsonl').read_text(encoding='utf8').splitlines():
        r = json.loads(line)
        topic = r['branch_id'].split('#')[0]
        result = {k:r[k] for k in ('id','branch_id','source','rating','scope')}
        result.update(action=r['action']['seq'], read=r['readback']['seq'])
        data.setdefault(topic,[]).append(result)
    queries = []
    for line in (REVIEW/'query_cases.jsonl').read_text(encoding='utf8').splitlines():
        c = json.loads(line)
        queries.append({k:c[k] for k in ('case_id','title','focus','branch_id','steps','cleanup')})
    return {'readbacks.json':data,'group-window.json':queries}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for filename,data in build().items():
        path = FIXTURES / filename
        if args.write:
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        if json.loads(path.read_text(encoding='utf8')) != data:
            raise SystemExit('Review and fixture differ: ' + filename)
    print('PASS readback and group/window designs agree with the review')
