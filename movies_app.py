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
       ["Revenue by genre" , "Movies rented by Date and Revenue" , "Movie sales by film Rating" , "Total Revenue By store location"]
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

                        
elif selected_tab == "Movies rented by Date and Revenue":
    st.title("Movies rented by Date and Revenue ")
    SQL_DATE = text("""
        WITH RECURSIVE date_spine AS (
            -- 1. Anchor member: find the earliest rental date
            SELECT MIN(DATE(rental_date)) AS rental_day
            FROM rental

            UNION ALL

            -- 2. Recursive member: add 1 day until reaching the latest rental date
            SELECT (rental_day + INTERVAL '1 day')::date
            FROM date_spine
            WHERE rental_day < (SELECT MAX(DATE(rental_date)) FROM rental)
        ),
        daily_movie_rentals AS (
            SELECT 
                ds.rental_day,
                f.film_id,
                COALESCE(INITCAP(TRIM(f.title)), 'No Rentals') AS movie_title,
                f.rating,
                COUNT(DISTINCT r.rental_id) AS total_rentals,
                COALESCE(SUM(p.amount), 0) AS daily_revenue
            FROM date_spine ds
            LEFT JOIN rental r ON DATE(r.rental_date) = ds.rental_day
            LEFT JOIN inventory i ON r.inventory_id = i.inventory_id
            LEFT JOIN film f ON i.film_id = f.film_id
            LEFT JOIN payment p ON r.rental_id = p.rental_id
            GROUP BY ds.rental_day, f.film_id, f.title, f.rating
        ),
        ranked_daily_movies AS (
            SELECT 
                rental_day,
                movie_title,
                rating,
                total_rentals,
                daily_revenue,
                DENSE_RANK() OVER (
                    PARTITION BY rental_day 
                    ORDER BY total_rentals DESC, daily_revenue DESC
                ) AS daily_rank
            FROM daily_movie_rentals
        )
        SELECT 
            rental_day,
            daily_rank,
            movie_title,
            rating,
            total_rentals,
            daily_revenue
        FROM ranked_daily_movies
        ORDER BY rental_day DESC, daily_rank ASC, movie_title ASC;
    """)

    @st.cache_data
    def running_date_dashboard():
        df = pd.read_sql(SQL_DATE, engine)
        return df

    all_dates_df = running_date_dashboard()

    active_dates_df = all_dates_df[all_dates_df["total_rentals"] > 0]
    available_dates = sorted(active_dates_df["rental_day"].unique(), reverse=True)

    default_idx = 1 if len(available_dates) > 1 else 0
    sorted_active_dates = sorted(available_dates)
    selected_date = st.select_slider(
        "Slide through active rental dates (only dates with rentals)",
        options=sorted_active_dates,
        value=sorted_active_dates[-2] if len(sorted_active_dates) > 1 else sorted_active_dates[0],
        format_func=lambda d: d.strftime("%b %d, %Y")
    )
    
    df = active_dates_df[active_dates_df["rental_day"] == selected_date]

    if df.empty:
        st.info("No data found for this specific date")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Top Rented Movie", df["movie_title"].iloc[0])
        col2.metric("Total Rentals (Top Movie)", int(df["total_rentals"].iloc[0]))
        col3.metric("Daily Revenue (Top Movie)", f"${df['daily_revenue'].iloc[0]:.2f}")

        st.dataframe(df, width="stretch")

        top_10_df = df.head(10)

        daily_film_trend = all_dates_df.groupby("rental_day")[ "total_rentals"].sum().reset_index()

        daily_film_trend = daily_film_trend.sort_values("rental_day")


        diff_graph_type = st.selectbox(
            "choose the graph type which is better for you",
            ["Bar Chart", "Line Chart", "Area Chart", "Scatter Chart"],
            key="date_graph_type"
        )
        if diff_graph_type == "Bar Chart":
            st.bar_chart(daily_film_trend, x="rental_day", y="total_rentals")
        elif diff_graph_type == "Line Chart":
            st.line_chart(daily_film_trend, x="rental_day", y="total_rentals")
        elif diff_graph_type == "Area Chart":
            st.area_chart(daily_film_trend, x="rental_day", y="total_rentals")
        elif diff_graph_type == "Scatter Chart":
            st.scatter_chart(daily_film_trend, x="rental_day", y="total_rentals")
            
