import datetime as dt
import os.path
import sys
import json

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# read only access to google calendar
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

def get_credentials():
  
  """Shows basic usage of the Google Calendar API.
  Prints the start and name of the next 10 events on the user's calendar.
  """
  creds = None
  # The file token.json stores the user's access and refresh tokens, and is
  # created automatically when the authorization flow completes for the first
  # time.
  if os.path.exists("token.json"):
    try:
      creds = Credentials.from_authorized_user_file('token.json', SCOPES)
      print("token exsits and loaded")
    except Exception as e:
        print(f"Error loading token.json: {e}")
        creds = None
        
  # If there are no (valid) credentials available, let the user log in.
  if not creds or not creds.valid:
    if creds and creds.expired and creds.refresh_token:
      try:
        creds.refresh(Request())
        print("Refreshed access token.")
      except Exception as e:
        print(f"Failed to refresh token: {e}")
        creds = None
    else:
      try:
          flow = InstalledAppFlow.from_client_secrets_file(
              'credentials.json', SCOPES)
          creds = flow.run_local_server(port=0)
      except FileNotFoundError:
          print("Missing credentials.json. Exiting.")
          sys.exit(1)
      except Exception as e:
          print(f"OAuth flow error: {e}")
          sys.exit(1)
      # Save the credentials for the next run
      with open("token.json", "w") as token:
        token.write(creds.to_json())
        
  service = build("calendar", "v3", credentials=creds)
  return service
          
def get_time_range_for_day(date):
  start_of_day = dt.datetime.combine(date, dt.time.min)
  end_of_day = dt.datetime.combine(date, dt.time.max)
  time_min = start_of_day.isoformat() + 'Z'
  time_max = end_of_day.isoformat() + 'Z'
  return time_min, time_max
        
def getEventByDate(date):
  service = get_credentials()
  
  time_min, time_max = get_time_range_for_day(date)
  try:      
    event_result = (
    service.events()
    .list(
      calendarId="primary",
      timeMin=time_min,
      timeMax=time_max,
      maxResults=10,
      singleEvents=True,
      orderBy="startTime",
    )
    .execute()
    )
    events = event_result.get("items", [])
    return events
          
  except HttpError as error:
      print("An error occured:", error)
  except Exception as e:
    print("error: ", e)

def getToday(date):
  print("SUS")
