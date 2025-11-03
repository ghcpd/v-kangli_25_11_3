# 🚀 Getting Started with CollabDocs

Welcome! This guide will help you get CollabDocs up and running in minutes.

---

## 📋 Prerequisites

Before you begin, ensure you have:
- ✅ Python 3.7 or higher installed
- ✅ pip (Python package manager)
- ✅ A modern web browser (Chrome, Firefox, Edge, Safari)
- ✅ ~100MB free disk space

### Check Your Python Version

```bash
python --version
# or
python3 --version
```

If you don't have Python, download it from: https://www.python.org/downloads/

---

## ⚡ Quick Start (30 seconds)

The fastest way to get started:

### Option 1: One-Command Start

```bash
python quickstart.py
```

This will:
1. ✓ Check Python version
2. ✓ Create virtual environment
3. ✓ Install dependencies
4. ✓ Verify all files
5. ✓ Start the server

### Option 2: Automated Setup Scripts

**Windows:**
```powershell
setup.bat
python app.py
```

**Linux/Mac:**
```bash
chmod +x setup.sh
./setup.sh
python app.py
```

### Option 3: Docker (If you have Docker installed)

```bash
docker-compose up --build
```

---

## 📝 Step-by-Step Setup

If you prefer manual control:

### Step 1: Navigate to Project Directory

```bash
cd v-kangli_25_11_3
```

### Step 2: Create Virtual Environment

