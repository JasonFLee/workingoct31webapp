"""
Daily Assistant Voice Web App
A Flask application that provides voice interaction with your calendar, emails, and tasks
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import os
import json
from datetime import datetime, timedelta
from functools import wraps

# Allow OAuth over HTTP for local development (REMOVE IN PRODUCTION!)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Google OAuth2 scopes
SCOPES = [
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/tasks.readonly'
]

# Configuration
DARTMOUTH_CALENDAR_ID = 'jason.lee.th@dartmouth.edu'
START_OF_DAY_HOUR = 7
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')

# Assistant instructions (matching your script)
MACHINE_PROMPT = """You are a silent operations assistant.
Do not narrate intentions or process.

do not skip over any single event or any single email dont be brief also tell me the dates and who sent the emails as you read them and the specific times of the calendars events
TASK ORDER:
1) Read TODAY'S CALENDAR (soonest upcoming → later).
   For each event: Title; time range; location (if any). One-line description if useful.
   Respond to "next" by moving on.
2) Then read EMAILS since the cutoff (newest → oldest).
   For each email: who it's from + one-line overview.
   Then ask: "Do you want to know more?"
   If yes: read/paraphrase clearly. If no: next email.
   Skip signatures/footers/unsubscribe blocks.

THREADS: Focus on newest message unless asked for context.
FINISH: Say "That's all for now." Then offer: "Archive, reply, or flag?"

