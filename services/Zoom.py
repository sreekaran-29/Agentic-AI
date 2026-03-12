import os
import json
import requests
from typing import Optional
from phi.tools.toolkit import Toolkit
from phi.utils.log import logger
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()


class ZoomTool(Toolkit):
    def __init__(
        self,
        account_id: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        name: str = "zoom_tool",
    ):
        super().__init__(name)

        self.account_id = account_id or os.getenv("ZOOM_ACCOUNT_ID")
        self.client_id = client_id or os.getenv("ZOOM_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("ZOOM_CLIENT_SECRET")
        self.__access_token = None

        if not self.account_id or not self.client_id or not self.client_secret:
            logger.error("Zoom credentials missing in environment or constructor.")

        self.authenticate()

        self.register(self.schedule_meeting)
        self.register(self.get_upcoming_meetings)
        self.register(self.list_meetings)
        self.register(self.get_meeting_recordings)
        self.register(self.delete_meeting)
        self.register(self.get_meeting)

    def authenticate(self) -> None:
        logger.debug("Authenticating with Zoom...")
        url = "https://zoom.us/oauth/token"
        auth = (self.client_id, self.client_secret)
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        data = {
            "grant_type": "account_credentials",
            "account_id": self.account_id,
        }

        try:
            response = requests.post(
                            url,
                            headers=headers,
                            data=data,
                            auth=auth,
                            verify=False
                        )
            response.raise_for_status()
            token_info = response.json()
            self.__access_token = token_info.get("access_token")
            logger.info("Zoom access token acquired.")
        except requests.RequestException as e:
            logger.error(f"Zoom authentication failed: {e}")
            self.__access_token = None

    def get_access_token(self) -> str:
        if not self.__access_token:
            self.authenticate()
        return str(self.__access_token) if self.__access_token else ""

    def schedule_meeting(self, topic: str, start_time: str, duration: int, timezone: str = "UTC") -> str:
        logger.debug(f"Scheduling meeting: {topic} at {start_time} for {duration} minutes in {timezone}")
        token = self.get_access_token()
        if not token:
            return json.dumps({"error": "Failed to obtain access token"})

        url = "https://api.zoom.us/v2/users/me/meetings"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        data = {
            "topic": topic,
            "type": 2,
            "start_time": start_time,
            "duration": duration,
            "timezone": timezone,
            "settings": {
                "host_video": True,
                "participant_video": True,
                "join_before_host": False,
                "mute_upon_entry": False,
                "audio": "voip",
                "auto_recording": "none"
            }
        }

        try:
            # Validate start_time format (basic check for ISO 8601)
            import re
            if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})?$", start_time):
                return json.dumps({"error": "Invalid start_time format. Use ISO 8601 (e.g., 2025-06-01T10:00:00Z)"})

            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            meeting = response.json()
            result = {
                "message": "Meeting scheduled successfully",
                "meeting_id": meeting["id"],
                "topic": meeting["topic"],
                "start_time": meeting["start_time"],
                "duration": meeting["duration"],
                "join_url": meeting["join_url"],
            }
            return json.dumps(result, indent=2)
        except requests.RequestException as e:
            logger.error(f"Schedule error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Zoom API response: {e.response.text}")
            return json.dumps({"error": str(e), "details": e.response.text if hasattr(e, 'response') and e.response else ""})
    
    def get_upcoming_meetings(self, user_id: str = "me") -> str:
        logger.debug(f"Fetching upcoming meetings for user {user_id}")
        token = self.get_access_token()
        if not token:
            return json.dumps({"error": "Failed to obtain access token"})

        url = f"https://api.zoom.us/v2/users/{user_id}/meetings"
        headers = {"Authorization": f"Bearer {token}"}
        params = {"type": "upcoming", "page_size": 30}

        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            meetings = response.json()
            return json.dumps({
                "message": "Upcoming meetings retrieved",
                "meetings": meetings.get("meetings", [])
            }, indent=2)
        except requests.RequestException as e:
            logger.error(f"Error getting meetings: {e}")
            return json.dumps({"error": str(e)})

    def list_meetings(self, user_id: str = "me", type: str = "scheduled") -> str:
        logger.debug(f"Listing meetings for user {user_id} of type {type}")
        token = self.get_access_token()
        if not token:
            return json.dumps({"error": "Failed to obtain access token"})

        url = f"https://api.zoom.us/v2/users/{user_id}/meetings"
        headers = {"Authorization": f"Bearer {token}"}
        params = {"type": type}

        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            meetings = response.json()
            return json.dumps({
                "message": "Meetings listed",
                "meetings": meetings.get("meetings", [])
            }, indent=2)
        except requests.RequestException as e:
            logger.error(f"List meetings error: {e}")
            return json.dumps({"error": str(e)})

    def get_meeting_recordings(
        self, meeting_id: str, include_download_token: bool = False, token_ttl: Optional[int] = None
    ) -> str:
        logger.debug(f"Fetching recordings for meeting {meeting_id}")
        token = self.get_access_token()
        if not token:
            return json.dumps({"error": "Failed to obtain access token"})

        url = f"https://api.zoom.us/v2/meetings/{meeting_id}/recordings"
        headers = {"Authorization": f"Bearer {token}"}
        params = {}
        if include_download_token:
            params["include_fields"] = "download_access_token"
            if token_ttl is not None:
                params["ttl"] = str(min(token_ttl, 604800))

        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            recordings = response.json()
            return json.dumps({
                "message": "Recordings fetched",
                "recording_count": recordings.get("recording_count", 0),
                "recording_files": recordings.get("recording_files", [])
            }, indent=2)
        except requests.RequestException as e:
            logger.error(f"Recordings error: {e}")
            return json.dumps({"error": str(e)})

    def delete_meeting(self, meeting_id: str, schedule_for_reminder: bool = True) -> str:
        logger.debug(f"Deleting meeting {meeting_id}")
        token = self.get_access_token()
        if not token:
            return json.dumps({"error": "Failed to obtain access token"})

        url = f"https://api.zoom.us/v2/meetings/{meeting_id}"
        headers = {"Authorization": f"Bearer {token}"}
        params = {"schedule_for_reminder": schedule_for_reminder}

        try:
            response = requests.delete(url, headers=headers, params=params)
            if response.status_code == 204:
                return json.dumps({"message": "Meeting deleted", "meeting_id": meeting_id}, indent=2)
            else:
                return json.dumps(response.json(), indent=2)
        except requests.RequestException as e:
            logger.error(f"Delete meeting error: {e}")
            return json.dumps({"error": str(e)})

    def get_meeting(self, meeting_id: str) -> str:
        logger.debug(f"Fetching meeting {meeting_id}")
        token = self.get_access_token()
        if not token:
            return json.dumps({"error": "Failed to obtain access token"})

        url = f"https://api.zoom.us/v2/meetings/{meeting_id}"
        headers = {"Authorization": f"Bearer {token}"}

        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            meeting = response.json()
            return json.dumps({
                "message": "Meeting fetched",
                "meeting_id": meeting.get("id", ""),
                "topic": meeting.get("topic", ""),
                "start_time": meeting.get("start_time", ""),
                "join_url": meeting.get("join_url", "")
            }, indent=2)
        except requests.RequestException as e:
            logger.error(f"Get meeting error: {e}")
            return json.dumps({"error": str(e)})

    def instructions(self) -> str:
        return (
            "Use this tool to interact with Zoom: schedule meetings, "
            "list them, delete, and fetch recordings."
        )
