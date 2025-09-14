# models/user_model.py
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)  # Male/Female/Other
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    health = db.relationship('UserHealth', backref='user', uselist=False)
    workout_sessions = db.relationship('WorkoutSession', backref='user', lazy=True)

class UserHealth(db.Model):
    __tablename__ = 'user_health'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    height = db.Column(db.Float, nullable=False)  # in cm
    weight = db.Column(db.Float, nullable=False)  # in kg
    blood_group = db.Column(db.String(5))  # A+, B-, O+, etc.
    injuries = db.Column(db.Text)  # Description of any injuries or limitations
    fitness_goal = db.Column(db.String(50), nullable=False)  # weight_loss, muscle_gain, endurance, etc.
    activity_level = db.Column(db.String(20), nullable=False)  # sedentary, light, moderate, active, very_active
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calculate_bmi(self):
        """Calculate Body Mass Index"""
        return self.weight / ((self.height / 100) ** 2)
    
    def calculate_bmr(self):
        """Calculate Basal Metabolic Rate using Harris-Benedict equation"""
        if self.user.gender.lower() == 'male':
            return 88.362 + (13.397 * self.weight) + (4.799 * self.height) - (5.677 * self.user.age)
        else:
            return 447.593 + (9.247 * self.weight) + (3.098 * self.height) - (4.330 * self.user.age)

class WorkoutSession(db.Model):
    __tablename__ = 'workout_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exercise_type = db.Column(db.String(50), nullable=False)  # pushup, squat, plank, etc.
    reps_completed = db.Column(db.Integer, default=0)
    accuracy_score = db.Column(db.Float, default=0.0)  # Percentage of correct form
    calories_burned = db.Column(db.Float, default=0.0)
    duration_minutes = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# models/exercise_model.py
class Exercise(db.Model):
    __tablename__ = 'exercises'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # strength, cardio, flexibility
    muscle_groups = db.Column(db.String(200))  # chest, legs, core, etc.
    difficulty_level = db.Column(db.String(20), nullable=False)  # beginner, intermediate, advanced
    calories_per_rep = db.Column(db.Float, default=0.5)  # Approximate calories burned per rep
    description = db.Column(db.Text)
    instructions = db.Column(db.Text)
    
    # Relationships
    sessions = db.relationship('ExerciseSession', backref='exercise', lazy=True)

class ExerciseSession(db.Model):
    __tablename__ = 'exercise_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    workout_session_id = db.Column(db.Integer, db.ForeignKey('workout_sessions.id'), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercises.id'), nullable=False)
    sets_completed = db.Column(db.Integer, default=1)
    reps_per_set = db.Column(db.Integer, default=0)
    weight_used = db.Column(db.Float, default=0.0)  # For weighted exercises
    rest_time_seconds = db.Column(db.Integer, default=60)
    form_feedback = db.Column(db.Text)  # AI feedback on exercise form

class WorkoutPlan(db.Model):
    __tablename__ = 'workout_plans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    duration_weeks = db.Column(db.Integer, default=4)
    difficulty_level = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    workout_days = db.relationship('WorkoutDay', backref='plan', lazy=True)

class WorkoutDay(db.Model):
    __tablename__ = 'workout_days'
    
    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('workout_plans.id'), nullable=False)
    day_number = db.Column(db.Integer, nullable=False)  # Day 1, 2, 3, etc.
    day_name = db.Column(db.String(50))  # "Push Day", "Leg Day", etc.
    exercises = db.Column(db.JSON)  # List of exercises with sets/reps
    rest_day = db.Column(db.Boolean, default=False)

class NutritionPlan(db.Model):
    __tablename__ = 'nutrition_plans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    daily_calories = db.Column(db.Integer, nullable=False)
    protein_grams = db.Column(db.Float, nullable=False)
    carbs_grams = db.Column(db.Float, nullable=False)
    fat_grams = db.Column(db.Float, nullable=False)
    meal_plan = db.Column(db.JSON)  # Detailed meal plan
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)