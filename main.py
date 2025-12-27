import cv2
import time
import os
import re
import glob
import threading
import pygetwindow as gw
from gesture_recognition import GestureRecognizer
from network import NetworkHandler
from device_manager import DeviceManager
from config import DOWNLOAD_DIR

def get_active_file():
    try:
        window = gw.getActiveWindow()
        if window:
            title = window.title.strip()
            print(f"🔍 Active window title: '{title}'")
            
            # Skip if it's our own application window
            if "Gesture File Sharing" in title or "python" in title.lower():
                print("⏭️ Skipping own application window")
                return None
            
            # Image file extensions
            image_exts = ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp', '.jfif']
            
            # Extract filename from various image viewer title formats
            filename = None
            
            print(f"🔎 Checking for image extensions in title...")
            
            # Pattern 1: "filename.ext - Application Name" or "filename.ext  Application Name"
            for ext in image_exts:
                if ext.lower() in title.lower():
                    print(f"✅ Found extension '{ext}' in title")
                    # Multiple patterns to match different image viewers
                    patterns = [
                        rf'([^\\/:*?"<>|]+{re.escape(ext)})',  # Basic pattern
                        rf'([\w\d\s\-_\.]+{re.escape(ext)})',   # More permissive
                        rf'([^\-]+{re.escape(ext)})',          # Before dash
                        rf'([^\s]+{re.escape(ext)})'           # No spaces
                    ]
                    
                    for pattern in patterns:
                        match = re.search(pattern, title, re.IGNORECASE)
                        if match:
                            filename = match.group(1).strip()
                            print(f"📋 Pattern matched: '{filename}'")
                            break
                    
                    if filename:
                        break
            
            if not filename:
                print(f"❌ No image filename found in title: '{title}'")
                print(f"💡 Make sure an image is open and the window title contains the filename")
                return None
            
            print(f"📁 Extracted filename: '{filename}'")
            
            # Search for the file only in the specified directory for speed
            search_paths = [
                "D:/pro_images",
                os.path.join(os.getcwd(), DOWNLOAD_DIR)  # Still check Downloads for received files
            ]
            
            # Search for the exact filename (optimized for speed)
            for search_path in search_paths:
                if os.path.exists(search_path):
                    print(f"🔍 Searching in: {search_path}")
                    
                    # Direct path check first (fastest)
                    direct_path = os.path.join(search_path, filename)
                    if os.path.exists(direct_path):
                        print(f"✅ Found file: {direct_path}")
                        return direct_path
                    
                    # Recursive search with limited depth for D:/pro_images
                    try:
                        for root, dirs, files in os.walk(search_path):
                            # Fast case-insensitive search
                            for file in files:
                                if file.lower() == filename.lower():
                                    found_path = os.path.join(root, file)
                                    print(f"✅ Found file: {found_path}")
                                    return found_path
                            
                            # Limit search depth to 5 levels max for performance
                            current_depth = len(root.split(os.sep)) - len(search_path.split(os.sep))
                            if current_depth > 5:
                                dirs[:] = []  # Don't recurse deeper
                    except (PermissionError, OSError) as e:
                        print(f"⚠️ Access denied to some folders in {search_path}")
                        continue
            
            print(f"❌ File '{filename}' not found in any search location")
            
    except Exception as e:
        print(f"Error getting active image file: {e}")
    return None

def command_input_handler(device_manager):
    """Handle keyboard commands for device management"""
    print("🔧 Device Management Commands (type in terminal):")
    print("  'list' - Show available devices")
    print("  'connect [number]' - Connect to device")
    print("  'approve [id]' - Approve connection")
    print("  'reject [id]' - Reject connection")
    print("  'disconnect' - Disconnect current device")
    print("  'status' - Show connection status")
    print("  'reset' - Reset sharing mode and return to idle\n")
    
    while True:
        try:
            command = input().strip().lower()
            if not command:
                continue
            
            parts = command.split()
            cmd = parts[0]
            args = parts[1:] if len(parts) > 1 else []
            
            if cmd == "list":
                show_devices(device_manager)
            elif cmd == "connect":
                connect_device(device_manager, args)
            elif cmd == "approve":
                approve_device(device_manager, args)
            elif cmd == "reject":
                reject_device(device_manager, args)
            elif cmd == "disconnect":
                disconnect_device(device_manager)
            elif cmd == "status":
                show_device_status(device_manager)
            elif cmd == "reset":
                reset_sharing_mode(device_manager)
            else:
                print(f"❓ Unknown command: {cmd}")
                
        except (EOFError, KeyboardInterrupt):
            break
        except Exception as e:
            print(f"❌ Command error: {e}")

