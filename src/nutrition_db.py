"""Reliable reference nutrition database and calorie estimation helpers.

All nutrition values are approximate reference estimates per 100 grams based on
standard USDA FoodData Central and culinary reference averages.
Covers all 101 Food-101 recognition classes plus common everyday foods for
manual selection.
"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import get_close_matches
from typing import Dict, List, Optional


@dataclass(frozen=True)
class FoodNutrition:
    """Nutritional profile per 100g for a food item."""

    key: str
    name: str
    category: str
    calories_per_100g: float
    protein_per_100g: float
    carbs_per_100g: float
    fat_per_100g: float
    fiber_per_100g: float
    default_serving_g: int
    description: str


def _f(
    key: str,
    name: str,
    category: str,
    kcal: float,
    protein: float,
    carbs: float,
    fat: float,
    fiber: float,
    serving_g: int,
    description: str,
) -> FoodNutrition:
    return FoodNutrition(
        key=key,
        name=name,
        category=category,
        calories_per_100g=float(kcal),
        protein_per_100g=float(protein),
        carbs_per_100g=float(carbs),
        fat_per_100g=float(fat),
        fiber_per_100g=float(fiber),
        default_serving_g=int(serving_g),
        description=description,
    )


# 101 Food-101 classes + popular everyday foods
_FOOD_LIST: List[FoodNutrition] = [
    # --- Food-101 Classes (A - Z) ---
    _f("apple_pie", "Apple Pie", "Dessert", 237, 2.0, 34.0, 11.0, 1.6, 125, "Baked fruit pie with spiced apple filling and flaky pastry crust."),
    _f("baby_back_ribs", "Baby Back Ribs", "Meat & Grill", 292, 22.0, 6.5, 20.0, 0.2, 220, "Slow-cooked pork ribs glazed with barbecue sauce."),
    _f("baklava", "Baklava", "Dessert", 428, 7.2, 46.0, 25.0, 2.8, 75, "Layered phyllo pastry filled with chopped nuts and honey syrup."),
    _f("beef_carpaccio", "Beef Carpaccio", "Meat & Grill", 145, 20.5, 1.2, 6.5, 0.2, 120, "Thinly sliced raw beef tenderloin dressed with olive oil and parmesan."),
    _f("beef_tartare", "Beef Tartare", "Meat & Grill", 195, 19.0, 2.0, 12.5, 0.3, 140, "Finely chopped seasoned raw beef with capers and egg yolk."),
    _f("beet_salad", "Beet Salad", "Salad & Produce", 88, 3.0, 10.5, 4.2, 2.5, 180, "Roasted beets with leafy greens, herbs, and light vinaigrette."),
    _f("beignets", "Beignets", "Dessert", 346, 6.0, 44.0, 16.5, 1.4, 90, "Deep-fried choux pastry dusted generously with powdered sugar."),
    _f("bibimbap", "Bibimbap", "Rice & Noodles", 142, 6.8, 20.5, 3.8, 2.1, 350, "Korean mixed rice bowl with vegetables, egg, meat, and gochujang."),
    _f("bread_pudding", "Bread Pudding", "Dessert", 212, 5.2, 31.0, 7.6, 1.0, 150, "Baked custard dessert made with soaked bread, milk, eggs, and sugar."),
    _f("breakfast_burrito", "Breakfast Burrito", "Sandwiches & Wraps", 215, 10.5, 21.0, 10.0, 2.2, 240, "Flour tortilla stuffed with scrambled eggs, cheese, potatoes, and salsa."),
    _f("bruschetta", "Bruschetta", "Appetizer & Bread", 196, 5.4, 26.0, 7.8, 2.0, 110, "Toasted artisan bread topped with diced tomatoes, garlic, basil, and olive oil."),
    _f("caesar_salad", "Caesar Salad", "Salad & Produce", 158, 7.5, 7.0, 11.5, 1.6, 200, "Romaine lettuce with creamy Caesar dressing, croutons, and parmesan."),
    _f("cannoli", "Cannoli", "Dessert", 330, 7.0, 35.0, 18.0, 1.1, 85, "Crisp fried pastry shell filled with sweet ricotta cream."),
    _f("caprese_salad", "Caprese Salad", "Salad & Produce", 148, 8.8, 3.2, 11.2, 0.6, 175, "Fresh mozzarella, ripe tomatoes, basil, and extra-virgin olive oil."),
    _f("carrot_cake", "Carrot Cake", "Dessert", 385, 4.5, 48.0, 19.5, 1.8, 120, "Spiced grated carrot sponge cake topped with cream cheese frosting."),
    _f("ceviche", "Ceviche", "Seafood", 92, 14.5, 5.0, 1.4, 0.8, 180, "Citrus-cured fresh fish or shrimp with red onion, cilantro, and chili."),
    _f("cheesecake", "Cheesecake", "Dessert", 321, 5.5, 25.5, 22.5, 0.4, 125, "Rich baked cream cheese dessert on a crushed biscuit crust."),
    _f("cheese_plate", "Cheese Plate", "Dairy & Snacks", 355, 21.0, 4.5, 28.0, 0.2, 120, "Assorted aged and soft cheeses served with fruit or crackers."),
    _f("chicken_curry", "Chicken Curry", "Poultry & Curry", 148, 13.5, 6.2, 7.8, 1.2, 260, "Simmered chicken in aromatic spiced onion, tomato, and curry sauce."),
    _f("chicken_quesadilla", "Chicken Quesadilla", "Sandwiches & Wraps", 268, 16.0, 22.0, 13.0, 1.8, 210, "Grilled tortilla folded with melted cheese and seasoned chicken."),
    _f("chicken_wings", "Chicken Wings", "Poultry & Curry", 290, 19.5, 3.5, 22.0, 0.2, 180, "Crispy fried or baked chicken wings coated in savory or spicy glaze."),
    _f("chocolate_cake", "Chocolate Cake", "Dessert", 371, 4.9, 53.0, 16.5, 2.7, 120, "Moist cocoa sponge cake layered with rich chocolate frosting."),
    _f("chocolate_mousse", "Chocolate Mousse", "Dessert", 252, 4.5, 22.0, 16.5, 1.8, 110, "Light whipped dark chocolate dessert folded with cream and egg."),
    _f("churros", "Churros", "Dessert", 380, 4.8, 45.0, 20.5, 1.6, 100, "Fried ridged dough sticks rolled in cinnamon sugar."),
    _f("clam_chowder", "Clam Chowder", "Soups & Stews", 98, 4.8, 9.2, 4.6, 0.8, 250, "Creamy soup with tender clams, diced potatoes, celery, and herbs."),
    _f("club_sandwich", "Club Sandwich", "Sandwiches & Wraps", 232, 14.0, 20.5, 10.5, 1.8, 230, "Triple-decker toasted sandwich with poultry, bacon, lettuce, and tomato."),
    _f("crab_cakes", "Crab Cakes", "Seafood", 215, 14.5, 11.5, 12.2, 0.6, 140, "Pan-seared patties of lump crab meat, breadcrumbs, and herbs."),
    _f("creme_brulee", "Creme Brulee", "Dessert", 295, 4.2, 23.5, 20.5, 0.0, 120, "Velvety vanilla custard topped with a caramelized sugar crust."),
    _f("croque_madame", "Croque Madame", "Sandwiches & Wraps", 258, 14.5, 18.0, 14.2, 0.9, 220, "Griddled ham and cheese sandwich topped with bechamel and fried egg."),
    _f("cup_cakes", "Cupcakes", "Dessert", 365, 3.8, 52.0, 16.0, 0.9, 75, "Individual frosted sponge cakes."),
    _f("deviled_eggs", "Deviled Eggs", "Breakfast & Eggs", 205, 11.5, 1.8, 16.8, 0.1, 100, "Hard-boiled egg halves filled with seasoned whipped yolk and mayo."),
    _f("donuts", "Donuts", "Dessert", 412, 5.2, 48.0, 22.5, 1.5, 70, "Fried ring pastries finished with sugar glaze or icing."),
    _f("dumplings", "Dumplings", "Rice & Noodles", 198, 8.2, 25.0, 7.0, 1.4, 160, "Steamed or pan-seared dough wrappers filled with seasoned meat or veggies."),
    _f("edamame", "Edamame", "Salad & Produce", 121, 11.9, 8.9, 5.2, 5.2, 120, "Steamed young green soybeans lightly tossed with sea salt."),
    _f("eggs_benedict", "Eggs Benedict", "Breakfast & Eggs", 238, 11.0, 14.5, 15.2, 0.7, 220, "English muffin topped with poached eggs, Canadian bacon, and hollandaise."),
    _f("escargots", "Escargots", "Seafood", 168, 15.0, 2.5, 11.0, 0.1, 100, "Baked land snails prepared in garlic parsley butter."),
    _f("falafel", "Falafel", "Vegetarian & Legumes", 333, 13.3, 31.8, 17.8, 4.9, 120, "Crispy herb-spiced chickpea fritters."),
    _f("filet_mignon", "Filet Mignon", "Meat & Grill", 248, 26.0, 0.0, 15.5, 0.0, 180, "Pan-seared tender beef tenderloin steak."),
    _f("fish_and_chips", "Fish and Chips", "Seafood", 245, 11.5, 22.0, 12.5, 1.6, 280, "Beer-battered fried white fish fillets served with thick-cut fries."),
    _f("foie_gras", "Foie Gras", "Meat & Grill", 462, 11.4, 4.7, 43.8, 0.0, 70, "Rich seared duck or goose liver delicacy."),
    _f("french_fries", "French Fries", "Appetizer & Bread", 312, 3.4, 41.4, 14.7, 3.8, 140, "Golden deep-fried potato strips lightly salted."),
    _f("french_onion_soup", "French Onion Soup", "Soups & Stews", 86, 4.5, 8.8, 3.6, 1.0, 280, "Caramelized onion beef broth topped with toasted baguette and melted Gruyere."),
    _f("french_toast", "French Toast", "Breakfast & Eggs", 229, 7.6, 28.0, 9.5, 1.4, 160, "Egg-battered pan-griddled bread slices."),
    _f("fried_calamari", "Fried Calamari", "Seafood", 242, 14.5, 18.0, 12.2, 0.8, 140, "Crispy lightly breaded fried squid rings."),
    _f("fried_rice", "Fried Rice", "Rice & Noodles", 168, 5.2, 24.5, 5.4, 1.3, 250, "Wok-tossed rice with egg, vegetables, soy sauce, and aromatics."),
    _f("frozen_yogurt", "Frozen Yogurt", "Dessert", 127, 3.5, 22.0, 2.8, 0.2, 140, "Chilled tangy cultured yogurt soft-serve dessert."),
    _f("garlic_bread", "Garlic Bread", "Appetizer & Bread", 350, 8.4, 42.0, 16.2, 2.1, 80, "Toasted bread brushed with garlic herb butter."),
    _f("gnocchi", "Gnocchi", "Rice & Noodles", 165, 4.5, 30.5, 2.8, 1.8, 220, "Soft Italian potato dumplings served with savory sauce."),
    _f("greek_salad", "Greek Salad", "Salad & Produce", 112, 4.2, 5.0, 8.5, 1.8, 220, "Tomatoes, cucumbers, olives, red onion, feta cheese, and olive oil."),
    _f("grilled_cheese_sandwich", "Grilled Cheese Sandwich", "Sandwiches & Wraps", 335, 12.8, 28.0, 19.2, 1.4, 150, "Buttered toasted bread filled with melted cheddar or American cheese."),
    _f("grilled_salmon", "Grilled Salmon", "Seafood", 206, 22.1, 0.0, 12.4, 0.0, 170, "Char-grilled Atlantic salmon fillet rich in omega-3 fatty acids."),
    _f("guacamole", "Guacamole", "Salad & Produce", 157, 2.0, 8.5, 14.2, 6.7, 100, "Mashed ripe avocado blended with lime, cilantro, onion, and tomato."),
    _f("gyoza", "Gyoza", "Rice & Noodles", 205, 8.5, 24.0, 8.2, 1.3, 150, "Japanese pan-fried potstickers filled with pork and cabbage."),
    _f("hamburger", "Hamburger", "Sandwiches & Wraps", 268, 15.2, 22.5, 13.0, 1.3, 210, "Grilled beef patty in a toasted bun with classic toppings."),
    _f("hot_and_sour_soup", "Hot and Sour Soup", "Soups & Stews", 48, 3.4, 5.2, 1.5, 0.6, 280, "Savory peppery broth with tofu, mushrooms, bamboo shoots, and egg ribbons."),
    _f("hot_dog", "Hot Dog", "Sandwiches & Wraps", 285, 10.6, 20.0, 18.0, 0.9, 120, "Grilled sausage served in a soft split bun."),
    _f("huevos_rancheros", "Huevos Rancheros", "Breakfast & Eggs", 156, 8.8, 14.0, 7.2, 2.6, 240, "Fried eggs over corn tortillas with warm tomato-chili salsa and beans."),
    _f("hummus", "Hummus", "Vegetarian & Legumes", 166, 7.9, 14.3, 9.6, 6.0, 90, "Creamy chickpea dip blended with tahini, olive oil, lemon, and garlic."),
    _f("ice_cream", "Ice Cream", "Dessert", 207, 3.5, 23.6, 11.0, 0.7, 120, "Sweetened churned dairy dessert."),
    _f("lasagna", "Lasagna", "Rice & Noodles", 162, 9.5, 14.5, 7.4, 1.4, 280, "Baked pasta sheets layered with ragu, ricotta, bechamel, and mozzarella."),
    _f("lobster_bisque", "Lobster Bisque", "Soups & Stews", 118, 6.2, 5.5, 7.8, 0.2, 250, "Smooth creamy French soup simmered with lobster stock and sherry."),
    _f("lobster_roll_sandwich", "Lobster Roll Sandwich", "Sandwiches & Wraps", 225, 14.0, 18.5, 10.5, 0.9, 180, "Chilled lobster salad tucked inside a butter-toasted split-top roll."),
    _f("macaroni_and_cheese", "Macaroni and Cheese", "Rice & Noodles", 198, 7.8, 20.5, 9.4, 1.0, 240, "Elbow pasta coated in a rich melted cheddar cheese sauce."),
    _f("macarons", "Macarons", "Dessert", 405, 6.5, 58.0, 16.5, 2.2, 60, "Delicate almond meringue sandwich cookies with ganache or buttercream."),
    _f("miso_soup", "Miso Soup", "Soups & Stews", 36, 2.6, 3.8, 1.1, 0.7, 240, "Traditional dashi broth seasoned with fermented miso paste, tofu, and scallions."),
    _f("mussels", "Mussels", "Seafood", 142, 18.5, 5.8, 4.4, 0.0, 200, "Steamed shellfish simmered in garlic, herbs, and broth."),
    _f("nachos", "Nachos", "Appetizer & Bread", 295, 9.0, 29.0, 16.0, 3.2, 180, "Crisp tortilla chips layered with melted cheese, beans, and toppings."),
    _f("omelette", "Omelette", "Breakfast & Eggs", 168, 11.5, 1.8, 12.8, 0.2, 160, "Folded beaten eggs cooked in butter with cheese or vegetable fillings."),
    _f("onion_rings", "Onion Rings", "Appetizer & Bread", 332, 4.2, 37.0, 18.5, 2.2, 120, "Crispy battered and fried sliced onion rings."),
    _f("oysters", "Oysters", "Seafood", 81, 9.5, 4.8, 2.3, 0.0, 140, "Fresh raw or lightly broiled coastal oysters on the half shell."),
    _f("pad_thai", "Pad Thai", "Rice & Noodles", 172, 7.5, 23.0, 5.6, 1.5, 280, "Stir-fried rice noodles with tamarind sauce, egg, bean sprouts, and peanuts."),
    _f("paella", "Paella", "Rice & Noodles", 158, 9.8, 19.0, 4.6, 1.2, 300, "Spanish saffron rice dish cooked with seafood, poultry, and peppers."),
    _f("pancakes", "Pancakes", "Breakfast & Eggs", 227, 6.4, 28.3, 9.7, 1.2, 150, "Fluffy griddled batter cakes served warm."),
    _f("panna_cotta", "Panna Cotta", "Dessert", 248, 3.2, 19.0, 17.5, 0.1, 120, "Chilled Italian sweetened cream pudding set with gelatin."),
    _f("peking_duck", "Peking Duck", "Poultry & Curry", 315, 19.0, 6.0, 24.0, 0.2, 180, "Crispy-skinned roasted duck served with hoisin glaze and thin pancakes."),
    _f("pho", "Pho", "Soups & Stews", 78, 5.8, 10.2, 1.5, 0.6, 450, "Aromatic Vietnamese beef or chicken broth with rice noodles and fresh herbs."),
    _f("pizza", "Pizza", "Appetizer & Bread", 266, 11.4, 33.0, 9.8, 2.3, 200, "Baked yeast dough crust topped with tomato sauce and melted mozzarella."),
    _f("pork_chop", "Pork Chop", "Meat & Grill", 228, 24.5, 0.5, 13.8, 0.0, 170, "Pan-seared or grilled bone-in or boneless pork loin chop."),
    _f("poutine", "Poutine", "Appetizer & Bread", 226, 6.2, 23.5, 11.8, 2.1, 260, "Crispy fries topped with squeaky cheese curds and warm brown gravy."),
    _f("prime_rib", "Prime Rib", "Meat & Grill", 295, 23.0, 0.2, 22.0, 0.0, 220, "Slow-roasted marbled beef rib roast."),
    _f("pulled_pork_sandwich", "Pulled Pork Sandwich", "Sandwiches & Wraps", 242, 15.0, 22.5, 10.2, 1.4, 220, "Shredded barbecue pork piled onto a soft burger bun."),
    _f("ramen", "Ramen", "Soups & Stews", 106, 5.4, 13.5, 3.4, 0.9, 450, "Japanese wheat noodles in savory broth with egg, sliced meat, and nori."),
    _f("ravioli", "Ravioli", "Rice & Noodles", 178, 7.6, 22.5, 6.2, 1.3, 230, "Stuffed pasta pillows served in tomato or butter herb sauce."),
    _f("red_velvet_cake", "Red Velvet Cake", "Dessert", 378, 4.3, 49.0, 18.2, 1.1, 125, "Cocoa-tinted red sponge cake layered with tangy cream cheese icing."),
    _f("risotto", "Risotto", "Rice & Noodles", 148, 4.4, 21.5, 4.6, 0.8, 240, "Creamy slow-simmered Arborio rice cooked with broth and parmesan."),
    _f("samosa", "Samosa", "Appetizer & Bread", 262, 5.5, 31.0, 13.2, 3.1, 110, "Crisp fried pastry triangle stuffed with spiced potatoes and peas."),
    _f("sashimi", "Sashimi", "Seafood", 128, 22.5, 0.4, 3.8, 0.0, 140, "Fresh thinly sliced raw fish served without rice."),
    _f("scallops", "Scallops", "Seafood", 118, 20.5, 4.2, 1.8, 0.0, 150, "Tender pan-seared sea scallops."),
    _f("seaweed_salad", "Seaweed Salad", "Salad & Produce", 72, 1.8, 10.5, 2.6, 2.4, 130, "Marinated wakame seaweed dressed with sesame oil and rice vinegar."),
    _f("shrimp_and_grits", "Shrimp and Grits", "Seafood", 155, 10.2, 14.0, 6.4, 0.8, 260, "Seasoned sauteed shrimp served over creamy stone-ground corn grits."),
    _f("spaghetti_bolognese", "Spaghetti Bolognese", "Rice & Noodles", 142, 7.6, 17.5, 4.4, 1.6, 300, "Spaghetti tossed with slow-simmered minced beef and tomato ragu."),
    _f("spaghetti_carbonara", "Spaghetti Carbonara", "Rice & Noodles", 196, 8.8, 21.0, 8.4, 1.1, 280, "Pasta tossed in creamy egg yolk, Pecorino Romano, and crispy pancetta."),
    _f("spring_rolls", "Spring Rolls", "Appetizer & Bread", 195, 5.2, 24.5, 8.4, 2.1, 120, "Crisp or fresh rice-paper rolls filled with vegetables and protein."),
    _f("steak", "Steak", "Meat & Grill", 252, 26.5, 0.0, 15.8, 0.0, 210, "Grilled or pan-seared beef steak."),
    _f("strawberry_shortcake", "Strawberry Shortcake", "Dessert", 242, 3.4, 34.0, 10.5, 1.3, 140, "Sweet biscuit or sponge layered with fresh strawberries and whipped cream."),
    _f("sushi", "Sushi", "Seafood", 145, 6.2, 24.5, 2.2, 0.9, 200, "Seasoned vinegared rice rolls or nigiri topped with fresh fish and nori."),
    _f("tacos", "Tacos", "Sandwiches & Wraps", 226, 11.2, 20.5, 11.0, 2.6, 180, "Warm tortillas filled with seasoned meat, salsa, and fresh toppings."),
    _f("takoyaki", "Takoyaki", "Seafood", 176, 7.4, 20.5, 7.0, 0.8, 150, "Savory Japanese batter balls filled with diced octopus and brushed with sauce."),
    _f("tiramisu", "Tiramisu", "Dessert", 283, 4.8, 28.0, 16.8, 0.6, 125, "Espresso-soaked ladyfingers layered with whipped mascarpone and cocoa."),
    _f("tuna_tartare", "Tuna Tartare", "Seafood", 136, 21.5, 2.0, 4.5, 0.4, 130, "Diced raw sushi-grade tuna tossed with sesame, soy, and avocado."),
    _f("waffles", "Waffles", "Breakfast & Eggs", 291, 7.9, 32.9, 14.1, 1.7, 140, "Crisp grid-patterned batter cakes."),

    # --- Extra Everyday Foods for Manual Selection ---
    _f("grilled_chicken_breast", "Grilled Chicken Breast", "Poultry & Curry", 165, 31.0, 0.0, 3.6, 0.0, 160, "Lean skinless chicken breast grilled with light herbs."),
    _f("oatmeal", "Oatmeal Bowl", "Breakfast & Eggs", 71, 2.5, 12.0, 1.5, 1.7, 240, "Cooked rolled oats made with water or milk."),
    _f("banana", "Banana", "Salad & Produce", 89, 1.1, 22.8, 0.3, 2.6, 118, "Fresh ripe banana."),
    _f("apple", "Apple", "Salad & Produce", 52, 0.3, 13.8, 0.2, 2.4, 182, "Crisp whole fresh apple."),
    _f("brown_rice", "Steamed Brown Rice", "Rice & Noodles", 112, 2.6, 23.5, 0.9, 1.8, 180, "Fluffy whole-grain steamed brown rice."),
    _f("white_rice", "Steamed White Rice", "Rice & Noodles", 130, 2.7, 28.2, 0.3, 0.4, 180, "Steamed long-grain white rice."),
    _f("greek_yogurt", "Greek Yogurt (Plain)", "Dairy & Snacks", 97, 9.0, 3.9, 5.0, 0.0, 170, "Thick strained plain yogurt rich in protein."),
    _f("avocado_toast", "Avocado Toast", "Breakfast & Eggs", 215, 5.6, 20.5, 12.5, 4.8, 140, "Whole-grain toast topped with mashed avocado and seasoning."),
    _f("boiled_egg", "Boiled Eggs", "Breakfast & Eggs", 155, 12.6, 1.1, 10.6, 0.0, 100, "Hard-boiled whole chicken eggs (about 2 medium eggs per 100g)."),
    _f("mixed_green_salad", "Mixed Green Salad", "Salad & Produce", 45, 2.0, 5.5, 1.8, 2.5, 180, "Fresh leafy greens, cucumber, cherry tomatoes, and light dressing."),
    _f("protein_smoothie", "Berry Protein Smoothie", "Dairy & Snacks", 84, 7.2, 11.5, 1.2, 1.8, 300, "Blended berries, yogurt or protein powder, and milk."),
    _f("burrito_bowl", "Chicken Burrito Bowl", "Rice & Noodles", 145, 11.2, 15.5, 4.4, 2.8, 340, "Rice bowl with grilled chicken, black beans, corn, and salsa."),
]


NUTRITION_DB: Dict[str, FoodNutrition] = {item.key: item for item in _FOOD_LIST}


def normalize_food_label(label: str) -> str:
    """Normalize an AI label or food name into our canonical snake_case key."""
    return (
        label.strip()
        .lower()
        .replace("-", "_")
        .replace(" ", "_")
        .replace("__", "_")
    )


def resolve_food_key(label: str) -> Optional[str]:
    """Resolve an AI prediction label or user query to a valid NUTRITION_DB key."""
    if not label:
        return None
    norm = normalize_food_label(label)
    if norm in NUTRITION_DB:
        return norm

    # Match by display name
    for key, item in NUTRITION_DB.items():
        if item.name.lower() == label.strip().lower():
            return key

    # Fuzzy close match against keys
    matches = get_close_matches(norm, list(NUTRITION_DB.keys()), n=1, cutoff=0.72)
    if matches:
        return matches[0]
    return None


def get_food_info(food_key: str) -> Optional[FoodNutrition]:
    """Return FoodNutrition for a given key or label."""
    resolved = resolve_food_key(food_key)
    if resolved is None:
        return None
    return NUTRITION_DB[resolved]


def get_all_foods_sorted() -> List[FoodNutrition]:
    """Return all foods sorted alphabetically by display name."""
    return sorted(NUTRITION_DB.values(), key=lambda x: x.name)


def get_categories() -> List[str]:
    """Return sorted unique food categories."""
    return sorted({item.category for item in NUTRITION_DB.values()})


def calculate_nutrition(food_key: str, serving_grams: float) -> Dict[str, float | str | bool]:
    """Calculate approximate calories and macronutrients for a serving size in grams."""
    food = get_food_info(food_key)
    if food is None:
        raise ValueError(f"Unknown food key: {food_key}")
    if serving_grams <= 0:
        raise ValueError("Serving size must be greater than 0 grams.")

    factor = float(serving_grams) / 100.0
    calories = round(food.calories_per_100g * factor, 1)
    protein = round(food.protein_per_100g * factor, 1)
    carbs = round(food.carbs_per_100g * factor, 1)
    fat = round(food.fat_per_100g * factor, 1)
    fiber = round(food.fiber_per_100g * factor, 1)

    return {
        "food_key": food.key,
        "food_name": food.name,
        "category": food.category,
        "serving_grams": round(float(serving_grams), 1),
        "calories": calories,
        "protein_g": protein,
        "carbs_g": carbs,
        "fat_g": fat,
        "fiber_g": fiber,
        "is_estimate": True,
    }
