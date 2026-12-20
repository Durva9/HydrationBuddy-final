# 💧 Hydration Buddy – Animated Desktop Water Reminder

Hydration Buddy is a lightweight Python-based desktop application that helps users maintain healthy hydration habits through automatic water reminders and an animated desktop companion.

Instead of using traditional notification messages, Hydration Buddy features an animated character that walks onto the desktop, reminds users to drink water, and performs a drinking animation when they confirm their water intake.

The application runs in the background and provides convenient controls through the Windows system tray.

## 📌 Project Overview

Hydration Buddy is designed for people who spend long hours working, studying, or coding on their computers and often forget to drink enough water.

The application periodically displays an animated character that encourages users to drink water.

Users can confirm their water intake, snooze reminders, track their daily glass count, and control reminder notifications directly from the system tray.

The project focuses on making hydration tracking simple, interactive, and engaging.

## ✨ Features

### 1. 🎭 Animated Desktop Companion
- Animated character walks onto the desktop.
- Character displays a water-drinking reminder.
- Smooth walking animation.
- Animated drinking sequence.
- Character walks away after the interaction.
- Transparent, borderless popup window.

### 2. ⏰ Automatic Water Reminders
- Automatically displays reminders at configured intervals.
- Default reminder interval of 30 minutes.
- Customizable reminder interval through configuration.
- Prevents overlapping reminder timers.

### 3. 💧 Water Intake Tracking
- Record water intake using the confirmation button.
- Track the number of glasses consumed during the day.
- Save daily hydration count.
- Automatically reset the count when a new day starts.
- Default configured daily goal of 8 glasses.

### 4. 😴 Snooze Functionality
- Snooze reminders for 10 minutes.
- Postpone reminders without closing the application.
- Automatically reschedule the next reminder.

### 5. 🖥️ System Tray Integration
The application runs in the background with a system tray icon.

Available options:

- Show buddy now.
- Log a glass now.
- Snooze 10 minutes.
- Pause reminders.
- Resume reminders.
- Quit application.

### 6. 💾 Local Data Storage
- Store hydration information using JSON.
- Save application configuration.
- Maintain daily water intake count.
- Store error logs for troubleshooting.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Tkinter | Desktop GUI and popup windows |
| Pillow (PIL) | Image processing and animation |
| Pystray | System tray integration |
| JSON | Local data storage |
| Threading | Background tray operations |
| Queue | Communication between threads |

## 📂 Project Structure

```text
HydrationBuddy-final/
│
├── assets/
│   └── walk/
│       ├── f_001.png
│       ├── f_002.png
│       ├── ...
│       └── f_144.png
│
├── hydration_buddy.pyw
│
├── hydration buddy.mp4
│
└── requirements.txt
```

### File Descriptions

- `hydration_buddy.pyw`: Main application and reminder logic.
- `assets/walk/`: Contains walking and drinking animation frames.
- `hydration buddy.mp4`: Source animation video.
- `requirements.txt`: Required Python libraries.

## ⚙️ Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3
- pip
- Git
- Windows operating system (recommended)
- VS Code (optional)

### Step 1: Clone the Repository

```bash
git clone https://github.com/Durva9/HydrationBuddy-final.git
```

### Step 2: Navigate to the Project Directory

```bash
cd HydrationBuddy-final
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment:

**Windows:**

```bash
venv\Scripts\activate
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

Note: The application uses Windows-specific transparent-window behavior, so Linux and macOS may require code changes.

### Step 4: Install Dependencies

Install the required Python libraries:

```bash
pip install -r requirements.txt
```

The requirements file contains:

```text
pillow
pystray
```

Tkinter is also required and is normally included with standard Python installations. On some Linux installations, it must be installed separately.

### Step 5: Verify Animation Assets

Make sure the following folder exists:

```text
assets/walk/
```

The application requires 144 PNG animation frames:

```text
f_001.png
f_002.png
...
f_144.png
```

Do not remove or rename the animation files.

### Step 6: Run the Application

Start the application using:

```bash
python hydration_buddy.pyw
```

Alternatively, on Windows:

```bash
pythonw hydration_buddy.pyw
```

The application will start in the background and display its icon in the system tray.

## 🚀 How to Use

1. Launch Hydration Buddy.
2. Find the water-drop icon in the Windows system tray.
3. Wait for the automatic reminder or select "Show buddy now".
4. The animated character walks onto your desktop.
5. Select "I DRANK" after drinking water.
6. The application records your water intake.
7. Select "SNOOZE" if you want to postpone the reminder.
8. Use the system tray menu to pause, resume, or quit the application.

## ⚙️ Default Configuration

The application creates a local configuration file automatically.

Default settings:

```json
{
    "reminder_minutes": 30,
    "snooze_minutes": 10,
    "daily_goal": 8
}
```

| Setting | Default Value | Description |
|---|---|---|
| reminder_minutes | 30 | Time between reminders |
| snooze_minutes | 10 | Snooze duration |
| daily_goal | 8 | Daily glass-count goal |

Configuration is stored in:

```text
~/HydrationBuddy/config.json
```

## 💾 Data Storage

Hydration Buddy stores its data locally rather than using a remote database.

Application data directory:

```text
~/HydrationBuddy/
```

Generated files:

| File | Purpose |
|---|---|
| `hydration_data.json` | Stores daily water intake |
| `config.json` | Stores application settings |
| `error.log` | Stores application error details |

The daily water count is automatically reset when the date changes.

## 🔄 Application Workflow

1. Application starts.
2. System tray icon is initialized.
3. Reminder timer is scheduled.
4. Animated character appears.
5. User confirms water intake or snoozes.
6. Hydration count is updated when drinking is confirmed.
7. Data is saved locally.
8. The next reminder is scheduled.

## ⚠️ Troubleshooting

### 1. Module Not Found Error

Install the dependencies again:

```bash
pip install -r requirements.txt
```

### 2. Missing Animation Assets

If the application displays a missing assets error, verify that:

```text
assets/walk/
```

exists and contains all 144 PNG files.

### 3. Tkinter Not Found

Verify that Tkinter is available:

```bash
python -m tkinter
```

If it is unavailable, install the appropriate Tkinter package for your Python installation.

### 4. Application Does Not Appear

- Check the Windows system tray.
- Verify that the Python process is running.
- Run the application using `python hydration_buddy.pyw` to see possible error messages.
- Inspect the generated `error.log` file.

## 🔐 Privacy

- Hydration data is stored locally.
- No user account is required.
- No remote database is required.
- The application does not require an internet connection for its core functionality.

## 🎯 Learning Outcomes

This project demonstrates practical knowledge of:

- Python desktop application development.
- GUI development using Tkinter.
- Image processing using Pillow.
- Sprite-based animation.
- System tray integration.
- Background threading.
- Timer scheduling.
- Local JSON data persistence.
- Desktop notification systems.

## 🔮 Future Enhancements

Possible future improvements include:

- Customizable reminder schedules through a settings interface.
- Weekly and monthly hydration analytics.
- Hydration progress charts.
- Multiple animated companion characters.
- Windows startup integration.
- Customizable daily hydration goals.
- Cross-platform desktop support.

## 📜 License

Please refer to the repository for licensing information.

---

**Project Name:** Hydration Buddy

**Project Type:** Desktop Application

**Programming Language:** Python

**GUI Framework:** Tkinter

**Storage:** Local JSON Files

**Purpose:** Automated Water Reminders and Daily Hydration Tracking
