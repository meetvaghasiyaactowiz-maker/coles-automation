import mysql.connector
import json
from datetime import datetime



mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Actowiz",
    database="coles"
)
mycursor = mydb.cursor()

def fetch_zipLinks_batch(start,end):
    query = f"SELECT url FROM urls WHERE status = 'pending' and id between {start} and {end}"
    
    mycursor.execute(query,)
    rows = mycursor.fetchall()

    return [row[0] for row in rows]

def update_zipLinks_status(urlname):
    query = """
    UPDATE urls
    SET status = 'completed'
    WHERE url = %s
    """

    mycursor.execute(query, (urlname,))
    mydb.commit()

def insert_product(product):
    query = """
    INSERT INTO products3 (
        product_id,
        brand_id,
        brand_name,
        category,
        sub_category,
        product_name,
        product_description,
        product_long_description,
        size,
        availability,
        final_price,
        comparable_price,
        product_variations
    )
    VALUES (
        %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s,
        %s, %s, %s
    )
    """

    values = (
        product.get("productId"),
        product.get("brandId"),
        product.get("brandName"),
        product.get("category"),
        product.get("subCategory"),
        product.get("productName"),
        product.get("productDescription"),
        product.get("productLongDescription"),
        product.get("size"),
        product.get("availability"),
        product.get("finalPrice"),
        product.get("comparablePrice"),
        json.dumps(product.get("productVariations"))
    )

    mycursor.execute(query, values)
    mydb.commit()