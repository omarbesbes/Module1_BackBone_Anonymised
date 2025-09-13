import os
import base64
from email.message import EmailMessage

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

def get_credentials_email():
    SCOPES = ['https://www.googleapis.com/auth/drive','https://www.googleapis.com/auth/gmail.compose']
    creds = None
    token_path = 'token.json'
    
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if creds and creds.valid:
        # OK, rien à faire
        pass
    elif creds and creds.expired and creds.refresh_token:
        # Tenter un refresh
        try:
            creds.refresh(Request())
        except Exception as e:
            print("Erreur lors du refresh. Besoin de ré-authentifier via l'UI.", e)
            raise Exception("REFRESH_ERROR")
    else:
        # Soit pas de creds, soit pas de refresh_token. 
        # => on ne peut pas auto-régénérer, 
        # => on doit faire la re-auth en cliquant sur le bouton
        raise Exception("NO_VALID_TOKEN")

    # A ce stade, creds est valide
    return creds

def gmail_send_message(subject, body, to_email, from_email):
  """Create and send an email message
  Print the returned  message id
  Returns: Message object, including message id

  Load pre-authorized user credentials from the environment.
  TODO(developer) - See https://developers.google.com/identity
  for guides on implementing OAuth2 for the application.
  """
  creds = get_credentials_email()

  try:
    service = build("gmail", "v1", credentials=creds)
    message = EmailMessage()

    message.set_content(body)

    message["To"] = to_email
    message["From"] = from_email
    message["Subject"] = subject

    # encoded message
    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

    create_message = {"raw": encoded_message}
    # pylint: disable=E1101
    send_message = (
        service.users()
        .messages()
        .send(userId="me", body=create_message)
        .execute()
    )
    print(f'Message Id: {send_message["id"]}')
  except HttpError as error:
    print(f"An error occurred: {error}")
    send_message = None
  return send_message
