import socket
import threading
import os
from config import BROADCAST_PORT, TRANSFER_PORT, BROADCAST_ADDR, BUFFER_SIZE, DOWNLOAD_DIR, TRANSFER_TIMEOUT, MAX_FILE_SIZE

CONTROL_PORT = 5002
DISCOVERY_PORT = 5003

class NetworkHandler:
    def __init__(self):
        self.broadcast_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.broadcast_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.broadcast_sock.bind(('', BROADCAST_PORT))
        
        self.control_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.control_sock.bind(('', CONTROL_PORT))
        
        self.discovery_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.discovery_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.discovery_sock.bind(('', DISCOVERY_PORT))
        
        # Setup transfer socket with reuse option
        self.setup_transfer_socket()
        
        self.sender_ip = None
        self.file_name = None
        self.file_to_send = None
        self.connected_peers = set()  # Track other computers running the app
        
        # Transfer state tracking
        self.active_connections = set()  # Track active transfer connections
        self.transfer_lock = threading.Lock()  # Prevent concurrent transfers
        
        # Get our own IP
        import socket as sock_mod
        hostname = sock_mod.gethostname()
        self.local_ip = sock_mod.gethostbyname(hostname)
        
        threading.Thread(target=self.listen_broadcast, daemon=True).start()
        threading.Thread(target=self.listen_control, daemon=True).start()
        threading.Thread(target=self.listen_transfer, daemon=True).start()
        threading.Thread(target=self.listen_discovery, daemon=True).start()
        threading.Thread(target=self.send_heartbeat, daemon=True).start()
    
    def setup_transfer_socket(self):
        """Setup transfer socket with proper reuse options"""
        try:
            self.transfer_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.transfer_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.transfer_sock.bind(('', TRANSFER_PORT))
            self.transfer_sock.listen(5)  # Allow more pending connections
            print(f"✅ Transfer socket ready on port {TRANSFER_PORT}")
        except Exception as e:
            print(f"❌ Transfer socket setup error: {e}")
    
    def broadcast(self, message):
        self.broadcast_sock.sendto(message.encode(), (BROADCAST_ADDR, BROADCAST_PORT))
    
    def listen_broadcast(self):
        # Get our own IP for comparison
        import socket
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        
        while True:
            try:
                data, addr = self.broadcast_sock.recvfrom(1024)
                message = data.decode()
                if message.startswith("GRAB:"):
                    parts = message.split(":")
                    sender_ip = addr[0]
                    file_name = parts[1]
                    
                    # Only process if it's from a different computer
                    if sender_ip != local_ip:
                        self.sender_ip = sender_ip
                        self.file_name = file_name
                        # Note: Device manager now handles the receive coordination
                        print(f"📡 File grab signal received from {sender_ip}: {file_name}")
                    else:
                        # Silently ignore own broadcasts to avoid confusion
                        pass
            except Exception as e:
                print(f"Broadcast listen error: {e}")
    
    def listen_control(self):
        while True:
            try:
                data, addr = self.control_sock.recvfrom(1024)
                message = data.decode()
                if message == "RELEASE":
                    # Send file to the device that sent the RELEASE signal
                    receiver_ip = addr[0]
                    if self.file_to_send:
                        print(f"📡 RELEASE signal received from {receiver_ip}")
                        print(f"📦 Sending file: {os.path.basename(self.file_to_send)}")
                        self.send_file(self.file_to_send, receiver_ip)
                    else:
                        print(f"⚠️ RELEASE received but no file to send!")
            except Exception as e:
                print(f"❌ Control listen error: {e}")
    
    def send_release(self, sender_ip):
        self.control_sock.sendto(b"RELEASE", (sender_ip, CONTROL_PORT))
    
    def listen_transfer(self):
        while True:
            conn, addr = self.transfer_sock.accept()
            threading.Thread(target=self.receive_file, args=(conn,)).start()
    
    def send_file(self, file_path, receiver_ip):
        # Use lock to prevent concurrent transfers
        with self.transfer_lock:
            sock = None
            try:
                # Check file size before sending
                file_size = os.path.getsize(file_path)
                if file_size > MAX_FILE_SIZE:
                    print(f"❌ File too large: {file_size/(1024*1024):.1f} MB (max: {MAX_FILE_SIZE/(1024*1024):.0f} MB)")
                    return
                
                print(f"🚀 Connecting to {receiver_ip}:{TRANSFER_PORT}...")
                print(f"📊 File size: {file_size/(1024*1024):.1f} MB")
                
                # Create fresh socket for each transfer
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.settimeout(TRANSFER_TIMEOUT)
                sock.connect((receiver_ip, TRANSFER_PORT))
                self.active_connections.add(sock)
                
                print(f"📁 Sending file: {os.path.basename(file_path)}")
                bytes_sent = 0
                
                with open(file_path, 'rb') as f:
                    while True:
                        data = f.read(BUFFER_SIZE)
                        if not data:
                            break
                        sock.send(data)
                        bytes_sent += len(data)
                        # Progress indicator for large files
                        if bytes_sent % (BUFFER_SIZE * 10) == 0:
                            progress = (bytes_sent / file_size) * 100
                            print(f"📤 Sent {bytes_sent/(1024*1024):.1f} MB ({progress:.1f}%)")
                
                print(f"✅ File sent successfully! Total: {bytes_sent/(1024*1024):.1f} MB")
                
                # Clear file_to_send after successful transfer
                self.file_to_send = None
                print("🗑️ Transfer complete - ready for next file")
                
            except Exception as e:
                print(f"❌ Error sending file: {e}")
                # Don't clear file_to_send on error in case we want to retry
            finally:
                # Always clean up the socket
                if sock:
                    try:
                        self.active_connections.discard(sock)
                        sock.close()
                        print("🧹 Sender socket cleaned up")
                    except:
                        pass
    
    def receive_file(self, conn):
        file_handle = None
        try:
            # Add this connection to active set
            self.active_connections.add(conn)
            
            if not os.path.exists(DOWNLOAD_DIR):
                os.makedirs(DOWNLOAD_DIR)
                print(f"📁 Created download directory: {DOWNLOAD_DIR}")
            
            received_file_name = f'received_{self.file_name}' if self.file_name else 'received_file.jpg'
            file_path = os.path.join(DOWNLOAD_DIR, received_file_name)
            
            print(f"📥 Receiving file: {received_file_name}...")
            print(f"💾 Saving to: {file_path}")
            
            bytes_received = 0
            file_handle = open(file_path, 'wb')
            
            while True:
                data = conn.recv(BUFFER_SIZE)
                if not data:
                    break
                file_handle.write(data)
                bytes_received += len(data)
                if bytes_received % (BUFFER_SIZE * 10) == 0:
                    print(f"📥 Received {bytes_received/(1024*1024):.1f} MB...")
            
            print(f"✅ File received successfully: {file_path}")
            print(f"📋 Total bytes received: {bytes_received/(1024*1024):.1f} MB")
            print(f"🚀 Opening file...")
            
            # Auto open
            import subprocess
            subprocess.Popen(['explorer', file_path], shell=True)
            
            # Clear file name after successful receive
            self.file_name = None
            self.sender_ip = None
            print("🧹 Receiver state cleaned up")
            
        except Exception as e:
            print(f"❌ Error receiving file: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Always clean up resources
            if file_handle:
                try:
                    file_handle.close()
                except:
                    pass
            
            try:
                self.active_connections.discard(conn)
                conn.close()
                print("🧹 Receiver socket cleaned up")
            except:
                pass
    
    def send_heartbeat(self):
        """Send periodic heartbeat to announce presence"""
        import time
        while True:
            try:
                message = f"HEARTBEAT:{self.local_ip}"
                self.discovery_sock.sendto(message.encode(), (BROADCAST_ADDR, DISCOVERY_PORT))
                time.sleep(5)  # Send heartbeat every 5 seconds
            except Exception as e:
                print(f"Heartbeat error: {e}")
                time.sleep(5)
    
    def listen_discovery(self):
        """Listen for heartbeats from other peers"""
        import time
        peer_last_seen = {}  # Track when we last heard from each peer
        
        while True:
            try:
                data, addr = self.discovery_sock.recvfrom(1024)
                message = data.decode()
                
                if message.startswith("HEARTBEAT:"):
                    peer_ip = addr[0]
                    if peer_ip != self.local_ip:  # Ignore our own heartbeat
                        current_time = time.time()
                        peer_last_seen[peer_ip] = current_time
                        
                        if peer_ip not in self.connected_peers:
                            self.connected_peers.add(peer_ip)
                            print(f"🟢 Peer connected: {peer_ip}")
                
                # Clean up old peers (haven't heard from in 15 seconds)
                current_time = time.time()
                disconnected_peers = []
                for peer_ip, last_seen in peer_last_seen.items():
                    if current_time - last_seen > 15:
                        disconnected_peers.append(peer_ip)
                
                for peer_ip in disconnected_peers:
                    if peer_ip in self.connected_peers:
                        self.connected_peers.remove(peer_ip)
                        print(f"🔴 Peer disconnected: {peer_ip}")
                    del peer_last_seen[peer_ip]
                        
            except Exception as e:
                print(f"Discovery listen error: {e}")
    
    def get_connected_peers(self):
        """Return list of currently connected peers"""
        return list(self.connected_peers)
    
    def is_peer_connected(self):
        """Check if any peer is connected"""
        return len(self.connected_peers) > 0
    
    def is_ready_for_sharing(self):
        """Check if exactly 2 computers are connected (1 peer + this computer)"""
        return len(self.connected_peers) == 1
    
    def get_connection_status(self):
        """Get detailed connection status"""
        peer_count = len(self.connected_peers)
        if peer_count == 0:
            return "waiting", "No peers connected - waiting for another computer"
        elif peer_count == 1:
            return "ready", f"Perfect! Connected to {list(self.connected_peers)[0]} (2 computers total)"
        else:
            return "too_many", f"Too many computers ({peer_count + 1} total) - need exactly 2"
    
    def cleanup_transfer_connections(self):
        """Clean up any hanging transfer connections"""
        try:
            connections_to_close = list(self.active_connections)
            for conn in connections_to_close:
                try:
                    conn.close()
                except:
                    pass
            self.active_connections.clear()
            
            if connections_to_close:
                print(f"🧹 Cleaned up {len(connections_to_close)} hanging connections")
        except Exception as e:
            print(f"❌ Connection cleanup error: {e}")