START PHRASE (reply with exactly): ready to go"""


def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'credentials' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def get_credentials():
    """Get credentials from session"""
    if 'credentials' not in session:
        return None

    credentials_dict = session['credentials']
    credentials = Credentials(
        token=credentials_dict['token'],
        refresh_token=credentials_dict.get('refresh_token'),
        token_uri=credentials_dict['token_uri'],
        client_id=credentials_dict['client_id'],
        client_secret=credentials_dict['client_secret'],
        scopes=credentials_dict['scopes']
    )

    # Refresh if expired
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        session['credentials'] = credentials_to_dict(credentials)

    return credentials


def credentials_to_dict(credentials):
    """Convert credentials to dictionary for session storage"""
    return {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }


@app.route('/')
def index():
    """Main page"""
    if 'credentials' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')


@app.route('/login')
def login():
    """Initiate OAuth2 flow"""
    if not os.path.exists('credentials.json'):
        return """
        <h1>Setup Required</h1>
        <p>Please create a credentials.json file with your Google OAuth2 credentials.</p>
        <ol>
            <li>Go to <a href="https://console.cloud.google.com/">Google Cloud Console</a></li>
            <li>Create a new project or select existing</li>
            <li>Enable Calendar API, Gmail API, and Tasks API</li>
            <li>Create OAuth2 credentials (Desktop app type)</li>
            <li>Download and save as credentials.json in this directory</li>
        </ol>
        """

    flow = Flow.from_client_secrets_file(
        'credentials.json',
        scopes=SCOPES,
        redirect_uri=url_for('oauth2callback', _external=True)
    )

    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='false',
        prompt='consent'
    )

    session['state'] = state
    return redirect(authorization_url)


@app.route('/oauth2callback')
def oauth2callback():
    """OAuth2 callback handler"""
    state = session['state']

    flow = Flow.from_client_secrets_file(
        'credentials.json',
        scopes=SCOPES,
        state=state,
        redirect_uri=url_for('oauth2callback', _external=True)
    )

    # Fetch token and ignore scope warnings (additional scopes are ok)
    try:
        flow.fetch_token(authorization_response=request.url)
    except Exception as e:
        # If it's a scope warning, ignore it and continue
        if 'Scope has changed' in str(e):
            pass
        else:
            raise

    credentials = flow.credentials
    session['credentials'] = credentials_to_dict(credentials)

    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    """Clear session"""
    session.clear()
    return redirect(url_for('login'))


@app.route('/api/config')
@login_required
def get_config():
    """Get configuration for frontend"""
    return jsonify({
        'openai_api_key': OPENAI_API_KEY,
        'instructions': MACHINE_PROMPT
    })


@app.route('/api/calendar')
@login_required
def get_calendar():
    """Get today's calendar events"""
    credentials = get_credentials()
    if not credentials:
        return jsonify({'error': 'Not authenticated'}), 401

    try:
        # Calculate today's range
        now = datetime.now()
        today_start = now.replace(hour=START_OF_DAY_HOUR, minute=0, second=0, microsecond=0)
        today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)

        service = build('calendar', 'v3', credentials=credentials)
        events = []

        # Get events from Dartmouth calendar
        try:
            dart_events = service.events().list(
                calendarId=DARTMOUTH_CALENDAR_ID,
                timeMin=today_start.isoformat() + 'Z',
                timeMax=today_end.isoformat() + 'Z',
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            for event in dart_events.get('items', []):
                events.append({
                    'title': event.get('summary', 'Untitled'),
                    'start': event['start'].get('dateTime', event['start'].get('date')),
                    'end': event['end'].get('dateTime', event['end'].get('date')),
                    'location': event.get('location', 'No location'),
                    'description': event.get('description', 'No description'),
                    'calendar': 'Dartmouth'
                })
        except Exception as e:
            print(f"Could not access Dartmouth calendar: {e}")

        # Get events from primary calendar
        primary_events = service.events().list(
            calendarId='primary',
            timeMin=today_start.isoformat() + 'Z',
            timeMax=today_end.isoformat() + 'Z',
            singleEvents=True,
            orderBy='startTime'
        ).execute()

        for event in primary_events.get('items', []):
            events.append({
                'title': event.get('summary', 'Untitled'),
                'start': event['start'].get('dateTime', event['start'].get('date')),
                'end': event['end'].get('dateTime', event['end'].get('date')),
                'location': event.get('location', 'No location'),
                'description': event.get('description', 'No description'),
                'calendar': 'Personal (Gmail)'
            })

        # Sort by start time
        events.sort(key=lambda x: x['start'])

        return jsonify({'events': events, 'count': len(events)})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/emails')
@login_required
def get_emails():
    """Get recent emails"""
    credentials = get_credentials()
    if not credentials:
        return jsonify({'error': 'Not authenticated'}), 401

    try:
        # Calculate cutoff date
        now = datetime.now()
        cutoff_date = now.replace(hour=START_OF_DAY_HOUR, minute=0, second=0, microsecond=0)

        # If Monday, go back to Friday
        if now.weekday() == 0:  # Monday
            cutoff_date -= timedelta(days=3)
        else:
            cutoff_date -= timedelta(days=1)

        service = build('gmail', 'v1', credentials=credentials)

        # Search for emails after cutoff
        after_epoch = int(cutoff_date.timestamp())
        query = f'in:inbox after:{after_epoch}'

        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=100
        ).execute()

        messages = results.get('messages', [])
        emails = []

        for msg in messages:
            # Get full message
            full_msg = service.users().messages().get(
                userId='me',
                id=msg['id'],
                format='full'
            ).execute()

            headers = full_msg['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No subject')
            from_header = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
            date_header = next((h['value'] for h in headers if h['name'] == 'Date'), '')

            # Get body
            body = ''
            if 'parts' in full_msg['payload']:
                for part in full_msg['payload']['parts']:
                    if part['mimeType'] == 'text/plain':
                        if 'data' in part['body']:
                            import base64
                            body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                            break
            elif 'body' in full_msg['payload'] and 'data' in full_msg['payload']['body']:
                import base64
                body = base64.urlsafe_b64decode(full_msg['payload']['body']['data']).decode('utf-8')

            # Truncate body
            if len(body) > 2000:
                body = body[:2000] + '...'

            emails.append({
                'from': from_header,
                'subject': subject,
                'date': date_header,
                'body': body,
                'timestamp': int(full_msg['internalDate']) / 1000
            })

        # Sort by date descending (newest first)
        emails.sort(key=lambda x: x['timestamp'], reverse=True)

        label = 'Friday' if now.weekday() == 0 else 'Yesterday'

        return jsonify({'emails': emails, 'count': len(emails), 'label': label})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tasks')
@login_required
def get_tasks():
    """Get tasks from 'You. Everyday' list"""
    credentials = get_credentials()
    if not credentials:
        return jsonify({'error': 'Not authenticated'}), 401

    try:
        service = build('tasks', 'v1', credentials=credentials)

        # Find the "You. Everyday" task list
        task_lists = service.tasklists().list(maxResults=50).execute()
        you_list = None

        for lst in task_lists.get('items', []):
            if lst['title'].lower().strip() == 'you. everyday':
                you_list = lst
                break

        if not you_list:
            return jsonify({'tasks': [], 'count': 0, 'message': 'No task list named "You. Everyday" found'})

        # Get tasks from the list
        tasks_result = service.tasks().list(tasklist=you_list['id']).execute()
        tasks = []

        for task in tasks_result.get('items', []):
            tasks.append({
                'title': task.get('title', 'Untitled Task'),
                'status': task.get('status', 'unknown'),
                'notes': task.get('notes', ''),
                'due': task.get('due', '')
            })

        return jsonify({'tasks': tasks, 'count': len(tasks)})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
