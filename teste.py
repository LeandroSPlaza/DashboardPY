# teste.py
import pandas as pd
import ast

print("1. Tentando ler o CSV...")
try:
    movies = pd.read_csv("movies.csv")
    print(f"✓ CSV lido com sucesso! {len(movies)} linhas encontradas")
    print(f"Colunas: {list(movies.columns)}")
    
    print("\n2. Testando primeira linha da coluna genres:")
    sample_genre = movies['genres'].iloc[0]
    print(f"Valor bruto: {sample_genre}")
    print(f"Tipo: {type(sample_genre)}")
    
    print("\n3. Testando conversão com ast.literal_eval:")
    try:
        genres_list = ast.literal_eval(sample_genre)
        print(f"✓ Convertido com sucesso!")
        print(f"Gêneros encontrados: {[g['name'] for g in genres_list]}")
    except Exception as e:
        print(f"✗ Erro na conversão: {e}")
        
except Exception as e:
    print(f"✗ Erro ao ler CSV: {e}")

print("\n4. Testando leitura direta com pandas:")
try:
    df = pd.read_csv("movies.csv", nrows=5)
    print("Primeiras 5 linhas:")
    print(df[['title', 'genres']].head())
except Exception as e:
    print(f"Erro: {e}")