# Simonka - base de nomes da Anatel
# Lê o estacoes_licenciadas.zip da Anatel, pega o Estacoes_Radioamador.csv e gera
# radioamadores.tsv (indicativo <TAB> nome completo), uma linha por indicativo.
import csv, io, re, sys, zipfile, collections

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
print(f'Indicativo: coluna {cab[c_ind]!r} | Nome: coluna {cab[c_nome]!r}')

base = {}
for l in dados:
    if max(c_ind, c_nome) >= len(l):
        continue
    ind = l[c_ind].strip().upper()
    nome = ' '.join(l[c_nome].split())
    if IND.match(ind) and nome:
        base.setdefault(ind, collections.Counter())[nome] += 1
with open(SAIDA, 'w', encoding='utf-8', newline='\n') as f:
    for ind in sorted(base):
        f.write(f'{ind}\t{base[ind].most_common(1)[0][0]}\n')
print(f'{SAIDA}: {len(base)} indicativos')
if len(base) < 1000:
    sys.exit('Poucos indicativos: algo mudou no arquivo da Anatel. Nada foi publicado.')
