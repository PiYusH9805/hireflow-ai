# Local application monitoring

The monitoring worker saves a local review alert for each recruiter-owned draft job at the first run after each seven-day interval. It counts only applications stored in HireFlow. Age starts at local job creation, not publication. It does not publish jobs, edit descriptions, or send email. If several weeks are missed, the next pass records the current week, not fabricated past snapshots.

Run a pass in the project folder:

```powershell
.\.venv\Scripts\python.exe run_monitoring.py --owner owner@example.com
```

To run it daily while Windows is available, create a Windows Task Scheduler task manually: choose a daily trigger, action **Start a program**, program `D:\PythonProject\hireflow-ai\.venv\Scripts\python.exe`, arguments `D:\PythonProject\hireflow-ai\run_monitoring.py --owner owner@example.com`, and set **Start in** to `D:\PythonProject\hireflow-ai`. Set the task to run under your Windows account. The computer must be running or configured to execute missed tasks. Task Scheduler is not configured automatically by this project.

Ask the assistant: `Check which jobs are due for a seven-day application review`. Saved alerts appear in that response. No push, email, or real-time notification is sent.

In the app, the **Overview** page shows the 10 most recent saved alerts for the signed-in recruiter. **Check for application reviews** runs one local pass immediately; it does not configure a background schedule or send a message.

Use **Review job description** on a saved alert to open that owned Draft in Manage jobs. Edit manually or use **Suggest an AI revision**. Review the suggestion and explicitly approve its save; neither option publishes a job. Archived or unavailable roles must be reviewed in Manage jobs.
