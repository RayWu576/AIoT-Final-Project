"""Review exported vector files and their data. With --study, check the original measured records."""
from pathlib import Path
import argparse,csv,json,xml.etree.ElementTree as ET,re
from rtl.check_edges import check
D=Path(__file__).resolve().parent
def read(fp):
    with fp.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def verify(study=None):
    params=json.loads((D/'parameters.json').read_text(encoding='utf-8-sig'))
    check(D/'rtl/edge_trace.csv')
    draw=ET.parse(D/'TrafficAgent.drawio')
    assert len(draw.findall('.//diagram'))==3
    for sheet in draw.findall('.//diagram'):
        base=sheet.attrib['id']
        els=sheet.findall('.//mxCell')
        assert len(set(e.attrib['id'] for e in els))==len(els)
        labels=[e.attrib['value'] for e in els if e.attrib.get('value')]
        svg=ET.parse(D/(base+'.svg'));assert svg.getroot().attrib['viewBox']=='0 0 1260 540'
        assert labels==[e.text for e in svg.findall('.//{http://www.w3.org/2000/svg}text')]
        tex=(D/(base+'.tex')).read_text(encoding='utf-8')
        assert labels and len(labels)==tex.count(r'\node[')
        assert tex.count('{')==tex.count('}') and tex.count(r'\begin{circuitikz}')==tex.count(r'\end{circuitikz}')==1
        assert (D/(base+'.pdf')).read_bytes().startswith(b'%PDF-')
        png=(D/(base+'.png')).read_bytes()
        assert (int.from_bytes(png[16:20],'big'),int.from_bytes(png[20:24],'big'))==(2520,1080)
    print('Three vector sets passed with matching draw.io and SVG labels.')
    if not study:return
    tr=read(study/'data/trials.csv')
    four=[r for r in tr if r['method']=='four']
    longest=max(four,key=lambda r:int(r['pre_ticks']))
    assert len(four)==256 and int(longest['slot'])==174 and int(longest['pre_ticks'])==params['pre_ticks']
    assert params['frequency_hz']==float(read(study/'data/calibration.csv')[0]['hz_est'])
    sel=[r for r in read(study/'rtl/evidence/rtl_events.csv') if int(r['slot'])==174 and int(r['lead_ms'])==params['lead_ms']]
    assert len(sel)==1 and int(sel[0]['sample_tick'])-int(sel[0]['table_tick'])==599339
    assert (D/'rtl/elastic_selector.sv').read_bytes()==(study/'rtl/elastic_selector.sv').read_bytes()
    src=(study/'rtl/tb.sv').read_text(encoding='utf-8')
    for row in params['directed']:
        patt="trial(16'd{trial},{P},{S},{D},16'h{table_word},4'h{sample},4'd{id});".format(**row)
        assert patt in src
    print('Measured duration, clock estimate, event order, directed vectors and RTL source checked.')
if __name__=='__main__':
    if not __debug__:raise ValueError('Use assertions')
    p=argparse.ArgumentParser()
    p.add_argument('--study',type=Path,help='Original lead_sweep_20261213 folder')
    verify(p.parse_args().study)

