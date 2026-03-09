import pandas as pd

# Caminhos dos arquivos no meu MacOS
FILE_PRODUTOS = '/Users/claitoncorrea/DOCUMENTOS/SIS5/EXERCICIO-BIGDATA/b183daa9-7cc2-44ca-83f6-c1d644cccf59.csv'
FILE_VENDAS = '/Users/claitoncorrea/DOCUMENTOS/SIS5/EXERCICIO-BIGDATA/f0ecf3d9-2763-45af-b14b-4d8e2bd21bdb.csv'
FILE_LOJAS = '/Users/claitoncorrea/DOCUMENTOS/SIS5/EXERCICIO-BIGDATA/fa571570-f77c-485b-a48e-9f259b94dbb3.csv'

# 1. Extração
print("--- Iniciando Extração ---")
try:
    df_produtos = pd.read_csv(FILE_PRODUTOS)
    df_vendas = pd.read_csv(FILE_VENDAS)
    df_lojas = pd.read_csv(FILE_LOJAS)
except FileNotFoundError as e:
    print(f"Erro: Arquivo não encontrado. Verifique os caminhos. {e}")
    exit()

# 2. Inspeção Inicial
def inspecionar_dados(df, nome_tabela):
    print(f"\n=== Tabela: {nome_tabela} ===")
    print(f"-> Primeiras 5 linhas:")
    print(df.head())
    print(f"\n-> Tipos de dados:")
    print(df.dtypes)
    print("-" * 40)

inspecionar_dados(df_produtos, "Produtos")
inspecionar_dados(df_vendas, "Vendas")
inspecionar_dados(df_lojas, "Lojas")

# 3. Documentação dos Problemas Identificados, Foram identificados os seguintes problemas que necessitam de tratamentos
"""
RELATÓRIO DE PROBLEMAS IDENTIFICADOS (VISUALMENTE):

1. Tabela de Vendas (Arquivo f0ecf3d9...):
   - Inconsistência de Datas: A coluna 'data' apresenta múltiplos formatos:
     * '2024-01-05' (Hífen, YYYY-MM-DD)
     * '2024/01/07' (Barra, YYYY/MM/DD)
     * '05-01-2024' (Dia primeiro, DD-MM-YYYY)
     Isso faz com que o Pandas leia a coluna como 'object' em vez de data.
   - Dados Faltantes (Null): A linha com id_venda=3 não possui valor na coluna 'quantidade'.
   - Integridade de Dados: A linha com id_venda=4 referencia o produto 'P999', que não existe no arquivo de Produtos (apenas P001, P002, P003).
   - Regra de Negócio/Qualidade: A linha com id_venda=5 possui 'valor_unitario' igual a 0.

2. Tipos de Dados (Dtypes):
   - Coluna 'quantidade' (Vendas): Foi convertida para float (ex: 2.0) devido à presença do valor nulo (NaN), mas deveria ser inteiro.
   - Coluna 'data' (Vendas): Está como 'object', necessita conversão para datetime.

3. Outras Tabelas:
   - Produtos e Lojas parecem estar consistentes em estrutura e tipos nesta inspeção inicial.
"""

# --- ETAPA 2: TRANSFORMAÇÃO ---
print("\n--- Iniciando Transformação de Dados ---")

# Fazendo uma cópia do DataFrame de vendas para manter o original intacto
df_vendas_tratado = df_vendas.copy()

print("\nDataFrame de Vendas ANTES do tratamento:")
print(df_vendas_tratado.info())
print(df_vendas_tratado)

# 1. Padronização de Datas
# A coluna 'data' possui formatos mistos e será convertida
# para datetime usando múltiplos formatos e unir os resultados.
print("\n1. Padronizando coluna 'data'...")
s_datas = df_vendas_tratado['data']
fmt1 = pd.to_datetime(s_datas, format='%Y-%m-%d', errors='coerce')
fmt2 = pd.to_datetime(s_datas, format='%Y/%m/%d', errors='coerce')
fmt3 = pd.to_datetime(s_datas, format='%d-%m-%Y', errors='coerce')

df_vendas_tratado['data'] = fmt1.fillna(fmt2).fillna(fmt3)

# 2. Tratamento de Valores Nulos (quantidade)
# Decisão: Imputar o valor 1.
# Justificativa: A venda (id_venda=3) ocorreu, mas a quantidade não foi registrada.
# Remover a linha resultaria na perda total do registro da transação. Assumir '1'
# é uma abordagem conservadora e comum para vendas unitárias, preservando o dado.
print("\n2. Tratando valores nulos na coluna 'quantidade'...")
df_vendas_tratado['quantidade'].fillna(1, inplace=True)
df_vendas_tratado['quantidade'] = df_vendas_tratado['quantidade'].astype(int)

# 3. Tratamento de Valores Inválidos (valor_unitario)
# Decisão: Remover a linha.
# Justificativa: Uma venda com valor unitário igual a zero (id_venda=5) não representa
# uma transação financeira e pode distorcer análises de faturamento e preço médio.
print("\n3. Removendo vendas com 'valor_unitario' igual a zero...")
df_vendas_tratado = df_vendas_tratado[df_vendas_tratado['valor_unitario'] > 0]

print("\nDataFrame de Vendas DEPOIS do tratamento:")
print(df_vendas_tratado.info())
print(df_vendas_tratado)

# 4. Validação de Integridade Referencial
# Removendo vendas que referenciam produtos inexistentes na tabela mestre de produtos.
print("\n4. Validando integridade referencial (id_produto)...")
ids_produtos_validos = df_produtos['id_produto'].unique()
# Filtra mantendo apenas os IDs que existem na lista de produtos
df_vendas_tratado = df_vendas_tratado[df_vendas_tratado['id_produto'].isin(ids_produtos_validos)]

# 5. Deduplicação
# Remove linhas duplicadas, caso a mesma venda tenha sido registrada duas vezes.
print("\n5. Removendo duplicatas...")
df_vendas_tratado = df_vendas_tratado.drop_duplicates()

# 6. Criação de Colunas Derivadas
print("\n6. Criando colunas derivadas (valor_total, mes_ano)...")
df_vendas_tratado['valor_total'] = df_vendas_tratado['quantidade'] * df_vendas_tratado['valor_unitario']
# Extrai o ano e mês no formato YYYY-MM
df_vendas_tratado['mes_ano'] = df_vendas_tratado['data'].dt.strftime('%Y-%m')

# 7. Enriquecimento dos Dados (Joins)
print("\n7. Enriquecendo dados com Produtos e Lojas...")

# Join com Produtos (trazendo nome e categoria)
# Renomeando 'nome' para 'nome_produto' para ficar mais claro no dataset final
df_final = df_vendas_tratado.merge(df_produtos.rename(columns={'nome': 'nome_produto'}), on='id_produto', how='left')

# Join com Lojas (trazendo cidade e estado)
df_final = df_final.merge(df_lojas, on='id_loja', how='left')

print("\n=== DataFrame Final Enriquecido ===")
print(df_final.head())
print(df_final.info())

# 8. Carga (Load)
print("\n8. Salvando dados tratados...")
OUTPUT_FILE = '/Users/claitoncorrea/DOCUMENTOS/SIS5/EXERCICIO-BIGDATA/vendas_consolidadas.csv'
df_final.to_csv(OUTPUT_FILE, index=False)
print(f"Sucesso! Arquivo salvo em: {OUTPUT_FILE}")