**Windows:**
```powershell
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

You should see:
```
Successfully installed Flask-3.0.0 Flask-SocketIO-5.3.5 Flask-Login-0.6.3 ...
```

### Step 4: Start the Server

```bash
python app.py
```

You should see:
```
============================================================
CollabDocs Server Starting
============================================================
Access the application at: http://localhost:5000
============================================================
```

---

## 🌐 Access the Application

Once the server is running:

1. Open your browser
2. Navigate to: **http://localhost:5000**
3. You'll be redirected to the login page

---

## 👤 Create Your First Account

### Register a New User

1. Click **"Register here"** on the login page
2. Enter a username (minimum 3 characters)
   - Example: `alice`
3. Enter a password (minimum 6 characters)
   - Example: `password123`
4. Confirm your password
5. Click **"Register"**

You'll see: ✅ "Registration successful. Redirecting to login..."

### Login

1. Enter your username: `alice`
2. Enter your password: `password123`
3. Click **"Log In"**

You'll be redirected to the collaborative editor!

---

## ✏️ Your First Edit

### Single User Editing

1. After login, you'll see a large text area
2. Start typing: `Hello, CollabDocs!`
3. Notice the status bar shows: "Typing..."
4. After 400ms of no typing: "Changes saved"
5. Check the right sidebar for version history
6. You should see your edit listed with:
   - Your username
   - Timestamp
   - "Added X characters"

---

## 👥 Test Collaboration

### Open Multiple Users

1. **Keep your first browser window open** (logged in as `alice`)
2. Open a **new browser window** or **Incognito mode**
3. Navigate to: http://localhost:5000
4. Click **"Register here"**
5. Create a second user:
   - Username: `bob`
   - Password: `password123`
6. Login as `bob`

### Watch Real-Time Sync

1. In **Alice's window**, notice the user count: "Currently online: 2"
2. In **Bob's window**, also shows: "Currently online: 2"
3. In **Alice's window**, type: "Hello from Alice!"
4. Watch **Bob's window** - the text appears automatically!
5. In **Bob's window**, type: "Hi Alice, this is Bob!"
6. Watch **Alice's window** - Bob's text appears!

🎉 **Congratulations!** You're now collaborating in real-time!

---

## ⚠️ Test Conflict Detection

### Create a Conflict

1. In both windows, click on the **same position** in the text (e.g., middle of the document)
2. In **Alice's window**, type quickly: "ALICE EDITING"
3. In **Bob's window**, type quickly: "BOB EDITING"

### What Happens

- A **yellow warning banner** appears: "⚠️ Concurrent edit detected"
- The editor **border turns red**
- Check browser console (F12) for conflict details
- The warning clears after 5 seconds
- The **last person to finish typing wins** (Last Write Wins)

---

## 📜 Check Version History

1. Look at the **right sidebar** labeled "Version History"
2. You should see entries like:
   ```
   👤 alice
   🕒 2 minutes ago
   Added 18 characters
   ```
3. Each edit creates a new version entry
4. Only the **last 10 versions** are kept
5. The list updates automatically every 10 seconds

---

## 🧪 Run Automated Tests

Want to verify everything is working correctly?

**Windows:**
```powershell
run_test.bat
```

**Linux/Mac:**
```bash
chmod +x run_test.sh
./run_test.sh
```

The test script will:
1. ✓ Check all dependencies
2. ✓ Verify file structure
3. ✓ Test server startup
4. ✓ Validate code quality
5. ✓ Generate a detailed report

Test report saved to: `test_report_YYYYMMDD_HHMMSS.txt`

---

## 📚 What to Try Next

### Feature Exploration

1. **User Presence**
   - Open 3-5 browser windows
   - Login as different users
   - Watch the user count update

2. **Debounce Effect**
   - Open browser DevTools (F12)
   - Go to Network tab
   - Type rapidly for 5 seconds
   - See how few requests are sent (~12 vs ~500 without debounce)

3. **Version History Limit**
   - Make 15 different edits
   - Check version history
   - Only last 10 are shown

4. **Connection Status**
   - Stop the server (Ctrl+C)
   - Watch status bar change to "Disconnected"
   - Restart server
   - Status returns to "Connected"

### Advanced Testing

5. **Performance Testing**
   - Run: `python demo.py`
   - See detailed performance metrics
   - Learn about all features

6. **Code Inspection**
   - Open `app.py` in your editor
   - Read the well-commented code
   - Understand the implementation

7. **UI Customization**
   - Edit `templates/index.html`
   - Change colors, fonts, layout
   - Refresh browser to see changes

---

## 🐛 Troubleshooting

### Server Won't Start

**Problem:** Port 5000 already in use

**Solution:**
```python
# Edit app.py, line 252:
socketio.run(app, host='0.0.0.0', port=5001, debug=True)
```

### Dependencies Won't Install

**Problem:** `pip install` fails

**Solution:**
```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Try again
pip install -r requirements.txt
```

### WebSocket Not Connecting

**Problem:** Changes don't sync between users

**Solution:**
1. Check firewall settings
2. Ensure port 5000 is open
3. Try different browser
4. Check browser console (F12) for errors

### Login Not Working

**Problem:** Can't login even with correct credentials

**Solution:**
1. Clear browser cookies
2. Try Incognito/Private mode
3. Check if server is running
4. Restart the server

### Changes Not Visible

**Problem:** Typing but changes don't appear in other windows

**Solution:**
1. Check "Currently online" count - should be > 1
2. Open browser DevTools → Network tab
3. Filter by "WS" to see WebSocket connection
4. Ensure both users are logged in (not just on login page)

---

## 📖 Next Steps

Now that you're up and running:

1. **Read the Documentation**
   - `README.md` - Complete documentation
   - `FEATURE_GUIDE.md` - Detailed feature testing
   - `QUICK_REFERENCE.md` - Command cheat sheet
   - `ARCHITECTURE.md` - System design

2. **Explore the Code**
   - `app.py` - Backend implementation
   - `static/client.js` - Frontend logic
   - `templates/` - UI templates

3. **Run the Demo**
   ```bash
   python demo.py
   ```

4. **Read Test Reports**
   ```bash
   python test_app.py
   ```

---

## 💡 Pro Tips

1. **Multiple Users Testing**
   - Use different browsers (Chrome, Firefox, Edge)
   - Use Incognito/Private windows
   - Use different devices on same network

2. **Debugging**
   - Always have DevTools open (F12)
   - Check Console tab for logs
   - Check Network tab for WebSocket traffic

3. **Performance**
   - Watch the debounce effect in Network tab
   - Monitor memory usage in browser
   - Test with many simultaneous users

4. **Learning**
   - Read the code comments
   - Modify and experiment
   - Break things and fix them!

---

## 🎯 Success Checklist

After following this guide, you should be able to:

- [ ] Start the CollabDocs server
- [ ] Register a new user account
- [ ] Login to the application
- [ ] Edit a document
- [ ] See changes from other users in real-time
- [ ] View version history
- [ ] Trigger conflict detection
- [ ] Understand the user count display
- [ ] Run automated tests
- [ ] Access all documentation

---

## 🎉 You're All Set!

You've successfully set up and tested CollabDocs!

### What You've Learned

✅ How to set up a Python Flask application
✅ How WebSocket real-time communication works
✅ How collaborative editing is implemented
✅ How conflict detection works
✅ How to test web applications

### Share Your Experience

If you built something cool with CollabDocs or learned something new, share it!

---

## 📞 Need Help?

If you get stuck:

1. Check the **Troubleshooting** section above
2. Review the test reports
3. Read `README.md` for detailed info
4. Check `FEATURE_GUIDE.md` for feature details
5. Inspect browser console for errors

---

## 🚀 Ready for More?

Try these challenges:

1. **Add rich text editing** (bold, italic, colors)
2. **Implement user avatars** in the UI
3. **Add document management** (multiple documents)
4. **Create a dark mode** theme
5. **Add export to PDF** functionality
6. **Implement cursor position sharing**

---

**Happy Collaborating! 🎊**

*CollabDocs - Real-time Collaborative Document Editing*

---

Last Updated: November 3, 2025
