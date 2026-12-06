import json, sexpdata as S, collections, sys
t = S.loads(open('net.net').read())
def kids(e, name): return [c for c in e if isinstance(c, list) and c and getattr(c[0], 'value', lambda: None)() == name]
nets = kids(kids(t, 'nets')[0], 'net')
actual = {}
for n in nets:
    name = kids(n, 'name')[0][1]
    for node in kids(n, 'node'):
        ref = kids(node, 'ref')[0][1]; pin = kids(node, 'pin')[0][1]
        actual[f'{ref}:{pin}'] = name.lstrip('/')
intended = json.load(open('intended.json'))
bad = 0
for k, v in intended.items():
    a = actual.get(k)
    if v is None:
        ok = a is None or a.startswith('unconnected') or a.startswith('Net-')
    else:
        ok = a == v
    if not ok:
        bad += 1; print('MISMATCH', k, 'want', v, 'got', a)
extra = set(actual) - set(intended)
print('pins checked', len(intended), 'mismatches', bad, 'extra pins', len(extra))
# nets with single connection (excluding NC)
cnt = collections.Counter(v for v in intended.values() if v)
for n, c in sorted(cnt.items()):
    if c < 2: print('SINGLE-PIN NET', n)
print('nets:', len(cnt))
