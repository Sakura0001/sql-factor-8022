"""Join each original point to concrete SQL and the result checks for that operation."""
import csv
import io
from pathlib import Path

TRACE = Path(__file__).resolve().parents[2] / 'reviews/breadth-8022/recheck-sql-8022/trace.tsv'

# 1-based inclusive step intervals within the selected case. Single-focus cases
# use their complete scenario. Several points can share one setup or projection.
RANGES = {
    1:(1,4),2:(5,6),3:(11,12),4:(13,18),5:(7,10),
    6:(2,3),7:(1,6),8:(7,14),9:(15,20),10:(21,28),
    15:(23,25),16:(5,7),18:(14,16),19:(21,22),20:(17,20),
    21:(3,3),22:(5,5),23:(6,6),24:(7,7),25:(6,7),26:(7,8),
    28:(3,4),29:(5,6),30:(4,4),31:(8,9),32:(10,13),33:(5,7),34:(7,9),35:(7,10),
    36:(3,5),37:(3,8),38:(3,6),39:(10,13),40:(17,18),42:(22,23),43:(3,5),44:(17,18),
    45:(7,9),46:(14,16),47:(19,21),49:(24,26),50:(5,9),51:(7,9),
    52:(2,10),53:(4,6),54:(4,10),55:(8,13),
    56:(11,20),57:(3,10),58:(4,10),59:(5,10),60:(1,4),61:(5,10),62:(13,15),
    63:(2,3),64:(8,10),65:(11,15),66:(9,9),67:(6,16),
    68:(7,7),69:(5,5),70:(6,6),71:(7,7),73:(8,9),74:(5,14),75:(6,7),76:(8,8),
    77:(5,7),78:(8,10),79:(4,4),80:(5,6),81:(5,16),82:(5,5),83:(8,8),85:(9,9),
    86:(10,10),87:(4,4),88:(8,8),90:(5,9),91:(10,14),92:(9,12),93:(9,9),94:(10,10),95:(11,12),
    **{i:(2,4) for i in [102,103,104,114,116,105,106,107]},
    **{i:(5,7) for i in [108,109,118,119,120,121]},
    **{i:(3,4) for i in [110,111,112,132,134]},
    **{i:(1,3) for i in [113,117]},
    **{i:(2,4) for i in [115,122,123]},
    **{i:(4,7) for i in [124,126]},
    **{i:(5,5) for i in [128,129,130]},
}


def render(cases):
    by_point = {}
    for case in cases:
        for num in case.get('checklist_ids',[]):
            assert num not in by_point
            by_point[num] = case
    with TRACE.open(encoding='utf8',newline='') as f:
        rows = list(csv.DictReader(f,delimiter='\t'))
    assert len(rows)==135 and set(by_point)==set(range(1,136))
    output = io.StringIO()
    writer = csv.writer(output,delimiter='\t',lineterminator='\n')
    writer.writerow(['编号','类别','检查点','用例 ID','步骤起止（从 1 开始）','结果行断言步骤','预期报错步骤','验证范围','用例文件','两轮记录（按用例 ID 查找）'])
    for num, row in enumerate(rows,1):
        case = by_point[num]
        assert str(num)==row['编号']
        first,last = RANGES.get(num,(1,len(case['steps'])))
        assert 1<=first<=last<=len(case['steps'])
        steps = list(enumerate(case['steps'][first-1:last],first))
        reads = [str(i) for i,s in steps if 'expect_rows' in s]
        negative = [str(i) for i,s in steps if s['expect_errno']]
        assert reads, (num,case['case_id'])
        evidence = case.get('verification',{}).get('evidence',[])
        writer.writerow([num,row['类别'],row['检查点'],case['case_id'],f'{first}..{last}',','.join(reads),
                         ','.join(negative),'两轮实测通过' if case['executed'] else '待验证',case['path'],' | '.join(evidence)])
    return output.getvalue().splitlines()
