"""Unit-test parser using synthetic rows only. Never persist mock device records."""
from pathlib import Path
import tempfile,hashlib,csv,shutil
from analyze import D,parse,summary
def unit(out,mode,n):
    words=['E2E_ACTION='+mode,'E2E_ALIAS_OK','E2E_PREFLIGHT_OK hw_server=7 no_clients serial_required=REDACTED_DEVICE_ID',
        'JTAG_TARGET dummy/REDACTED_DEVICE_ID','JTAG_DEVICE fake part=xck26','E2E_PL_LOADING fake','E2E_PL_PROGRAMMED fake']
    for name in ['host/measure.tcl','host/controller.tcl','images/e2e.bit','images/e2e.ltx']:
        data=(out/name).read_bytes()
        words.append(f'E2E_FILE {name} {len(data)} '+hashlib.sha256(data).hexdigest())
    words+=[f'CLOCK {role} delta=125000000 min_us=2499900 max_us=2500100 estimated_hz=50000000.000' for role in ['start','end']]
    words.append(f'E2E_START mode={mode} rows={n} gap_ticks=500000')
    for i,row in enumerate(list(csv.DictReader((D/'data/order.csv').open()))[:n]):
        r=['E2E_ROW',str(i)]
        for j in range(3):
            seq=i*3+1+(j-i)%3; tag=(int(row['changed'])*2+int(row['recheck']))*1024
            h=(seq<<16)+tag+256*j+int(row['id'])*17
            pre=(0,700000 if i==0 else 1800,50000000 if i==0 else 9000)[j]
            late=(1000,550000 if i==0 else 100,1)[j]
            r.append(f'{h:08X}{pre:08X}{late:08X}')
        words.append(' '.join(r))
    words+=['E2E_COMPLETE trials='+str(n*3),f'E2E_REMOTE_OK mode={mode} trials={n*3}','SSH_EXIT=0','E2E_LOCAL_COMPLETE']
    log=out/'fake.txt';log.write_text('\n'.join(words))
    mode1,result,cal=parse(log,out)
    assert mode==mode1 and len(result)==3*n and cal['gap']==500000
    table=summary(result)
    assert table[0]['response_late']==0 and table[4]['response_late']==1 and table[8]['schedule_miss']==1
    assert table[2]['n']==28 and table[11]['n']==11
    for trial in [words[:-1],words[:14]+words[15:],words+words[-1:],[x.replace('E2E_ROW 0 ','E2E_ROW 5 ') for x in words],
                  [x.replace('E2E_ROW 1 ','E2E_ROW 1 F') for x in words],[x.replace('E2E_FILE','CHANGED') for x in words]]:
        log.write_text('\n'.join(trial))
        try:parse(log,out)
        except ValueError:pass
        else:raise AssertionError('accepted bad input')
    print('SYNTHETIC ONLY',mode,n,'passed positive and six negative cases')
with tempfile.TemporaryDirectory() as t:
    w=Path(t);(w/'images').mkdir();(w/'host').mkdir();(w/'data').mkdir()
    for name in ['host/measure.tcl','host/controller.tcl','images/e2e.bit','images/e2e.ltx']:(w/name).write_text('synthetic')
    for name in ['order.csv','cases.mem']:shutil.copyfile(D/'data'/name,w/'data'/name)
    for m,n in [('pilot',256),('full',7296)]:unit(w,m,n)
