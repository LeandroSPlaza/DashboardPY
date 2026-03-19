# app.py - Versão Robusta com Tratamento de Erros
import streamlit as st
import pandas as pd
import plotly.express as px
import ast
import numpy as np

# ----------------------
# Configurações da página
# ----------------------
st.set_page_config(page_title="Qual filme assistir hoje?", layout="wide")
st.title("🎬 Qual filme assistir hoje?")
st.markdown("""
Escolha seu próximo filme em poucos cliques!  
Filtre por gênero, nota, duração e mais, ou deixe o sistema te surpreender!  
**Aluno:** Leandro
""")

# ----------------------
# Função para limpar valores numéricos
# ----------------------
def clean_numeric(value):
    """Converte valores para float, tratando erros"""
    if pd.isna(value):
        return 0.0
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0

# ----------------------
# Carregar dados (com tratamento de erros)
# ----------------------
@st.cache_data
def load_data():
    # Mostrar progresso
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    status_text.text("Carregando CSV...")
    try:
        movies = pd.read_csv("movies.csv", on_bad_lines='skip')  # Pular linhas problemáticas
    except Exception as e:
        st.error(f"Erro ao ler CSV: {e}")
        return pd.DataFrame()
    
    progress_bar.progress(20)
    
    status_text.text("Processando anos...")
    movies['year'] = pd.to_datetime(movies['release_date'], errors='coerce').dt.year
    progress_bar.progress(30)
    
    status_text.text("Processando gêneros...")
    
    # Função segura para extrair gêneros
    def safe_extract_genres(genres_str):
        if pd.isna(genres_str) or genres_str == '':
            return ''
        try:
            # Tentar converter string para lista
            if isinstance(genres_str, str):
                # Remover caracteres problemáticos
                genres_str = genres_str.replace('\\', '')
                genres_list = ast.literal_eval(genres_str)
                if isinstance(genres_list, list):
                    return '|'.join([g.get('name', '') for g in genres_list if isinstance(g, dict)])
            return ''
        except:
            return ''
    
    # Aplicar extração de gêneros
    movies['genres'] = movies['genres'].apply(safe_extract_genres)
    progress_bar.progress(50)
    
    status_text.text("Limpando dados numéricos...")
    
    # Limpar colunas numéricas
    numeric_columns = ['runtime', 'vote_average', 'popularity', 'budget', 'revenue', 'vote_count']
    for col in numeric_columns:
        if col in movies.columns:
            movies[col] = movies[col].apply(clean_numeric)
    
    progress_bar.progress(70)
    
    # Remover linhas com problemas graves
    status_text.text("Removendo dados inválidos...")
    movies = movies.dropna(subset=['title'], how='any')
    movies = movies[movies['title'].notna() & (movies['title'] != '')]
    
    progress_bar.progress(90)
    
    # Ordenar e resetar índice
    movies = movies.reset_index(drop=True)
    
    progress_bar.progress(100)
    status_text.text(f"✅ {len(movies)} filmes carregados com sucesso!")
    progress_bar.empty()
    status_text.empty()
    
    return movies

# Carregar dados
with st.spinner('Carregando base de dados... Isso pode levar alguns segundos...'):
    movies = load_data()

if movies.empty:
    st.error("Não foi possível carregar os dados. Verifique o arquivo CSV.")
    st.stop()

st.sidebar.success(f"✅ {len(movies)} filmes carregados!")

# ----------------------
# Filtros interativos
# ----------------------
st.sidebar.header("🎛 Filtros")

# 1. Gênero
all_genres = set()
for genres in movies['genres']:
    if genres and isinstance(genres, str) and genres != '':
        all_genres.update(genres.split('|'))

selected_genres = st.sidebar.multiselect("Gênero", sorted(all_genres))

# 2. Nota mínima
min_rating = st.sidebar.slider("Nota mínima", 0.0, 10.0, 7.0, 0.1)

# 3. Duração máxima
max_runtime = st.sidebar.slider("Duração máxima (minutos)", 0, 300, 120, 5)

# 4. Ano de lançamento
anos_validos = movies['year'].dropna()
if not anos_validos.empty:
    min_year = int(anos_validos.min())
    max_year = int(anos_validos.max())
else:
    min_year, max_year = 1900, 2025
year_range = st.sidebar.slider("Ano de lançamento", min_year, max_year, (2000, 2025))

