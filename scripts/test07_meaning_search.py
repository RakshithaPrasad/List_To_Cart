import sys; import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import match_recommend as m
words = ['panir','paner','paneeer','dahee','tamatar','tamaato','shakkar','sugr','atta','aata','haldi','turmric','dhaniya','kothmir',
         'ಪನೀರ್','पनीर','दही','ಹಾಲು','दूध','ಸಕ್ಕರೆ','ಅಕ್ಕಿ ಹಿಟ್ಟು','godhi hittu','menasina pudi','cottage cheese','bada wala tamatar',
         'brinjol','ladyfinger','toothpaste','biscuits','akka baruvu','sover atta']
lines = [{"original": w, "product": None} for w in words]
sp = m.process(lines, meaning=False); mn = m.process(lines, meaning=True)
key = lambda rows: {r["original"]: r for r in rows}
sp, mn = key(sp), key(mn)
tag = {"ready": "READY", "check": "CHECK", "not_available": "N/A"}
print(f"{'written':18} | {'spelling only':32} | {'spelling + meaning':32}")
for w in words:
    a, b = sp[w], mn[w]
    print(f"{w:18} | {a['match']:20} {tag[a['status']]:5} {a['confidence']:.2f} | {b['match']:20} {tag[b['status']]:5} {b['confidence']:.2f}")
