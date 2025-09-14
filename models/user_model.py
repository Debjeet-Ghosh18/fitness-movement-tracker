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