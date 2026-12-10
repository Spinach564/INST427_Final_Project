# Connect Streamlit to pagila
import streamlit as st
from sqlalchemy import create_engine, text
import pandas as pd


DB_URL = st.secrets["myPagilaDatabase"]["url"]

@st.cache_resource
def get_engine():
    return create_engine(DB_URL)

engine = get_engine()

@st.cache_data
def collecting_genre():

    sql_querry_genre = text("""
    select name 
    from category
    order by name
""")

    return pd.read_sql(sql_querry_genre , engine)


genre = collecting_genre()

selected_category = st.selectbox(
"Category",
genre["name"]
)


with engine.connect() as conn:
    result = conn.execute(text("select current_database()"))
    print(result.scalar())




SQL = text("""
with rev_by_genre as (
	select c.name as genre, 

	count(distinct r.rental_id) as numb_of_rentals, 

	coalesce(sum(p.amount) , 0) as total_revenue 

	from category c

	join film_category fc on fc.category_id = c.category_id

	join inventory i  on i.film_id = fc.film_id 

	join rental r on r.inventory_id = i.inventory_id 

	left join payment p on p.rental_id = r.rental_id

    where c.name = :category

	group by genre
)

select * from rev_by_genre

order by  total_revenue desc

""")

@st.cache_data
def running_dashboard(selected_category):
    df = pd.read_sql(
        SQL,
        engine,
        params={
                "category": selected_category
                
                }
    )

    return df 


df = running_dashboard(selected_category)

if df.empty:

        st.info("No data found for this specific genre ")
else:
    
    st.metric("All rentals", df['numb_of_rentals'].iloc[0])
    st.metric("Total revenue", df['total_revenue'].iloc[0])
    st.dataframe(df, width="stretch")


    st.bar_chart(df, x="genre", y="total_revenue")