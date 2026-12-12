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




st.sidebar.title("Film Analytical Info")

selected_tab = st.sidebar.selectbox(
       "Choose the specific analysis you would like to do ",
       ["Revenue by genre" , "Movies rented by Date" , "Movie sales by film Rating" , "Total Revenue By store location "]
)

if selected_tab == "Revenue by genre":

            st.title("Revenue By Genre")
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

                

                group by genre
            )

            select * from rev_by_genre

            order by  total_revenue desc

            """)

            @st.cache_data
            def running_dashboard():
                df = pd.read_sql(
                    SQL,
                    engine
                )

                return df 

            all_genre = running_dashboard()

            df = all_genre[all_genre["genre"]== selected_category]

            if df.empty:

                    st.info("No data found for this specific genre ")
            else:
                
                st.metric("All rentals", df['numb_of_rentals'].iloc[0])
                st.metric("Total revenue", df['total_revenue'].iloc[0])
                st.dataframe(df, width="stretch")

            # PLZ COPY AND PASTE THIS FOR EVERY SPECIFIC QUERY



            diff_graph_type  = st.selectbox(
                    "choose the graph type which is better for you" , ["Bar Chart" , "Line Chart" , "Area Chart" , "Scatter Chart"]
                )

            if diff_graph_type == "Bar Chart":
                    st.bar_chart(all_genre , x="genre" , y="total_revenue")

            elif diff_graph_type == "Line Chart":

                    st.line_chart(all_genre , x="genre" , y="total_revenue")
            elif diff_graph_type == "Area Chart":

                    st.area_chart(all_genre, x="genre" , y="total_revenue")

            elif diff_graph_type == "Scatter Chart":
                
                        st.scatter_chart(all_genre, x="genre" , y="total_revenue")

                        
elif selected_tab == "Movies rented by Date":

    #    Write the query and also copy and paste diff_graph_type to the last elif diff_graph_typ == "Scatter Chart"  

    pass

elif selected_tab == "Movie sales by film Rating":

    #    Write the query and also copy and paste diff_graph_type to the last elif diff_graph_typ == "Scatter Chart"  

    pass

elif selected_tab == "Total Revenue By store location":

    #    Write the query and also copy and paste diff_graph_type to the last elif diff_graph_typ == "Scatter Chart"  

    pass

















       










