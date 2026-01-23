import json
import praw
import requests
from datetime import datetime

# Reddit API credentials
# Get these from: https://www.reddit.com/prefs/apps
REDDIT_CLIENT_ID = "your_client_id"
REDDIT_CLIENT_SECRET = "your_client_secret"
REDDIT_USER_AGENT = "python:reddit_scraper:v1.0 (by u/yourusername)"

def setup_reddit():
    """Initialize Reddit API connection"""
    reddit = praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT
    )
    return reddit


def search_posts(reddit, subreddit_name, search_query, limit=10):
    """
    Search for posts in a subreddit
    
    Args:
        reddit: PRAW Reddit instance
        subreddit_name: Name of subreddit (without r/)
        search_query: Search term or topic
        limit: Number of posts to retrieve
    """
    print(f"Searching r/{subreddit_name} for: {search_query}")
    
    subreddit = reddit.subreddit(subreddit_name)
    posts_data = []
    
    # Search posts
    for submission in subreddit.search(search_query, limit=limit, sort='relevance'):
        print(f"\nProcessing: {submission.title}")
        
        post_data = extract_post_data(submission)
        posts_data.append(post_data)
    
    return posts_data


def extract_post_data(submission):
    """Extract complete post information including comments and media"""
    
    # Basic post information
    post_data = {
        "title": submission.title,
        "url": f"https://reddit.com{submission.permalink}",
        "author": str(submission.author) if submission.author else "[deleted]",
        "subreddit": str(submission.subreddit),
        "created_utc": datetime.fromtimestamp(submission.created_utc).isoformat(),
        "upvotes": submission.score,
        "upvote_ratio": submission.upvote_ratio,
        "num_comments": submission.num_comments,
        "is_self": submission.is_self,
        "selftext": submission.selftext,
        "post_description": generate_description(submission),
        "images": [],
        "videos": [],
        "external_links": [],
        "comments": []
    }
    
    # Extract media (images/videos)
    post_data = extract_media(submission, post_data)
    
    # Extract comments
    post_data["comments"] = extract_comments(submission)
    
    return post_data


def generate_description(submission):
    """Generate a description of what the post is about"""
    description = f"Post Title: {submission.title}\n\n"
    
    if submission.is_self and submission.selftext:
        # Text post
        text_preview = submission.selftext[:500]
        if len(submission.selftext) > 500:
            text_preview += "..."
        description += f"This is a text post discussing: {text_preview}"
    elif hasattr(submission, 'is_video') and submission.is_video:
        description += "This is a video post."
    elif hasattr(submission, 'post_hint') and submission.post_hint == 'image':
        description += "This is an image post."
    elif submission.url:
        description += f"This is a link post to: {submission.url}"
    
    description += f"\n\nEngagement: {submission.score} upvotes, {submission.num_comments} comments"
    
    return description


def extract_media(submission, post_data):
    """Extract images, videos, and links from post"""
    
    # Check for images
    if hasattr(submission, 'preview'):
        try:
            images = submission.preview['images']
            for image in images:
                source_url = image['source']['url'].replace('&amp;', '&')
                post_data["images"].append(source_url)
        except:
            pass
    
    # Check for gallery
    if hasattr(submission, 'is_gallery') and submission.is_gallery:
        try:
            for item_id in submission.gallery_data['items']:
                media_id = item_id['media_id']
                media_item = submission.media_metadata[media_id]
                if media_item['e'] == 'Image':
                    image_url = media_item['s']['u'].replace('&amp;', '&')
                    post_data["images"].append(image_url)
        except:
            pass
    
    # Check for video
    if hasattr(submission, 'is_video') and submission.is_video:
        try:
            video_url = submission.media['reddit_video']['fallback_url']
            post_data["videos"].append(video_url)
        except:
            pass
    
    # External link
    if not submission.is_self and submission.url:
        post_data["external_links"].append(submission.url)
    
    return post_data


def extract_comments(submission, max_comments=50):
    """Extract comments with username and text"""
    
    comments_data = []
    
    # Load all comments
    submission.comments.replace_more(limit=0)
    
    # Get top-level comments
    for comment in submission.comments.list()[:max_comments]:
        if isinstance(comment, praw.models.Comment):
            comment_data = {
                "username": str(comment.author) if comment.author else "[deleted]",
                "comment": comment.body,
                "upvotes": comment.score,
                "created_utc": datetime.fromtimestamp(comment.created_utc).isoformat(),
                "is_submitter": comment.is_submitter,
                "depth": comment.depth
            }
            comments_data.append(comment_data)
    
    print(f"  Extracted {len(comments_data)} comments")
    
    return comments_data


def download_images(posts_data, output_folder="reddit_images"):
    """Download all images from posts"""
    import os
    
    os.makedirs(output_folder, exist_ok=True)
    
    for i, post in enumerate(posts_data):
        post_folder = os.path.join(output_folder, f"post_{i+1}")
        os.makedirs(post_folder, exist_ok=True)
        
        for j, image_url in enumerate(post["images"]):
            try:
                response = requests.get(image_url)
                if response.status_code == 200:
                    file_ext = image_url.split('.')[-1].split('?')[0]
                    filename = os.path.join(post_folder, f"image_{j+1}.{file_ext}")
                    with open(filename, 'wb') as f:
                        f.write(response.content)
                    print(f"  Downloaded: {filename}")
            except Exception as e:
                print(f"  Error downloading image: {e}")


def main():
    """Main function to run the scraper"""
    
    # Initialize Reddit API
    reddit = setup_reddit()
    
    # Configuration
    SUBREDDIT = "marketing"
    SEARCH_QUERY = "social media strategy"
    NUM_POSTS = 5
    
    # Search and extract posts
    posts_data = search_posts(reddit, SUBREDDIT, SEARCH_QUERY, limit=NUM_POSTS)
    
    # Save to JSON
    output_file = "reddit_data.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(posts_data, f, indent=4, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print(f"✓ Successfully saved {len(posts_data)} posts to {output_file}")
    print(f"{'='*60}")
    
    # Print summary
    for i, post in enumerate(posts_data, 1):
        print(f"\nPost {i}:")
        print(f"  Title: {post['title']}")
        print(f"  Author: {post['author']}")
        print(f"  URL: {post['url']}")
        print(f"  Upvotes: {post['upvotes']}")
        print(f"  Comments: {len(post['comments'])}")
        print(f"  Images: {len(post['images'])}")
        print(f"  Videos: {len(post['videos'])}")
    
    # Optional: Download images
    download_choice = input("\nDownload all images? (y/n): ")
    if download_choice.lower() == 'y':
        download_images(posts_data)


if __name__ == "__main__":
    main()
