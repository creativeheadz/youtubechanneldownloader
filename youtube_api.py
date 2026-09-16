#!/usr/bin/env python3
"""
YouTube API Module
Handles all interactions with the official YouTube API v3
Provides channel info and video metadata fetching
"""

import os
from typing import Dict, List, Optional, Callable
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class YouTubeAPIClient:
    """Official YouTube API v3 client for channel and video operations."""

    def __init__(self, api_key: str, log_callback: Optional[Callable] = None):
        """
        Initialize YouTube API client.

        Args:
            api_key: YouTube API key (from Google Cloud Console)
            log_callback: Optional function to call for logging
        """
        self.api_key = api_key
        self.log_callback = log_callback
        self.youtube = build('youtube', 'v3', developerKey=api_key)
        self.log("YouTube API v3 initialized successfully")

    def log(self, message: str, level: str = "INFO"):
        """Log a message."""
        if self.log_callback:
            self.log_callback(f"[API] {message}", level)
        else:
            print(f"[{level}] [API] {message}")

    def get_channel_info(self, channel_identifier: str) -> Dict:
        """
        Get channel information (name, description, custom URL, etc.).

        Args:
            channel_identifier: Channel URL, @handle, or channel ID
                Examples:
                - https://www.youtube.com/@channelname
                - @channelname
                - UCxxxxxxxxxxxxxxxxxxxxxx

        Returns:
            Dictionary with channel information
        """
        try:
            channel_id = self._extract_channel_id(channel_identifier)
            if not channel_id:
                self.log(f"Could not extract channel ID from: {channel_identifier}", "ERROR")
                return {}

            self.log(f"Fetching channel info for: {channel_id}")

            request = self.youtube.channels().list(
                part='snippet,statistics,contentDetails',
                id=channel_id
            )
            response = request.execute()

            if not response.get('items'):
                self.log(f"Channel not found: {channel_id}", "ERROR")
                return {}

            channel = response['items'][0]
            channel_info = {
                'channel_id': channel['id'],
                'title': channel['snippet']['title'],
                'description': channel['snippet']['description'],
                'custom_url': channel['snippet'].get('customUrl', ''),
                'thumbnail_url': channel['snippet']['thumbnails']['default']['url'],
                'subscriber_count': channel['statistics'].get('subscriberCount', '0'),
                'video_count': int(channel['statistics'].get('videoCount', '0')),
                'view_count': channel['statistics'].get('viewCount', '0'),
                'uploads_playlist_id': channel['contentDetails']['relatedPlaylists']['uploads'],
            }

            self.log(f"Channel found: {channel_info['title']} ({channel_info['video_count']} videos)")
            return channel_info

        except HttpError as e:
            self.log(f"API Error getting channel info: {e}", "ERROR")
            return {}
        except Exception as e:
            self.log(f"Error getting channel info: {e}", "ERROR")
            return {}

    def get_channel_videos(self, channel_identifier: str, max_results: int = 50) -> List[Dict]:
        """
        Get all videos from a channel using the uploads playlist.

        Args:
            channel_identifier: Channel URL, @handle, or channel ID
            max_results: Maximum number of videos to fetch per request (max 50)

        Returns:
            List of video information dictionaries
        """
        try:
            # First get channel info to get uploads playlist ID
            channel_info = self.get_channel_info(channel_identifier)
            if not channel_info:
                return []

            uploads_playlist_id = channel_info['uploads_playlist_id']
            channel_title = channel_info['title']

            self.log(f"Fetching videos from playlist: {uploads_playlist_id}")

            videos = []
            next_page_token = None
            page_count = 0

            while True:
                page_count += 1
                request = self.youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=uploads_playlist_id,
                    maxResults=min(max_results, 50),  # Max 50 per API call
                    pageToken=next_page_token
                )
                response = request.execute()

                # Get video details for all items in this page
                video_ids = [item['snippet']['resourceId']['videoId'] for item in response.get('items', [])]

                if video_ids:
                    video_details = self._get_video_details(video_ids)
                    videos.extend(video_details)

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

            self.log(f"Fetched {len(videos)} videos from {channel_title} ({page_count} pages)")
            return videos

        except HttpError as e:
            self.log(f"API Error getting channel videos: {e}", "ERROR")
            return []
        except Exception as e:
            self.log(f"Error getting channel videos: {e}", "ERROR")
            return []

    def _get_video_details(self, video_ids: List[str]) -> List[Dict]:
        """
        Get detailed information for specific videos.

        Args:
            video_ids: List of video IDs

        Returns:
            List of video information dictionaries
        """
        try:
            if not video_ids:
                return []

            videos = []
            # API allows up to 50 videos per request
            for i in range(0, len(video_ids), 50):
                batch = video_ids[i:i+50]
                request = self.youtube.videos().list(
                    part='snippet,statistics,contentDetails',
                    id=','.join(batch)
                )
                response = request.execute()

                for item in response.get('items', []):
                    try:
                        # Safely extract duration, handle missing or malformed data
                        duration = 0
                        if 'contentDetails' in item and 'duration' in item['contentDetails']:
                            duration = self._parse_duration(item['contentDetails']['duration'])

                        video_data = {
                            'id': item['id'],
                            'title': item['snippet']['title'],
                            'description': item['snippet'].get('description', ''),
                            'channel_id': item['snippet']['channelId'],
                            'channel_title': item['snippet']['channelTitle'],
                            'published_at': item['snippet']['publishedAt'],
                            'thumbnail_url': item['snippet']['thumbnails']['default']['url'],
                            'duration': duration,
                            'upload_date': item['snippet']['publishedAt'][:10],  # YYYY-MM-DD
                            'view_count': int(item.get('statistics', {}).get('viewCount', 0)),
                            'like_count': int(item.get('statistics', {}).get('likeCount', 0)),
                            'comment_count': int(item.get('statistics', {}).get('commentCount', 0)),
                            'url': f"https://www.youtube.com/watch?v={item['id']}",
                            'selected': True,  # Default to selected
                        }
                        videos.append(video_data)
                    except KeyError as e:
                        self.log(f"Skipping video {item.get('id', 'unknown')} - missing field: {e}", "WARNING")
                        continue
                    except Exception as e:
                        self.log(f"Skipping video {item.get('id', 'unknown')} - error: {e}", "WARNING")
                        continue

            return videos

        except HttpError as e:
            self.log(f"API Error getting video details: {e}", "ERROR")
            return []
        except Exception as e:
            self.log(f"Error getting video details: {e}", "ERROR")
            return []

    def _extract_channel_id(self, channel_identifier: str) -> Optional[str]:
        """
        Extract channel ID from various input formats.

        Args:
            channel_identifier: Can be:
                - Full URL: https://www.youtube.com/@channelname
                - Handle: @channelname
                - Channel ID: UCxxxxxxxxxxxxxxxxxxxxxx

        Returns:
            Channel ID or None if not found
        """
        # Already a channel ID (starts with UC)
        if channel_identifier.startswith('UC') and len(channel_identifier) == 24:
            return channel_identifier

        # Handle format: @channelname
        if channel_identifier.startswith('@'):
            return self._get_channel_id_by_handle(channel_identifier[1:])

        # URL format: https://www.youtube.com/@channelname or /channel/UCxx
        if 'youtube.com' in channel_identifier:
            if '@' in channel_identifier:
                handle = channel_identifier.split('@')[1].split('/')[0]
                return self._get_channel_id_by_handle(handle)
            elif '/channel/' in channel_identifier:
                channel_id = channel_identifier.split('/channel/')[1].split('/')[0].split('?')[0]
                if channel_id.startswith('UC') and len(channel_id) == 24:
                    return channel_id

        return None

    def _get_channel_id_by_handle(self, handle: str) -> Optional[str]:
        """
        Get channel ID by @handle using the forHandle parameter.

        Args:
            handle: Channel handle (without @)

        Returns:
            Channel ID or None if not found
        """
        try:
            # Use the forHandle parameter for exact matching (introduced in YouTube API)
            # This is more reliable than search which returns "most relevant" results
            self.log(f"Looking up channel by handle: @{handle}")
            request = self.youtube.channels().list(
                part='snippet',
                forHandle=handle
            )
            response = request.execute()

            if response.get('items'):
                channel_id = response['items'][0]['id']
                channel_title = response['items'][0]['snippet']['title']
                self.log(f"Found channel: {channel_title} ({channel_id})")
                return channel_id

            # Fallback to search if forHandle doesn't work (older API versions)
            self.log(f"forHandle lookup failed, trying search fallback...")
            request = self.youtube.search().list(
                part='snippet',
                q=f"@{handle}",
                type='channel',
                maxResults=1
            )
            response = request.execute()

            if response.get('items'):
                return response['items'][0]['snippet']['channelId']

            return None

        except HttpError as e:
            self.log(f"Error looking up channel handle: {e}", "ERROR")
            return None

    @staticmethod
    def _parse_duration(duration_str: str) -> int:
        """
        Parse ISO 8601 duration to seconds.

        Args:
            duration_str: Duration in ISO 8601 format (e.g., PT1H23M45S)

        Returns:
            Duration in seconds
        """
        import re
        pattern = r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?'
        match = re.match(pattern, duration_str)

        if not match:
            return 0

        hours = int(match.group(1)) if match.group(1) else 0
        minutes = int(match.group(2)) if match.group(2) else 0
        seconds = int(match.group(3)) if match.group(3) else 0

        return hours * 3600 + minutes * 60 + seconds

    def get_playlist_videos(self, playlist_identifier: str, max_results: int = 50) -> List[Dict]:
        """
        Get all videos from a YouTube playlist.

        Args:
            playlist_identifier: Playlist URL or playlist ID
                Examples:
                - https://www.youtube.com/playlist?list=PLxxxxxx
                - PLxxxxxx

        Returns:
            List of video information dictionaries
        """
        try:
            # Extract playlist ID from URL if needed
            playlist_id = self._extract_playlist_id(playlist_identifier)
            if not playlist_id:
                self.log(f"Could not extract playlist ID from: {playlist_identifier}", "ERROR")
                return []

            self.log(f"Fetching videos from playlist: {playlist_id}")

            videos = []
            next_page_token = None
            page_count = 0

            while True:
                page_count += 1
                request = self.youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=playlist_id,
                    maxResults=min(max_results, 50),  # Max 50 per API call
                    pageToken=next_page_token
                )
                response = request.execute()

                # Get video details for all items in this page
                video_ids = [item['snippet']['resourceId']['videoId'] for item in response.get('items', [])]

                if video_ids:
                    video_details = self._get_video_details(video_ids)
                    videos.extend(video_details)

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

            self.log(f"Fetched {len(videos)} videos from playlist ({page_count} pages)")
            return videos

        except HttpError as e:
            self.log(f"API Error getting playlist videos: {e}", "ERROR")
            return []
        except Exception as e:
            self.log(f"Error getting playlist videos: {e}", "ERROR")
            return []

    def _extract_playlist_id(self, playlist_identifier: str) -> Optional[str]:
        """
        Extract playlist ID from various input formats.

        Args:
            playlist_identifier: Can be:
                - Full URL: https://www.youtube.com/playlist?list=PLxxxxxx
                - Watch URL with list: https://www.youtube.com/watch?v=xxx&list=PLxxxxxx
                - Playlist ID: PLxxxxxx

        Returns:
            Playlist ID or None if not found
        """
        import re

        # Already a playlist ID (starts with PL, UU, etc.)
        if re.match(r'^[A-Z]{2}[A-Za-z0-9_-]{16,}$', playlist_identifier):
            return playlist_identifier

        # URL format with list= parameter
        match = re.search(r'[?&]list=([A-Z]{2}[A-Za-z0-9_-]{16,})', playlist_identifier)
        if match:
            return match.group(1)

        return None

    def search_videos(self, query: str, max_results: int = 25) -> List[Dict]:
        """
        Search for videos on YouTube.

        Args:
            query: Search query
            max_results: Maximum number of results (max 50)

        Returns:
            List of video information dictionaries
        """
        try:
            self.log(f"Searching for videos: {query}")

            request = self.youtube.search().list(
                part='snippet',
                q=query,
                type='video',
                maxResults=min(max_results, 50),
                order='relevance'
            )
            response = request.execute()

            video_ids = [item['id']['videoId'] for item in response.get('items', [])]
            videos = self._get_video_details(video_ids)

            self.log(f"Found {len(videos)} videos matching: {query}")
            return videos

        except HttpError as e:
            self.log(f"API Error searching videos: {e}", "ERROR")
            return []
        except Exception as e:
            self.log(f"Error searching videos: {e}", "ERROR")
            return []
