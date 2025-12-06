import praw
import os
from google import generativeai as genai


reddit = praw.Reddit(
    client_id="CLIENT_ID",         
    client_secret="CLIENT_SECRET", 
    user_agent="GeminiRedditBot v1.0 (by u/REDDIT_USERNAME)",
    username="REDDIT_USERNAME",
    password="REDDIT_PASSWORD"     
)

# Verify authentication
print(f"Authenticated as: {reddit.user.me()}")

genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))  
model = genai.GenerativeModel('gemini-1.5-flash')  

subreddit_name = "learnpython"  # Change to your target subreddit
subreddit = reddit.subreddit(subreddit_name)

print(f"\nReading top 5 hot posts from r/{subreddit_name}:")
for submission in subreddit.hot(limit=5):
    print(f"- Title: {submission.title}")
    print(f"  Content: {submission.selftext[:200]}...")

target_post = next(subreddit.hot(limit=1))  # Get the hottest post
post_content = f"Title: {target_post.title}\nContent: {target_post.selftext}"

response = model.generate_content(f"Summarize this Reddit post in 2-3 sentences: {post_content}")
gemini_summary = response.text
print(f"\nGemini Summary of the post: {gemini_summary}")

generate_prompt = f"Generate a helpful response to this Reddit post: {post_content}. Keep it under 200 words."
response = model.generate_content(generate_prompt)
gemini_generated_text = response.text
print(f"\nGemini Generated Response: {gemini_generated_text}")

new_post = subreddit.submit(
    title="My AI-Generated Post Based on Hot Topic",
    selftext=gemini_generated_text
)
print(f"\nPosted new submission: {new_post.url}")
