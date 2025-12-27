import socket
import threading
import time
import json
import uuid
from datetime import datetime

class DeviceManager:
    def __init__(self, network_handler):
        self.network_handler = network_handler
        self.device_id = str(uuid.uuid4())[:8]  # Short unique ID
        self.device_name = socket.gethostname()
        self.local_ip = network_handler.local_ip
        
        # Device discovery
        self.discovered_devices = {}  # {device_id: device_info}
        self.connection_requests = {}  # {device_id: request_info}
        self.connected_device = None
        
        # Connection status
        self.connection_approved = False
        self.waiting_for_approval = False
        
        # Status synchronization
        self.my_status = "idle"  # idle, sharing, receiving
        self.peer_status = "idle"
        
        # Discovery socket (separate from heartbeat)
        self.discovery_port = 5004
        self.discovery_sock = None
        
        self.setup_discovery_socket()
        
    def setup_discovery_socket(self):
        """Setup discovery socket for device management"""
        try:
            self.discovery_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.discovery_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self.discovery_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.discovery_sock.bind(('', self.discovery_port))
            
            # Start discovery listener
            threading.Thread(target=self.listen_discovery_messages, daemon=True).start()
            threading.Thread(target=self.broadcast_presence, daemon=True).start()
        except Exception as e:
            print(f"❌ Discovery setup error: {e}")
    
    def broadcast_presence(self):
        """Broadcast device presence every 0.5 seconds for real-time synchronization"""
        while True:
            try:
                device_info = {
                    "type": "DEVICE_PRESENCE",
                    "device_id": self.device_id,
                    "device_name": self.device_name,
                    "ip": self.local_ip,
                    "timestamp": datetime.now().isoformat(),
                    "status": "available" if not self.connected_device else "connected",
                    "current_mode": self.my_status  # idle, sharing, receiving
                }
                
                message = json.dumps(device_info)
                # Send to both broadcast and direct peer if connected
                self.discovery_sock.sendto(message.encode(), ('<broadcast>', self.discovery_port))
                
                # Also send directly to connected peer for reliability
                if self.connected_device:
                    try:
                        self.discovery_sock.sendto(message.encode(), (self.connected_device['ip'], self.discovery_port))
                    except:
                        pass  # Ignore direct send errors
                
                time.sleep(0.5)  # Even faster broadcasting for real-time sync
            except Exception as e:
                print(f"❌ Broadcast error: {e}")
                time.sleep(0.5)
    
    def listen_discovery_messages(self):
        """Listen for device discovery messages"""
        while True:
            try:
                data, addr = self.discovery_sock.recvfrom(1024)
                message = json.loads(data.decode())
                sender_ip = addr[0]
                
                if sender_ip == self.local_ip:
                    continue  # Ignore own messages
                
                self.handle_discovery_message(message, sender_ip)
                
            except Exception as e:
                print(f"❌ Discovery listen error: {e}")
    
    def handle_discovery_message(self, message, sender_ip):
        """Handle different types of discovery messages"""
        msg_type = message.get("type")
        device_id = message.get("device_id")
        
        if msg_type == "DEVICE_PRESENCE":
            self.update_discovered_device(message, sender_ip)
        elif msg_type == "CONNECTION_REQUEST":
            self.handle_connection_request(message, sender_ip)
        elif msg_type == "CONNECTION_RESPONSE":
            self.handle_connection_response(message, sender_ip)
        elif msg_type == "CONNECTION_DISCONNECT":
            self.handle_disconnection(message, sender_ip)
        elif msg_type == "RESET_SHARING":
            self.handle_reset_sharing(message, sender_ip)
        elif msg_type == "ENTER_SHARE_MODE":
            self.handle_peer_enter_share_mode(message, sender_ip)
        elif msg_type == "ENTER_RECEIVE_MODE":
            self.handle_peer_enter_receive_mode(message, sender_ip)
    
    def update_discovered_device(self, device_info, sender_ip):
        """Update list of discovered devices"""
        device_id = device_info.get("device_id")
        device_info["last_seen"] = time.time()
        device_info["ip"] = sender_ip
        
        # Only add if not already connected
        if device_id != self.device_id:
            was_new = device_id not in self.discovered_devices
            self.discovered_devices[device_id] = device_info
            
            # Update peer status if this is our connected device
            if self.connected_device and self.connected_device["device_id"] == device_id:
                new_peer_status = device_info.get("current_mode", "idle")
                if new_peer_status != self.peer_status:
                    old_status = self.peer_status
                    self.peer_status = new_peer_status
                    device_name = self.connected_device['device_name']
                    
                    print(f"📡 {device_name} status: {old_status} → {self.peer_status}")
                    print(f"🔄 Status sync: My={self.my_status}, Peer={self.peer_status}")
                    
                    if new_peer_status == "sharing":
                        print(f"📱 {device_name} is now SHARING - ready to receive files!")
                        print(f"👉 You will automatically enter receive mode")
                    elif new_peer_status == "idle" and old_status in ["sharing", "receiving"]:
                        print(f"✅ {device_name} finished file sharing - back to idle")
                else:
                    # Even if status didn't change, confirm we have the right peer status
                    expected_status = device_info.get("current_mode", "idle")
                    if expected_status != self.peer_status:
                        print(f"🔄 Status correction: Peer {self.peer_status} → {expected_status}")
                        self.peer_status = expected_status
            
            if was_new:
                print(f"🔍 Discovered device: {device_info['device_name']} ({sender_ip})")
    
    def get_available_devices(self):
        """Get list of available devices (not connected)"""
        current_time = time.time()
        available_devices = []
        
        for device_id, info in self.discovered_devices.items():
            # Remove old devices (not seen for 10 seconds)
            if current_time - info.get("last_seen", 0) > 10:
                continue
            
            # Only show available devices
            if info.get("status") == "available":
                available_devices.append({
                    "device_id": device_id,
                    "name": info["device_name"],
                    "ip": info["ip"],
                    "last_seen": info["last_seen"]
                })
        
        return available_devices
    
    def send_connection_request(self, target_device_id):
        """Send connection request to specific device"""
        target_device = self.discovered_devices.get(target_device_id)
        if not target_device:
            return False, "Device not found"
        
        if self.connected_device:
            return False, "Already connected to another device"
        
        request_message = {
            "type": "CONNECTION_REQUEST",
            "device_id": self.device_id,
            "device_name": self.device_name,
            "ip": self.local_ip,
            "timestamp": datetime.now().isoformat(),
            "message": f"Connection request from {self.device_name}"
        }
        
        try:
            message = json.dumps(request_message)
            self.discovery_sock.sendto(message.encode(), (target_device["ip"], self.discovery_port))
            self.waiting_for_approval = True
            print(f"📤 Connection request sent to {target_device['device_name']}")
            return True, "Request sent"
        except Exception as e:
            return False, f"Failed to send request: {e}"
    
    def handle_connection_request(self, request, sender_ip):
        """Handle incoming connection request"""
        device_id = request.get("device_id")
        device_name = request.get("device_name")
        
        if self.connected_device:
            # Already connected, send rejection
            self.send_connection_response(device_id, sender_ip, False, "Already connected")
            return
        
        # Store the request for user approval
        self.connection_requests[device_id] = {
            "device_name": device_name,
            "ip": sender_ip,
            "timestamp": time.time(),
            "message": request.get("message", "")
        }
        
        print(f"📥 Connection request from {device_name} ({sender_ip})")
        print(f"💡 Use 'approve {device_id[:4]}' or 'reject {device_id[:4]}' to respond")
    
    def approve_connection(self, device_id_prefix):
        """Approve connection request"""
        # Find device by ID prefix
        target_request = None
        target_device_id = None
        
        for dev_id, request in self.connection_requests.items():
            if dev_id.startswith(device_id_prefix):
                target_request = request
                target_device_id = dev_id
                break
        
        if not target_request:
            return False, "Request not found"
        
        # Send approval
        self.send_connection_response(target_device_id, target_request["ip"], True, "Connection approved")
        
        # Set as connected device
        self.connected_device = {
            "device_id": target_device_id,
            "device_name": target_request["device_name"],
            "ip": target_request["ip"]
        }
        self.connection_approved = True
        
        # Clear other requests
        self.connection_requests.clear()
        
        print(f"✅ Connected to {target_request['device_name']}")
        return True, "Connection approved"
    
    def reject_connection(self, device_id_prefix):
        """Reject connection request"""
        # Find device by ID prefix
        target_request = None
        target_device_id = None
        
        for dev_id, request in self.connection_requests.items():
            if dev_id.startswith(device_id_prefix):
                target_request = request
                target_device_id = dev_id
                break
        
        if not target_request:
            return False, "Request not found"
        
        # Send rejection
        self.send_connection_response(target_device_id, target_request["ip"], False, "Connection rejected")
        
        # Remove from requests
        del self.connection_requests[target_device_id]
        
        print(f"❌ Rejected connection from {target_request['device_name']}")
        return True, "Connection rejected"
    
    def send_connection_response(self, target_device_id, target_ip, approved, message):
        """Send connection response"""
        response_message = {
            "type": "CONNECTION_RESPONSE",
            "device_id": self.device_id,
            "device_name": self.device_name,
            "ip": self.local_ip,
            "target_device_id": target_device_id,
            "approved": approved,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            message_json = json.dumps(response_message)
            self.discovery_sock.sendto(message_json.encode(), (target_ip, self.discovery_port))
        except Exception as e:
            print(f"❌ Failed to send response: {e}")
    
    def handle_connection_response(self, response, sender_ip):
        """Handle connection response"""
        if not self.waiting_for_approval:
            return
        
        device_name = response.get("device_name")
        approved = response.get("approved")
        message = response.get("message", "")
        
        self.waiting_for_approval = False
        
        if approved:
            self.connected_device = {
                "device_id": response.get("device_id"),
                "device_name": device_name,
                "ip": sender_ip
            }
            self.connection_approved = True
            print(f"✅ Connection approved by {device_name}: {message}")
        else:
            print(f"❌ Connection rejected by {device_name}: {message}")
    
    def disconnect(self):
        """Disconnect from current device"""
        if not self.connected_device:
            return False, "Not connected to any device"
        
        # Send disconnect message
        disconnect_message = {
            "type": "CONNECTION_DISCONNECT",
            "device_id": self.device_id,
            "device_name": self.device_name,
            "ip": self.local_ip,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            message = json.dumps(disconnect_message)
            self.discovery_sock.sendto(message.encode(), (self.connected_device["ip"], self.discovery_port))
        except Exception as e:
            print(f"❌ Disconnect message error: {e}")
        
        device_name = self.connected_device["device_name"]
        self.connected_device = None
        self.connection_approved = False
        
        print(f"🔌 Disconnected from {device_name}")
        return True, "Disconnected"
    
    def handle_disconnection(self, message, sender_ip):
        """Handle disconnection from peer"""
        if self.connected_device and self.connected_device["ip"] == sender_ip:
            device_name = message.get("device_name", "Unknown")
            self.connected_device = None
            self.connection_approved = False
            print(f"🔌 {device_name} disconnected")
    
    def is_connected(self):
        """Check if connected to exactly one device"""
        return self.connected_device is not None and self.connection_approved
    
    def get_connection_status(self):
        """Get current connection status"""
        if self.connected_device:
            return {
                "status": "connected",
                "device": self.connected_device,
                "peer_count": 1
            }
        elif self.waiting_for_approval:
            return {
                "status": "waiting_approval",
                "device": None,
                "peer_count": 0
            }
        else:
            return {
                "status": "disconnected",
                "device": None,
                "peer_count": 0
            }
    
    def set_my_status(self, status):
        """Update my current status (idle/sharing/receiving)"""
        if status in ["idle", "sharing", "receiving"]:
            old_status = self.my_status
            self.my_status = status
            print(f"🔄 My status changed: {old_status} → {status}")
            # Force multiple broadcasts to ensure peers get the update
            for i in range(3):  # Send 3 times for reliability
                self._broadcast_presence()
                time.sleep(0.1)  # Small delay between broadcasts
    
    def get_my_status(self):
        """Get my current status"""
        return self.my_status
    
    def get_peer_status(self):
        """Get peer's current status"""
        return self.peer_status
    
    def should_enter_receive_mode(self):
        """Check if this device should automatically enter receive mode"""
        return (self.is_connected() and 
                self.my_status == "idle" and 
                self.peer_status == "sharing")
    
    def can_start_sharing(self):
        """Check if this device can start sharing (peer not already sharing or receiving)"""
        return (self.is_connected() and 
                self.my_status == "idle" and 
                self.peer_status == "idle")  # Only allow if peer is completely idle
    
    def force_peer_to_receive_mode(self):
        """Force connected peer into receive mode when this device starts sharing"""
        if self.connected_device and self.my_status == "sharing":
            self.signal_enter_share_mode()
            print(f"🔒 Locked: You are SENDER, {self.connected_device['device_name']} is RECEIVER")
    
    def _broadcast_presence(self):
        """Force broadcast device presence immediately (for status updates)"""
        try:
            device_info = {
                "type": "DEVICE_PRESENCE",
                "device_id": self.device_id,
                "device_name": self.device_name,
                "ip": self.local_ip,
                "timestamp": datetime.now().isoformat(),
                "status": "available" if not self.connected_device else "connected",
                "current_mode": self.my_status  # idle, sharing, receiving
            }
            
            message = json.dumps(device_info)
            self.discovery_sock.sendto(message.encode(), ('<broadcast>', self.discovery_port))
        except Exception as e:
            print(f"❌ Force broadcast error: {e}")
    
    def reset_peer_sharing_mode(self):
        """Send a reset signal to peer to end sharing mode after successful handoff"""
        if self.connected_device:
            try:
                # Reset our own status to idle after transfer
                self.my_status = "idle"
                
                reset_message = {
                    "type": "RESET_SHARING",
                    "device_id": self.device_id,
                    "timestamp": datetime.now().isoformat(),
                    "message": "Transfer completed - resetting to idle"
                }
                message = json.dumps(reset_message)
                self.discovery_sock.sendto(message.encode(), (self.connected_device["ip"], self.discovery_port))
                
                # Force immediate status broadcast
                self._broadcast_presence()
                print("📡 Transfer complete - both devices reset to idle (connection maintained)")
            except Exception as e:
                print(f"❌ Reset signal error: {e}")
    
    def handle_reset_sharing(self, message, sender_ip):
        """Handle reset sharing signal from peer after successful handoff"""
        if self.connected_device and self.connected_device["ip"] == sender_ip:
            device_name = self.connected_device['device_name']
            old_status = self.my_status
            self.my_status = "idle"
            
            print(f"✅ Transfer completed with {device_name}! Reset to idle mode.")
            print(f"🔄 Status: {old_status} → idle (connection maintained)")
            print(f"📷 Ready for next file sharing session!")
            
            self._broadcast_presence()  # Update status immediately
    
    def handle_peer_enter_share_mode(self, message, sender_ip):
        """Handle peer entering share mode - force this device to receive mode"""
        if self.connected_device and self.connected_device["ip"] == sender_ip:
            if self.my_status == "idle":
                self.my_status = "receiving"
                device_name = self.connected_device['device_name']
                print(f"📥 AUTOMATIC: {device_name} entered SHARE mode - you are now in RECEIVE mode!")
                print(f"👉 Show FIST to grab file, then OPEN PALM to receive it!")
                print(f"❗ You are now the RECEIVER - do NOT try to share!")
                self._broadcast_presence()
    
    def handle_peer_enter_receive_mode(self, message, sender_ip):
        """Handle peer entering receive mode - acknowledge"""
        if self.connected_device and self.connected_device["ip"] == sender_ip:
            device_name = self.connected_device['device_name']
            print(f"✅ {device_name} is now ready to receive your file!")
    
    def signal_enter_share_mode(self):
        """Send immediate signal to peer that this device entered share mode"""
        if self.connected_device:
            try:
                signal_message = {
                    "type": "ENTER_SHARE_MODE",
                    "device_id": self.device_id,
                    "device_name": self.device_name,
                    "timestamp": datetime.now().isoformat()
                }
                message = json.dumps(signal_message)
                self.discovery_sock.sendto(message.encode(), (self.connected_device["ip"], self.discovery_port))
                print("📡 Signaled peer to enter RECEIVE mode")
            except Exception as e:
                print(f"❌ Share mode signal error: {e}")
    
    def signal_enter_receive_mode(self):
        """Send signal to peer that this device entered receive mode"""
        if self.connected_device:
            try:
                signal_message = {
                    "type": "ENTER_RECEIVE_MODE",
                    "device_id": self.device_id,
                    "device_name": self.device_name,
                    "timestamp": datetime.now().isoformat()
                }
                message = json.dumps(signal_message)
                self.discovery_sock.sendto(message.encode(), (self.connected_device["ip"], self.discovery_port))
            except Exception as e:
                print(f"❌ Receive mode signal error: {e}")
