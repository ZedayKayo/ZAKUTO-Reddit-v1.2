import os
import sys
import json
import requests
import time
import argparse
from pathlib import Path
from typing import List, Dict, Optional

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import STORY_OUTPUT_DIR as OUTPUT_DIR
from utils.niche_loader import NicheLoader

# Set up logger
logger = setup_logger(__name__)

class RedditStoryFetcher:
    """Fetches stories from Reddit using the Reddit API."""
    
    def __init__(self):
        """Initialize the Reddit API client with credentials."""
        # Load credentials from environment variables
        self.client_id = os.getenv('REDDIT_CLIENT_ID')
        self.client_secret = os.getenv('REDDIT_CLIENT_SECRET')
        
        if not self.client_id or not self.client_secret:
            raise ValueError("Reddit API credentials not found. Please set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in your .env file")
            
        self.user_agent = "RedditStoryFetcher/1.0"
        self.base_url = "https://oauth.reddit.com"
        self.auth_url = "https://www.reddit.com/api/v1/access_token"
        self.access_token = None
        self.used_stories_file = os.path.join(OUTPUT_DIR, "used_stories.json")
        self.used_story_ids = self._load_used_stories()
        self._authenticate()
        
    def _load_used_stories(self) -> set:
        """Load previously used story IDs from file."""
        try:
            if os.path.exists(self.used_stories_file):
                with open(self.used_stories_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return set(data.get('used_ids', []))
            return set()
        except Exception as e:
            logger.error(f"Error loading used stories: {e}")
            return set()
            
    def _save_used_stories(self):
        """Save used story IDs to file."""
        try:
            os.makedirs(OUTPUT_DIR, exist_ok=True)
            with open(self.used_stories_file, 'w', encoding='utf-8') as f:
                json.dump({'used_ids': list(self.used_story_ids)}, f)
        except Exception as e:
            logger.error(f"Error saving used stories: {e}")
    
    def _authenticate(self):
        """Authenticate with Reddit API and get access token."""
        try:
            auth_data = {
                'grant_type': 'client_credentials'
            }
            
            headers = {
                'User-Agent': self.user_agent
            }
            
            auth = (self.client_id, self.client_secret)
            
            response = requests.post(
                self.auth_url,
                data=auth_data,
                headers=headers,
                auth=auth
            )
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                logger.info("Successfully authenticated with Reddit API")
            else:
                logger.error(f"Failed to authenticate: {response.status_code} - {response.text}")
                raise Exception("Authentication failed")
                
        except Exception as e:
            logger.error(f"Error during authentication: {str(e)}")
            raise
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make authenticated request to Reddit API."""
        if not self.access_token:
            raise Exception("Not authenticated")
        
        headers = {
            'Authorization': f'bearer {self.access_token}',
            'User-Agent': self.user_agent
        }
        
        url = f"{self.base_url}/{endpoint}"
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 401:
                logger.warning("Access token expired, re-authenticating...")
                self._authenticate()
                headers['Authorization'] = f'bearer {self.access_token}'
                response = requests.get(url, headers=headers, params=params)
                return response.json() if response.status_code == 200 else {}
            else:
                logger.error(f"API request failed: {response.status_code} - {response.text}")
                return {}
                
        except Exception as e:
            logger.error(f"Error making request: {str(e)}")
            return {}
    
    def fetch_stories_from_niche(self, niche_name: str, sort: str = "top", 
                               limit: int = 10, time_filter: str = "week") -> List[Dict]:
        """
        Fetch stories for a specific niche using its configured subreddit.
        
        Args:
            niche_name: Name of the niche to fetch stories for
            sort: Sort method (hot, new, top, rising)
            limit: Number of posts to fetch
            time_filter: Time filter for 'top' sort
            
        Returns:
            List of story dictionaries
        """
        niche_loader = NicheLoader()
        subreddit = niche_loader.get_subreddit_for_niche(niche_name)
        
        if not subreddit:
            logger.error(f"Could not find subreddit for niche: {niche_name}")
            return []
            
        logger.info(f"Fetching stories for niche '{niche_name}' from r/{subreddit}")
        return self.fetch_stories_from_subreddit(subreddit, sort, limit, time_filter)
        
    def fetch_stories_from_subreddit(self, subreddit: str, sort: str = "hot", 
                                   limit: int = 25, time_filter: str = "day") -> List[Dict]:
        """
        Fetch stories from a specific subreddit.
        
        Args:
            subreddit: Name of the subreddit (without r/)
            sort: Sort method (hot, new, top, rising)
            limit: Number of posts to fetch (max 100)
            time_filter: Time filter for 'top' sort (hour, day, week, month, year, all)
        
        Returns:
            List of story dictionaries
        """
        logger.info(f"Fetching stories from r/{subreddit}")
        
        endpoint = f"r/{subreddit}/{sort}"
        params = {
            'limit': min(limit, 100),  # Reddit API limit
            'raw_json': 1
        }
        
        if sort == "top":
            params['t'] = time_filter
        
        data = self._make_request(endpoint, params)
        
        if not data or 'data' not in data:
            logger.warning("No data received from Reddit API")
            return []
        
        stories = []
        for post in data['data']['children']:
            post_data = post['data']
            
            # Skip if it's a link post without text content
            if post_data.get('is_self') and post_data.get('selftext'):
                story = self._extract_story_data(post_data)
                stories.append(story)
        
        logger.info(f"Successfully fetched {len(stories)} stories from r/{subreddit}")
        return stories
    
    def _extract_story_data(self, post_data: Dict) -> Dict:
        """Extract relevant story data from Reddit post."""
        return {
            'id': post_data.get('id', ''),
            'title': post_data.get('title', ''),
            'content': post_data.get('selftext', ''),
            'author': post_data.get('author', ''),
            'subreddit': post_data.get('subreddit', ''),
            'score': post_data.get('score', 0),
            'upvote_ratio': post_data.get('upvote_ratio', 0),
            'num_comments': post_data.get('num_comments', 0),
            'created_utc': post_data.get('created_utc', 0),
            'url': f"https://reddit.com{post_data.get('permalink', '')}",
            'gilded': post_data.get('gilded', 0),
            'stickied': post_data.get('stickied', False),
            'nsfw': post_data.get('over_18', False)
        }
    
    def fetch_story_comments(self, subreddit: str, post_id: str, limit: int = 10) -> List[Dict]:
        """
        Fetch comments for a specific story.
        
        Args:
            subreddit: Name of the subreddit
            post_id: ID of the post
            limit: Number of top-level comments to fetch
        
        Returns:
            List of comment dictionaries
        """
        logger.info(f"Fetching comments for post {post_id}")
        
        endpoint = f"r/{subreddit}/comments/{post_id}"
        params = {
            'limit': limit,
            'raw_json': 1
        }
        
        data = self._make_request(endpoint, params)
        
        if not data or len(data) < 2:
            logger.warning("No comment data received")
            return []
        
        comments = []
        comment_listing = data[1]['data']['children']
        
        for comment_obj in comment_listing:
            if comment_obj['kind'] == 't1':  # Comment type
                comment_data = comment_obj['data']
                if comment_data.get('body') and comment_data.get('body') != '[deleted]':
                    comment = {
                        'id': comment_data.get('id', ''),
                        'body': comment_data.get('body', ''),
                        'author': comment_data.get('author', ''),
                        'score': comment_data.get('score', 0),
                        'created_utc': comment_data.get('created_utc', 0),
                        'gilded': comment_data.get('gilded', 0)
                    }
                    comments.append(comment)
        
        logger.info(f"Successfully fetched {len(comments)} comments")
        return comments
    
    def save_stories_to_file(self, stories: List[Dict], niche_name: str = None):
        """Save fetched stories to a JSON file using niche-specific filename."""
        if not stories:
            logger.warning("No stories to save")
            return
            
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = f"{niche_name}_stories.json" if niche_name else "reddit_stories.json"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(stories, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(stories)} stories to {filepath}")
            logger.info(f"Stories saved to {filepath}")
        except Exception as e:
            logger.error(f"Error saving stories: {str(e)}")
    
    def save_story_as_text(self, story: Dict, filename: str = None):
        """Save a single story as a formatted text file."""
        if not filename:
            filename = f"reddit_story_{story['id']}.txt"
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"Title: {story['title']}\n")
                f.write(f"Author: u/{story['author']}\n")
                f.write(f"Subreddit: r/{story['subreddit']}\n")
                f.write(f"Score: {story['score']}\n")
                f.write(f"URL: {story['url']}\n")
                f.write("\n" + "="*50 + "\n\n")
                f.write(story['content'])
            logger.info(f"Story saved as text to {filepath}")
        except Exception as e:
            logger.error(f"Error saving story as text: {str(e)}")

    def fetch_stories_from_niche(self, niche_name: str, target_count: int = 10) -> List[Dict]:
        """
        Fetch stories based on a niche's Reddit configuration.
        
        Args:
            niche_name: Name of the niche configuration to use
            target_count: Number of stories to aim for (default 10)
            
        Returns:
            List of story dictionaries
        """
        # Load niche configuration
        niche_loader = NicheLoader()
        niche_config = niche_loader.get_niche(niche_name)
        
        if not niche_config:
            logger.error(f"Niche configuration not found: {niche_name}")
            return []
            
        reddit_config = niche_config.get('reddit_config')
        if not reddit_config:
            logger.error(f"No Reddit configuration found in niche: {niche_name}")
            return []

        # Time ranges to try in order if we don't get enough stories
        time_ranges = ['day', 'week', 'month']
        all_stories = []
        subreddits = reddit_config.get('subreddits', [])

        for time_range in time_ranges:
            logger.info(f"Trying time range: {time_range}")
            current_stories = []
            
            for subreddit in subreddits:
                try:
                    stories = self.fetch_stories_from_subreddit(
                        subreddit=subreddit,
                        sort='top',  # Always use top for best stories
                        time_filter=time_range,
                        limit=100  # Fetch more to ensure we have enough after filtering
                    )
                    
                    # Apply filters from niche config
                    filtered_stories = []
                    for story in stories:
                        # Skip if we've used this story before
                        if story['id'] in self.used_story_ids:
                            continue
                            
                        if reddit_config.get('min_upvotes') and story['score'] < reddit_config['min_upvotes']:
                            continue
                        if reddit_config.get('min_comments') and story['num_comments'] < reddit_config['min_comments']:
                            continue
                        if reddit_config.get('min_upvote_ratio') and story['upvote_ratio'] < reddit_config['min_upvote_ratio']:
                            continue
                        if reddit_config.get('min_word_count') and len(story['content'].split()) < reddit_config['min_word_count']:
                            continue
                        if reddit_config.get('exclude_keywords'):
                            if any(kw.lower() in story['title'].lower() or kw.lower() in story['content'].lower() 
                                  for kw in reddit_config['exclude_keywords']):
                                continue
                        filtered_stories.append(story)
                    
                    current_stories.extend(filtered_stories)
                    
                except Exception as e:
                    logger.error(f"Error fetching from r/{subreddit}: {str(e)}")
                    continue
            
            # Sort by score and add to all_stories
            current_stories.sort(key=lambda x: x['score'], reverse=True)
            all_stories.extend(current_stories)
            
            # If we have enough stories, stop trying more time ranges
            if len(all_stories) >= target_count:
                break
        
        # Sort all stories by score and take only the top ones
        all_stories.sort(key=lambda x: x['score'], reverse=True)
        top_stories = all_stories[:target_count]
        
        # Record these stories as used
        for story in top_stories:
            self.used_story_ids.add(story['id'])
        self._save_used_stories()
        
        return top_stories

def main():
    """Main function for command-line usage."""
    parser = argparse.ArgumentParser(description="Fetch stories from Reddit")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--subreddit', help='Subreddit name (without r/)')
    group.add_argument('--niche', help='Name of the niche configuration to use')
    
    parser.add_argument('--sort', choices=['hot', 'new', 'top', 'rising'], 
                       default='hot', help='Sort method (ignored if using --niche)')
    parser.add_argument('--limit', type=int, default=25, 
                       help='Number of posts to fetch (max 100, ignored if using --niche)')
    parser.add_argument('--time', choices=['hour', 'day', 'week', 'month', 'year', 'all'],
                       default='day', help='Time filter for top sort (ignored if using --niche)')
    parser.add_argument('--output', default='reddit_stories.json', 
                       help='Output filename')
    parser.add_argument('--text-format', action='store_true',
                       help='Save stories as individual text files')
    
    args = parser.parse_args()
    
    try:
        fetcher = RedditStoryFetcher()
        
        if args.niche:
            stories = fetcher.fetch_stories_from_niche(args.niche)
            if not stories:
                logger.warning(f"No stories were fetched for niche: {args.niche}")
                return False
                
            # Save stories with niche-specific filename (pass raw niche name so
            # save_stories_to_file constructs the filename consistently)
            fetcher.save_stories_to_file(stories, args.niche)
        else:
            if not args.subreddit:
                logger.error("Subreddit is required when niche is not provided")
                return False
                
            stories = fetcher.fetch_stories_from_subreddit(
                subreddit=args.subreddit,
                sort=args.sort,
                limit=args.limit,
                time_filter=args.time
            )
            if not stories:
                logger.warning("No stories were fetched")
                return False
            
            # Save stories with default filename if no niche specified
            if args.text_format:
                for story in stories:
                    fetcher.save_story_as_text(story)
            else:
                fetcher.save_stories_to_file(stories)
        
        source = args.niche if args.niche else args.subreddit
        logger.info(f"Successfully processed {len(stories)} stories from {source}")
        
        # Display summary
        print(f"\nFetched {len(stories)} stories from {source}")
        for i, story in enumerate(stories[:5], 1):
            print(f"{i}. {story['title'][:60]}{'...' if len(story['title']) > 60 else ''}")
            print(f"   Score: {story['score']}, Comments: {story['num_comments']}")
        
        if len(stories) > 5:
            print(f"... and {len(stories) - 5} more stories")
    except Exception as e:
        logger.error(f"Script failed: {str(e)}")
        return False
    
    return bool(stories)

if __name__ == "__main__":
    exit(main())