import os,re,sys,collections
root=sys.argv[1]; mod="github.com/VictoriaMetrics/VictoriaMetrics/"
imp=collections.defaultdict(set)
rx=re.compile(r'"([^"]+)"')
for base in ("app","lib"):
  for d,_,fs in os.walk(os.path.join(root,base)):
    for f in fs:
      if not f.endswith(".go") or f.endswith("_test.go"): continue
      src=open(os.path.join(d,f),encoding="utf-8",errors="ignore").read()
      if re.search(r'//go:build .*ignore',src): continue
      blocks=re.findall(r'^import\s*\((.*?)^\)',src,re.S|re.M)+re.findall(r'^import\s+(?:\w+\s+)?("[^"]+")',src,re.M)
      pkg=os.path.relpath(d,root)
      for b in blocks:
        for p in rx.findall(b):
          if p.startswith(mod): imp[pkg].add(p[len(mod):])
          elif p.startswith("github.com/VictoriaMetrics/metricsql"): imp[pkg].add("@metricsql")
def reach(start):
  seen={start};st=[start];par={start:None}
  while st:
    x=st.pop()
    for y in imp.get(x,()):
      if y not in seen: seen.add(y);par[y]=x;st.append(y)
  return seen,par
for b in sys.argv[2:]:
  s,par=reach(b)
  if "@metricsql" in s:
    # shortest-ish path
    path=[];x="@metricsql"
    while x: path.append(x);x=par[x]
    print(b,"YES via"," <- ".join(path))
  else: print(b,"no")
