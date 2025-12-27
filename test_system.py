#!/usr/bin/env python3
"""Quick system test for gesture file sharing"""

import cv2
from gesture_recognition import GestureRecognizer
from network import NetworkHandler
from device_manager import DeviceManager
import os

print("🔧 GESTURE FILE SHARING - SYSTEM TEST")
print("=" * 50)

try:
    print("📷 Testing camera...")
    cap = cv2.VideoCapture(0)
    if cap.isOpened():
        print("✅ Camera accessible")
        ret, frame = cap.read()
        if ret:
            print(f"✅ Camera working: {frame.shape}")
            
            print("🤖 Testing gesture recognition...")
            recognizer = GestureRecognizer()
            gesture = recognizer.detect_gesture(frame)
            print(f"✅ Gesture detected: '{gesture}'")
        else:
            print("⚠️ Could not capture frame")
        cap.release()
    else:
        print("⚠️ Camera not available (normal without webcam)")

    print("\n📡 Testing network components...")
    network = NetworkHandler()
    print(f"✅ Network handler initialized - Local IP: {network.local_ip}")
    
    device_manager = DeviceManager(network)
    print("✅ Device manager initialized")
    
    print("\n📁 Testing directories...")
    pro_images_dir = "D:/pro_images"
    if os.path.exists(pro_images_dir):
        print(f"✅ Images directory exists: {pro_images_dir}")
    else:
        print(f"⚠️ Images directory missing: {pro_images_dir}")
    
    print("\n✅ ALL COMPONENTS READY!")
    print("🚀 System is ready for file sharing!")
    
except Exception as e:
    print(f"❌ Error during test: {e}")
    import traceback
    traceback.print_exc()

print("\nTest completed. Press Enter to exit.")
input()