def show_devices(device_manager):
    """Show available devices"""
    devices = device_manager.get_available_devices()
    if not devices:
        print("🔍 No devices found")
        return
    
    print(f"\n📱 Available Devices ({len(devices)}):")
    for i, device in enumerate(devices, 1):
        print(f"{i}. {device['name']} ({device['ip']}) - ID: {device['device_id'][:4]}")
    print()

def connect_device(device_manager, args):
    """Connect to a device"""
    devices = device_manager.get_available_devices()
    if not devices:
        print("❌ No devices available")
        return
    
    if not args:
        print("❌ Specify device number")
        return
    
    try:
        device_num = int(args[0])
        if 1 <= device_num <= len(devices):
            device = devices[device_num - 1]
            success, message = device_manager.send_connection_request(device["device_id"])
            print(f"📤 {message}")
        else:
            print(f"❌ Invalid number. Choose 1-{len(devices)}")
    except ValueError:
        print("❌ Invalid number format")

def approve_device(device_manager, args):
    """Approve connection request"""
    if not args:
        requests = device_manager.connection_requests
        if requests:
            print("\n📥 Pending requests:")
            for device_id, req in requests.items():
                print(f"• {req['device_name']} - ID: {device_id[:4]}")
            print()
        else:
            print("📭 No pending requests")
        return
    
    success, message = device_manager.approve_connection(args[0])
    print(f"{'✅' if success else '❌'} {message}")

def reject_device(device_manager, args):
    """Reject connection request"""
    if not args:
        print("❌ Specify device ID to reject")
        return
    
    success, message = device_manager.reject_connection(args[0])
    print(f"{'✅' if success else '❌'} {message}")

def disconnect_device(device_manager):
    """Disconnect from current device"""
    success, message = device_manager.disconnect()
    print(f"{'✅' if success else '❌'} {message}")

def show_device_status(device_manager):
    """Show device connection status"""
    status = device_manager.get_connection_status()
    print(f"\n📊 Status: {status['status']}")
    if status['device']:
        device = status['device']
        print(f"Connected to: {device['device_name']} ({device['ip']})")
        print(f"My status: {device_manager.get_my_status()}")
        print(f"Peer status: {device_manager.get_peer_status()}")
    print()

def reset_sharing_mode(device_manager):
    """Reset sharing mode and return both devices to idle"""
    global sharing_mode, grabbed, is_sender, file_path
    
    if device_manager.is_connected():
        connected_device = device_manager.connected_device
        
        # Reset local variables
        sharing_mode = False
        grabbed = False
        is_sender = False
        file_path = None
        
        # Clean up any hanging transfer connections
        device_manager.network_handler.cleanup_transfer_connections()
        
        # Reset device manager status
        device_manager.set_my_status("idle")
        device_manager.reset_peer_sharing_mode()
        
        print(f"✅ Reset complete - both devices returned to idle mode")
        print(f"🔗 Connection maintained with {connected_device['device_name']}")
        print("📷 Open an image to start next sharing session")
    else:
        print("❌ Not connected to any device")

