"""Static checks for common model coding mistakes. Standard library only.

tekle(): drops repeated copies of the same code, keeps the last valid one.
eksik_cpp(): finds a C++ name the task asked for that is missing from the answer.
tanimsiz(): lists undefined names in Python code.
"""
import ast,builtins,re,symtable,textwrap
PY=('python','py','python3');CP=('cpp','c++','cc','cxx','h','hpp')
BLOK=re.compile(r'```([\w+#.-]*)[^\n]*\n(.*?)```',re.S)

def _duz(k):
    """C++ kodundan yorum ve metinleri siler, süslü derinliği 0 olan kısmı bırakır."""
    k=re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'',' ',k,flags=re.S)
    d=0;o=[]
    for c in k:
        if c=='}':d=max(0,d-1);o.append('}' if not d else '');continue
        if not d:o.append(c)
        if c=='{':d+=1
    return ''.join(o)

def ust_adlar(dil,kod):
    """Bloğun en dışta tanımladığı sınıf ve işlevler."""
    if dil in PY:
        try:t=ast.parse(textwrap.dedent(kod))
        except SyntaxError:return set()
        return {x.name for x in t.body if isinstance(x,(ast.FunctionDef,ast.ClassDef,ast.AsyncFunctionDef))}
    if dil in CP:
        k=_duz(kod)
        return set(re.findall(r'\b(?:class|struct)\s+(\w+)[^;{}()]*\{',k))|{a for a in re.findall(r'[\w>&*\]]\s+[&*]*(\w+)\s*\([^;{}]*\)\s*(?:const\s*)?(?:noexcept\s*)?\{',k) if a not in('if','for','while','switch','main')}
    return set()

def tekle(soru,metin,saglam):
    """Aynı kod bir yanıtta birkaç kez yazıldıysa yalnız sağlam olan son hâlini bırakır. saglam(blok_metni)->bool"""
    if re.search(r'(?i)alternatif|karşılaştır|(?:iki|üç|birkaç|farklı|ayrı)\s+(?:farklı\s+|ayrı\s+)?(?:yol|yöntem|çözüm|sürüm|biçim|örnek)|önce(?:ki)? ve sonra',soru):return metin
    B=[(m.start(),m.end(),m[1].lower(),m[2]) for m in BLOK.finditer(metin)]
    B=[(a,b,d,ust_adlar(d,k)) for a,b,d,k in B]
    aile=lambda d:'p' if d in PY else 'c' if d in CP else d
    for j in range(len(B)-1,0,-1):
        a,b,d,ad=B[j]
        ayni=[i for i in range(j) if B[i][3] and aile(B[i][2])==aile(d) and B[i][3]<=ad]
        if not ayni:continue
        # Arada başka işe yarayan blok varsa dokunma
        if any(B[i][3] and i not in ayni for i in range(ayni[0],j)):continue
        if not saglam(metin[a:b]):continue
        return metin[:B[ayni[0]][0]]+metin[a:]
    return metin

TIP=r'(?:void|bool|int|long long|long|double|float|char|size_t|auto|(?:std::)?(?:string|vector|pair|map|set|optional|unordered_map|deque|list)\b(?:<[^()]*?>)?)'
def eksik_cpp(soru,kodlar):
    """İstekte C++ imzasıyla verilen ad ya da 'class X yaz' sınıfı kodda yoksa adını döndürür."""
    kod='\n'.join(k for d,k in kodlar if d in CP)
    if not kod or '```' in soru:return None
    for x in re.findall(r'\b(?:class|struct)\s+(\w+)\b[^.\n]{0,400}?\byaz\b',soru):
        if not re.search(r'\b(?:class|struct)\s+'+x+r'\b',kod):return x
    for x in re.findall(r'(?<![\w<:])'+TIP+r'[&*\s]+(\w+)\s*\(',soru):
        if not re.search(r'\b'+x+r'\s*\(',kod):return x
    return None

def tanimsiz(kod):
    """Python kodunda kullanılan ama hiçbir yerde tanımlanmayan adlar."""
    try:t=ast.parse(kod);tablo=symtable.symtable(kod,'kod.py','exec')
    except (SyntaxError,ValueError):return []
    if any(isinstance(x,ast.ImportFrom) and any(a.name=='*' for a in x.names) for x in ast.walk(t)) or re.search(r'\b(?:globals|exec|setattr)\s*\(',kod):return []
    bil=set(dir(builtins))|{'__name__','__file__','__doc__','__class__','__builtins__','__annotations__'}
    bil|={s.get_name() for s in tablo.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    for x in ast.walk(t):
        if isinstance(x,ast.Global):bil|=set(x.names)
    son=[]
    def gez(b):
        for s in b.get_symbols():
            if s.is_referenced() and s.is_global() and s.get_name() not in bil and s.get_name() not in son:son.append(s.get_name())
        for c in b.get_children():gez(c)
    for c in tablo.get_children():gez(c)
    return son
