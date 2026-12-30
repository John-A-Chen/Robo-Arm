"""Sample the Hand 2 ROS geometry from straight MCP to the configured end."""
from pathlib import Path
import sys, csv, math
here = Path(__file__).resolve().parent
package = here.parent / 'ros2' / 'gundam_hand_description'
sys.path.insert(0, str(package / 'scripts'))
import hand_kinematics as hk

def sweep():
    for name, f in hk.load(package / 'config' / 'fingers.json').items():
        start = math.dist(f['R'], f['T']) - f['closed_length']
        assert 0 <= start < f['travel']
        for sample in range(101):
            t = start + (f['travel'] - start) * sample / 100
            q = hk.solve(f, t)
            a = [math.degrees(q[j]) for j in ('mcp', 'pip', 'dip')]
            if sample == 0:
                assert abs(a[0]) < 1e-6
            yield [name, sample] + [round(x, 8) for x in [1000*t, *a, sum(a)]]

if __name__ == '__main__':
    with (here / 'hand2.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['finger','sample','travel_mm','mcp_deg','pip_deg','dip_deg','sum_deg'])
        writer.writerows(sweep())