def main():
    global sharing_mode, grabbed, is_sender, file_path
    file_path = None
    
    # Check if pro_images directory exists
    pro_images_dir = "D:/pro_images"
    if not os.path.exists(pro_images_dir):
        print(f"⚠️ Directory {pro_images_dir} doesn't exist. Creating it...")
        try:
            os.makedirs(pro_images_dir)
            print(f"✅ Created directory: {pro_images_dir}")
        except Exception as e:
            print(f"❌ Error creating directory: {e}")
    else:
        print(f"✅ Using images directory: {pro_images_dir}")
    
    cap = cv2.VideoCapture(0)
    gesture_recognizer = GestureRecognizer()
    network_handler = NetworkHandler()
    device_manager = DeviceManager(network_handler)
    
    # Start command input thread for device management
    threading.Thread(target=command_input_handler, args=(device_manager,), daemon=True).start()
    
    sharing_mode = False
    grabbed = False
    last_gesture = None
    is_sender = False  # Track if this computer is currently sending
    file_path = None
    last_image_check = 0  # Track when we last checked for images
    IMAGE_CHECK_INTERVAL = 2  # Check for images every 2 seconds
    
    print("Starting Gesture-Controlled File Sharing Demo")
    print(f"📡 Local IP: {network_handler.local_ip}")
    print("ℹ️ This system works between EXACTLY 2 computers only!")
    print("🔍 Scanning for the other computer...")
    print("📷 Continuous image detection enabled - open any image to start sharing!")

    # Check for active image file at startup
    file_path = get_active_file()
    if file_path:
        sharing_mode = True
        print(f"Image file detected at startup: {file_path}")
    else:
        print("No image file detected at startup.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        gesture = gesture_recognizer.detect_gesture(frame)
        
        if gesture != last_gesture:
            print(f"Gesture detected: {gesture}")
            last_gesture = gesture
        
        # Periodic image detection check (every 2 seconds)
        current_time = time.time()
        if (current_time - last_image_check > IMAGE_CHECK_INTERVAL and 
            not sharing_mode and not grabbed and device_manager.is_connected() and 
            device_manager.get_my_status() == "idle" and device_manager.can_start_sharing()):
            
            new_file_path = get_active_file()
            if new_file_path and new_file_path != file_path:
                file_path = new_file_path
                print(f"🎆 NEW image detected: {os.path.basename(file_path)}")
                print(f"👉 Show OPEN PALM to start sharing this image!")
            elif not new_file_path and file_path:
                file_path = None
                print("🗑️ Image closed - no longer available for sharing")
            
            last_image_check = current_time
        
        # Check if we should automatically enter receive mode
        # Add detailed debugging
        if device_manager.is_connected():
            my_status = device_manager.get_my_status()
            peer_status = device_manager.get_peer_status()
            should_enter = device_manager.should_enter_receive_mode()
            
            # Debug output every 10 seconds
            if hasattr(main, 'last_debug_time'):
                if current_time - main.last_debug_time > 10:
                    print(f"🔍 Status Debug: Me={my_status}, Peer={peer_status}, Should_receive={should_enter}, Sharing_mode={sharing_mode}")
                    main.last_debug_time = current_time
            else:
                main.last_debug_time = current_time
        
        # Auto-enter receive mode when peer starts sharing (ONLY if we're idle)
        if (device_manager.should_enter_receive_mode() and not sharing_mode and 
            device_manager.get_my_status() == "idle"):
            connected_device = device_manager.connected_device
            print(f"🔄 AUTOMATIC: {connected_device['device_name']} is sharing - entering receive mode")
            print(f"📱 YOU ARE NOW IN RECEIVE MODE - ready to receive files!")
            print(f"👉 Show FIST to grab the file, then OPEN PALM to receive it!")
            print(f"❗ DO NOT try to share - you are now the RECEIVER!")
            device_manager.set_my_status("receiving")
            sharing_mode = False  # We're receiving, not sharing
            file_path = None  # Clear any detected file path to prevent sharing
        
        if gesture == "open_palm":
            # FIRST: Check if we're in receive mode or should be receiving
            if device_manager.get_my_status() == "receiving":
                # We're already in receive mode, handle the receive
                if device_manager.is_connected():
                    connected_device = device_manager.connected_device
                    print(f"✋ Open Palm detected: File transfer completed from {connected_device['device_name']}!")
                    print(f"🎉 File will open automatically when received!")
                    device_manager.set_my_status("idle")  # Reset after receiving
                    device_manager.reset_peer_sharing_mode()
                else:
                    print("⚠️ No connected device for file transfer")
            
            # SECOND: Check if peer is sharing (should enter receive mode)
            elif device_manager.get_peer_status() == "sharing":
                connected_device = device_manager.connected_device
                print(f"📥 {connected_device['device_name']} is sharing - you are now in RECEIVE MODE")
                print(f"👉 Show FIST to grab the incoming file, then OPEN PALM to receive it!")
                device_manager.set_my_status("receiving")
                device_manager.signal_enter_receive_mode()  # Signal peer we're ready
                sharing_mode = False
            
            # THIRD: Only then check for sharing mode (but NOT if already in receiving mode)
            elif device_manager.is_connected() and device_manager.get_my_status() != "receiving":
                # Check if we can start sharing (peer not already sharing)
                peer_status = device_manager.get_peer_status()
                if peer_status == "sharing":
                    print(f"⚠️ Cannot start sharing - peer is already sharing!")
                    print(f"🔄 Use 'reset' command to reset both devices to idle")
                    print(f"📋 Or wait for peer to finish their sharing session")
                elif not device_manager.can_start_sharing():
                    print(f"⚠️ Cannot start sharing - peer is currently: {peer_status}")
                    print(f"🔄 Use 'reset' command if both devices are stuck")
                else:
                    # Use the continuously detected file_path, or check for new one
                    current_file = file_path or get_active_file()
                    if current_file:
                        file_path = current_file  # Update the current file_path
                        print(f"🎯 Image file ready to share: {os.path.basename(file_path)}")
                        connected_device = device_manager.connected_device
                        print(f"📋 Connected to: {connected_device['device_name']} ({connected_device['ip']}) - Perfect!")
                        sharing_mode = True
                        is_sender = True  # Mark this computer as sender
                        device_manager.set_my_status("sharing")  # Update status
                        # IMMEDIATELY signal the other computer to enter receive mode
                        device_manager.signal_enter_share_mode()
                        print("✋ Open Palm detected: Entering sharing mode - Make a fist to grab the file!")
                        print("📡 IMMEDIATE signal sent to other computer to enter RECEIVE mode!")
                    else:
                        print("❌ No image file detected on screen. Please open an image file first.")
                        connected_device = device_manager.connected_device
                        print(f"📋 Ready to share with: {connected_device['device_name']} (as soon as you open an image)")
            
            # LAST: Handle connection issues
            else:
                status = device_manager.get_connection_status()
                if status["status"] == "waiting_approval":
                    print("⏳ Waiting for connection approval from other device...")
                elif status["status"] == "disconnected":
                    print("❌ No devices connected! Use 'list' and 'connect' commands to connect.")
                    available = device_manager.get_available_devices()
                    if available:
                        print(f"📋 {len(available)} device(s) available - use 'connect [number]' command")
                    else:
                        print("🔍 Still scanning for devices...")
        
        elif gesture == "fist" and sharing_mode and not grabbed:
            print(f"✊ Fist detected: File '{os.path.basename(file_path)}' grabbed and ready!")
            grabbed = True
            network_handler.file_to_send = file_path
            # Broadcast grab intent with file name
            network_handler.broadcast(f"GRAB:{os.path.basename(file_path)}")
            print("🚀 File is ready to transfer!")
            print("👉 NOW: Move your FIST to the OTHER computer and show it there!")
            print("💡 The other computer will detect your fist and prepare to receive")
        
        # Receiver side: Detect fist from user coming from sender computer
        elif gesture == "fist" and not sharing_mode:
            peer_status = device_manager.get_peer_status()
            print(f"🔍 Fist on receiver: sharing_mode={sharing_mode}, peer_status={peer_status}")
            
            if peer_status == "sharing":
                if device_manager.is_connected():
                    connected_device = device_manager.connected_device
                    print(f"✊ Fist detected from sender computer! File incoming from {connected_device['device_name']}")
                    print(f"📥 Preparing to receive file...")
                    device_manager.set_my_status("receiving")
                    # Automatically trigger file transfer from sender
                    network_handler.send_release(connected_device['ip'])
                    print("👉 NOW: Show OPEN PALM to receive and open the file!")
                else:
                    print("⚠️ No connected device for file transfer")
            else:
                print(f"🔄 Fist detected but peer not sharing (peer status: {peer_status})")
        
        # Note: Receiver open palm logic is now handled in the main open_palm section above
        
        # Check if we need to reset variables after successful handoff
        # Reset when status returns to idle (either from sharing or receiving)
        current_status = device_manager.get_my_status()
        if current_status == "idle" and (sharing_mode or grabbed or is_sender):
            # Reset all variables when sharing mode ends
            was_sharing = sharing_mode
            was_receiving = not sharing_mode and (grabbed or is_sender)
            
            sharing_mode = False
            grabbed = False
            is_sender = False
            file_path = None  # Clear file path to force fresh detection
            
            if was_sharing:
                print("✅ File sent successfully - both devices ready for next transfer")
            elif was_receiving:
                print("✅ File received successfully - both devices ready for next transfer")
            
            print(f"🔗 Connection maintained with {device_manager.connected_device['device_name']}")
            print("📷 Open any image to start next sharing session!")
            
            # Trigger immediate image check after reset
            last_image_check = 0
        
        # Legacy cleanup - clear any old broadcast messages
        if network_handler.sender_ip == network_handler.local_ip:
            network_handler.sender_ip = None
            network_handler.file_name = None
        
        # Show the frame with status information
        cv2.putText(frame, f"Gesture: {gesture}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
        
        # Display device manager connection status
        status = device_manager.get_connection_status()
        
        if status["status"] == "connected":
            device_name = status["device"]["device_name"][:12]  # Truncate long names
            cv2.putText(frame, f"Connected: {device_name}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
            
            # Show status synchronization info
            my_status = device_manager.get_my_status()
            peer_status = device_manager.get_peer_status()
            cv2.putText(frame, f"Me: {my_status} | Peer: {peer_status}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
            
        elif status["status"] == "waiting_approval":
            cv2.putText(frame, "Waiting approval...", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,140,255), 2)
        else:
            available_count = len(device_manager.get_available_devices())
            if available_count > 0:
                cv2.putText(frame, f"{available_count} devices found", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,140,0), 2)
                cv2.putText(frame, "Use 'connect' command", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,140,0), 2)
            else:
                cv2.putText(frame, "Scanning devices...", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
        
        # Display mode and role status based on device manager status
        if device_manager.is_connected():
            my_status = device_manager.get_my_status()
            peer_status = device_manager.get_peer_status()
            
            # Check for conflict situation (both sharing)
            if my_status == "sharing" and peer_status == "sharing":
                cv2.putText(frame, "CONFLICT: BOTH SHARING!", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
                cv2.putText(frame, "Type 'reset' to fix", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 2)
            elif my_status == "sharing":
                if grabbed:
                    cv2.putText(frame, "SENDER: FILE GRABBED", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,165,255), 2)
                    cv2.putText(frame, "Move fist to OTHER computer", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,165,255), 2)
                else:
                    cv2.putText(frame, "SENDER: READY TO GRAB", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,165,0), 2)
            elif my_status == "receiving":
                cv2.putText(frame, "RECEIVER: READY", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,165), 2)
                cv2.putText(frame, "Open palm to RECEIVE", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,165), 2)
            elif peer_status == "sharing" and my_status == "idle":
                cv2.putText(frame, "AUTO-RECEIVE MODE", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)
                cv2.putText(frame, "Peer is sharing...", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,0), 2)
            elif my_status == "idle" and peer_status == "idle":
                # Show image detection status
                if file_path:
                    cv2.putText(frame, f"IMAGE READY: {os.path.basename(file_path)[:20]}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255), 2)
                    cv2.putText(frame, "Show OPEN PALM to share", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,255), 2)
                else:
                    cv2.putText(frame, "CONTINUOUS DETECTION ON", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (128,128,128), 2)
                    cv2.putText(frame, "Open an image to share", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (128,128,128), 2)
        
        cv2.imshow("Gesture File Sharing", frame)
        
        if cv2.waitKey(1) & 0xFF == 27:  # ESC to quit
            break
    
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