elif selected_tab == "Movie sales by film Rating":
  
    st.title("Movie sales by film Rating")
    
    SQL_Rating= text("""
    WITH rating_sales AS(
        SELECT COUNT(r.rental_id) AS total_rentals, COALESCE(SUM(p.amount), 0) AS sales,
            r.inventory_id
        FROM rental r
        LEFT JOIN payment p ON r.rental_id = p.rental_id
        GROUP BY inventory_id
    )
    SELECT f.title, f.rating, SUM(rp.total_rentals), SUM(rp.sales) as sales
        FROM film f
        JOIN inventory i ON f.film_id = i.film_id
        JOIN rating_sales rp ON i.inventory_id = rp.inventory_id
        GROUP BY f.film_id
        ORDER BY sales DESC;
 """)
    
    @st.cache_data
    def running_rate_dashboard():
        return pd.read_sql(SQL_Rating, engine)
    
    ratings = running_rate_dashboard()
    
    selected_rating = st.selectbox("Ratings", ratings["rating"].unique())
    
    df = ratings[ratings["rating"] == selected_rating]
    
    st.dataframe(df, width = "stretch")
    
    diff_graph_type  = st.selectbox(
     "choose the graph type which is better for you" , ["Bar Chart" , "Line Chart" , "Area Chart" , "Scatter Chart"]
                    )

    rev_rating = ratings.groupby("rating")["sales"].sum().reset_index()
    rev_rating = rev_rating.sort_values("sales" , ascending=False)
    
    if diff_graph_type == "Bar Chart":
        st.bar_chart(rev_rating , x="rating" , y="sales")
    elif diff_graph_type == "Line Chart":
        st.line_chart(rev_rating , x="rating" , y="sales")
    elif diff_graph_type == "Area Chart":
        st.area_chart(rev_rating, x="rating" , y="sales")
    elif diff_graph_type == "Scatter Chart":
        st.scatter_chart(rev_rating, x="rating" , y="sales")

elif selected_tab == "Total Revenue By store location":

    st.title("Total Revenue By Store Location")

    # using original query
    SQL_STORE = text("""
    WITH revenue_by_store AS (
        SELECT
            s.store_id,
            ci.city AS store_city,
            COUNT(DISTINCT r.rental_id) AS total_rentals,
            COALESCE(SUM(p.amount), 0) AS total_revenue
        FROM store s
        JOIN address a
            ON s.address_id = a.address_id
        JOIN city ci
            ON a.city_id = ci.city_id
        JOIN inventory i
            ON s.store_id = i.store_id
        JOIN rental r
            ON i.inventory_id = r.inventory_id
        LEFT JOIN payment p
            ON r.rental_id = p.rental_id
        GROUP BY s.store_id, ci.city
    )

    select * from revenue_by_store
    order by total_revenue DESC;
    """)

    # using genre tab
    @st.cache_data
    def running_store_dashboard():
        df = pd.read_sql(SQL_STORE, engine)
        return df

    all_store = running_store_dashboard()

    selected_store = st.selectbox(
        "Store Location",
        all_store["store_city"].unique()
    )

    df = all_store[all_store["store_city"] == selected_store]

    if df.empty:
        st.info("No data found for this specific store")
    else:
        st.metric("All rentals", df["total_rentals"].iloc[0])
        st.metric("Total revenue", df["total_revenue"].iloc[0])
        st.dataframe(df, width="stretch")

    diff_graph_type = st.selectbox(
        "choose the graph type which is better for you",
        ["Bar Chart", "Line Chart", "Area Chart", "Scatter Chart"]
    )

    if diff_graph_type == "Bar Chart":
        st.bar_chart(all_store, x="store_city", y="total_revenue")

    elif diff_graph_type == "Line Chart":
        st.line_chart(all_store, x="store_city", y="total_revenue")

    elif diff_graph_type == "Area Chart":
        st.area_chart(all_store, x="store_city", y="total_revenue")

    elif diff_graph_type == "Scatter Chart":
        st.scatter_chart(all_store, x="store_city", y="total_revenue")
    

















       










