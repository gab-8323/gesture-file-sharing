import cv2
import mediapipe as mp
import numpy as np

class GestureRecognizer:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        self.mp_draw = mp.solutions.drawing_utils

    def detect_gesture(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Get landmarks
                landmarks = hand_landmarks.landmark
                
                # Finger tips and bases
                thumb_tip = landmarks[4]
                index_tip = landmarks[8]
                middle_tip = landmarks[12]
                ring_tip = landmarks[16]
                pinky_tip = landmarks[20]
                
                thumb_base = landmarks[2]
                index_base = landmarks[5]
                middle_base = landmarks[9]
                ring_base = landmarks[13]
                pinky_base = landmarks[17]
                
                # Check if fingers are extended (open palm) or curled (fist)
                fingers_extended = 0
                
                # Thumb
                if thumb_tip.x > thumb_base.x:
                    fingers_extended += 1
                
                # Index
                if index_tip.y < index_base.y:
                    fingers_extended += 1
                
                # Middle
                if middle_tip.y < middle_base.y:
                    fingers_extended += 1
                
                # Ring
                if ring_tip.y < ring_base.y:
                    fingers_extended += 1
                
                # Pinky
                if pinky_tip.y < pinky_base.y:
                    fingers_extended += 1
                
                if fingers_extended >= 4:
                    return "open_palm"
                elif fingers_extended <= 1:
                    return "fist"
        
        return "none"

    def draw_landmarks(self, frame, results):
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
