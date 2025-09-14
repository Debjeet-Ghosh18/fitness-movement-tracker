# services/pose_detection_service.py
import cv2
import numpy as np
import mediapipe as mp
import base64
from typing import Dict, List, Tuple
import math
from dataclasses import dataclass

@dataclass
class PoseKeypoints:
    """Structure to hold pose keypoints"""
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
        
        # Exercise-specific configurations
        self.exercise_configs = {
            'pushup': {
                'key_angles': ['left_elbow', 'right_elbow'],
                'min_angle': 70,
                'max_angle': 160,
                'body_alignment_check': True
            },
            'squat': {
                'key_angles': ['left_knee', 'right_knee'],
                'min_angle': 70,
                'max_angle': 160,
                'body_alignment_check': True
            },
            'plank': {
                'key_angles': ['left_elbow', 'right_elbow'],
                'min_angle': 160,
                'max_angle': 180,
                'body_alignment_check': True
            },
            'jumping_jack': {
                'key_angles': ['left_shoulder', 'right_shoulder'],
                'min_angle': 20,
                'max_angle': 160,
                'body_alignment_check': False
            }
        }
    
    def analyze_exercise_video(self, video_path: str, exercise_type: str) -> Dict:
        """Analyze entire video for exercise performance"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return {'error': 'Could not open video file'}
            
            frames_analyzed = 0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            rep_count = 0
            current_state = 'up'  # Track exercise state
            angle_history = []
            form_feedback = []
            frame_keypoints = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Process frame
                result = self._process_frame(frame, exercise_type)
                
                if result['keypoints_detected']:
                    frames_analyzed += 1
                    frame_keypoints.append(result)
                    
                    # Track angles for rep counting
                    if result['primary_angle'] is not None:
                        angle_history.append(result['primary_angle'])
                        
                        # Count reps based on angle changes
                        rep_count, current_state = self._count_reps(
                            result['primary_angle'], 
                            current_state, 
                            rep_count, 
                            exercise_type
                        )
                    
                    # Collect form feedback
                    if result['form_feedback']:
                        form_feedback.extend(result['form_feedback'])
            
            cap.release()
            
            # Calculate overall statistics
            if frames_analyzed == 0:
                return {
                    'error': 'No pose detected in video',
                    'rep_count': 0,
                    'accuracy_score': 0
                }
            
            # Calculate accuracy score
            accuracy_score = self._calculate_accuracy_score(frame_keypoints, exercise_type)
            
            # Generate summary feedback
            summary_feedback = self._generate_summary_feedback(form_feedback, exercise_type)
            
            return {
                'rep_count': rep_count,
                'accuracy_score': round(accuracy_score, 2),
                'total_frames': total_frames,
                'frames_analyzed': frames_analyzed,
                'video_duration_seconds': round(total_frames / fps, 2),
                'average_form_score': round(accuracy_score, 2),
                'form_feedback': summary_feedback,
                'exercise_type': exercise_type,
                'calories_burned': self._estimate_calories_burned(rep_count, exercise_type)
            }
        
        except Exception as e:
            return {'error': f'Video analysis failed: {str(e)}'}
    
    def analyze_frame(self, frame_data: str, exercise_type: str) -> Dict:
        """Analyze single frame for real-time feedback"""
        try:
            # Decode base64 image
            image_data = base64.b64decode(frame_data.split(',')[1])
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            return self._process_frame(frame, exercise_type)
        
        except Exception as e:
            return {'error': f'Frame analysis failed: {str(e)}'}
    
    def _process_frame(self, frame: np.ndarray, exercise_type: str) -> Dict:
        """Process single frame and extract pose information"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(rgb_frame)
        
        if not results.pose_landmarks:
            return {
                'keypoints_detected': False,
                'primary_angle': None,
                'form_feedback': [],
                'pose_landmarks': None
            }
        
        # Extract keypoints
        keypoints = self._extract_keypoints(results.pose_landmarks)
        
        # Calculate angles based on exercise type
        angles = self._calculate_angles(keypoints, exercise_type)
        
        # Check form
        form_feedback = self._check_exercise_form(keypoints, angles, exercise_type)
        
        # Get primary angle for rep counting
        primary_angle = self._get_primary_angle(angles, exercise_type)
        
        return {
            'keypoints_detected': True,
            'primary_angle': primary_angle,
            'all_angles': angles,
            'form_feedback': form_feedback,
            'pose_landmarks': results.pose_landmarks,
            'keypoints': keypoints
        }
    
    def _extract_keypoints(self, landmarks) -> PoseKeypoints:
        """Extract key body landmarks"""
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
    
    def _calculate_angle(self, point1: Tuple[float, float], 
                        point2: Tuple[float, float], 
                        point3: Tuple[float, float]) -> float:
        """Calculate angle between three points"""
        # Convert to vectors
        vector1 = np.array(point1) - np.array(point2)
        vector2 = np.array(point3) - np.array(point2)
        
        # Calculate angle
        cosine_angle = np.dot(vector1, vector2) / (np.linalg.norm(vector1) * np.linalg.norm(vector2))
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        
        return math.degrees(angle)
    
    def _calculate_angles(self, keypoints: PoseKeypoints, exercise_type: str) -> Dict[str, float]:
        """Calculate relevant angles for the exercise"""
        angles = {}
        
        # Left elbow angle
        angles['left_elbow'] = self._calculate_angle(
            keypoints.left_shoulder, keypoints.left_elbow, keypoints.left_wrist
        )
        
        # Right elbow angle
        angles['right_elbow'] = self._calculate_angle(
            keypoints.right_shoulder, keypoints.right_elbow, keypoints.right_wrist
        )
        
        # Left knee angle
        angles['left_knee'] = self._calculate_angle(
            keypoints.left_hip, keypoints.left_knee, keypoints.left_ankle
        )
        
        # Right knee angle
        angles['right_knee'] = self._calculate_angle(
            keypoints.right_hip, keypoints.right_knee, keypoints.right_ankle
        )
        
        # Shoulder angles (for jumping jacks)
        angles['left_shoulder'] = self._calculate_angle(
            keypoints.left_hip, keypoints.left_shoulder, keypoints.left_elbow
        )
        
        angles['right_shoulder'] = self._calculate_angle(
            keypoints.right_hip, keypoints.right_shoulder, keypoints.right_elbow
        )
        
        return angles
    
    def _get_primary_angle(self, angles: Dict[str, float], exercise_type: str) -> float:
        """Get the primary angle to track for rep counting"""
        config = self.exercise_configs.get(exercise_type, {})
        key_angles = config.get('key_angles', ['left_elbow'])
        
        # Return average of key angles
        relevant_angles = [angles.get(angle, 0) for angle in key_angles if angle in angles]
        
        if relevant_angles:
            return sum(relevant_angles) / len(relevant_angles)
        
        return None
    
    def _count_reps(self, current_angle: float, state: str, rep_count: int, exercise_type: str) -> Tuple[int, str]:
        """Count repetitions based on angle changes"""
        config = self.exercise_configs.get(exercise_type, {})
        min_angle = config.get('min_angle', 70)
        max_angle = config.get('max_angle', 160)
        
        if exercise_type in ['pushup', 'squat']:
            if state == 'up' and current_angle < min_angle + 10:
                state = 'down'
            elif state == 'down' and current_angle > max_angle - 10:
                state = 'up'
                rep_count += 1
        
        elif exercise_type == 'jumping_jack':
            if state == 'down' and current_angle > max_angle - 20:
                state = 'up'
                rep_count += 1
            elif state == 'up' and current_angle < min_angle + 20:
                state = 'down'
        
        return rep_count, state
    
    def _check_exercise_form(self, keypoints: PoseKeypoints, angles: Dict[str, float], exercise_type: str) -> List[str]:
        """Check exercise form and provide feedback"""
        feedback = []
        
        if exercise_type == 'pushup':
            feedback.extend(self._check_pushup_form(keypoints, angles))
        elif exercise_type == 'squat':
            feedback.extend(self._check_squat_form(keypoints, angles))
        elif exercise_type == 'plank':
            feedback.extend(self._check_plank_form(keypoints, angles))
        
        return feedback
    
    def _check_pushup_form(self, keypoints: PoseKeypoints, angles: Dict[str, float]) -> List[str]:
        """Check pushup form specifically"""
        feedback = []
        
        # Check elbow angles
        left_elbow = angles.get('left_elbow', 0)
        right_elbow = angles.get('right_elbow', 0)
        
        if abs(left_elbow - right_elbow) > 20:
            feedback.append("Keep both arms at the same angle")
        
        if min(left_elbow, right_elbow) > 120:
            feedback.append("Go deeper - bend your elbows more")
        
        # Check body alignment
        shoulder_hip_ankle_aligned = self._check_body_alignment(
            keypoints.left_shoulder, keypoints.left_hip, keypoints.left_ankle
        )
        
        if not shoulder_hip_ankle_aligned:
            feedback.append("Keep your body in a straight line")
        
        # Check hand position relative to shoulders
        if abs(keypoints.left_shoulder[0] - keypoints.left_wrist[0]) > 0.1:
            feedback.append("Position hands directly under shoulders")
        
        return feedback
    
    def _check_squat_form(self, keypoints: PoseKeypoints, angles: Dict[str, float]) -> List[str]:
        """Check squat form specifically"""
        feedback = []
        
        # Check knee angles
        left_knee = angles.get('left_knee', 0)
        right_knee = angles.get('right_knee', 0)
        
        if min(left_knee, right_knee) > 120:
            feedback.append("Go deeper - bend your knees more")
        
        # Check knee alignment (knees shouldn't cave inward)
        knee_distance = abs(keypoints.left_knee[0] - keypoints.right_knee[0])
        hip_distance = abs(keypoints.left_hip[0] - keypoints.right_hip[0])
        
        if knee_distance < hip_distance * 0.8:
            feedback.append("Don't let your knees cave inward")
        
        # Check torso upright
        if keypoints.nose[1] > keypoints.left_hip[1] + 0.1:
            feedback.append("Keep your chest up and torso more upright")
        
        return feedback
    
    def _check_plank_form(self, keypoints: PoseKeypoints, angles: Dict[str, float]) -> List[str]:
        """Check plank form specifically"""
        feedback = []
        
        # Check body alignment
        aligned = self._check_body_alignment(
            keypoints.left_shoulder, keypoints.left_hip, keypoints.left_ankle
        )
        
        if not aligned:
            feedback.append("Keep your body in a straight line")
        
        # Check if hips are too high
        if keypoints.left_hip[1] < keypoints.left_shoulder[1] - 0.05:
            feedback.append("Lower your hips")
        
        # Check if hips are sagging
        if keypoints.left_hip[1] > keypoints.left_ankle[1] - 0.05:
            feedback.append("Lift your hips up")
        
        # Check elbow position
        if abs(keypoints.left_shoulder[0] - keypoints.left_elbow[0]) > 0.05:
            feedback.append("Keep elbows directly under shoulders")
        
        return feedback
    
    def _check_body_alignment(self, point1: Tuple[float, float], 
                             point2: Tuple[float, float], 
                             point3: Tuple[float, float]) -> bool:
        """Check if three points are roughly in a straight line"""
        # Calculate the angle between the three points
        angle = self._calculate_angle(point1, point2, point3)
        
        # If angle is close to 180 degrees, points are aligned
        return abs(angle - 180) < 15
    
    def _calculate_accuracy_score(self, frame_data: List[Dict], exercise_type: str) -> float:
        """Calculate overall accuracy score for the exercise"""
        if not frame_data:
            return 0.0
        
        total_score = 0
        valid_frames = 0
        
        for frame in frame_data:
            if frame['keypoints_detected'] and frame['primary_angle'] is not None:
                # Score based on angle correctness
                angle_score = self._score_angle_correctness(frame['primary_angle'], exercise_type)
                
                # Score based on form feedback (fewer issues = higher score)
                form_score = max(0, 100 - len(frame['form_feedback']) * 10)
                
                # Combined score
                frame_score = (angle_score + form_score) / 2
                total_score += frame_score
                valid_frames += 1
        
        return total_score / valid_frames if valid_frames > 0 else 0.0
    
    def _score_angle_correctness(self, angle: float, exercise_type: str) -> float:
        """Score how correct the angle is for the exercise"""
        config = self.exercise_configs.get(exercise_type, {})
        min_angle = config.get('min_angle', 70)
        max_angle = config.get('max_angle', 160)
        
        # Score based on whether angle is in acceptable range
        if min_angle <= angle <= max_angle:
            return 100.0
        elif angle < min_angle:
            # Too much bend
            deviation = min_angle - angle
            return max(0, 100 - deviation * 2)
        else:
            # Not enough bend
            deviation = angle - max_angle
            return max(0, 100 - deviation * 1.5)
    
    def _generate_summary_feedback(self, all_feedback: List[str], exercise_type: str) -> List[str]:
        """Generate summary feedback from all frame feedback"""
        if not all_feedback:
            return ["Great form! Keep it up!"]
        
        # Count frequency of each feedback type
        feedback_counts = {}
        for feedback in all_feedback:
            feedback_counts[feedback] = feedback_counts.get(feedback, 0) + 1
        
        # Sort by frequency and return top issues
        sorted_feedback = sorted(feedback_counts.items(), key=lambda x: x[1], reverse=True)
        
        summary = []
        for feedback, count in sorted_feedback[:3]:  # Top 3 issues
            if count > len(all_feedback) * 0.2:  # If it occurs in >20% of frames
                summary.append(f"{feedback} (occurred {count} times)")
        
        if not summary:
            summary = ["Good form overall! Minor adjustments needed."]
        
        return summary
    
    def _estimate_calories_burned(self, rep_count: int, exercise_type: str) -> float:
        """Estimate calories burned based on exercise type and reps"""
        calories_per_rep = {
            'pushup': 0.5,
            'squat': 0.4,
            'plank': 0.3,  # per second, not rep
            'jumping_jack': 0.2
        }
        
        base_calories = calories_per_rep.get(exercise_type, 0.3)
        return round(rep_count * base_calories, 2)
    
    def get_exercise_instructions(self, exercise_type: str) -> Dict[str, str]:
        """Get instructions for proper exercise form"""
        instructions = {
            'pushup': {
                'setup': "Start in plank position with hands shoulder-width apart",
                'movement': "Lower body until chest nearly touches ground, then push back up",
                'key_points': [
                    "Keep body in straight line",
                    "Don't let hips sag or pike up",
                    "Lower until chest is 2-3 inches from ground",
                    "Push through palms, not fingertips"
                ]
            },
            'squat': {
                'setup': "Stand with feet shoulder-width apart, toes slightly out",
                'movement': "Lower by bending knees and hips, keeping chest up",
                'key_points': [
                    "Keep knees in line with toes",
                    "Don't let knees cave inward",
                    "Lower until thighs are parallel to ground",
                    "Keep chest up and core tight"
                ]
            },
            'plank': {
                'setup': "Start in push-up position, lower to forearms",
                'movement': "Hold position keeping body straight",
                'key_points': [
                    "Keep body in straight line from head to heels",
                    "Don't let hips sag or pike up",
                    "Keep elbows directly under shoulders",
                    "Engage core and breathe normally"
                ]
            },
            'jumping_jack': {
                'setup': "Stand with feet together, arms at sides",
                'movement': "Jump feet apart while raising arms overhead, then return",
                'key_points': [
                    "Land softly on balls of feet",
                    "Keep core engaged",
                    "Maintain steady rhythm",
                    "Keep arms straight but not locked"
                ]
            }
        }
        
        return instructions.get(exercise_type, {
            'setup': 'Exercise instructions not available',
            'movement': 'Please consult a fitness professional',
            'key_points': []
        })