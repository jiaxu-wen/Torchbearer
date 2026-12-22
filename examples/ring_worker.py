"""Example fixed-purpose material worker: numerical evolution on a three-site ring."""
import json
import math
import sys


def main():
    message = json.load(sys.stdin)
    if message['task']['kind'] != 'material' or not message['task']['id'].startswith('study:ring-diffusion:'):
        raise ValueError('Only ring-diffusion material requests are in scope')
    # No model-supplied code, commands or file paths are executed.
    estimates = {}
    for steps in (1000, 2000, 4000):
        p = [1., 0., 0.]
        for _ in range(steps):
            p = [p[i] + (p[i-1] + p[(i+1) % 3] - 2*p[i])/steps for i in range(3)]
        estimates[steps] = -math.log((p[0] - 1/3)/(1 - 1/3))
    report = {'response': 'N=3, k=1: decay estimates by step count: ' + json.dumps(estimates),
              'provenance': 'examples/ring_worker.py; forward Euler t=0 to 1, point initial condition; only the three-site check.'}
    print(json.dumps({'status': 'completed', 'content': report}))


if __name__ == '__main__':
    main()
