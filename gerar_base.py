# Simonka - base de nomes da Anatel
# Lê o estacoes_licenciadas.zip da Anatel, pega o Estacoes_Radioamador.csv e gera
# radioamadores.tsv (indicativo <TAB> nome completo <TAB> município <TAB> UF da estação <TAB> UF da entidade), uma linha por indicativo.
import csv, io, re, sys, zipfile

ZIP = sys.argv[1] if len(sys.argv) > 1 else 'estacoes.zip'
SAIDA = 'radioamadores.tsv'
IND = re.compile(r'^(P[P-Y]|Z[V-Z])\d[A-Z]{1,3}$')   # indicativos brasileiros

z = zipfile.ZipFile(ZIP)
print('Arquivos no zip:', ', '.join(z.namelist()))
nome_csv = next(n for n in z.namelist() if n.lower().endswith('estacoes_radioamador.csv'))
bruto = z.read(nome_csv)
for cod in ('utf-8-sig', 'cp1252'):
    try:
        texto = bruto.decode(cod); break
    except UnicodeDecodeError:
        pass
amostra = texto[:20000]
sep = max(';,\t|', key=amostra.count)
linhas = list(csv.reader(io.StringIO(texto), delimiter=sep))
cab, dados = linhas[0], [l for l in linhas[1:] if l]
print(f'{nome_csv}: {len(dados)} linhas, codificação {cod}, separador {sep!r}')
print('Colunas:', cab)
for l in dados[:3]:
    print('Exemplo:', l)

# coluna do indicativo: a que mais tem valores com cara de indicativo brasileiro
teste = dados[:5000]
def acertos(i):
    return sum(1 for l in teste if i < len(l) and IND.match(l[i].strip().upper()))
c_ind = max(range(len(cab)), key=acertos)
# coluna do nome: cabeçalho com "nome", de preferência da entidade/titular, com nomes de várias palavras
def nota(i):
    h = cab[i].lower()
    if i == c_ind or 'nome' not in h:
        return -1
    espacos = sum(1 for l in teste if i < len(l) and ' ' in l[i].strip())
    return espacos + (10**6 if any(p in h for p in ('entidade', 'titular', 'razao', 'razão')) else 0)
c_nome = max(range(len(cab)), key=nota)
def coluna(*partes):   # primeira coluna cujo cabeçalho tem todas as partes
    for i, h in enumerate(cab):
        if all(p in h.lower() for p in partes):
            return i
    return None
c_mun = coluna('munic', 'esta')
c_uf = coluna('uf', 'esta')
c_ufent = coluna('uf', 'entidade')
c_data = coluna('ltimo', 'licenc')
print(f'Indicativo: {cab[c_ind]!r} | Nome: {cab[c_nome]!r} | Município: {c_mun is not None and cab[c_mun]!r} | '
      f'UF: {c_uf is not None and cab[c_uf]!r} | Data: {c_data is not None and cab[c_data]!r}')

def campo(l, i):
    v = l[i].strip() if i is not None and i < len(l) else ''
    return '' if v.upper() in ('N/I', 'N/A', 'NA', '-', 'NULL', 'NONE') else ' '.join(v.split())
def data(l):   # dd/mm/aaaa -> aaaammdd (para achar a estação licenciada mais recente)
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', campo(l, c_data))
    return f'{m[3]}{int(m[2]):02d}{int(m[1]):02d}' if m else ''

# um registro por indicativo: o da estação licenciada mais recentemente (que tenha município)
base = {}
for l in dados:
    if max(c_ind, c_nome) >= len(l):
        continue
    ind = l[c_ind].strip().upper()
    nome = campo(l, c_nome)
    if not (IND.match(ind) and nome):
        continue
    mun = campo(l, c_mun)
    reg = (bool(mun), data(l), nome, mun, campo(l, c_uf).upper() if mun else '', campo(l, c_ufent).upper())
    if ind not in base or reg[:2] > base[ind][:2]:
        base[ind] = reg
with open(SAIDA, 'w', encoding='utf-8', newline='\n') as f:
    for ind in sorted(base):
        _, _, nome, mun, uf, ufent = base[ind]
        f.write(f'{ind}\t{nome}\t{mun}\t{uf}\t{ufent}\n')
print(f'{SAIDA}: {len(base)} indicativos, {sum(1 for r in base.values() if r[3])} com município')
if len(base) < 1000:
    sys.exit('Poucos indicativos: algo mudou no arquivo da Anatel. Nada foi publicado.')
