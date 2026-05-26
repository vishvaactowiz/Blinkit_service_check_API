from lxml import html
from request import *
import re
import json
from curl_cffi import requests
import jmespath

def get_page_json(url):
    data = request(url)
    tree = html.fromstring(data)
    script = tree.xpath("//script/text()")
    for s in script:
        if 'window.__PRELOADED_STATE__' in s[:1000]:
            match = re.search(r'JSON\.parse\("(.*)"\)', s)
            json_str = match.group(1)
            json_str = json_str.encode().decode('unicode_escape')
            break
    return json_str

def parser(url,get_id):
    json_str = get_page_json(url)
    data= json.loads(json_str)

    zomato = []

    all_data = data.get('pages').get('search').get(get_id).get('sections').get("SECTION_SEARCH_RESULT")
    for a in all_data:
        zomato.append({
            "res_id": a.get('info').get('resId'),
            "res_name": a.get('info').get('name'),
            "res_rating": a.get('info').get('rating').get('aggregate_rating'),
            "address": a.get('info').get('locality').get('address'),
        })

    with open('name.json', 'w') as f:
        json.dump(data, f, indent=4)
    return zomato


def swiggy_parser(city, dish_name):

    swiggy_restaurants = []

    try:

        # ==========================================
        # GET PLACE ID
        # ==========================================

        payload = {
            "input": city,
            "types": [],
            "_csrf": "token"
        }

        response = requests.post(
            AUTOCOMPLETE_URL,
            headers=headers,
            json=payload,
            impersonate="chrome120"
        )

        print("AUTOCOMPLETE STATUS :", response.status_code)

        place_id = response.json()["data"][0]["place_id"]

        print("PLACE ID :", place_id)

        # ==========================================
        # GET LAT LNG
        # ==========================================

        payload = {
            "place_id": place_id,
            "_csrf": "token"
        }

        response = requests.post(
            ADDRESS_RECOMMEND,
            headers=headers,
            json=payload,
            impersonate="chrome120"
        )

        print("LOCATION STATUS :", response.status_code)

        location = response.json()["data"][0]["geometry"]["location"]

        lat = location["lat"]
        lng = location["lng"]

        print("LAT :", lat)
        print("LNG :", lng)

        # ==========================================
        # ITEM SEARCH SUGGESTION
        # ==========================================

        params = {
            "lat": lat,
            "lng": lng,
            "str": dish_name,
            "trackingId": "123",
            "includeIMItem": "true"
        }

        response = requests.get(
            ITEM_SEARCH_SUGGESTION,
            params=params,
            headers=headers,
            impersonate="chrome120"
        )

        print("SUGGESTION STATUS :", response.status_code)

        suggestion = response.json()["data"]["suggestions"][0]

        item_name = suggestion["text"]

        metaData = json.loads(suggestion["metadata"])

        print("ITEM NAME :", item_name)

        # ==========================================
        # RESTAURANT SEARCH
        # ==========================================

        params = {
            "lat": lat,
            "lng": lng,
            "str": item_name,
            "trackingId": "123",
            "submitAction": "SUGGESTION",
            "queryUniqueId": "123",
            "metaData": metaData,
            "selectedPLTab": "RESTAURANT"
        }

        response = requests.get(
            RESTAURANT_SEARCH,
            params=params,
            headers=headers,
            impersonate="chrome120"
        )

        print("RESTAURANT STATUS :", response.status_code)

        response_json = response.json()

        # ==========================================
        # SAVE JSON
        # ==========================================

        with open("swiggy_response.json", "w", encoding="utf-8") as f:
            json.dump(response_json, f, indent=4, ensure_ascii=False)

        # ==========================================
        # GET RESTAURANTS
        # ==========================================

        restaurants = jmespath.search(
            "data.cards[0].groupedCard.cardGroupMap.RESTAURANT.cards[*].card.card.info",
            response_json
        )

        if restaurants:

            for restaurant in restaurants:

                swiggy_restaurants.append({
                    "res_id": restaurant.get("id"),
                    "res_name": restaurant.get("name"),
                    "res_rating": restaurant.get("avgRatingString"),
                    "delivery_time": restaurant.get("sla", {}).get("deliveryTime"),
                    "cuisines": restaurant.get("cuisines"),
                    "address": restaurant.get("address"),
                    "locality": restaurant.get("locality"),
                    "cost_for_two": restaurant.get("costForTwo"),
                    "image_id": restaurant.get("cloudinaryImageId")
                })

        return swiggy_restaurants[:10]

    except Exception as e:

        print("SWIGGY PARSER ERROR :", e)

        return []