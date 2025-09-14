# app.py - Complete Flask Fitness Tracker Application
from flask import Flask, request, jsonify, render_template_string
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
import cv2
import numpy as np
import mediapipe as mp
import base64
import math
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import json

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fitness_tracker.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'

# Initialize extensions
db = SQLAlchemy(app)
CORS(app)

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ============ DATABASE MODELS ============

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    health = db.relationship('UserHealth', backref='user', uselist=False, cascade='all, delete-orphan')
    workout_sessions = db.relationship('WorkoutSession', backref='user', lazy=True, cascade='all, delete-orphan')

class UserHealth(db.Model):
    __tablename__ = 'user_health'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    height = db.Column(db.Float, nullable=False)  # in cm
    weight = db.Column(db.Float, nullable=False)  # in kg
    blood_group = db.Column(db.String(5))
    injuries = db.Column(db.Text)
    fitness_goal = db.Column(db.String(50), nullable=False)
    activity_level = db.Column(db.String(20), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calculate_bmi(self):
        return self.weight / ((self.height / 100) ** 2)
    
    def calculate_bmr(self):
        if self.user.gender.lower() == 'male':
            return 88.362 + (13.397 * self.weight) + (4.799 * self.height) - (5.677 * self.user.age)
        else:
            return 447.593 + (9.247 * self.weight) + (3.098 * self.height) - (4.330 * self.user.age)

class WorkoutSession(db.Model):
    __tablename__ = 'workout_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exercise_type = db.Column(db.String(50), nullable=False)
    reps_completed = db.Column(db.Integer, default=0)
    accuracy_score = db.Column(db.Float, default=0.0)
    calories_burned = db.Column(db.Float, default=0.0)
    duration_minutes = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ============ POSE DETECTION SERVICE ============

@dataclass
class PoseKeypoints:
    nose: Tuple[float, float]
    left_shoulder: Tuple[float, float]
    right_shoulder: Tuple[float, float]
    left_elbow: Tuple[float, float]
    right_elbow: Tuple[float, float]
    left_wrist: Tuple[float, float]
    right_wrist: Tuple[float, float]
    left_hip: Tuple[float, float]
    right_hip: Tuple[float, float]
    left_knee: Tuple[float, float]
    right_knee: Tuple[float, float]
    left_ankle: Tuple[float, float]
    right_ankle: Tuple[float, float]

class PoseDetectionService:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        self.exercise_configs = {
            'pushup': {'key_angles': ['left_elbow', 'right_elbow'], 'min_angle': 70, 'max_angle': 160},
            'squat': {'key_angles': ['left_knee', 'right_knee'], 'min_angle': 70, 'max_angle': 160},
            'plank': {'key_angles': ['left_elbow', 'right_elbow'], 'min_angle': 160, 'max_angle': 180},
            'jumping_jack': {'key_angles': ['left_shoulder', 'right_shoulder'], 'min_angle': 20, 'max_angle': 160}
        }
    
    def analyze_exercise_video(self, video_path: str, exercise_type: str) -> Dict:
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return {'error': 'Could not open video file'}
            
            frames_analyzed = 0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            rep_count = 0
            current_state = 'up'
            angle_history = []
            form_feedback = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                result = self._process_frame(frame, exercise_type)
                
                if result['keypoints_detected']:
                    frames_analyzed += 1
                    
                    if result['primary_angle'] is not None:
                        angle_history.append(result['primary_angle'])
                        rep_count, current_state = self._count_reps(
                            result['primary_angle'], current_state, rep_count, exercise_type
                        )
                    
                    if result['form_feedback']:
                        form_feedback.extend(result['form_feedback'])
            
            cap.release()
            
            if frames_analyzed == 0:
                return {'error': 'No pose detected in video', 'rep_count': 0, 'accuracy_score': 0}
            
            accuracy_score = max(70, min(100, 100 - len(form_feedback) * 5))  # Simple accuracy calculation
            
            return {
                'rep_count': rep_count,
                'accuracy_score': round(accuracy_score, 2),
                'total_frames': total_frames,
                'frames_analyzed': frames_analyzed,
                'video_duration_seconds': round(total_frames / fps, 2) if fps > 0 else 0,
                'form_feedback': list(set(form_feedback))[:5],  # Top 5 unique feedback items
                'exercise_type': exercise_type,
                'calories_burned': round(rep_count * 0.5, 2)
            }
        
        except Exception as e:
            return {'error': f'Video analysis failed: {str(e)}'}
    
    def _process_frame(self, frame: np.ndarray, exercise_type: str) -> Dict:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(rgb_frame)
        
        if not results.pose_landmarks:
            return {
                'keypoints_detected': False,
                'primary_angle': None,
                'form_feedback': []
            }
        
        keypoints = self._extract_keypoints(results.pose_landmarks)
        angles = self._calculate_angles(keypoints, exercise_type)
        form_feedback = self._check_exercise_form(keypoints, angles, exercise_type)
        primary_angle = self._get_primary_angle(angles, exercise_type)
        
        return {
            'keypoints_detected': True,
            'primary_angle': primary_angle,
            'form_feedback': form_feedback
        }
    
    def _extract_keypoints(self, landmarks) -> PoseKeypoints:
        def get_landmark_coords(landmark_id):
            landmark = landmarks.landmark[landmark_id]
            return (landmark.x, landmark.y)
        
        return PoseKeypoints(
            nose=get_landmark_coords(self.mp_pose.PoseLandmark.NOSE),
            left_shoulder=get_landmark_coords(self.mp_pose.PoseLandmark.LEFT_SHOULDER),
            right_shoulder=get_landmark_coords(self.mp_pose.PoseLandmark.RIGHT_SHOULDER),
            left_elbow=get_landmark_coords(self.mp_pose.PoseLandmark.LEFT_ELBOW),
            right_elbow=get_landmark_coords(self.mp_pose.PoseLandmark.RIGHT_ELBOW),
            left_wrist=get_landmark_coords(self.mp_pose.PoseLandmark.LEFT_WRIST),
            right_wrist=get_landmark_coords(self.mp_pose.PoseLandmark.RIGHT_WRIST),
            left_hip=get_landmark_coords(self.mp_pose.PoseLandmark.LEFT_HIP),
            right_hip=get_landmark_coords(self.mp_pose.PoseLandmark.RIGHT_HIP),
            left_knee=get_landmark_coords(self.mp_pose.PoseLandmark.LEFT_KNEE),
            right_knee=get_landmark_coords(self.mp_pose.PoseLandmark.RIGHT_KNEE),
            left_ankle=get_landmark_coords(self.mp_pose.PoseLandmark.LEFT_ANKLE),
            right_ankle=get_landmark_coords(self.mp_pose.PoseLandmark.RIGHT_ANKLE)
        )
    
    def _calculate_angle(self, point1: Tuple[float, float], point2: Tuple[float, float], point3: Tuple[float, float]) -> float:
        vector1 = np.array(point1) - np.array(point2)
        vector2 = np.array(point3) - np.array(point2)
        
        cosine_angle = np.dot(vector1, vector2) / (np.linalg.norm(vector1) * np.linalg.norm(vector2))
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        
        return math.degrees(angle)
    
    def _calculate_angles(self, keypoints: PoseKeypoints, exercise_type: str) -> Dict[str, float]:
        angles = {}
        
        angles['left_elbow'] = self._calculate_angle(
            keypoints.left_shoulder, keypoints.left_elbow, keypoints.left_wrist
        )
        angles['right_elbow'] = self._calculate_angle(
            keypoints.right_shoulder, keypoints.right_elbow, keypoints.right_wrist
        )
        angles['left_knee'] = self._calculate_angle(
            keypoints.left_hip, keypoints.left_knee, keypoints.left_ankle
        )
        angles['right_knee'] = self._calculate_angle(
            keypoints.right_hip, keypoints.right_knee, keypoints.right_ankle
        )
        angles['left_shoulder'] = self._calculate_angle(
            keypoints.left_hip, keypoints.left_shoulder, keypoints.left_elbow
        )
        angles['right_shoulder'] = self._calculate_angle(
            keypoints.right_hip, keypoints.right_shoulder, keypoints.right_elbow
        )
        
        return angles
    
    def _get_primary_angle(self, angles: Dict[str, float], exercise_type: str) -> Optional[float]:
        config = self.exercise_configs.get(exercise_type, {})
        key_angles = config.get('key_angles', ['left_elbow'])
        
        relevant_angles = [angles.get(angle, 0) for angle in key_angles if angle in angles]
        
        if relevant_angles:
            return sum(relevant_angles) / len(relevant_angles)
        
        return None
    
    def _count_reps(self, current_angle: float, state: str, rep_count: int, exercise_type: str) -> Tuple[int, str]:
        config = self.exercise_configs.get(exercise_type, {})
        min_angle = config.get('min_angle', 70)
        max_angle = config.get('max_angle', 160)
        
        if exercise_type in ['pushup', 'squat']:
            if state == 'up' and current_angle < min_angle + 10:
                state = 'down'
            elif state == 'down' and current_angle > max_angle - 10:
                state = 'up'
                rep_count += 1
        
        return rep_count, state
    
    def _check_exercise_form(self, keypoints: PoseKeypoints, angles: Dict[str, float], exercise_type: str) -> List[str]:
        feedback = []
        
        if exercise_type == 'pushup':
            left_elbow = angles.get('left_elbow', 0)
            right_elbow = angles.get('right_elbow', 0)
            
            if abs(left_elbow - right_elbow) > 20:
                feedback.append("Keep both arms at the same angle")
            
            if min(left_elbow, right_elbow) > 120:
                feedback.append("Go deeper - bend your elbows more")
        
        elif exercise_type == 'squat':
            left_knee = angles.get('left_knee', 0)
            right_knee = angles.get('right_knee', 0)
            
            if min(left_knee, right_knee) > 120:
                feedback.append("Go deeper - bend your knees more")
        
        return feedback

# ============ WORKOUT GENERATOR SERVICE ============

class WorkoutGeneratorService:
    def __init__(self):
        self.exercises_db = {
            'strength': {
                'beginner': [
                    {'name': 'pushup', 'sets': 3, 'reps': '8-12', 'rest': 60},
                    {'name': 'squat', 'sets': 3, 'reps': '12-15', 'rest': 60},
                    {'name': 'plank', 'sets': 3, 'reps': '30sec', 'rest': 30}
                ],
                'intermediate': [
                    {'name': 'pushup', 'sets': 4, 'reps': '12-15', 'rest': 45},
                    {'name': 'squat', 'sets': 4, 'reps': '15-20', 'rest': 60},
                    {'name': 'plank', 'sets': 3, 'reps': '45sec', 'rest': 30},
                    {'name': 'lunges', 'sets': 3, 'reps': '12/leg', 'rest': 60}
                ],
                'advanced': [
                    {'name': 'diamond_pushup', 'sets': 4, 'reps': '10-15', 'rest': 45},
                    {'name': 'pistol_squat', 'sets': 3, 'reps': '5-8/leg', 'rest': 90},
                    {'name': 'plank', 'sets': 4, 'reps': '60sec', 'rest': 30}
                ]
            },
            'cardio': {
                'beginner': [
                    {'name': 'jumping_jack', 'sets': 3, 'reps': '30sec', 'rest': 30},
                    {'name': 'high_knees', 'sets': 3, 'reps': '20sec', 'rest': 40}
                ],
                'intermediate': [
                    {'name': 'jumping_jack', 'sets': 4, 'reps': '45sec', 'rest': 15},
                    {'name': 'burpee', 'sets': 3, 'reps': '8-10', 'rest': 60}
                ],
                'advanced': [
                    {'name': 'burpee', 'sets': 5, 'reps': '12-15', 'rest': 45},
                    {'name': 'jump_squat', 'sets': 4, 'reps': '15-20', 'rest': 45}
                ]
            }
        }
    
    def generate_personalized_plan(self, user, health, duration_weeks: int = 4) -> Dict:
        fitness_level = self._determine_fitness_level(user, health)
        goals = health.fitness_goal.lower()
        
        weekly_schedule = self._create_weekly_schedule(goals, fitness_level)
        
        return {
            'user_id': user.id,
            'plan_name': f"Personalized {goals.title()} Plan",
            'duration_weeks': duration_weeks,
            'fitness_level': fitness_level,
            'goals': goals,
            'weekly_schedule': weekly_schedule,
            'schedule_overview': {
                'workout_days_per_week': len([day for day in weekly_schedule.values() if day['type'] != 'rest']),
                'rest_days_per_week': len([day for day in weekly_schedule.values() if day['type'] == 'rest'])
            },
            'tips_and_guidance': {
                'general': [
                    "Stay hydrated throughout your workouts",
                    "Focus on proper form over speed",
                    "Listen to your body and rest when needed",
                    "Be consistent with your routine"
                ]
            }
        }
    
    def _determine_fitness_level(self, user, health) -> str:
        age = user.age
        activity_level = health.activity_level.lower()
        bmi = health.calculate_bmi()
        
        score = 0
        
        if age < 25:
            score += 2
        elif age < 40:
            score += 1
        elif age >= 55:
            score -= 1
        
        activity_scores = {
            'sedentary': -1,
            'light': 0,
            'moderate': 1,
            'active': 2,
            'very_active': 3
        }
        score += activity_scores.get(activity_level, 0)
        
        if 18.5 <= bmi <= 24.9:
            score += 1
        elif bmi > 30:
            score -= 1
        
        if score >= 3:
            return 'advanced'
        elif score >= 1:
            return 'intermediate'
        else:
            return 'beginner'
    
    def _create_weekly_schedule(self, goals: str, fitness_level: str) -> Dict:
        if goals in ['weight_loss', 'endurance']:
            return {
                'monday': {'type': 'cardio', 'focus': 'full_body', 'duration': 20},
                'tuesday': {'type': 'strength', 'focus': 'upper_body', 'duration': 25},
                'wednesday': {'type': 'rest'},
                'thursday': {'type': 'cardio', 'focus': 'full_body', 'duration': 20},
                'friday': {'type': 'strength', 'focus': 'lower_body', 'duration': 25},
                'saturday': {'type': 'rest'},
                'sunday': {'type': 'rest'}
            }
        elif goals == 'muscle_gain':
            return {
                'monday': {'type': 'strength', 'focus': 'push', 'duration': 45},
                'tuesday': {'type': 'strength', 'focus': 'pull', 'duration': 45},
                'wednesday': {'type': 'rest'},
                'thursday': {'type': 'strength', 'focus': 'legs', 'duration': 45},
                'friday': {'type': 'strength', 'focus': 'upper_body', 'duration': 40},
                'saturday': {'type': 'rest'},
                'sunday': {'type': 'rest'}
            }
        else:
            return {
                'monday': {'type': 'strength', 'focus': 'full_body', 'duration': 30},
                'tuesday': {'type': 'cardio', 'focus': 'moderate', 'duration': 25},
                'wednesday': {'type': 'rest'},
                'thursday': {'type': 'strength', 'focus': 'full_body', 'duration': 30},
                'friday': {'type': 'rest'},
                'saturday': {'type': 'cardio', 'focus': 'fun', 'duration': 30},
                'sunday': {'type': 'rest'}
            }

# Initialize services
pose_service = PoseDetectionService()
workout_service = WorkoutGeneratorService()

# ============ ROUTES ============

@app.route('/')
def index():
    # Return the HTML template inline to avoid file path issues
    html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Fitness Tracker</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: #333; line-height: 1.6; min-height: 100vh;
            }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            header {
                background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(10px);
                border-radius: 20px; padding: 30px; margin-bottom: 30px;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1); text-align: center;
            }
            h1 {
                color: #4a5568; font-size: 2.5rem; margin-bottom: 10px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                -webkit-background-clip: text; -webkit-text-fill-color: transparent;
            }
            .subtitle { color: #718096; font-size: 1.2rem; margin-bottom: 20px; }
            .main-nav { display: flex; justify-content: center; gap: 20px; flex-wrap: wrap; }
            .nav-btn {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white; border: none; padding: 12px 24px; border-radius: 25px;
                cursor: pointer; font-size: 1rem; font-weight: 600;
                transition: all 0.3s ease; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
            }
            .nav-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 25px rgba(102, 126, 234, 0.6); }
            .nav-btn.active { background: #4a5568; }
            .feature-grid {
                display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
                gap: 30px; margin-top: 40px;
            }
            .feature-card {
                background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(10px);
                border-radius: 20px; padding: 30px; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
                transition: all 0.3s ease;
            }
            .feature-card:hover { transform: translateY(-5px); }
            .feature-card h3 { color: #4a5568; font-size: 1.5rem; margin-bottom: 15px; }
            .feature-description { color: #718096; margin-bottom: 20px; }
            .form-group { margin-bottom: 20px; }
            .form-group label { display: block; margin-bottom: 5px; color: #4a5568; font-weight: 600; }
            .form-group input, .form-group select, .form-group textarea {
                width: 100%; padding: 12px; border: 2px solid #e2e8f0;
                border-radius: 10px; font-size: 1rem; transition: border-color 0.3s ease;
            }
            .form-group input:focus, .form-group select:focus, .form-group textarea:focus {
                outline: none; border-color: #667eea; box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
            }
            .action-btn {
                background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
                color: white; border: none; padding: 10px 20px; border-radius: 15px;
                cursor: pointer; font-size: 0.9rem; font-weight: 500; margin-right: 10px;
                transition: all 0.3s ease;
            }
            .action-btn:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(72, 187, 120, 0.4); }
            .file-upload {
                border: 2px dashed #cbd5e0; border-radius: 10px; padding: 20px;
                text-align: center; cursor: pointer; transition: all 0.3s ease;
            }
            .file-upload:hover { border-color: #667eea; background-color: rgba(102, 126, 234, 0.05); }
            .results-section { margin-top: 30px; display: none; }
            .result-card {
                background: white; padding: 20px; border-radius: 15px;
                margin-bottom: 15px; box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
            }
            .stat-grid {
                display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 15px; margin: 20px 0;
            }
            .stat-card {
                background: rgba(255, 255, 255, 0.9); padding: 15px;
                border-radius: 10px; text-align: center; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
            }
            .stat-value { font-size: 2rem; font-weight: bold; color: #667eea; }
            .stat-label { font-size: 0.9rem; color: #718096; margin-top: 5px; }
            .loading { display: none; text-align: center; color: #667eea; font-weight: 600; }
            .error-message { color: #e53e3e; background: rgba(229, 62, 62, 0.1); padding: 10px; border-radius: 8px; margin: 10px 0; }
            .success-message { color: #38a169; background: rgba(56, 161, 105, 0.1); padding: 10px; border-radius: 8px; margin: 10px 0; }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1>🏋️ AI Fitness Tracker</h1>
                <p class="subtitle">Your Personal AI-Powered Fitness Coach</p>
                <nav class="main-nav">
                    <button class="nav-btn active" onclick="showSection('video-analysis')">📹 Video Analysis</button>
                    <button class="nav-btn" onclick="showSection('workout-planner')">💪 Workout Planner</button>
                    <button class="nav-btn" onclick="showSection('nutrition-guide')">🥗 Nutrition Guide</button>
                    <button class="nav-btn" onclick="showSection('progress-tracker')">📊 Progress</button>
                </nav>
            </header>

            <!-- Video Analysis Section -->
            <div id="video-analysis" class="feature-grid">
                <div class="feature-card">
                    <h3>📹 Exercise Video Analysis</h3>
                    <p class="feature-description">Upload your workout videos for AI-powered form analysis and rep counting.</p>
                    
                    <div class="form-group">
                        <label>Exercise Type:</label>
                        <select id="exercise-type">
                            <option value="pushup">Push-ups</option>
                            <option value="squat">Squats</option>
                            <option value="plank">Plank Hold</option>
                            <option value="jumping_jack">Jumping Jacks</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <div class="file-upload" onclick="document.getElementById('video-file').click()">
                            <p id="upload-text">📹 Click to upload your workout video (MP4, AVI, MOV)</p>
                            <input type="file" id="video-file" accept="video/*" style="display: none;" onchange="handleFileSelect(event)">
                        </div>
                    </div>
                    
                    <button class="action-btn" onclick="analyzeVideo()">Analyze Video</button>
                    <div class="loading" id="analysis-loading">🔄 Analyzing your video... This may take a moment.</div>
                </div>
            </div>

            <!-- Results Section -->
            <div id="results-section" class="results-section">
                <div class="feature-card">
                    <h3>📊 Analysis Results</h3>
                    <div id="results-content"></div>
                </div>
            </div>

            <!-- Workout Planner Section -->
            <div id="workout-planner" class="feature-grid" style="display: none;">
                <div class="feature-card">
                    <h3>💪 Personal Information</h3>
                    <p class="feature-description">Tell us about yourself to create a personalized workout plan.</p>
                    
                    <div class="form-group">
                        <label>Name:</label>
                        <input type="text" id="user-name" placeholder="Enter your name">
                    </div>
                    <div class="form-group">
                        <label>Email:</label>
                        <input type="email" id="user-email" placeholder="Enter your email">
                    </div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                        <div class="form-group">
                            <label>Age:</label>
                            <input type="number" id="user-age" placeholder="25" min="16" max="100">
                        </div>
                        <div class="form-group">
                            <label>Gender:</label>
                            <select id="user-gender">
                                <option value="male">Male</option>
                                <option value="female">Female</option>
                                <option value="other">Other</option>
                            </select>
                        </div>
                    </div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                        <div class="form-group">
                            <label>Height (cm):</label>
                            <input type="number" id="user-height" placeholder="175" min="120" max="250">
                        </div>
                        <div class="form-group">
                            <label>Weight (kg):</label>
                            <input type="number" id="user-weight" placeholder="70" min="30" max="200">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Fitness Goal:</label>
                        <select id="fitness-goal">
                            <option value="weight_loss">Weight Loss</option>
                            <option value="muscle_gain">Muscle Gain</option>
                            <option value="endurance">Endurance</option>
                            <option value="general">General Fitness</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Activity Level:</label>
                        <select id="activity-level">
                            <option value="sedentary">Sedentary</option>
                            <option value="light">Light Activity</option>
                            <option value="moderate">Moderate Activity</option>
                            <option value="active">Active</option>
                            <option value="very_active">Very Active</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Injuries/Limitations:</label>
                        <textarea id="user-injuries" placeholder="Describe any injuries..." rows="3"></textarea>
                    </div>
                    <button class="action-btn" onclick="generateWorkoutPlan()">Generate Workout Plan</button>
                    <div class="loading" id="plan-loading">🔄 Generating your personalized plan...</div>
                </div>

                <div id="workout-plan-display" class="feature-card" style="display: none;">
                    <h3>📋 Your Personalized Plan</h3>
                    <div id="workout-plan-content"></div>
                </div>
            </div>

            <!-- Nutrition Guide Section -->
            <div id="nutrition-guide" class="feature-grid" style="display: none;">
                <div class="feature-card">
                    <h3>🥗 Nutrition Guide</h3>
                    <p class="feature-description">Get personalized nutrition advice based on your fitness goals.</p>
                    <div id="nutrition-content">
                        <p>Complete your profile in the Workout Planner section first to get personalized nutrition guidance.</p>
                    </div>
                </div>
            </div>

            <!-- Progress Tracker Section -->
            <div id="progress-tracker" class="feature-grid" style="display: none;">
                <div class="feature-card">
                    <h3>📊 Progress Tracker</h3>
                    <p class="feature-description">Track your workout progress and see your improvement over time.</p>
                    <div id="progress-content">
                        <p>Complete workouts and create a profile to see your progress here.</p>
                        <button class="action-btn" onclick="loadSampleProgress()">Load Sample Data</button>
                    </div>
                </div>
            </div>
        </div>

        <script>
            let currentUser = null;

            function showSection(sectionId) {
                const sections = ['video-analysis', 'workout-planner', 'nutrition-guide', 'progress-tracker'];
                
                // Hide all sections
                sections.forEach(id => {
                    const element = document.getElementById(id);
                    if (element) element.style.display = 'none';
                });
                
                // Remove active class from all nav buttons
                document.querySelectorAll('.nav-btn').forEach(btn => {
                    btn.classList.remove('active');
                });
                
                // Show selected section
                const targetSection = document.getElementById(sectionId);
                if (targetSection) {
                    targetSection.style.display = 'grid';
                }
                
                // Add active class to clicked button
                event.target.classList.add('active');
            }

            function handleFileSelect(event) {
                const file = event.target.files[0];
                if (file) {
                    const fileSize = (file.size / 1024 / 1024).toFixed(2); // Size in MB
                    document.getElementById('upload-text').innerHTML = `✅ Selected: ${file.name}<br><small>Size: ${fileSize} MB</small>`;
                }
            }

            async function analyzeVideo() {
                const fileInput = document.getElementById('video-file');
                const exerciseType = document.getElementById('exercise-type').value;
                
                if (!fileInput.files.length) {
                    showMessage('Please select a video file first', 'error');
                    return;
                }

                const formData = new FormData();
                formData.append('video', fileInput.files[0]);
                formData.append('exercise_type', exerciseType);

                // Show loading
                document.getElementById('analysis-loading').style.display = 'block';
                document.querySelector('#video-analysis .action-btn').disabled = true;

                try {
                    const response = await fetch('/api/analyze-video', {
                        method: 'POST',
                        body: formData
                    });

                    const result = await response.json();
                    
                    if (result.error) {
                        showMessage('Error: ' + result.error, 'error');
                        return;
                    }

                    displayResults(result);
                    showMessage('Video analysis completed successfully!', 'success');
                } catch (error) {
                    showMessage('Error analyzing video: ' + error.message, 'error');
                } finally {
                    document.getElementById('analysis-loading').style.display = 'none';
                    document.querySelector('#video-analysis .action-btn').disabled = false;
                }
            }

            function displayResults(results) {
                const resultsSection = document.getElementById('results-section');
                const resultsContent = document.getElementById('results-content');
                
                resultsContent.innerHTML = `
                    <div class="stat-grid">
                        <div class="stat-card">
                            <div class="stat-value">${results.rep_count}</div>
                            <div class="stat-label">Reps Detected</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${results.accuracy_score}%</div>
                            <div class="stat-label">Form Accuracy</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${results.calories_burned}</div>
                            <div class="stat-label">Calories Burned</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${results.video_duration_seconds}s</div>
                            <div class="stat-label">Video Duration</div>
                        </div>
                    </div>
                    <div class="result-card">
                        <h4>Form Feedback:</h4>
                        ${results.form_feedback && results.form_feedback.length > 0 ? 
                            '<ul>' + results.form_feedback.map(feedback => `<li>${feedback}</li>`).join('') + '</ul>' : 
                            '<p style="color: #38a169;">Good form detected! Keep up the excellent work.</p>'}
                    </div>
                    <div class="result-card">
                        <h4>Analysis Summary:</h4>
                        <p><strong>Exercise:</strong> ${results.exercise_type.charAt(0).toUpperCase() + results.exercise_type.slice(1).replace('_', ' ')}</p>
                        <p><strong>Frames Analyzed:</strong> ${results.frames_analyzed} / ${results.total_frames}</p>
                        <p><strong>Detection Rate:</strong> ${Math.round((results.frames_analyzed / results.total_frames) * 100)}%</p>
                    </div>
                `;
                
                resultsSection.style.display = 'block';
                resultsSection.scrollIntoView({ behavior: 'smooth' });
            }

            async function generateWorkoutPlan() {
                const userData = {
                    name: document.getElementById('user-name').value,
                    email: document.getElementById('user-email').value,
                    age: parseInt(document.getElementById('user-age').value),
                    gender: document.getElementById('user-gender').value,
                    height: parseFloat(document.getElementById('user-height').value),
                    weight: parseFloat(document.getElementById('user-weight').value),
                    fitness_goal: document.getElementById('fitness-goal').value,
                    activity_level: document.getElementById('activity-level').value,
                    injuries: document.getElementById('user-injuries').value
                };

                if (!userData.name || !userData.email || !userData.age || !userData.height || !userData.weight) {
                    showMessage('Please fill in all required fields', 'error');
                    return;
                }

                // Show loading
                document.getElementById('plan-loading').style.display = 'block';

                try {
                    const userResponse = await fetch('/api/users', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(userData)
                    });

                    const userResult = await userResponse.json();
                    if (userResult.error) {
                        if (userResult.error.includes('already exists')) {
                            showMessage('User already exists. Using existing profile.', 'success');
                            // Continue with existing user
                        } else {
                            showMessage('Error: ' + userResult.error, 'error');
                            return;
                        }
                    }

                    currentUser = { id: userResult.user_id, ...userData };

                    const planResponse = await fetch('/api/generate-workout', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            user_id: userResult.user_id,
                            duration_weeks: 4
                        })
                    });

                    const planResult = await planResponse.json();
                    if (planResult.error) {
                        showMessage('Error: ' + planResult.error, 'error');
                        return;
                    }

                    // Generate nutrition plan as well
                    const nutritionResponse = await fetch('/api/nutrition-plan', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({ user_id: userResult.user_id })
                    });

                    const nutritionResult = await nutritionResponse.json();
                    
                    // Display the workout plan
                    displayWorkoutPlan(planResult);
                    displayNutritionPlan(nutritionResult);
                    
                    showMessage('Workout and nutrition plans generated successfully!', 'success');
                    
                } catch (error) {
                    showMessage('Error: ' + error.message, 'error');
                } finally {
                    document.getElementById('plan-loading').style.display = 'none';
                }
            }

            function displayWorkoutPlan(plan) {
                const planDisplay = document.getElementById('workout-plan-display');
                const planContent = document.getElementById('workout-plan-content');
                
                let scheduleHtml = '<h4>Weekly Schedule:</h4><div class="stat-grid">';
                Object.entries(plan.weekly_schedule).forEach(([day, schedule]) => {
                    scheduleHtml += `
                        <div class="stat-card">
                            <div style="font-weight: bold; color: #667eea; margin-bottom: 8px;">${day.charAt(0).toUpperCase() + day.slice(1)}</div>
                            <div style="font-size: 0.9rem;">${schedule.type === 'rest' ? 'Rest Day' : schedule.type.charAt(0).toUpperCase() + schedule.type.slice(1)}</div>
                            ${schedule.duration ? `<div style="font-size: 0.8rem; color: #718096;">${schedule.duration} min</div>` : ''}
                        </div>
                    `;
                });
                scheduleHtml += '</div>';

                planContent.innerHTML = `
                    <div class="result-card">
                        <h4>Plan Overview:</h4>
                        <p><strong>Goal:</strong> ${plan.goals.replace('_', ' ').toUpperCase()}</p>
                        <p><strong>Fitness Level:</strong> ${plan.fitness_level.toUpperCase()}</p>
                        <p><strong>Duration:</strong> ${plan.duration_weeks} weeks</p>
                        <p><strong>Workouts per week:</strong> ${plan.schedule_overview.workout_days_per_week}</p>
                    </div>
                    <div class="result-card">
                        ${scheduleHtml}
                    </div>
                    <div class="result-card">
                        <h4>Tips for Success:</h4>
                        <ul>
                            ${plan.tips_and_guidance.general.map(tip => `<li>${tip}</li>`).join('')}
                        </ul>
                    </div>
                `;
                
                planDisplay.style.display = 'block';
            }

            function displayNutritionPlan(nutrition) {
                const nutritionContent = document.getElementById('nutrition-content');
                nutritionContent.innerHTML = `
                    <h4>Daily Nutrition Targets:</h4>
                    <div class="stat-grid">
                        <div class="stat-card">
                            <div class="stat-value">${nutrition.daily_targets.daily_calories}</div>
                            <div class="stat-label">Calories</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${nutrition.daily_targets.protein_grams}g</div>
                            <div class="stat-label">Protein</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${nutrition.daily_targets.carbs_grams}g</div>
                            <div class="stat-label">Carbs</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${nutrition.daily_targets.fat_grams}g</div>
                            <div class="stat-label">Fat</div>
                        </div>
                    </div>
                    <div class="result-card">
                        <h4>Nutrition Tips:</h4>
                        <ul>
                            ${nutrition.nutrition_tips.map(tip => `<li>${tip}</li>`).join('')}
                        </ul>
                    </div>
                    <div class="result-card">
                        <h4>Shopping List:</h4>
                        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px;">
                            ${Object.entries(nutrition.shopping_list).map(([category, items]) => `
                                <div>
                                    <h5 style="color: #667eea; margin-bottom: 10px;">${category.charAt(0).toUpperCase() + category.slice(1)}</h5>
                                    <ul style="list-style: none; padding: 0; font-size: 0.9rem;">
                                        ${items.map(item => `<li style="padding: 2px 0;">• ${item}</li>`).join('')}
                                    </ul>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `;
            }

            function loadSampleProgress() {
                const progressContent = document.getElementById('progress-content');
                progressContent.innerHTML = `
                    <h4>Sample Progress Data:</h4>
                    <div class="stat-grid">
                        <div class="stat-card">
                            <div class="stat-value">15</div>
                            <div class="stat-label">Total Sessions</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">287</div>
                            <div class="stat-label">Total Reps</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">143</div>
                            <div class="stat-label">Calories Burned</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">82%</div>
                            <div class="stat-label">Avg Accuracy</div>
                        </div>
                    </div>
                    <div class="result-card">
                        <h4>Recent Sessions:</h4>
                        <div style="display: grid; gap: 10px;">
                            <div style="padding: 10px; border-left: 4px solid #667eea; background: #f8f9fa;">
                                <strong>Push-ups</strong> - 20 reps, 85% accuracy (Today)
                            </div>
                            <div style="padding: 10px; border-left: 4px solid #48bb78; background: #f8f9fa;">
                                <strong>Squats</strong> - 25 reps, 90% accuracy (Yesterday)
                            </div>
                            <div style="padding: 10px; border-left: 4px solid #ed8936; background: #f8f9fa;">
                                <strong>Plank</strong> - 45 seconds, 78% accuracy (2 days ago)
                            </div>
                        </div>
                    </div>
                `;
            }

            function showMessage(message, type) {
                const messageDiv = document.createElement('div');
                messageDiv.className = type === 'error' ? 'error-message' : 'success-message';
                messageDiv.textContent = message;
                
                // Insert at the top of the current active section
                const activeSection = document.querySelector('.feature-grid:not([style*="display: none"])');
                if (activeSection) {
                    activeSection.insertBefore(messageDiv, activeSection.firstChild);
                    
                    // Remove message after 5 seconds
                    setTimeout(() => {
                        if (messageDiv.parentNode) {
                            messageDiv.parentNode.removeChild(messageDiv);
                        }
                    }, 5000);
                }
            }

            // Initialize the application
            document.addEventListener('DOMContentLoaded', function() {
                console.log('AI Fitness Tracker initialized');
                
                // Add form validation
                const numberInputs = document.querySelectorAll('input[type="number"]');
                numberInputs.forEach(input => {
                    input.addEventListener('input', function() {
                        if (this.value < 0) this.value = 0;
                    });
                });
            });
        </script>
    </body>
    </html>
    """
    return render_template_string(html_template)

@app.route('/api/analyze-video', methods=['POST'])
def analyze_video():
    try:
        if 'video' not in request.files:
            return jsonify({'error': 'No video file uploaded'}), 400
        
        video_file = request.files['video']
        exercise_type = request.form.get('exercise_type', 'pushup')
        
        if video_file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{video_file.filename}"
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        video_file.save(video_path)
        
        analysis_result = pose_service.analyze_exercise_video(video_path, exercise_type)
        
        # Clean up uploaded file
        try:
            os.remove(video_path)
        except:
            pass
        
        return jsonify(analysis_result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/users', methods=['POST'])
def create_user():
    try:
        data = request.json
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=data['email']).first()
        if existing_user:
            return jsonify({'message': 'User already exists', 'user_id': existing_user.id})
        
        user = User(
            name=data['name'],
            email=data['email'],
            age=data['age'],
            gender=data['gender']
        )
        
        db.session.add(user)
        db.session.commit()
        
        health = UserHealth(
            user_id=user.id,
            height=data['height'],
            weight=data['weight'],
            blood_group=data.get('blood_group'),
            injuries=data.get('injuries', ''),
            fitness_goal=data['fitness_goal'],
            activity_level=data['activity_level']
        )
        
        db.session.add(health)
        db.session.commit()
        
        return jsonify({'message': 'User created successfully', 'user_id': user.id})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate-workout', methods=['POST'])
def generate_workout():
    try:
        data = request.json
        user_id = data['user_id']
        duration_weeks = data.get('duration_weeks', 4)
        
        user = User.query.get(user_id)
        health = UserHealth.query.filter_by(user_id=user_id).first()
        
        if not user or not health:
            return jsonify({'error': 'User or health profile not found'}), 404
        
        workout_plan = workout_service.generate_personalized_plan(user, health, duration_weeks)
        
        return jsonify(workout_plan)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/nutrition-plan', methods=['POST'])
def generate_nutrition_plan():
    try:
        data = request.json
        user_id = data['user_id']
        
        user = User.query.get(user_id)
        health = UserHealth.query.filter_by(user_id=user_id).first()
        
        if not user or not health:
            return jsonify({'error': 'User or health profile not found'}), 404
        
        # Simple nutrition calculation
        bmr = health.calculate_bmr()
        activity_multipliers = {'sedentary': 1.2, 'light': 1.375, 'moderate': 1.55, 'active': 1.725, 'very_active': 1.9}
        tdee = bmr * activity_multipliers.get(health.activity_level, 1.55)
        
        if health.fitness_goal == 'weight_loss':
            daily_calories = int(tdee - 500)
        elif health.fitness_goal == 'muscle_gain':
            daily_calories = int(tdee + 300)
        else:
            daily_calories = int(tdee)
        
        protein_grams = int(daily_calories * 0.25 / 4)
        carbs_grams = int(daily_calories * 0.45 / 4)
        fat_grams = int(daily_calories * 0.30 / 9)
        
        nutrition_plan = {
            'user_id': user_id,
            'daily_targets': {
                'daily_calories': daily_calories,
                'protein_grams': protein_grams,
                'carbs_grams': carbs_grams,
                'fat_grams': fat_grams
            },
            'nutrition_tips': [
                "Eat protein with every meal to support muscle recovery",
                "Stay hydrated throughout the day - aim for 8-10 glasses of water",
                "Include plenty of vegetables and fruits for micronutrients",
                "Choose whole grains over processed foods for sustained energy",
                "Time your carbs around workouts for optimal performance"
            ],
            'shopping_list': {
                'proteins': ['Chicken Breast', 'Eggs', 'Greek Yogurt', 'Salmon', 'Lean Ground Turkey'],
                'carbohydrates': ['Brown Rice', 'Quinoa', 'Oatmeal', 'Sweet Potato', 'Whole Grain Bread'],
                'fats': ['Avocado', 'Olive Oil', 'Almonds', 'Walnuts', 'Chia Seeds'],
                'vegetables': ['Broccoli', 'Spinach', 'Bell Peppers', 'Carrots', 'Tomatoes']
            }
        }
        
        return jsonify(nutrition_plan)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/workout-session', methods=['POST'])
def log_workout_session():
    try:
        data = request.json
        
        session = WorkoutSession(
            user_id=data['user_id'],
            exercise_type=data['exercise_type'],
            reps_completed=data['reps_completed'],
            accuracy_score=data.get('accuracy_score', 0),
            calories_burned=data.get('calories_burned', 0),
            duration_minutes=data.get('duration_minutes', 0)
        )
        
        db.session.add(session)
        db.session.commit()
        
        return jsonify({'message': 'Workout session logged successfully'})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/users/<int:user_id>/progress', methods=['GET'])
def get_user_progress(user_id):
    try:
        sessions = WorkoutSession.query.filter_by(user_id=user_id).order_by(WorkoutSession.created_at.desc()).limit(30).all()
        
        total_sessions = len(sessions)
        total_reps = sum(s.reps_completed for s in sessions)
        avg_accuracy = sum(s.accuracy_score for s in sessions) / total_sessions if total_sessions > 0 else 0
        total_calories = sum(s.calories_burned for s in sessions)
        
        return jsonify({
            'total_sessions': total_sessions,
            'total_reps': total_reps,
            'avg_accuracy': round(avg_accuracy, 2),
            'total_calories': total_calories,
            'recent_sessions': [
                {
                    'date': s.created_at.strftime("%Y-%m-%d %H:%M"),
                    'exercise_type': s.exercise_type,
                    'reps_completed': s.reps_completed,
                    'accuracy_score': s.accuracy_score,
                    'calories_burned': s.calories_burned,
                    'duration_minutes': s.duration_minutes
                } for s in sessions[:10]
            ]
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user_profile(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        health = UserHealth.query.filter_by(user_id=user_id).first()
        
        return jsonify({
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'age': user.age,
                'gender': user.gender,
                'created_at': user.created_at.strftime("%Y-%m-%d")
            },
            'health': {
                'height': health.height,
                'weight': health.weight,
                'blood_group': health.blood_group,
                'injuries': health.injuries,
                'fitness_goal': health.fitness_goal,
                'activity_level': health.activity_level,
                'bmi': round(health.calculate_bmi(), 2),
                'bmr': round(health.calculate_bmr(), 2)
            } if health else None
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Initialize database
def create_tables():
    """Create database tables"""
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")

if __name__ == '__main__':
    # Create tables before starting the app
    create_tables()
    print("Starting AI Fitness Tracker...")
    print("Access the app at: http://localhost:5000")
    print("Ready to analyze your workouts and create personalized fitness plans!")
    app.run(debug=True, host='0.0.0.0', port=5000)