
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent.parent
CLIENT_SECRET = BASE_DIR / "client_secret.json"
TOKEN_FILE = BASE_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def main():
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError("client_secret.json not found in project root.")

    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_FILE), SCOPES
        )

        if credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
                print("Existing OAuth token refreshed successfully.")

            except RefreshError as error:
                if "invalid_grant" not in str(error):
                    raise

                print(
                    "Existing refresh token is invalid or revoked. "
                    "Starting fresh Google authorization."
                )
                credentials = None

    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CLIENT_SECRET), SCOPES
        )

        credentials = flow.run_local_server(
            port=0,
            prompt="consent",
            access_type="offline",
        )

    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=credentials)

    response = youtube.channels().list(
        part="snippet",
        mine=True,
    ).execute()

    channels = response.get("items", [])

    if not channels:
        print("Authentication succeeded, but no YouTube channel was found.")
        return

    for channel in channels:
        print("\nYouTube authentication successful!")
        print("Channel:", channel["snippet"]["title"])
        print("Channel ID:", channel["id"])

    print("\nOAuth token saved successfully.")


if __name__ == "__main__":
    main()
