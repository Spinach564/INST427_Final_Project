--Number of Movies and revenue based on movie genre :  

   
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

order by  total_revenue desc;


--Top Rented Movies by Date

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

--Movie Sales by film rating 

WITH rating_sales AS(
	SELECT COUNT(DISTINCT r.rental_id) AS total_rentals, COALESCE(SUM(p.amount), 0) AS sales,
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


--Total Revenue by Store Location 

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



--Audit customer table query 



create table customer_audit_log(
audit_id serial primary key ,
customer_id int not null,
operation_type varchar(10) not null
	check(operation_type in('INSERT','UPDATE' ,'DELETE')),
old_first_name text,
new_first_name text,

old_last_name text,
new_last_name text,

old_email text,
new_email text,

old_customer_id integer,
new_customer_id integer,

old_store_id smallint,
new_store_id smallint,

old_address_id smallint,
new_address_id smallint,

old_activebool boolean,
new_activebool boolean,

old_create_date date,
new_create_date date,

old_last_update timestamp with time zone ,
new_last_update timestamp with time zone,

old_active integer ,
new_active integer,

changed_by text not null default current_user,
changed_at timestamp not null default now()

);


CREATE OR REPLACE FUNCTION track_customer_audit()
returns trigger as $$ 

Begin 

	if TG_OP = 'INSERT' THEN 

	
		insert into  customer_audit_log(customer_id , operation_type ,new_first_name,new_last_name,new_email,new_customer_id,
		new_store_id,new_address_id,new_activebool,new_create_date,new_last_update,new_active )
		
		values(NEW.customer_id, TG_OP ,NEW.first_name, NEW.last_name,NEW.email, NEW.customer_id,
		NEW.store_id, NEW.address_id, NEW.activebool, NEW.create_date, NEW.last_update, NEW.active);


		
	ELSIF TG_OP = 'DELETE' THEN
	
		insert into  customer_audit_log(customer_id , operation_type ,old_first_name,old_last_name,old_email,old_customer_id,
		old_store_id,old_address_id,old_activebool,old_create_date,old_last_update,old_active )
		
		values(OLD.customer_id, TG_OP ,OLD.first_name, OLD.last_name,OLD.email, OLD.customer_id,
		OLD.store_id, OLD.address_id, OLD.activebool, OLD.create_date, OLD.last_update, OLD.active);

	ELSIF TG_OP = 'UPDATE' THEN 
	
		insert into  customer_audit_log(customer_id , operation_type ,old_first_name,old_last_name,old_email,old_customer_id,
		old_store_id,old_address_id,old_activebool,old_create_date,old_last_update,old_active,new_first_name,new_last_name,
		new_email,new_customer_id,new_store_id,new_address_id,new_activebool,new_create_date,new_last_update,new_active  )
		
		
		values(OLD.customer_id, TG_OP ,OLD.first_name, OLD.last_name,OLD.email, OLD.customer_id,
		OLD.store_id, OLD.address_id, OLD.activebool, OLD.create_date, OLD.last_update, OLD.active , 
		NEW.first_name, NEW.last_name,NEW.email, NEW.customer_id,
		NEW.store_id, NEW.address_id, NEW.activebool, NEW.create_date, NEW.last_update, NEW.active);
		

	END IF ;
	return null ;
	end;
	$$ language plpgsql;


create trigger customer_audit_trigger
after insert or update or delete on customer 
for each row 
execute function track_customer_audit();



select *
from customer
where customer_id = 2;

--Testing update 
update customer 
set last_name = 'Audit_test'
where customer_id = 2;


select * from customer where customer_id = 2;
select * from customer_audit_log where customer_id = 2;
-- testing insert 

insert into customer (customer_id,
store_id , first_name , last_name , email , address_id) 
values(610,1 , 'test first name' , 'test last name ' , 'audittest@gmail.com' , 2)
returning customer_id; 

select *
from customer
where customer_id = 610; 

select * from customer_audit_log where customer_id = 610;

-- testing delete

delete from customer where customer_id = 610;

select *
from customer
where customer_id = 610; 

select * from customer_audit_log where customer_id = 610;

-- Explain analyze query with indexes 

create index if not exists index_film_inventory
on inventory(inventory_id , film_id);


create index if not exists index_payment_rental
on payment(rental_id , amount);

create index if not exists index_date_rental 
on  rental ((rental_date));


analyze inventory ;
analyze rental ;
analyze payment;

explain(analyze , buffers)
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