# 5. Popularidade mínima
max_pop = float(movies['popularity'].max()) if not movies['popularity'].empty else 100
min_popularity = st.sidebar.slider("Popularidade mínima", 0.0, max_pop, 0.0, 0.1)

# 6. Busca por título
search_title = st.sidebar.text_input("Buscar por título")

# ----------------------
# Aplicar filtros
# ----------------------
def apply_filters(movies, selected_genres, min_rating, max_runtime, year_range, min_popularity, search_title):
    filtered = movies.copy()
    
    if selected_genres:
        mask = filtered['genres'].apply(
            lambda x: any(g in str(x) for g in selected_genres) if pd.notna(x) and x != '' else False
        )
        filtered = filtered[mask]
    
    filtered = filtered[
        (filtered['vote_average'] >= min_rating) &
        (filtered['runtime'] <= max_runtime) &
        (filtered['year'] >= year_range[0]) &
        (filtered['year'] <= year_range[1]) &
        (filtered['popularity'] >= min_popularity)
    ]
    
    if search_title:
        filtered = filtered[filtered['title'].str.contains(search_title, case=False, na=False)]
    
    return filtered

filtered = apply_filters(movies, selected_genres, min_rating, max_runtime, year_range, min_popularity, search_title)

# ----------------------
# Lista de recomendações
# ----------------------
st.subheader("🎯 Filmes recomendados")
if filtered.empty:
    st.warning("Nenhum filme encontrado com os filtros selecionados.")
else:
    display_df = filtered[['title', 'year', 'vote_average', 'runtime', 'genres']].copy()
    display_df['genres'] = display_df['genres'].str.replace('|', ', ')
    display_df = display_df.sort_values(by='vote_average', ascending=False)
    
    if len(display_df) > 100:
        st.info(f"Mostrando 100 de {len(display_df)} filmes encontrados")
        display_df = display_df.head(100)
    
    st.dataframe(display_df, use_container_width=True)

# ----------------------
# Botão Me Surpreenda
# ----------------------
if st.button("🎉 Me Surpreenda"):
    if not filtered.empty:
        movie = filtered.sample(1).iloc[0]
        st.success(f"Hoje você deve assistir: **{movie['title']} ({int(movie['year']) if pd.notna(movie['year']) else 'N/A'})**")
        st.write(f"Nota: {movie['vote_average']:.1f}, Duração: {int(movie['runtime']) if movie['runtime'] > 0 else 'N/A'} min")
        genres_display = str(movie['genres']).replace('|', ', ') if pd.notna(movie['genres']) else 'N/A'
        st.write(f"Gênero: {genres_display}")

# ----------------------
# Visualizações gráficas
# ----------------------
st.subheader("📊 Visualizações")

if not filtered.empty:
    col1, col2 = st.columns(2)
    
    with col1:
        # Distribuição das notas (apenas valores válidos)
        valid_ratings = filtered[filtered['vote_average'] > 0]
        if not valid_ratings.empty:
            fig1 = px.histogram(valid_ratings, x='vote_average', nbins=20, 
                               title='Distribuição das Notas',
                               labels={'vote_average': 'Nota'})
            st.plotly_chart(fig1, use_container_width=True)
    
    with col2:
        # Popularidade x Nota (com amostra)
        valid_data = filtered[(filtered['popularity'] > 0) & (filtered['vote_average'] > 0)]
        if not valid_data.empty:
            sample_size = min(1000, len(valid_data))
            fig3 = px.scatter(valid_data.sample(sample_size), x='popularity', y='vote_average', 
                             hover_data=['title'], 
                             title=f'Popularidade vs Nota (amostra de {sample_size} filmes)',
                             labels={'popularity': 'Popularidade', 'vote_average': 'Nota'})
            st.plotly_chart(fig3, use_container_width=True)
    
    # Filmes por gênero
    all_genres_in_filtered = []
    for genres in filtered['genres']:
        if genres and isinstance(genres, str) and genres != '':
            all_genres_in_filtered.extend(genres.split('|'))
    
    if all_genres_in_filtered:
        genre_counts = pd.Series(all_genres_in_filtered).value_counts().head(15)
        fig2 = px.bar(x=genre_counts.index, y=genre_counts.values, 
                     title='Top 15 Gêneros',
                     labels={'x': 'Gênero', 'y': 'Quantidade'})
        st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("Aplique filtros para ver as visualizações")