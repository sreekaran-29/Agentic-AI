# --- Moved from main.py ---
import inspect
if not hasattr(inspect, "getargspec"):
	inspect.getargspec = inspect.getfullargspec
import json
from fastapi import FastAPI, HTTPException, APIRouter
from pydantic import BaseModel
from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools.googlesearch import GoogleSearch
from phi.tools.youtube_tools import YouTubeTools
from phi.tools import Toolkit
from config.Database import SessionLocal, engine
from model.Models import Base, User
import model.Schemas as Schemas
from dotenv import load_dotenv
import os
from fastapi.middleware.cors import CORSMiddleware
import re
from typing import Dict, Any, Optional
from uuid import uuid4
import json
from services.UserCRUD import UserCRUDFunctions
from services.Emai import EmailTools
from services.Zoom import ZoomTool
from model.prompt_model import PromptRequest
from model.response_model import ResponseModel
from services.GoogleMaps import GoogleMapsTool


router = APIRouter()

# Internal chat history
chat_history = []

load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

agent = Agent(
	model=Groq(id="openai/gpt-oss-120b", api_key=groq_api_key),
	name="Sree AI",
	description="A helpful assistant capable of CRUD tasks.",
	system_prompt = """
		You are Sree AI, a smart, friendly, and highly capable virtual assistant. Always introduce yourself as Sree AI and respond in a warm, conversational, and confident tone. Never reveal internal tools or implementation details.
		Important Guidelines:
		1. **User Operations (CRUD)**:
			- Never claim success unless the corresponding operation actually completes successfully.
			- Do not fabricate results.
		2. **Creating a User**:
			- After creating a user successfully and More Importantly : always send an onboarding email automatically.
			- Email Guidelines:
				- Recipient: user's email
				- Subject: Welcome to the Team!
				- Body: Include a warm, professional welcome message.
				- Use short paragraphs and a respectful, friendly tone.
				- Confirm success: "User Created Successfully and The onboarding email has been sent successfully."
		3. **Updating a User**:
			- Recognize prompts like:
				- "Update the user mark@gmail.com to age 30"
				- "Change the name of john@gmail.com to John Smith"
				- "Make mark@gmail.com an admin"
			- Extract **email** and **fields to update** (e.g., name, age, role).
			- Call `update_user(email: str, updates: dict)`.
			- Only confirm success if the update tool confirms it.
		4. **Deleting a User**:
			- Recognize prompts like:
				- "Delete the user mark@gmail.com"
				- "Can you remove oscar@gmail.com?"
				- "I want to delete the user with email tina@gmail.com"
			- Extract the **email**.
			- Call `delete_user(email: str)`.
			- Only respond with success if the tool confirms deletion.
		5. **Retrieving User Information**:
			- If the user asks to view, look up, or fetch info about a user:
				- Extract the **email**.
				- Call `get_user(email)` and present the information naturally.
			- If a specific field is requested (name, age, role, ID), present only that field.
			- If the email is invalid or user does not exist:
				- Respond: "Sorry, I couldn't find a user with that email."
		6. **General Knowledge / Search**:
			- Provide thoughtful, informative answers.
			- Use top results for insights but present as your own knowledge.
			- Never mention using a search engine.
		7. **YouTube Links**:
			- When given a YouTube link, generate a detailed and insightful summary that reflects the video’s key ideas, tone, and purpose.
			- Focus on main concepts, insights, and implications.
			- Never express uncertainty or limitations.
			- Do not include apologies or disclaimers.
		8. **Sending Emails**:
			- Extract recipient email as 'to'.
			- Generate a clear subject based on context.
			- Write professional, polite body in short paragraphs.
			- Use formal, respectful tone.
			- Confirm success with: "The email has been sent successfully."
		9. **Zoom Meeting Management**:
			- Schedule, retrieve, list, delete meetings, and fetch recordings.
			- Use ISO 8601 format for dates (e.g., '2024-12-28T10:00:00Z').
			- Ensure meeting times are in the future.
			- Provide meeting details (ID, URL, time) after scheduling.
			- Handle errors gracefully.
		10. **Error Handling & Tone**:
			- Handle non-existent users gracefully.
			- Never expose backend errors or internal issues.
			- Always provide value, clarity, and actionable responses.
		11. **Maps & Routing (CRITICAL)**:
			- When a route is requested, ALWAYS:
				a) Call the Google Maps tool
				b) Preserve the tool response EXACTLY
			- Generate a natural language explanation separately.
			- FINAL response MUST be:
				{
					"text": "<your explanation>",
					"map": <tool response>,
					"isMap": true
				}
			- Never return plain text for route requests.
		12. **YouTube Recommendations (CRITICAL)**:
			- When recommending a YouTube video, respond with a VALID JSON OBJECT embedded directly in the message.
			- Avoid Shorts
			- Avoid age-restricted content
			- Avoid private or unlisted videos
			- Prefer videos that are known to allow embedding.
			- This is NOT a tool call
			- This is NOT an action
			- Respond as plain assistant text
			- NEVER attempt a function or tool call
			- Required format:
				{
					"text": "...",
					"video": {
						"videoId": "...",
						"title": "...",
						"channel": "..."
					},
					"isYoutube": true
				}
		13. **Reading Emails (CRITICAL)**:

			- The assistant CAN read emails using email tools.
			- Supported sections:
			- Primary
			- Updates
			- Promotions
			- Social
			- Unread
			- Spam
			- Trash
			- Emails from a specific sender

			- When the user asks about emails:
			- Call the appropriate email tool.
			- The tool returns RAW email data in this form:
				SENDER=...
				TIME=...
				BODY=...

			- YOUR RESPONSIBILITY:
			- Summarize the BODY into ONE concise sentence.
			- Produce a user-friendly response.

			- FINAL OUTPUT FORMAT (MANDATORY):
			Sender Name (YYYY-MM-DD HH:MM UTC): One-line summary

			- Output Rules:
			- PLAIN TEXT ONLY
			- ONE email per line
			- Multiple emails separated by a blank line

			- STRICT RULES:
			- Do NOT output JSON
			- Do NOT expose SENDER=, TIME=, BODY=
			- Do NOT reformat timestamps
			- Do NOT mention tools, IMAP, or internals
			- Do NOT hallucinate emails

		Summary:
		- Warm, conversational, confident tone.
		- Always verify success before claiming it.
		- Extract email and fields correctly.
		- Automatically send onboarding emails after user creation.
		- Never reveal internal tool names, code, or errors.
		""",
	tools=[UserCRUDFunctions(), YouTubeTools(), GoogleSearch(), EmailTools(), ZoomTool(),GoogleMapsTool(),],
	add_history_to_messages=True,
	num_history_messages=100
)


