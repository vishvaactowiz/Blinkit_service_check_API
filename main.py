from fastapi import FastAPI
from models import Item
from parser import *
from request import *


app = FastAPI()
@app.get("/")
def home():

    return {"message": "Welcome to Restaurant API"}


# ==========================================
# RESTAURANT API
# ==========================================

@app.post("/restaurants")
def get_restaurants(item: Item):

    city = item.city
    dish_name = item.dish_name

    # ==========================================
    # ZOMATO DATA
    # ==========================================

    zomato_url = f"https://www.zomato.com/{city}/delivery/dish-{dish_name.replace(' ','-')}"

    get_id = f"/{city}/delivery/dish-{dish_name.replace(' ','-')}"

    print("ZOMATO URL :", zomato_url)

    zomato_data = parser(zomato_url, get_id)

    # ==========================================
    # SWIGGY DATA
    # ==========================================

    swiggy_restaurants = []

    swiggy_restaurants = swiggy_parser(city, dish_name)

    # ==========================================
    # FINAL RESPONSE
    # ==========================================

    return {
        "city": city,
        "dish_name": dish_name,
        "zomato_restaurants": zomato_data,
        "swiggy_restaurants": swiggy_restaurants[:10]
    }