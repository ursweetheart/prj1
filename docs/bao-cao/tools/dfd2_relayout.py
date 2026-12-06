"""Compact the level-2 DFDs: hand-placed nodes, straight edges, long two-way labels on two lines."""
import sys, xml.etree.ElementTree as ET
L = {
 'dfd-2-1-kham-pha': ({'n2': (30, 320), 'n3': (400, 60), 'n4': (400, 320), 'n5': (400, 580),
                       'n7': (820, 30), 'n8': (820, 360), 'n9': (820, 620), 'n6': (1180, 60), 'n10': (1195, 300)},
                      {('n2', 'n6'): [(115, 10), (1300, 10)], ('n5', 'n6'): [(1460, 520), (1460, 200)]}),
 'dfd-2-2-tuong-tac': ({'n2': (30, 180), 'n9': (30, 420), 'n10': (30, 520), 'n4': (380, 40), 'n6': (380, 330),
                        'n8': (740, 200), 'n5': (1040, 40), 'n3': (1075, 280)}, {}),
 'dfd-2-3-noi-dung': ({'n2': (30, 300), 'n4': (30, 620), 'n5': (330, 40), 'n9': (330, 300), 'n8': (330, 520),
                       'n6': (690, 40), 'n12': (690, 330), 'n13': (690, 640), 'n3': (1095, 60), 'n11': (1075, 190),
                       'n7': (1060, 300), 'n10': (1420, 332)},
                      {('n5', 'n10'): [(450, 15), (1525, 15)], ('n7', 'n2'): [(1180, 465), (115, 465)],
                       ('n8', 'n10'): [(1525, 575)]}),
 'dfd-2-4-khach-tiem-nang': ({'n2': (30, 60), 'n9': (30, 260), 'n5': (330, 140), 'n10': (700, 40), 'n8': (700, 240),
                              'n4': (1180, 260), 'n3': (1180, 400)}, {}),
 'dfd-2-5-xu-huong': ({'n2': (30, 100), 'n6': (440, 80), 'n10': (830, 112), 'n7': (1190, 80), 'n11': (830, 290),
                       'n3': (475, 280), 'n12': (1205, 440), 'n8': (830, 420), 'n9': (440, 420), 'n4': (30, 380),
                       'n5': (30, 520)},
                      {('n12', 'n9'): [(1310, 600), (560, 600)]}),
}
src, out, name = sys.argv[1], sys.argv[2], sys.argv[3]
pos, routes = L[name]
tree = ET.parse(src)
for c in tree.iter('mxCell'):
    g = c.find('mxGeometry')
    if c.get('vertex') == '1' and c.get('id') in pos:
        g.set('x', str(pos[c.get('id')][0])); g.set('y', str(pos[c.get('id')][1]))
        c.set('style', c.get('style').replace('fontSize=11', 'fontSize=13'))
        if c.get('style').startswith('ellipse'):
            g.set('width', '240')  # room for the 13 pt names
    elif c.get('edge') == '1':
        for a in list(g):
            if a.tag == 'Array' or a.get('as') == 'offset':
                g.remove(a)
        c.set('value', c.get('value', '').replace(' / ', '<br>'))
        c.set('style', c.get('style').replace('fontSize=10', 'fontSize=12'))
        pts = routes.get((c.get('source'), c.get('target')))
        if pts:
            arr = ET.SubElement(g, 'Array', {'as': 'points'})
            for x, y in pts:
                ET.SubElement(arr, 'mxPoint', {'x': str(x), 'y': str(y)})
tree.write(out, encoding='unicode')
