# 🚀 Gesture File Sharing - Second Computer Deployment Guide

## 📋 What You Need to Do

To get your gesture file sharing working on **TWO computers**, follow these steps:

### Step 1: Copy Project to Second Computer
1. **Copy the entire `guesture_file_sharing` folder** to the second computer
2. **Recommended location**: `D:\guesture_file_sharing\`
3. Make sure ALL files are copied, including:
   - All `.py` files
   - `requirements.txt`
   - `SETUP_SECOND_COMPUTER.bat`
   - `setup_second_computer.ps1`

### Step 2: Run Automated Setup on Second Computer
1. **Navigate** to the copied folder on the second computer
2. **Right-click** on `SETUP_SECOND_COMPUTER.bat`
3. **Select "Run as administrator"**
4. **Click "Yes"** when Windows asks for permission
5. **Press any key** to continue when prompted
6. **Wait** for the automatic installation to complete (5-10 minutes)

## 🔧 What the Automated Setup Does

The setup script will automatically:

✅ **Install Python 3.11** (compatible with MediaPipe)  
✅ **Install all required packages** (OpenCV, MediaPipe, NumPy, etc.)  
✅ **Configure Windows Firewall** (allow Python through firewall)  
✅ **Create required directories** (`D:\pro_images`, `Downloads`)  
✅ **Create run shortcuts** for easy launching  
✅ **Test the installation** to make sure everything works  

## 🚀 Running the Application

### On Both Computers:
1. **Double-click** `run_gesture_sharing.bat`
2. **Or run manually**:
   ```bash
   C:\Users\[USERNAME]\AppData\Local\Programs\Python\Python311\python.exe main.py
   ```

## 🔗 Connecting the Two Computers

### Computer A (First Computer):
1. Start the application
2. Wait for "1 devices found" message
3. Type: `list`
4. Type: `connect 1`

### Computer B (Second Computer):
1. Start the application  
2. When connection request appears, type: `approve [device_id]`
3. Both computers should show "Connected" status

## 📱 File Sharing Process

### Sender (Computer A):
1. **Put images** in `D:\pro_images\` folder
2. **Open an image** in any image viewer (Windows Photos, Paint, etc.)
3. **Show OPEN PALM** to enter sharing mode
4. **Show FIST** to grab the file  
5. **Move to Computer B**

### Receiver (Computer B):
1. **Automatically enters receive mode** when A starts sharing
2. **Show FIST** when sender arrives
3. **Show OPEN PALM** to receive the file
4. **File saves** to `Downloads\received_*.jpg`

## ⚠️ Troubleshooting

### If Setup Fails:
- **Run as Administrator**: Make sure you right-click → "Run as administrator"
- **Internet connection**: Required to download Python and packages
- **Antivirus**: May block the setup, temporarily disable if needed

### If Connection Fails:
- **Same network**: Both computers must be on same WiFi/network
- **Firewall**: Make sure Windows Firewall is configured (setup does this automatically)
- **Ports**: Application uses UDP 5000 and TCP 5001

### If Gestures Don't Work:
- **Good lighting**: Make sure camera can see your hand clearly
- **Clear background**: Hold hand against contrasting background
- **Distance**: Hand should be 1-2 feet from camera

## 📂 File Locations

| Computer | Python Location | Project Location | Images | Downloads |
|----------|----------------|------------------|---------|-----------|
| Computer A | `C:\Users\Gabrieal\AppData\Local\Programs\Python\Python311\` | `D:\guesture_file_sharing\` | `D:\pro_images\` | `D:\guesture_file_sharing\Downloads\` |
| Computer B | `C:\Users\[USERNAME]\AppData\Local\Programs\Python\Python311\` | `D:\guesture_file_sharing\` | `D:\pro_images\` | `D:\guesture_file_sharing\Downloads\` |

## 🆘 Manual Setup (If Automated Setup Fails)

If the automated setup doesn't work, you can do it manually:

1. **Install Python 3.11**: Download from https://python.org
2. **Install packages**: `pip install opencv-python mediapipe numpy pillow pygetwindow`
3. **Configure firewall**: Allow Python.exe through Windows Firewall
4. **Create directories**: `D:\pro_images` and `Downloads`

## ✅ Success Indicators

You'll know everything is working when:
- ✅ Both applications start without errors
- ✅ Both show "Connected" status  
- ✅ Image detection shows "IMAGE READY" when you open an image
- ✅ Gesture recognition detects "open_palm" and "fist"
- ✅ Status shows "Me: idle | Peer: idle" when ready to share

## 🎉 You're Ready!

Once both computers are set up and connected, you can share images using hand gestures between the two computers! The system will automatically detect when images are open, coordinate between sender and receiver, and transfer files seamlessly.

---

**Need help?** Check the console output for detailed status messages and error information.