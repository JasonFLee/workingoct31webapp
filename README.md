# Daily Assistant Voice Web App

A voice-powered web application that provides interactive access to your calendar events, emails, and tasks using OpenAI's Realtime Voice API.

## Features

- 🎤 **Voice Interaction**: Talk naturally with your assistant using OpenAI's voice mode
- 📅 **Calendar Integration**: Access events from both personal and Dartmouth calendars
- 📧 **Email Summary**: Get briefed on recent emails with interactive read-through
- ✅ **Task Management**: Review tasks from your "You. Everyday" list
- 🔒 **Secure Authentication**: OAuth2 integration with Google services

## Prerequisites

- Python 3.8 or higher
- Google Cloud Platform account
- OpenAI API account with Realtime API access
- Modern web browser with microphone support

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - Google Calendar API
   - Gmail API
   - Google Tasks API
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth 2.0 Client ID"
   - Choose "Desktop app" as the application type
   - Download the JSON file
5. Save the downloaded file as `credentials.json` in this directory

### 3. Configure the Application

The OpenAI API key is already configured in `app.py`. If you need to update it or use a different configuration:

1. Edit `app.py`
2. Update the following variables:
   ```python
   DARTMOUTH_CALENDAR_ID = 'your.dartmouth.email@dartmouth.edu'
   START_OF_DAY_HOUR = 7  # When to consider "today" starts
   OPENAI_API_KEY = 'your-openai-api-key'
   ```

### 4. Set Flask Secret Key (Optional but Recommended)

For production use, set a secure secret key:

```bash
export FLASK_SECRET_KEY='your-secure-random-key-here'
```

Or edit `app.py` and replace the default secret key.

## Running the Application

### Start the Server

```bash
python app.py
```

The server will start on `http://localhost:8000`

### First-Time Use

1. Open your browser and navigate to `http://localhost:8000`
2. You'll be redirected to Google's OAuth consent screen
3. Sign in with your Google account
4. Grant the requested permissions:
   - Read calendar events
   - Read emails
   - Read tasks
5. You'll be redirected back to the application

### Using Voice Mode

1. Click the microphone button to start
2. Wait for "Connected - Speak now!"
3. The assistant will acknowledge it's ready with "ready to go"
4. Start speaking naturally - the assistant will:
   - First read through your calendar events for today
   - Then go through your recent emails
   - Offer to provide more details on any item
   - Help you manage your schedule

## Usage Tips

### Voice Commands

- Say "next" to move to the next item
- Say "yes" or "tell me more" for full email details
- Say "no" or "skip" to move on
- Natural conversation works - just talk normally!

### Navigation

- **Clear Transcript**: Removes all conversation history from the display
- **Logout**: Clears your Google authentication and returns to login

### Data Refresh

- Reload the page to fetch the latest calendar events, emails, and tasks
- The app pulls:
  - Today's calendar events (from 7 AM onwards)
  - Yesterday's emails (or Friday's emails if today is Monday)
  - All tasks from "You. Everyday" task list

## Project Structure

```
webappversiongmailreader/
├── app.py                 # Flask backend with API endpoints
├── requirements.txt       # Python dependencies
├── credentials.json       # Google OAuth credentials (you create this)
├── templates/
│   └── index.html        # Frontend with voice interface
└── README.md             # This file
```

## API Endpoints

- `GET /` - Main application page
- `GET /login` - Initiate Google OAuth flow
- `GET /oauth2callback` - OAuth callback handler
- `GET /logout` - Clear session
- `GET /api/config` - Get OpenAI API key and instructions
- `GET /api/calendar` - Fetch today's calendar events
- `GET /api/emails` - Fetch recent emails
- `GET /api/tasks` - Fetch tasks from "You. Everyday"

## Troubleshooting

### "Setup Required" Message

Make sure you've created and placed your `credentials.json` file in the project directory.

### "Not authenticated" Errors

Clear your browser cookies or visit `/logout` and log in again.

### Voice Not Working

1. Check browser console for errors
2. Ensure microphone permissions are granted
3. Verify OpenAI API key has Realtime API access
4. Try a different browser (Chrome/Edge recommended)

### "Could not access Dartmouth calendar"

Update `DARTMOUTH_CALENDAR_ID` in `app.py` with the correct calendar email, or ensure the calendar is shared with your Google account.

### API Rate Limits

If you hit rate limits:
- Google APIs: Check your quota in Google Cloud Console
- OpenAI API: Check your usage dashboard

## Security Notes

- Never commit `credentials.json` to version control
- Keep your OpenAI API key secure
- The Flask secret key should be changed for production
- Run behind HTTPS in production environments
- Consider implementing session timeouts

## Browser Compatibility

- ✅ Chrome/Edge 89+
- ✅ Firefox 88+
- ✅ Safari 14.1+
- ❌ Internet Explorer (not supported)

## Known Limitations

- Requires modern browser with WebRTC support
- OpenAI Realtime API requires active internet connection
- Voice recognition accuracy depends on microphone quality
- Email body limited to 2000 characters per email
- Maximum 100 emails fetched per session

## Future Enhancements

- [ ] Add ability to reply to emails via voice
- [ ] Calendar event creation via voice commands
- [ ] Task completion and creation
- [ ] Multiple language support
- [ ] Dark mode UI
- [ ] Mobile app version
- [ ] Offline mode with cached data

## Support

For issues related to:
- **Google APIs**: Check [Google API Documentation](https://developers.google.com/calendar)
- **OpenAI Realtime API**: Visit [OpenAI Documentation](https://platform.openai.com/docs/)
- **Flask**: See [Flask Documentation](https://flask.palletsprojects.com/)

## License

This is a personal project. Modify and use as needed.
