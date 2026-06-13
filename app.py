import os
import csv
import json
from pathlib import Path
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS


# Setup

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent


# Pure Python Inference Engine

class RestaurantInferenceEngine:
    def __init__(self):
        self.restaurants = []
        self.user_preference = None
        self.recommendations = []

    def load_restaurants(self, restaurants):
        self.restaurants = restaurants

    def set_user_preference(self, cuisine, rating_level, online_order,
                            table_booking, area, max_budget):
        self.user_preference = {
            'cuisine': cuisine.lower() if cuisine else None,
            'rating_level': rating_level.lower() if rating_level else None,
            'online_order': online_order,
            'table_booking': table_booking,
            'area': area.lower() if area else None,
            'max_budget': max_budget  # EXACT user-entered budget
        }

    def match_restaurant(self, restaurant):
        if not self.user_preference:
            return False, "No user preference set"

        pref = self.user_preference
        matches = []


        # Cuisine Match

        if pref['cuisine'] not in restaurant['cuisines']:
            return False, f"Does not serve {pref['cuisine']} cuisine"
        matches.append(f"Serves {pref['cuisine']} cuisine")


        # Rating Match

        rating = restaurant['rating']
        rating_level = pref['rating_level']

        if rating_level == 'low':
            threshold = 2.5
        elif rating_level == 'medium':
            threshold = 3.0
        elif rating_level == 'high':
            threshold = 4.0
        else:
            threshold = 0

        if rating < threshold:
            return False, f"Rating {rating} below required {threshold}+"
        matches.append(f"Rating {rating} meets {rating_level} preference")


        # Online Order Match

        if pref['online_order'] == "yes":
            if restaurant['online_order'] != "yes":
                return False, "✗ Online order not available"
            matches.append("Online order available")
        else:
            matches.append(f"Online order: {restaurant['online_order'].capitalize()}")


        # Table Booking Match

        if pref['table_booking'] == "yes":
            if restaurant['table_booking'] != "yes":
                return False, "✗ Table booking not available"
            matches.append("Table booking available")
        else:
            matches.append(f"Table booking: {restaurant['table_booking'].capitalize()}")


        # Area Match

        if pref['area'] != restaurant['area']:
            return False, f"Not located in {pref['area']}"
        matches.append(f"Located in {pref['area']}")


        # Budget Match

        user_budget = pref['max_budget']
        restaurant_cost = restaurant['cost']

        if user_budget is not None:
            if restaurant_cost > user_budget:
                return False, f"✗ Budget ₹{restaurant_cost} exceeds limit ₹{user_budget}"
            matches.append(f"Budget ₹{restaurant_cost} within limit ₹{user_budget}")

        explanation = " | ".join(matches)
        return True, explanation

    def run_inference(self):
        self.recommendations = []

        for restaurant in self.restaurants:
            is_match, explanation = self.match_restaurant(restaurant)
            if is_match:
                self.recommendations.append({
                    'name': restaurant['name'],
                    'type': restaurant['type'],
                    'rating': restaurant['rating'],
                    'cost': restaurant['cost'],
                    'online_order': restaurant['online_order'],
                    'table_booking': restaurant['table_booking'],
                    'cuisines': ', '.join(restaurant['cuisines']),
                    'area': restaurant['area'],
                    'address': restaurant['address'],
                    'explanation': explanation
                })

        # Sort by highest rating first
        self.recommendations.sort(key=lambda x: x['rating'], reverse=True)
        return self.recommendations


# Data Loading

def load_restaurants_from_csv(csv_path):
    restaurants = []

    if not os.path.exists(csv_path):
        print(f"CSV file not found: {csv_path}")
        return restaurants

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row_num, row in enumerate(reader, start=2):
            try:
                if not row.get('restaurant name'):
                    continue

                # rating: handle empty / non-numeric values safely
                try:
                    rating = float(row.get('rate (out of 5)', 0) or 0)
                except ValueError:
                    rating = 0.0

                # cost: CSV stores this as a float string like "200.0",
                # so cast through float first before int()
                try:
                    cost = int(float(row.get('avg cost (two people)', 0) or 0))
                except ValueError:
                    cost = 0

                cuisines = [
                    c.strip().lower()
                    for c in row.get('cuisines type', '').split(',')
                    if c.strip()
                ]

                if not cuisines:
                    continue

                restaurant = {
                    'name': row['restaurant name'].strip(),
                    'type': row.get('restaurant type', '').strip().lower(),
                    'rating': rating,
                    'cost': cost,
                    'online_order': row.get('online_order', 'no').strip().lower(),
                    'table_booking': row.get('table booking', 'no').strip().lower(),
                    'cuisines': cuisines,
                    'area': row.get('area', '').strip().lower(),
                    'address': row.get('local address', '').strip()
                }

                restaurants.append(restaurant)

            except Exception as e:
                print(f"Row {row_num} skipped: {e}")

    return restaurants


# Initialize Engine

engine = RestaurantInferenceEngine()

csv_path = os.path.join(BASE_DIR, "zomato_clean.csv")
engine.load_restaurants(load_restaurants_from_csv(csv_path))

print(f"Loaded {len(engine.restaurants)} restaurants from {csv_path}")

# Routes

@app.route("/")
def index():
    with open(os.path.join(BASE_DIR, "cuisines.json")) as f:
        cuisines = json.load(f)
    with open(os.path.join(BASE_DIR, "areas.json")) as f:
        areas = json.load(f)
    return render_template("index.html", cuisines=cuisines, areas=areas)
 
@app.route("/recommend", methods=["POST"])
def recommend():
    try:
        cuisine = request.form.get("cuisine")
        rating_level = request.form.get("rating")
        online_order = request.form.get("online_order", "").lower()
        table_booking = request.form.get("table_booking", "").lower()
        area = request.form.get("area")
 
        budget = request.form.get("budget")
        max_budget = int(budget) if budget else None
 
        engine.set_user_preference(
            cuisine,
            rating_level,
            online_order,
            table_booking,
            area,
            max_budget
        )
 
        recommendations = engine.run_inference()
        return jsonify({"success": True, "restaurants": recommendations})
 
    except Exception as e:
        print("Error:", e)
        return jsonify({"success": False, "message": str(e)})
 
# Main Entry

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
