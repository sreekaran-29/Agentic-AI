from phi.agent import Agent
from phi.tools.googlesearch import GoogleSearch
from phi.tools.youtube_tools import YouTubeTools
from phi.model.groq import Groq
from dotenv import load_dotenv
import os
#import re

# Load environment variables
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

Youtube_agent = Agent(
    model=Groq(
        id="deepseek-r1-distill-llama-70b",
        api_key=groq_api_key
    ),
    tools=[YouTubeTools()],
    show_tool_calls=True,
    description="You are a YouTube agent. Analyze the YouTube video and provide a detailed explanation of title and key points and summary with a minimum of 100 lines."
)

Google_agent = Agent(
    model=Groq(
        id="deepseek-r1-distill-llama-70b",
        api_key=groq_api_key
    ),
    tools=[GoogleSearch()],
    description="You are a news agent that helps users find the latest news.",
    instructions=[
        "Given a topic by the user, respond with 4 latest news items about that topic.",
        "Search for 10 news items and select the top 4 unique items.",
        "Search in English and in French.",
    ]
)


video_url = "https://www.youtube.com/watch?v=mDOqyIk_lLk"
youtube_output = Youtube_agent.run(f"Transcribe this video {video_url}")
transcript = youtube_output.content
print(transcript)

# def extract_section(text, keywords):
#     # Matches lines like **title analysis:** or **title analysis**:
#     # Captures the header text without the colon
#     pattern = re.compile(
#         r"(?:^|\n)\*\*(.+?)\:?\*\*\s*\n(.+?)(?=\n\*\*.+?\:?\*\*|\Z)", 
#         re.DOTALL | re.IGNORECASE
#     )
#     for match in pattern.finditer(text):
#         header = match.group(1).strip().lower()
#         content = match.group(2).strip()
#         if any(keyword.lower() in header for keyword in keywords):
#             return content
#     return ""


# title_section = extract_section(transcript, keywords=["title", "title analysis", "title explanation"])
# keypoints_section = extract_section(transcript, keywords=["key points", "main points", "core ideas"])
# conclusion_section = extract_section(transcript, keywords=["summary", "conclusion", "final thoughts"])

# print("📌 Title Section:\n", title_section)
# print("\n📌 Key Points Section:\n", keypoints_section)
# print("\n📌 Conclusion Section:\n", conclusion_section)

# def extract_subtopics(section_text):
#     lines = section_text.splitlines()
#     subtopics = []
#     for line in lines:
#         stripped = line.strip()
#         if re.match(r"^(\d+\.|\-|\*|\•)", stripped):
#             subtopics.append(stripped.lstrip("0123456789.-•* ").strip())
#     return subtopics

# title_subtopics = extract_subtopics(title_section)
# keypoints_subtopics = extract_subtopics(keypoints_section)
# conclusion_subtopics = extract_subtopics(conclusion_section)

# def search_subtopics(subtopics, google_agent):
#     for topic in subtopics:
#         print(f"\n🔎 Searching Google for: **{topic}**")
#         google_agent.print_response(topic, markdown=True)

# print("\n🧠 Title Subtopics")
# search_subtopics(title_subtopics, Google_agent)

# print("\n🧠 Key Points Subtopics")
# search_subtopics(keypoints_subtopics, Google_agent)

# print("\n🧠 Conclusion Subtopics")
# search_subtopics(conclusion_subtopics, Google_agent)
