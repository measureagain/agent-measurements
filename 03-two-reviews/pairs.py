"""Count distinct review topics, using the topic key in README.md."""
from itertools import combinations
from statistics import mean
import csv
import sys

TOPICS = {'C1':'abcdefg', 'C2':'abcdefg', 'C3':'abcdefgh', 'C4':'abefgh',
          'S1':'ijkgl', 'S2':'bjgiem', 'S3':'djign', 'S4':'bdigokp'}


def pairs():
    for a,b in combinations(TOPICS,2):
        x,y = set(TOPICS[a]),set(TOPICS[b])
        topics = x|y
        alternate = topics.copy()
        if 'S4' in (a,b):
            alternate.add('j')
        if 'S' in a+b:
            alternate.add('q')
        yield a,b,''.join(sorted(x&y)),''.join(sorted(topics)),len(topics),len(alternate)


if __name__ == '__main__':
    rows = list(pairs())
    assert len(rows)==28 and set(''.join(TOPICS.values())) == set('abcdefghijklmnop')
    for kind,n,avg,alt in [('CC',6,47/6,47/6),('SS',6,8.5,9.5),('CS',16,10.625,11.875)]:
        group = [r for r in rows if r[0][0]+r[1][0]==kind]
        assert len(group)==n and mean(r[-2] for r in group)==avg and mean(r[-1] for r in group)==alt
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['report_1','report_2','shared','union','count','alternate_count'])
    writer.writerows(rows)