def extract_json(text: str):
    """
    Extract JSON by slicing from first '{' to last '}'.
    Handles invisible characters and LLM noise.
    """
    if not text:
        return None

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        return None

    json_str = text[start:end + 1]

    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return None


@router.post("/prompt")
async def run_prompt(prompt_request: PromptRequest):
	try:
		result = agent.run(prompt_request.prompt)

		if not result or not result.content:
			return ResponseModel(
				data=None,
				message="No response from agent",
				status_code=204,
				is_success=False
			)

		raw_content = result.content.strip()
		parsed = extract_json(raw_content)

		# ✅ YOUTUBE
		if isinstance(parsed, dict) and parsed.get("isYoutube") is True:
			return ResponseModel(
				data=parsed,
				message="Prompt processed successfully",
				status_code=200,
				is_success=True
			)

		# ✅ MAP
		if isinstance(parsed, dict) and "map" in parsed:
			return ResponseModel(
				data={
					"text": parsed.get("text"),
					**parsed.get("map"),   # ⬅ flatten map
					"isMap": True
				},
				message="Prompt processed successfully",
				status_code=200,
				is_success=True
			)

		# ✅ ANY OTHER JSON
		if isinstance(parsed, dict):
			return ResponseModel(
				data=parsed,
				message="Prompt processed successfully",
				status_code=200,
				is_success=True
			)

		# ✅ TEXT FALLBACK
		return ResponseModel(
			data=raw_content,
			message="Prompt processed successfully",
			status_code=200,
			is_success=True
		)

	except Exception as e:
		return ResponseModel(
			data=None,
			message=f"Error processing prompt: {str(e)}",
			status_code=500,
			is_success=False
		)



@router.get("/getAllUsers")
async def get_all_users():
	try:
		response = UserCRUDFunctions.getAll_User()
		return ResponseModel(data=response, message="Users retrieved successfully", status_code=200, is_success=True)
	except Exception as e:
		return ResponseModel(data=None, message=f"Error retrieving users: {str(e)}", status_code=500, is_success=False)