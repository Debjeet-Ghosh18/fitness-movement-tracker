# services/nutrition_service.py
from typing import Dict, List, Any
import math

class NutritionService:
    def __init__(self):
        # Food database with nutritional information
        self.foods_db = {
            'proteins': {
                'chicken_breast': {'calories': 165, 'protein': 31, 'carbs': 0, 'fat': 3.6, 'serving': '100g'},
                'eggs': {'calories': 155, 'protein': 13, 'carbs': 1.1, 'fat': 11, 'serving': '2 large'},
                'greek_yogurt': {'calories': 100, 'protein': 10, 'carbs': 6, 'fat': 0.4, 'serving': '170g cup'},
                'salmon': {'calories': 208, 'protein': 20, 'carbs': 0, 'fat': 12, 'serving': '100g'},
                'tofu': {'calories': 94, 'protein': 10, 'carbs': 2.3, 'fat': 6, 'serving': '100g'},
                'lentils': {'calories': 230, 'protein': 18, 'carbs': 40, 'fat': 0.8, 'serving': '1 cup cooked'},
                'cottage_cheese': {'calories': 98, 'protein': 11, 'carbs': 3.4, 'fat': 4.3, 'serving': '100g'},
                'tuna': {'calories': 144, 'protein': 30, 'carbs': 0, 'fat': 1, 'serving': '100g'}
            },
            'carbohydrates': {
                'brown_rice': {'calories': 218, 'protein': 4.5, 'carbs': 45, 'fat': 1.6, 'serving': '1 cup cooked'},
                'quinoa': {'calories': 222, 'protein': 8, 'carbs': 39, 'fat': 3.6, 'serving': '1 cup cooked'},
                'oatmeal': {'calories': 154, 'protein': 6, 'carbs': 28, 'fat': 3, 'serving': '1 cup cooked'},
                'sweet_potato': {'calories': 112, 'protein': 2, 'carbs': 26, 'fat': 0.1, 'serving': '1 medium'},
                'whole_wheat_bread': {'calories': 80, 'protein': 4, 'carbs': 20, 'fat': 1, 'serving': '1 slice'},
                'banana': {'calories': 105, 'protein': 1.3, 'carbs': 27, 'fat': 0.4, 'serving': '1 medium'},
                'apple': {'calories': 95, 'protein': 0.5, 'carbs': 25, 'fat': 0.3, 'serving': '1 medium'},
                'pasta': {'calories': 220, 'protein': 8, 'carbs': 44, 'fat': 1.3, 'serving': '1 cup cooked'}
            },
            'fats': {
                'avocado': {'calories': 234, 'protein': 2.9, 'carbs': 12, 'fat': 21, 'serving': '1/2 medium'},
                'olive_oil': {'calories': 119, 'protein': 0, 'carbs': 0, 'fat': 13.5, 'serving': '1 tbsp'},
                'almonds': {'calories': 164, 'protein': 6, 'carbs': 6, 'fat': 14, 'serving': '28g (23 nuts)'},
                'peanut_butter': {'calories': 188, 'protein': 8, 'carbs': 8, 'fat': 16, 'serving': '2 tbsp'},
                'walnuts': {'calories': 185, 'protein': 4.3, 'carbs': 3.9, 'fat': 18.5, 'serving': '28g'},
                'chia_seeds': {'calories': 137, 'protein': 4.4, 'carbs': 12, 'fat': 8.6, 'serving': '28g'},
                'coconut_oil': {'calories': 121, 'protein': 0, 'carbs': 0, 'fat': 13.5, 'serving': '1 tbsp'}
            },
            'vegetables': {
                'broccoli': {'calories': 25, 'protein': 3, 'carbs': 5, 'fat': 0.4, 'serving': '1 cup'},
                'spinach': {'calories': 7, 'protein': 0.9, 'carbs': 1.1, 'fat': 0.1, 'serving': '1 cup raw'},
                'carrots': {'calories': 25, 'protein': 0.5, 'carbs': 6, 'fat': 0.1, 'serving': '1 medium'},
                'bell_pepper': {'calories': 20, 'protein': 1, 'carbs': 4.6, 'fat': 0.2, 'serving': '1 medium'},
                'cucumber': {'calories': 8, 'protein': 0.3, 'carbs': 2, 'fat': 0.1, 'serving': '1/2 cup'},
                'tomato': {'calories': 22, 'protein': 1.1, 'carbs': 4.8, 'fat': 0.2, 'serving': '1 medium'},
                'cauliflower': {'calories': 25, 'protein': 2, 'carbs': 5, 'fat': 0.1, 'serving': '1 cup'}
            }
        }
        
        # Meal templates for different goals
        self.meal_templates = {
            'weight_loss': {
                'breakfast': ['protein', 'carbs', 'vegetables'],
                'lunch': ['protein', 'vegetables', 'fats'],
                'dinner': ['protein', 'vegetables'],
                'snacks': ['protein', 'fats']
            },
            'muscle_gain': {
                'breakfast': ['protein', 'carbs', 'fats'],
                'lunch': ['protein', 'carbs', 'vegetables'],
                'dinner': ['protein', 'carbs', 'vegetables'],
                'snacks': ['protein', 'carbs']
            },
            'endurance': {
                'breakfast': ['carbs', 'protein', 'fats'],
                'lunch': ['carbs', 'protein', 'vegetables'],
                'dinner': ['protein', 'carbs', 'vegetables'],
                'snacks': ['carbs', 'fats']
            },
            'general': {
                'breakfast': ['protein', 'carbs', 'fats'],
                'lunch': ['protein', 'carbs', 'vegetables'],
                'dinner': ['protein', 'vegetables', 'carbs'],
                'snacks': ['protein', 'fats']
            }
        }
        
        # Activity multipliers for BMR
        self.activity_multipliers = {
            'sedentary': 1.2,
            'light': 1.375,
            'moderate': 1.55,
            'active': 1.725,
            'very_active': 1.9
        }
    
    def generate_meal_plan(self, user, health) -> Dict:
        """Generate personalized meal plan"""
        try:
            # Calculate nutritional needs
            nutritional_needs = self._calculate_nutritional_needs(user, health)
            
            # Get meal template based on goals
            goal = health.fitness_goal.lower()
            meal_template = self.meal_templates.get(goal, self.meal_templates['general'])
            
            # Generate 7-day meal plan
            weekly_meal_plan = {}
            days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
            
            for day in days:
                weekly_meal_plan[day] = self._generate_daily_meals(
                    nutritional_needs, meal_template, day
                )
            
            # Calculate weekly nutritional summary
            weekly_summary = self._calculate_weekly_summary(weekly_meal_plan)
            
            return {
                'user_id': user.id,
                'plan_name': f"Personalized {goal.title()} Nutrition Plan",
                'daily_targets': nutritional_needs,
                'weekly_meal_plan': weekly_meal_plan,
                'weekly_summary': weekly_summary,
                'nutrition_tips': self._generate_nutrition_tips(goal, user, health),
                'shopping_list': self._generate_shopping_list(weekly_meal_plan),
                'meal_prep_suggestions': self._generate_meal_prep_suggestions()
            }
        
        except Exception as e:
            return {'error': f'Failed to generate nutrition plan: {str(e)}'}
    
    def _calculate_nutritional_needs(self, user, health) -> Dict:
        """Calculate daily nutritional needs"""
        # Calculate BMR (Basal Metabolic Rate)
        bmr = health.calculate_bmr()
        
        # Calculate TDEE (Total Daily Energy Expenditure)
        activity_level = health.activity_level.lower()
        multiplier = self.activity_multipliers.get(activity_level, 1.55)
        tdee = bmr * multiplier
        
        # Adjust calories based on goal
        goal = health.fitness_goal.lower()
        if goal == 'weight_loss':
            daily_calories = int(tdee - 500)  # 500 calorie deficit
        elif goal == 'muscle_gain':
            daily_calories = int(tdee + 300)  # 300 calorie surplus
        else:
            daily_calories = int(tdee)  # Maintenance
        
        # Calculate macronutrient distribution
        if goal == 'weight_loss':
            protein_percent = 0.30
            carbs_percent = 0.40
            fat_percent = 0.30
        elif goal == 'muscle_gain':
            protein_percent = 0.25
            carbs_percent = 0.45
            fat_percent = 0.30
        elif goal == 'endurance':
            protein_percent = 0.20
            carbs_percent = 0.55
            fat_percent = 0.25
        else:  # general fitness
            protein_percent = 0.25
            carbs_percent = 0.45
            fat_percent = 0.30
        
        # Calculate grams of each macronutrient
        protein_grams = int((daily_calories * protein_percent) / 4)  # 4 calories per gram
        carbs_grams = int((daily_calories * carbs_percent) / 4)  # 4 calories per gram
        fat_grams = int((daily_calories * fat_percent) / 9)  # 9 calories per gram
        
        return {
            'daily_calories': daily_calories,
            'protein_grams': protein_grams,
            'carbs_grams': carbs_grams,
            'fat_grams': fat_grams,
            'fiber_grams': max(25, int(daily_calories / 1000 * 14)),  # 14g per 1000 calories
            'water_liters': max(2.0, health.weight * 0.035)  # 35ml per kg body weight
        }
    
    def _generate_daily_meals(self, nutritional_needs: Dict, meal_template: Dict, day: str) -> Dict:
        """Generate meals for a single day"""
        # Distribute calories across meals
        calorie_distribution = {
            'breakfast': 0.25,
            'lunch': 0.35,
            'dinner': 0.30,
            'snacks': 0.10
        }
        
        daily_meals = {}
        
        for meal_name, macros in meal_template.items():
            target_calories = int(nutritional_needs['daily_calories'] * calorie_distribution[meal_name])
            
            # Generate meal based on macro requirements
            meal = self._create_meal(target_calories, macros, nutritional_needs)
            daily_meals[meal_name] = meal
        
        return daily_meals
    
    def _create_meal(self, target_calories: int, required_macros: List[str], nutritional_needs: Dict) -> Dict:
        """Create a single meal with specified macros"""
        meal_foods = []
        total_calories = 0
        total_protein = 0
        total_carbs = 0
        total_fat = 0
        
        # Select foods from each required macro category
        for macro in required_macros:
            if macro in self.foods_db:
                # Get a random food from this category
                foods = list(self.foods_db[macro].keys())
                selected_food = foods[hash(macro) % len(foods)]  # Pseudo-random selection
                food_info = self.foods_db[macro][selected_food]
                
                # Calculate appropriate serving size
                serving_multiplier = self._calculate_serving_size(
                    target_calories, len(required_macros), food_info['calories']
                )
                
                meal_food = {
                    'name': selected_food.replace('_', ' ').title(),
                    'category': macro,
                    'serving': food_info['serving'],
                    'servings': round(serving_multiplier, 2),
                    'calories': int(food_info['calories'] * serving_multiplier),
                    'protein': round(food_info['protein'] * serving_multiplier, 1),
                    'carbs': round(food_info['carbs'] * serving_multiplier, 1),
                    'fat': round(food_info['fat'] * serving_multiplier, 1)
                }
                
                meal_foods.append(meal_food)
                total_calories += meal_food['calories']
                total_protein += meal_food['protein']
                total_carbs += meal_food['carbs']
                total_fat += meal_food['fat']
        
        return {
            'foods': meal_foods,
            'total_calories': total_calories,
            'total_protein': round(total_protein, 1),
            'total_carbs': round(total_carbs, 1),
            'total_fat': round(total_fat, 1),
            'preparation_time': self._estimate_prep_time(meal_foods)
        }
    
    def _calculate_serving_size(self, target_calories: int, num_foods: int, food_calories: int) -> float:
        """Calculate appropriate serving size for a food"""
        calories_per_food = target_calories / num_foods
        return calories_per_food / food_calories
    
    def _estimate_prep_time(self, foods: List[Dict]) -> str:
        """Estimate meal preparation time"""
        base_time = len(foods) * 5  # 5 minutes per food item
        
        # Add time based on food types
        prep_times = {
            'proteins': 15,  # cooking time
            'carbohydrates': 10,  # cooking time
            'vegetables': 5,  # prep time
            'fats': 2  # minimal prep
        }
        
        total_time = base_time
        for food in foods:
            total_time += prep_times.get(food['category'], 5)
        
        if total_time <= 10:
            return "5-10 minutes"
        elif total_time <= 20:
            return "10-20 minutes"
        elif total_time <= 30:
            return "20-30 minutes"
        else:
            return "30+ minutes"
    
    def _calculate_weekly_summary(self, weekly_meal_plan: Dict) -> Dict:
        """Calculate nutritional summary for the week"""
        total_calories = 0
        total_protein = 0
        total_carbs = 0
        total_fat = 0
        
        for day_meals in weekly_meal_plan.values():
            for meal in day_meals.values():
                total_calories += meal['total_calories']
                total_protein += meal['total_protein']
                total_carbs += meal['total_carbs']
                total_fat += meal['total_fat']
        
        return {
            'weekly_calories': total_calories,
            'daily_average_calories': round(total_calories / 7),
            'weekly_protein': round(total_protein, 1),
            'weekly_carbs': round(total_carbs, 1),
            'weekly_fat': round(total_fat, 1),
            'protein_percentage': round((total_protein * 4 / total_calories) * 100, 1),
            'carbs_percentage': round((total_carbs * 4 / total_calories) * 100, 1),
            'fat_percentage': round((total_fat * 9 / total_calories) * 100, 1)
        }
    
    def _generate_nutrition_tips(self, goal: str, user, health) -> List[str]:
        """Generate personalized nutrition tips"""
        tips = [
            "Eat slowly and mindfully to improve digestion and satisfaction",
            "Stay hydrated - drink water throughout the day",
            "Include a variety of colorful fruits and vegetables",
            "Plan and prep meals in advance to stay on track"
        ]
        
        if goal == 'weight_loss':
            tips.extend([
                "Focus on whole, unprocessed foods to feel full on fewer calories",
                "Include protein with every meal to maintain muscle mass",
                "Consider eating smaller, more frequent meals to manage hunger",
                "Track your food intake to stay aware of portion sizes"
            ])
        
        elif goal == 'muscle_gain':
            tips.extend([
                "Don't skip meals - consistent eating supports muscle growth",
                "Include post-workout nutrition within 2 hours of training",
                "Don't fear carbohydrates - they fuel your workouts",
                "Consider a protein shake if you struggle to meet protein goals"
            ])
        
        elif goal == 'endurance':
            tips.extend([
                "Eat adequate carbohydrates to fuel your training",
                "Time carb intake around your workouts for best performance",
                "Don't cut calories too drastically - you need energy for training",
                "Consider electrolyte replacement for longer training sessions"
            ])
        
        # Age-specific tips
        if user.age >= 50:
            tips.extend([
                "Focus on calcium and vitamin D for bone health",
                "Include omega-3 fatty acids for heart and brain health",
                "Consider smaller, more frequent meals if appetite decreases"
            ])
        
        return tips
    
    def _generate_shopping_list(self, weekly_meal_plan: Dict) -> Dict:
        """Generate organized shopping list"""
        shopping_list = {
            'proteins': set(),
            'carbohydrates': set(),
            'fats': set(),
            'vegetables': set(),
            'pantry_staples': set()
        }
        
        # Collect all foods from the meal plan
        for day_meals in weekly_meal_plan.values():
            for meal in day_meals.values():
                for food in meal['foods']:
                    category = food['category']
                    food_name = food['name']
                    
                    if category in shopping_list:
                        shopping_list[category].add(food_name)
        
        # Convert sets to sorted lists
        for category in shopping_list:
            shopping_list[category] = sorted(list(shopping_list[category]))
        
        # Add common pantry staples
        shopping_list['pantry_staples'] = [
            'Salt', 'Black pepper', 'Garlic', 'Onions', 'Cooking spray',
            'Herbs (basil, oregano, thyme)', 'Lemon', 'Vinegar'
        ]
        
        return shopping_list
    
    def _generate_meal_prep_suggestions(self) -> Dict:
        """Generate meal prep suggestions and tips"""
        return {
            'batch_cooking': [
                "Cook grains (rice, quinoa) in large batches and store for the week",
                "Prepare proteins in bulk - grill chicken, bake salmon, cook lentils",
                "Wash and chop vegetables when you get home from shopping",
                "Hard boil eggs for quick protein additions"
            ],
            'storage_tips': [
                "Use glass containers for better food preservation",
                "Store proteins and grains separately from vegetables to maintain freshness",
                "Freeze individual portions of cooked proteins for longer storage",
                "Keep pre-cut vegetables in water to maintain crispness"
            ],
            'time_saving': [
                "Dedicate 2-3 hours on Sunday for meal prep",
                "Use a slow cooker or instant pot for hands-off cooking",
                "Prepare mason jar salads for grab-and-go lunches",
                "Pre-portion snacks into single-serving containers"
            ],
            'weekly_prep_schedule': {
                'sunday': [
                    "Grocery shopping",
                    "Wash and prep vegetables",
                    "Cook grains and proteins in bulk",
                    "Prepare grab-and-go snacks"
                ],
                'wednesday': [
                    "Mid-week check-in",
                    "Prep fresh vegetables if needed",
                    "Prepare remaining proteins for the week"
                ]
            }
        }
    
    def calculate_recipe_nutrition(self, ingredients: List[Dict]) -> Dict:
        """Calculate nutrition for a custom recipe"""
        total_nutrition = {
            'calories': 0,
            'protein': 0,
            'carbs': 0,
            'fat': 0,
            'fiber': 0
        }
        
        for ingredient in ingredients:
            food_name = ingredient['name'].lower().replace(' ', '_')
            amount = ingredient.get('amount', 1)
            
            # Find food in database
            food_info = None
            for category in self.foods_db.values():
                if food_name in category:
                    food_info = category[food_name]
                    break
            
            if food_info:
                total_nutrition['calories'] += food_info['calories'] * amount
                total_nutrition['protein'] += food_info['protein'] * amount
                total_nutrition['carbs'] += food_info['carbs'] * amount
                total_nutrition['fat'] += food_info['fat'] * amount
        
        # Round values
        for key in total_nutrition:
            total_nutrition[key] = round(total_nutrition[key], 1)
        
        return total_nutrition
    
    def generate_meal_suggestions(self, dietary_restrictions: List[str], cuisine_preference: str = None) -> Dict:
        """Generate meal suggestions based on preferences"""
        meal_ideas = {
            'breakfast': [
                {
                    'name': 'Greek Yogurt Bowl',
                    'ingredients': ['Greek yogurt', 'berries', 'almonds', 'honey'],
                    'prep_time': '5 minutes',
                    'tags': ['high-protein', 'vegetarian']
                },
                {
                    'name': 'Veggie Omelet',
                    'ingredients': ['Eggs', 'spinach', 'bell pepper', 'cheese'],
                    'prep_time': '10 minutes',
                    'tags': ['high-protein', 'vegetarian', 'low-carb']
                },
                {
                    'name': 'Overnight Oats',
                    'ingredients': ['oats', 'milk', 'chia seeds', 'banana'],
                    'prep_time': '5 minutes + overnight',
                    'tags': ['make-ahead', 'vegetarian', 'fiber-rich']
                }
            ],
            'lunch': [
                {
                    'name': 'Quinoa Buddha Bowl',
                    'ingredients': ['quinoa', 'roasted vegetables', 'chickpeas', 'tahini'],
                    'prep_time': '20 minutes',
                    'tags': ['vegan', 'high-fiber', 'complete-protein']
                },
                {
                    'name': 'Grilled Chicken Salad',
                    'ingredients': ['chicken breast', 'mixed greens', 'avocado', 'olive oil'],
                    'prep_time': '15 minutes',
                    'tags': ['high-protein', 'low-carb', 'gluten-free']
                },
                {
                    'name': 'Lentil Soup',
                    'ingredients': ['lentils', 'vegetables', 'broth', 'herbs'],
                    'prep_time': '30 minutes',
                    'tags': ['vegan', 'high-protein', 'meal-prep-friendly']
                }
            ],
            'dinner': [
                {
                    'name': 'Baked Salmon with Vegetables',
                    'ingredients': ['salmon', 'broccoli', 'sweet potato', 'olive oil'],
                    'prep_time': '25 minutes',
                    'tags': ['high-protein', 'omega-3', 'gluten-free']
                },
                {
                    'name': 'Stir-fry with Tofu',
                    'ingredients': ['tofu', 'mixed vegetables', 'brown rice', 'soy sauce'],
                    'prep_time': '20 minutes',
                    'tags': ['vegan', 'high-protein', 'quick']
                },
                {
                    'name': 'Turkey Meatballs with Pasta',
                    'ingredients': ['ground turkey', 'whole wheat pasta', 'marinara', 'vegetables'],
                    'prep_time': '35 minutes',
                    'tags': ['high-protein', 'family-friendly', 'make-ahead']
                }
            ],
            'snacks': [
                {
                    'name': 'Apple with Peanut Butter',
                    'ingredients': ['apple', 'natural peanut butter'],
                    'prep_time': '2 minutes',
                    'tags': ['quick', 'portable', 'balanced']
                },
                {
                    'name': 'Hummus with Veggies',
                    'ingredients': ['hummus', 'carrots', 'cucumber', 'bell pepper'],
                    'prep_time': '5 minutes',
                    'tags': ['vegan', 'high-fiber', 'low-calorie']
                },
                {
                    'name': 'Greek Yogurt with Berries',
                    'ingredients': ['Greek yogurt', 'mixed berries', 'honey'],
                    'prep_time': '3 minutes',
                    'tags': ['high-protein', 'antioxidant-rich', 'vegetarian']
                }
            ]
        }
        
        # Filter based on dietary restrictions
        if dietary_restrictions:
            filtered_meals = {}
            for meal_type, meals in meal_ideas.items():
                filtered_meals[meal_type] = []
                for meal in meals:
                    include_meal = True
                    for restriction in dietary_restrictions:
                        if restriction == 'vegetarian' and 'vegetarian' not in meal['tags'] and 'vegan' not in meal['tags']:
                            include_meal = False
                            break
                        elif restriction == 'vegan' and 'vegan' not in meal['tags']:
                            include_meal = False
                            break
                        elif restriction == 'gluten_free' and 'gluten-free' not in meal['tags']:
                            # Check if meal contains gluten ingredients
                            gluten_ingredients = ['pasta', 'bread', 'oats']
                            if any(ing in ' '.join(meal['ingredients']).lower() for ing in gluten_ingredients):
                                include_meal = False
                                break
                    
                    if include_meal:
                        filtered_meals[meal_type].append(meal)
            
            meal_ideas = filtered_meals
        
        return meal_ideas
    
    def track_daily_nutrition(self, user_id: int, meals_consumed: List[Dict]) -> Dict:
        """Track nutrition for consumed meals"""
        daily_totals = {
            'calories': 0,
            'protein': 0,
            'carbs': 0,
            'fat': 0,
            'fiber': 0
        }
        
        meal_breakdown = {}
        
        for meal in meals_consumed:
            meal_name = meal['meal_name']
            foods = meal.get('foods', [])
            
            meal_nutrition = {
                'calories': 0,
                'protein': 0,
                'carbs': 0,
                'fat': 0
            }
            
            for food in foods:
                # Add food nutrition to meal and daily totals
                for nutrient in meal_nutrition:
                    value = food.get(nutrient, 0)
                    meal_nutrition[nutrient] += value
                    daily_totals[nutrient] += value
            
            meal_breakdown[meal_name] = meal_nutrition
        
        return {
            'daily_totals': {k: round(v, 1) for k, v in daily_totals.items()},
            'meal_breakdown': {k: {n: round(v, 1) for n, v in meal.items()} for k, meal in meal_breakdown.items()},
            'tracking_date': str(datetime.now().date())
        }
    
    def get_nutrition_recommendations(self, current_nutrition: Dict, target_nutrition: Dict) -> List[str]:
        """Provide nutrition recommendations based on current vs target intake"""
        recommendations = []
        
        # Check calories
        calorie_diff = current_nutrition['calories'] - target_nutrition['daily_calories']
        if calorie_diff > 200:
            recommendations.append(f"You're {calorie_diff:.0f} calories over your daily target. Consider smaller portions or lower-calorie foods.")
        elif calorie_diff < -200:
            recommendations.append(f"You're {abs(calorie_diff):.0f} calories under your daily target. Add a healthy snack or increase portion sizes.")
        
        # Check protein
        protein_diff = current_nutrition['protein'] - target_nutrition['protein_grams']
        if protein_diff < -10:
            recommendations.append(f"You need {abs(protein_diff):.0f}g more protein today. Consider adding Greek yogurt, eggs, or lean meat.")
        elif protein_diff > 20:
            recommendations.append("Your protein intake is quite high today. This is generally fine, but ensure you're getting adequate carbs and fats too.")
        
        # Check carbs
        carb_diff = current_nutrition['carbs'] - target_nutrition['carbs_grams']
        if carb_diff < -20:
            recommendations.append(f"You're low on carbohydrates by {abs(carb_diff):.0f}g. Add some fruit, whole grains, or vegetables.")
        
        # Check fat
        fat_diff = current_nutrition['fat'] - target_nutrition['fat_grams']
        if fat_diff < -10:
            recommendations.append(f"You need {abs(fat_diff):.0f}g more healthy fats. Consider adding nuts, avocado, or olive oil.")
        
        if not recommendations:
            recommendations.append("Great job! Your nutrition is well-balanced for today.")
        
        return recommendations
    
    def generate_hydration_plan(self, user, health, activity_level: str = None) -> Dict:
        """Generate personalized hydration recommendations"""
        base_water_ml = health.weight * 35  # 35ml per kg body weight
        
        # Adjust for activity
        activity_multipliers = {
            'low': 1.0,
            'moderate': 1.2,
            'high': 1.5,
            'intense': 1.8
        }
        
        if activity_level:
            multiplier = activity_multipliers.get(activity_level, 1.0)
            daily_water_ml = base_water_ml * multiplier
        else:
            daily_water_ml = base_water_ml
        
        daily_water_liters = daily_water_ml / 1000
        
        # Create hourly drinking schedule
        waking_hours = 16  # Assume 16 waking hours
        ml_per_hour = daily_water_ml / waking_hours
        
        hourly_schedule = []
        for hour in range(7, 23):  # 7 AM to 11 PM
            if hour in [7, 12, 18]:  # Meal times - drink more
                amount = ml_per_hour * 1.5
            else:
                amount = ml_per_hour * 0.8
            
            hourly_schedule.append({
                'time': f"{hour:02d}:00",
                'amount_ml': int(amount),
                'note': 'With meal' if hour in [7, 12, 18] else 'Between meals'
            })
        
        return {
            'daily_target_liters': round(daily_water_liters, 1),
            'daily_target_ml': int(daily_water_ml),
            'hourly_schedule': hourly_schedule,
            'hydration_tips': [
                "Start your day with a glass of water",
                "Keep a water bottle with you throughout the day",
                "Drink water before, during, and after workouts",
                "Monitor urine color - pale yellow indicates good hydration",
                "Eat water-rich foods like fruits and vegetables"
            ],
            'signs_of_dehydration': [
                "Dark yellow urine",
                "Feeling thirsty",
                "Dry mouth or lips",
                "Headache",
                "Fatigue or dizziness"
            ]
        }