# services/workout_generator_service.py
from typing import Dict, List, Any
import random
from datetime import datetime, timedelta

class WorkoutGeneratorService:
    def __init__(self):
        # Exercise database with categories and difficulty levels
        self.exercises_db = {
            'strength': {
                'beginner': [
                    {'name': 'pushup', 'sets': 3, 'reps': '8-12', 'rest': 60},
                    {'name': 'squat', 'sets': 3, 'reps': '12-15', 'rest': 60},
                    {'name': 'plank', 'sets': 3, 'reps': '30sec', 'rest': 30},
                    {'name': 'glute_bridge', 'sets': 3, 'reps': '12-15', 'rest': 45},
                    {'name': 'wall_sit', 'sets': 3, 'reps': '30sec', 'rest': 45},
                    {'name': 'modified_burpee', 'sets': 2, 'reps': '8-10', 'rest': 90}
                ],
                'intermediate': [
                    {'name': 'pushup', 'sets': 4, 'reps': '12-15', 'rest': 45},
                    {'name': 'squat', 'sets': 4, 'reps': '15-20', 'rest': 60},
                    {'name': 'plank', 'sets': 3, 'reps': '45sec', 'rest': 30},
                    {'name': 'lunges', 'sets': 3, 'reps': '12/leg', 'rest': 60},
                    {'name': 'mountain_climber', 'sets': 3, 'reps': '20/leg', 'rest': 45},
                    {'name': 'burpee', 'sets': 3, 'reps': '8-12', 'rest': 90},
                    {'name': 'pike_pushup', 'sets': 3, 'reps': '8-10', 'rest': 60}
                ],
                'advanced': [
                    {'name': 'diamond_pushup', 'sets': 4, 'reps': '10-15', 'rest': 45},
                    {'name': 'pistol_squat', 'sets': 3, 'reps': '5-8/leg', 'rest': 90},
                    {'name': 'plank', 'sets': 4, 'reps': '60sec', 'rest': 30},
                    {'name': 'single_leg_deadlift', 'sets': 3, 'reps': '10/leg', 'rest': 60},
                    {'name': 'handstand_pushup', 'sets': 3, 'reps': '5-8', 'rest': 90},
                    {'name': 'burpee_box_jump', 'sets': 4, 'reps': '8-10', 'rest': 120}
                ]
            },
            'cardio': {
                'beginner': [
                    {'name': 'jumping_jack', 'sets': 3, 'reps': '30sec', 'rest': 30},
                    {'name': 'high_knees', 'sets': 3, 'reps': '20sec', 'rest': 40},
                    {'name': 'butt_kicks', 'sets': 3, 'reps': '20sec', 'rest': 40},
                    {'name': 'step_ups', 'sets': 3, 'reps': '10/leg', 'rest': 45}
                ],
                'intermediate': [
                    {'name': 'jumping_jack', 'sets': 4, 'reps': '45sec', 'rest': 15},
                    {'name': 'high_knees', 'sets': 4, 'reps': '30sec', 'rest': 30},
                    {'name': 'burpee', 'sets': 3, 'reps': '8-10', 'rest': 60},
                    {'name': 'mountain_climber', 'sets': 4, 'reps': '30sec', 'rest': 30}
                ],
                'advanced': [
                    {'name': 'burpee', 'sets': 5, 'reps': '12-15', 'rest': 45},
                    {'name': 'mountain_climber', 'sets': 4, 'reps': '45sec', 'rest': 15},
                    {'name': 'jump_squat', 'sets': 4, 'reps': '15-20', 'rest': 45},
                    {'name': 'tuck_jump', 'sets': 3, 'reps': '10-12', 'rest': 60}
                ]
            },
            'flexibility': {
                'beginner': [
                    {'name': 'cat_cow', 'sets': 2, 'reps': '10', 'rest': 15},
                    {'name': 'child_pose', 'sets': 2, 'reps': '30sec', 'rest': 15},
                    {'name': 'hip_circles', 'sets': 2, 'reps': '10/direction', 'rest': 15},
                    {'name': 'shoulder_rolls', 'sets': 2, 'reps': '10/direction', 'rest': 15}
                ],
                'intermediate': [
                    {'name': 'downward_dog', 'sets': 3, 'reps': '30sec', 'rest': 15},
                    {'name': 'cobra_stretch', 'sets': 3, 'reps': '20sec', 'rest': 15},
                    {'name': 'pigeon_pose', 'sets': 2, 'reps': '30sec/side', 'rest': 15},
                    {'name': 'spinal_twist', 'sets': 2, 'reps': '30sec/side', 'rest': 15}
                ],
                'advanced': [
                    {'name': 'warrior_III', 'sets': 2, 'reps': '30sec/side', 'rest': 15},
                    {'name': 'king_pigeon', 'sets': 2, 'reps': '45sec/side', 'rest': 20},
                    {'name': 'full_wheel', 'sets': 3, 'reps': '30sec', 'rest': 30},
                    {'name': 'side_crow', 'sets': 2, 'reps': '15sec/side', 'rest': 45}
                ]
            }
        }
        
        # Injury modifications
        self.injury_modifications = {
            'knee': {
                'avoid': ['squat', 'lunges', 'jump_squat', 'burpee'],
                'modify': {
                    'squat': 'wall_sit',
                    'lunges': 'glute_bridge',
                    'jump_squat': 'squat'
                }
            },
            'back': {
                'avoid': ['burpee', 'mountain_climber', 'full_wheel'],
                'modify': {
                    'burpee': 'modified_burpee',
                    'mountain_climber': 'high_knees'
                }
            },
            'shoulder': {
                'avoid': ['pushup', 'handstand_pushup', 'pike_pushup'],
                'modify': {
                    'pushup': 'wall_pushup',
                    'handstand_pushup': 'pike_pushup',
                    'pike_pushup': 'pushup'
                }
            },
            'wrist': {
                'avoid': ['plank', 'pushup', 'burpee'],
                'modify': {
                    'plank': 'wall_sit',
                    'pushup': 'wall_pushup',
                    'burpee': 'squat'
                }
            }
        }
    
    def generate_personalized_plan(self, user, health, duration_weeks: int = 4) -> Dict:
        """Generate a complete personalized workout plan"""
        try:
            # Determine user's fitness level
            fitness_level = self._determine_fitness_level(user, health)
            
            # Get user's goals and constraints
            goals = health.fitness_goal.lower()
            injuries = self._parse_injuries(health.injuries)
            
            # Generate weekly schedule
            weekly_schedule = self._create_weekly_schedule(goals, fitness_level)
            
            # Generate detailed workout plan
            workout_plan = {
                'user_id': user.id,
                'plan_name': f"Personalized {goals.title()} Plan",
                'duration_weeks': duration_weeks,
                'fitness_level': fitness_level,
                'goals': goals,
                'schedule_overview': {
                    'workout_days_per_week': len([day for day in weekly_schedule.values() if day['type'] != 'rest']),
                    'rest_days_per_week': len([day for day in weekly_schedule.values() if day['type'] == 'rest'])
                },
                'weekly_schedule': weekly_schedule,
                'detailed_workouts': {},
                'progression_plan': self._create_progression_plan(duration_weeks, fitness_level),
                'tips_and_guidance': self._generate_tips(goals, fitness_level, injuries)
            }
            
            # Generate detailed workouts for each workout day
            for day, schedule in weekly_schedule.items():
                if schedule['type'] != 'rest':
                    workout_plan['detailed_workouts'][day] = self._create_detailed_workout(
                        schedule, fitness_level, injuries
                    )
            
            return workout_plan
        
        except Exception as e:
            return {'error': f'Failed to generate workout plan: {str(e)}'}
    
    def _determine_fitness_level(self, user, health) -> str:
        """Determine user's fitness level based on profile"""
        age = user.age
        activity_level = health.activity_level.lower()
        bmi = health.calculate_bmi()
        
        # Simple scoring system
        score = 0
        
        # Age factor
        if age < 25:
            score += 2
        elif age < 40:
            score += 1
        elif age >= 55:
            score -= 1
        
        # Activity level factor
        activity_scores = {
            'sedentary': -1,
            'light': 0,
            'moderate': 1,
            'active': 2,
            'very_active': 3
        }
        score += activity_scores.get(activity_level, 0)
        
        # BMI factor
        if 18.5 <= bmi <= 24.9:
            score += 1
        elif bmi > 30:
            score -= 1
        
        # Determine level
        if score >= 3:
            return 'advanced'
        elif score >= 1:
            return 'intermediate'
        else:
            return 'beginner'
    
    def _parse_injuries(self, injuries_text: str) -> List[str]:
        """Parse injury text and return list of injury types"""
        if not injuries_text:
            return []
        
        injuries = []
        text = injuries_text.lower()
        
        if any(word in text for word in ['knee', 'acl', 'meniscus']):
            injuries.append('knee')
        if any(word in text for word in ['back', 'spine', 'lumbar', 'disc']):
            injuries.append('back')
        if any(word in text for word in ['shoulder', 'rotator', 'cuff']):
            injuries.append('shoulder')
        if any(word in text for word in ['wrist', 'carpal', 'hand']):
            injuries.append('wrist')
        
        return injuries
    
    def _create_weekly_schedule(self, goals: str, fitness_level: str) -> Dict:
        """Create a weekly workout schedule based on goals"""
        if goals in ['weight_loss', 'endurance']:
            if fitness_level == 'beginner':
                return {
                    'monday': {'type': 'cardio', 'focus': 'full_body', 'duration': 20},
                    'tuesday': {'type': 'strength', 'focus': 'upper_body', 'duration': 25},
                    'wednesday': {'type': 'rest'},
                    'thursday': {'type': 'cardio', 'focus': 'full_body', 'duration': 20},
                    'friday': {'type': 'strength', 'focus': 'lower_body', 'duration': 25},
                    'saturday': {'type': 'flexibility', 'focus': 'full_body', 'duration': 15},
                    'sunday': {'type': 'rest'}
                }
            else:
                return {
                    'monday': {'type': 'cardio', 'focus': 'hiit', 'duration': 30},
                    'tuesday': {'type': 'strength', 'focus': 'upper_body', 'duration': 35},
                    'wednesday': {'type': 'cardio', 'focus': 'steady_state', 'duration': 25},
                    'thursday': {'type': 'strength', 'focus': 'lower_body', 'duration': 35},
                    'friday': {'type': 'cardio', 'focus': 'hiit', 'duration': 30},
                    'saturday': {'type': 'flexibility', 'focus': 'full_body', 'duration': 20},
                    'sunday': {'type': 'rest'}
                }
        
        elif goals == 'muscle_gain':
            return {
                'monday': {'type': 'strength', 'focus': 'push', 'duration': 45},
                'tuesday': {'type': 'strength', 'focus': 'pull', 'duration': 45},
                'wednesday': {'type': 'cardio', 'focus': 'low_intensity', 'duration': 20},
                'thursday': {'type': 'strength', 'focus': 'legs', 'duration': 45},
                'friday': {'type': 'strength', 'focus': 'upper_body', 'duration': 40},
                'saturday': {'type': 'flexibility', 'focus': 'full_body', 'duration': 20},
                'sunday': {'type': 'rest'}
            }
        
        else:  # general fitness
            return {
                'monday': {'type': 'strength', 'focus': 'full_body', 'duration': 30},
                'tuesday': {'type': 'cardio', 'focus': 'moderate', 'duration': 25},
                'wednesday': {'type': 'flexibility', 'focus': 'full_body', 'duration': 15},
                'thursday': {'type': 'strength', 'focus': 'full_body', 'duration': 30},
                'friday': {'type': 'rest'},
                'saturday': {'type': 'cardio', 'focus': 'fun', 'duration': 30},
                'sunday': {'type': 'rest'}
            }
    
    def _create_detailed_workout(self, schedule: Dict, fitness_level: str, injuries: List[str]) -> Dict:
        """Create detailed workout with specific exercises"""
        workout_type = schedule['type']
        focus = schedule['focus']
        duration = schedule['duration']
        
        # Get base exercises
        if workout_type == 'strength':
            exercises = self._get_strength_exercises(focus, fitness_level)
        elif workout_type == 'cardio':
            exercises = self._get_cardio_exercises(focus, fitness_level)
        else:  # flexibility
            exercises = self._get_flexibility_exercises(fitness_level)
        
        # Apply injury modifications
        exercises = self._apply_injury_modifications(exercises, injuries)
        
        # Calculate warm-up and cool-down
        warmup_duration = max(5, duration // 6)
        cooldown_duration = max(3, duration // 10)
        main_duration = duration - warmup_duration - cooldown_duration
        
        return {
            'type': workout_type,
            'focus': focus,
            'total_duration_minutes': duration,
            'structure': {
                'warmup': {
                    'duration_minutes': warmup_duration,
                    'exercises': self._get_warmup_exercises()
                },
                'main_workout': {
                    'duration_minutes': main_duration,
                    'exercises': exercises
                },
                'cooldown': {
                    'duration_minutes': cooldown_duration,
                    'exercises': self._get_cooldown_exercises()
                }
            },
            'equipment_needed': ['none'],  # Bodyweight exercises
            'estimated_calories': self._estimate_workout_calories(duration, workout_type, fitness_level)
        }
    
    def _get_strength_exercises(self, focus: str, fitness_level: str) -> List[Dict]:
        """Get strength exercises based on focus area"""
        all_exercises = self.exercises_db['strength'][fitness_level]
        
        if focus == 'upper_body':
            upper_exercises = [e for e in all_exercises if any(muscle in e['name'] for muscle in ['pushup', 'plank', 'pike'])]
            return random.sample(upper_exercises, min(4, len(upper_exercises)))
        elif focus == 'lower_body':
            lower_exercises = [e for e in all_exercises if any(muscle in e['name'] for muscle in ['squat', 'lunge', 'glute', 'deadlift'])]
            return random.sample(lower_exercises, min(4, len(lower_exercises)))
        else:  # full_body or other
            return random.sample(all_exercises, min(5, len(all_exercises)))
    
    def _get_cardio_exercises(self, focus: str, fitness_level: str) -> List[Dict]:
        """Get cardio exercises based on focus"""
        cardio_exercises = self.exercises_db['cardio'][fitness_level]
        
        if focus == 'hiit':
            # High intensity intervals
            return [
                {**ex, 'style': 'HIIT', 'work_rest_ratio': '30sec on, 30sec rest'}
                for ex in cardio_exercises
            ]
        else:
            return cardio_exercises
    
    def _get_flexibility_exercises(self, fitness_level: str) -> List[Dict]:
        """Get flexibility exercises"""
        return self.exercises_db['flexibility'][fitness_level]
    
    def _apply_injury_modifications(self, exercises: List[Dict], injuries: List[str]) -> List[Dict]:
        """Modify exercises based on user injuries"""
        if not injuries:
            return exercises
        
        modified_exercises = []
        
        for exercise in exercises:
            exercise_name = exercise['name']
            should_avoid = False
            
            # Check if exercise should be avoided
            for injury in injuries:
                if injury in self.injury_modifications:
                    if exercise_name in self.injury_modifications[injury]['avoid']:
                        should_avoid = True
                        break
            
            if should_avoid:
                # Try to find a replacement
                replacement_found = False
                for injury in injuries:
                    if injury in self.injury_modifications:
                        if exercise_name in self.injury_modifications[injury]['modify']:
                            # Replace with modified version
                            new_name = self.injury_modifications[injury]['modify'][exercise_name]
                            modified_exercise = exercise.copy()
                            modified_exercise['name'] = new_name
                            modified_exercise['modification'] = f"Modified for {injury} injury"
                            modified_exercises.append(modified_exercise)
                            replacement_found = True
                            break
                
                if not replacement_found:
                    # Skip this exercise
                    continue
            else:
                modified_exercises.append(exercise)
        
        return modified_exercises
    
    def _get_warmup_exercises(self) -> List[Dict]:
        """Get standard warm-up exercises"""
        return [
            {'name': 'arm_circles', 'duration': '30sec', 'description': 'Small to large circles'},
            {'name': 'leg_swings', 'duration': '20sec/leg', 'description': 'Forward and back'},
            {'name': 'hip_circles', 'duration': '30sec', 'description': 'Both directions'},
            {'name': 'light_jog_in_place', 'duration': '60sec', 'description': 'Gradual intensity increase'}
        ]
    
    def _get_cooldown_exercises(self) -> List[Dict]:
        """Get standard cool-down exercises"""
        return [
            {'name': 'deep_breathing', 'duration': '60sec', 'description': 'Slow, controlled breaths'},
            {'name': 'forward_fold', 'duration': '30sec', 'description': 'Gentle hamstring stretch'},
            {'name': 'quad_stretch', 'duration': '30sec/leg', 'description': 'Standing or lying'},
            {'name': 'shoulder_stretch', 'duration': '30sec/arm', 'description': 'Cross-body stretch'}
        ]
    
    def _create_progression_plan(self, duration_weeks: int, fitness_level: str) -> Dict:
        """Create a progression plan for the workout program"""
        progression = {
            'week_1': {
                'intensity': 'Base level',
                'modifications': 'Focus on form and technique',
                'reps_modifier': 1.0,
                'sets_modifier': 1.0
            },
            'week_2': {
                'intensity': 'Slight increase',
                'modifications': 'Add 2-3 reps per exercise or 5-10 seconds for time-based',
                'reps_modifier': 1.1,
                'sets_modifier': 1.0
            }
        }
        
        # Add progression for remaining weeks
        for week in range(3, duration_weeks + 1):
            if week <= 4:
                progression[f'week_{week}'] = {
                    'intensity': 'Moderate increase',
                    'modifications': f'Increase reps by 10-15% from week 1',
                    'reps_modifier': 1.0 + (week - 1) * 0.1,
                    'sets_modifier': 1.0
                }
            elif week <= 6:
                progression[f'week_{week}'] = {
                    'intensity': 'Higher intensity',
                    'modifications': 'Add extra set or increase difficulty',
                    'reps_modifier': 1.0 + (week - 1) * 0.1,
                    'sets_modifier': 1.2
                }
            else:
                progression[f'week_{week}'] = {
                    'intensity': 'Peak intensity',
                    'modifications': 'Maximum challenge - consider advanced variations',
                    'reps_modifier': 1.0 + (week - 1) * 0.1,
                    'sets_modifier': 1.3
                }
        
        return progression
    
    def _generate_tips(self, goals: str, fitness_level: str, injuries: List[str]) -> Dict:
        """Generate personalized tips and guidance"""
        tips = {
            'general': [
                "Stay hydrated - drink water before, during, and after workouts",
                "Listen to your body - rest if you feel pain or extreme fatigue",
                "Consistency is key - it's better to do shorter workouts regularly than long ones occasionally",
                "Track your progress to stay motivated"
            ],
            'nutrition': [],
            'recovery': [
                "Aim for 7-9 hours of sleep per night for optimal recovery",
                "Include rest days in your schedule",
                "Consider light stretching or walking on rest days"
            ],
            'safety': []
        }
        
        # Goal-specific tips
        if goals == 'weight_loss':
            tips['nutrition'].extend([
                "Create a moderate caloric deficit (300-500 calories below maintenance)",
                "Focus on whole foods: lean proteins, vegetables, fruits, whole grains",
                "Eat protein with each meal to preserve muscle mass"
            ])
            tips['general'].append("Combine cardio with strength training for best results")
        
        elif goals == 'muscle_gain':
            tips['nutrition'].extend([
                "Eat in a slight caloric surplus (200-300 calories above maintenance)",
                "Consume 1.6-2.2g protein per kg body weight",
                "Don't skip carbs - they fuel your workouts"
            ])
            tips['general'].append("Progressive overload is crucial - gradually increase difficulty")
        
        elif goals == 'endurance':
            tips['nutrition'].extend([
                "Carbs are your friend for endurance training",
                "Stay well hydrated, especially during longer sessions",
                "Consider eating a small snack 30-60 minutes before workouts"
            ])
        
        # Fitness level specific tips
        if fitness_level == 'beginner':
            tips['safety'].extend([
                "Start slowly and focus on proper form before increasing intensity",
                "It's normal to feel sore - but sharp pain means stop",
                "Consider working with a trainer initially if possible"
            ])
        
        # Injury-specific tips
        if injuries:
            tips['safety'].extend([
                "Always warm up thoroughly before exercising",
                "Stop immediately if you feel pain in injured areas",
                "Consider consulting a physical therapist for exercise modifications"
            ])
            
            if 'knee' in injuries:
                tips['safety'].append("Avoid high-impact exercises and deep knee bends")
            if 'back' in injuries:
                tips['safety'].append("Focus on core strengthening and avoid twisting movements")
            if 'shoulder' in injuries:
                tips['safety'].append("Avoid overhead movements and listen to your shoulder")
        
        return tips
    
    def _estimate_workout_calories(self, duration_minutes: int, workout_type: str, fitness_level: str) -> int:
        """Estimate calories burned during workout"""
        # Base calories per minute by workout type (for average person)
        base_calories = {
            'strength': 6,
            'cardio': 8,
            'flexibility': 3
        }
        
        # Fitness level multiplier
        level_multiplier = {
            'beginner': 0.8,
            'intermediate': 1.0,
            'advanced': 1.2
        }
        
        base = base_calories.get(workout_type, 5)
        multiplier = level_multiplier.get(fitness_level, 1.0)
        
        return int(duration_minutes * base * multiplier)
    
    def generate_weekly_schedule_summary(self, user_id: int) -> Dict:
        """Generate a weekly schedule summary for quick reference"""
        # This would typically fetch from database, but for now return template
        return {
            'week_overview': {
                'total_workouts': 5,
                'total_duration_minutes': 140,
                'rest_days': 2,
                'estimated_weekly_calories': 850
            },
            'daily_schedule': {
                'monday': {'type': 'Strength', 'focus': 'Upper Body', 'duration': '30 min'},
                'tuesday': {'type': 'Cardio', 'focus': 'HIIT', 'duration': '25 min'},
                'wednesday': {'type': 'Rest', 'activity': 'Light stretching optional'},
                'thursday': {'type': 'Strength', 'focus': 'Lower Body', 'duration': '35 min'},
                'friday': {'type': 'Cardio', 'focus': 'Steady State', 'duration': '30 min'},
                'saturday': {'type': 'Flexibility', 'focus': 'Full Body', 'duration': '20 min'},
                'sunday': {'type': 'Rest', 'activity': 'Complete rest or light walk'}
            },
            'weekly_goals': {
                'strength_sessions': 2,
                'cardio_sessions': 2,
                'flexibility_sessions': 1,
                'target_calories': 850
            }
        }
    
    def get_exercise_alternatives(self, exercise_name: str, fitness_level: str) -> List[Dict]:
        """Get alternative exercises for a given exercise"""
        alternatives = {
            'pushup': [
                {'name': 'wall_pushup', 'difficulty': 'easier'},
                {'name': 'incline_pushup', 'difficulty': 'easier'},
                {'name': 'diamond_pushup', 'difficulty': 'harder'},
                {'name': 'pike_pushup', 'difficulty': 'harder'}
            ],
            'squat': [
                {'name': 'wall_sit', 'difficulty': 'easier'},
                {'name': 'chair_squat', 'difficulty': 'easier'},
                {'name': 'jump_squat', 'difficulty': 'harder'},
                {'name': 'pistol_squat', 'difficulty': 'harder'}
            ],
            'plank': [
                {'name': 'knee_plank', 'difficulty': 'easier'},
                {'name': 'wall_plank', 'difficulty': 'easier'},
                {'name': 'side_plank', 'difficulty': 'harder'},
                {'name': 'plank_up_down', 'difficulty': 'harder'}
            ]
        }
        
        return alternatives.get(exercise_name, [])
    
    def adjust_workout_difficulty(self, workout: Dict, adjustment: str) -> Dict:
        """Adjust workout difficulty (easier/harder)"""
        adjusted_workout = workout.copy()
        
        if adjustment == 'easier':
            # Reduce sets/reps by 20%
            for exercise in adjusted_workout['structure']['main_workout']['exercises']:
                if 'sets' in exercise:
                    exercise['sets'] = max(1, int(exercise['sets'] * 0.8))
                if 'reps' in exercise and isinstance(exercise['reps'], int):
                    exercise['reps'] = max(5, int(exercise['reps'] * 0.8))
        
        elif adjustment == 'harder':
            # Increase sets/reps by 20%
            for exercise in adjusted_workout['structure']['main_workout']['exercises']:
                if 'sets' in exercise:
                    exercise['sets'] = int(exercise['sets'] * 1.2)
                if 'reps' in exercise and isinstance(exercise['reps'], int):
                    exercise['reps'] = int(exercise['reps'] * 1.2)
        
        return adjusted_workout