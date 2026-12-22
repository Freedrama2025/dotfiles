#!/usr/bin/env python3
"""
Reddit Lead Scraper for fixed-price 2-week sprint services.
Uses PRAW (Reddit API) to find buying signals in target subreddits.
Outputs leads to CSV with deduplication.
"""

import csv
import os
import sys
import time
import re
from datetime import datetime, timedelta
from typing import List, Dict, Set
from dataclasses import dataclass, asdict

import praw
from praw.models import Submission, Comment


# ============================================================
# CONFIGURATION
# ============================================================

# Target subreddits for lead generation
TARGET_SUBREDDITS = [
    "forhire",
    "hireaprogrammer",
    "freelance",
    "SaaS",
    "startups",
    "indiehackers",
    "entrepreneur",
    "webdev",
    "programming",
    "nocode",
]

# Buying signal keywords (case-insensitive)
BUYING_SIGNALS = [
    # Direct hiring intent
    r"hiring a developer",
    r"need a dev to build",
    r"looking for contractor",
    r"looking for a developer",
    r"need a developer",
    r"hiring dev",
    r"need dev",
    # Founder/cofounder signals
    r"technical cofounder",
    r"non-technical founder",
    r"non technical founder",
    r"no-code limit reached",
    r"no code limit reached",
    r"outgrown no-code",
    r"no code.*limit",
    # Agency overflow
    r"agency overflow",
    r"bandwidth full",
    r"need extra hands",
    r"overflow work",
    r"at capacity",
    r"too much work",
    # Sprint/fixed-price signals
    r"fixed price",
    r"fixed-price",
    r"2 week sprint",
    r"two week sprint",
    r"2-week sprint",
    r"MVP in 2 weeks",
    r"mvp in 2 weeks",
    r"build in 2 weeks",
    r"2 week build",
    # General project needs
    r"need.*built",
    r"build.*mvp",
    r"prototype",
    r"auth feature",
    r"authentication",
    r"payment integration",
    r"stripe integration",
    r"user dashboard",
    r"admin panel",
]

# Compile regex patterns
SIGNAL_PATTERNS = [re.compile(pattern, re.IGNORECASE) for pattern in BUYING_SIGNALS]

# Exclusion patterns (filter out noise)
EXCLUSION_PATTERNS = [
    re.compile(r"hiring.*intern", re.IGNORECASE),
    re.compile(r"entry.level", re.IGNORECASE),
    re.compile(r"junior.*position", re.IGNORECASE),
    re.compile(r"unpaid", re.IGNORECASE),
    re.compile(r"equity.only", re.IGNORECASE),
    re.compile(r"for equity", re.IGNORECASE),
    re.compile(r"revenue.share", re.IGNORECASE),
    re.compile(r"cofounder.*wanted", re.IGNORECASE),  # Usually equity-only
    re.compile(r"learn.*programming", re.IGNORECASE),
    re.compile(r"how to", re.IGNORECASE),
    re.compile(r"tutorial", re.IGNORECASE),
]

# Output file
OUTPUT_CSV = "reddit_leads.csv"

# Days to look back (avoid ancient posts)
LOOKBACK_DAYS = 14

# Rate limiting
REQUEST_DELAY = 1.0  # seconds between requests


# ============================================================
# DATA MODELS
# ============================================================

@dataclass
class Lead:
    """Represents a potential lead from Reddit."""
    subreddit: str
    post_id: str
    post_title: str
    post_url: str
    post_author: str
    post_created_utc: int
    matched_signal: str
    matched_text: str
    post_score: int
    num_comments: int
    is_comment: bool
    comment_id: str = ""
    comment_author: str = ""
    comment_url: str = ""
    scraped_at: str = ""

    def to_dict(self) -> Dict:
        return asdict(self)

    def dedup_key(self) -> str:
        """Unique key for deduplication."""
        if self.is_comment:
            return f"comment:{self.comment_id}"
        return f"post:{self.post_id}"


# ============================================================
# REDDIT CLIENT SETUP
# ============================================================

def get_reddit_client() -> praw.Reddit:
    """Create Reddit client from environment variables."""
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")
    user_agent = os.getenv("REDDIT_USER_AGENT", "lead-scraper/1.0 by u/yourusername")

    if not client_id or not client_secret:
        print("⚠️  Reddit API credentials not found in environment.")
        print("   Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET")
        print("   Get them at: https://www.reddit.com/prefs/apps")
        print("   Running in read-only mode (limited)...")
        return praw.Reddit(
            client_id="dummy",
            client_secret="dummy",
            user_agent=user_agent,
            read_only=True,
        )

    return praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
    )


# ============================================================
# SIGNAL MATCHING
# ============================================================

def check_buying_signals(text: str) -> List[tuple]:
    """Check text for buying signals. Returns list of (pattern, matched_text)."""
    matches = []
    for pattern in SIGNAL_PATTERNS:
        match = pattern.search(text)
        if match:
            matches.append((pattern.pattern, match.group(0)))
    return matches


def is_excluded(text: str) -> bool:
    """Check if text matches exclusion patterns."""
    for pattern in EXCLUSION_PATTERNS:
        if pattern.search(text):
            return True
    return False


# ============================================================
# SCRAPING LOGIC
# ============================================================

def scrape_subreddit(reddit: praw.Reddit, subreddit_name: str, lookback_cutoff: datetime) -> List[Lead]:
    """Scrape a single subreddit for leads."""
    leads = []
    subreddit = reddit.subreddit(subreddit_name)

    print(f"🔍 Scraping r/{subreddit_name}...")

    try:
        # Search new posts
        for submission in subreddit.new(limit=100):
            created = datetime.fromtimestamp(submission.created_utc)
            if created < lookback_cutoff:
                break

            # Check title + selftext
            full_text = f"{submission.title} {submission.selftext}"

            if is_excluded(full_text):
                continue

            signal_matches = check_buying_signals(full_text)
            for pattern, matched_text in signal_matches:
                lead = Lead(
                    subreddit=subreddit_name,
                    post_id=submission.id,
                    post_title=submission.title[:200],
                    post_url=f"https://reddit.com{submission.permalink}",
                    post_author=str(submission.author) if submission.author else "[deleted]",
                    post_created_utc=submission.created_utc,
                    matched_signal=pattern,
                    matched_text=matched_text[:200],
                    post_score=submission.score,
                    num_comments=submission.num_comments,
                    is_comment=False,
                    scraped_at=datetime.now().isoformat(),
                )
                leads.append(lead)

            # Check top comments (limit to avoid rate limits)
            submission.comments.replace_more(limit=0)
            for comment in submission.comments.list()[:20]:
                if not isinstance(comment, Comment):
                    continue

                created = datetime.fromtimestamp(comment.created_utc)
                if created < lookback_cutoff:
                    continue

                if is_excluded(comment.body):
                    continue

                signal_matches = check_buying_signals(comment.body)
                for pattern, matched_text in signal_matches:
                    lead = Lead(
                        subreddit=subreddit_name,
                        post_id=submission.id,
                        post_title=submission.title[:200],
                        post_url=f"https://reddit.com{submission.permalink}",
                        post_author=str(submission.author) if submission.author else "[deleted]",
                        post_created_utc=submission.created_utc,
                        matched_signal=pattern,
                        matched_text=matched_text[:200],
                        post_score=submission.score,
                        num_comments=submission.num_comments,
                        is_comment=True,
                        comment_id=comment.id,
                        comment_author=str(comment.author) if comment.author else "[deleted]",
                        comment_url=f"https://reddit.com{comment.permalink}",
                        scraped_at=datetime.now().isoformat(),
                    )
                    leads.append(lead)

            time.sleep(REQUEST_DELAY)

    except Exception as e:
        print(f"  ✗ Error scraping r/{subreddit_name}: {e}")

    return leads


def load_existing_leads(filepath: str) -> Set[str]:
    """Load existing lead dedup keys from CSV."""
    keys = set()
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("is_comment") == "True":
                        keys.add(f"comment:{row.get('comment_id', '')}")
                    else:
                        keys.add(f"post:{row.get('post_id', '')}")
        except Exception as e:
            print(f"  ⚠️  Could not read existing CSV: {e}")
    return keys


def save_leads(leads: List[Lead], filepath: str, existing_keys: Set[str]) -> int:
    """Save new leads to CSV, avoiding duplicates."""
    fieldnames = [
        "subreddit", "post_id", "post_title", "post_url", "post_author",
        "post_created_utc", "matched_signal", "matched_text", "post_score",
        "num_comments", "is_comment", "comment_id", "comment_author",
        "comment_url", "scraped_at"
    ]

    file_exists = os.path.exists(filepath)
    new_count = 0

    with open(filepath, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()

        for lead in leads:
            if lead.dedup_key() not in existing_keys:
                writer.writerow(lead.to_dict())
                existing_keys.add(lead.dedup_key())
                new_count += 1

    return new_count


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 60)
    print("Reddit Lead Scraper - Fixed-Price Sprint Services")
    print("=" * 60)

    # Initialize
    reddit = get_reddit_client()
    lookback_cutoff = datetime.now() - timedelta(days=LOOKBACK_DAYS)
    existing_keys = load_existing_leads(OUTPUT_CSV)

    all_leads = []

    # Scrape each subreddit
    for sub in TARGET_SUBREDDITS:
        leads = scrape_subreddit(reddit, sub, lookback_cutoff)
        all_leads.extend(leads)
        print(f"  → Found {len(leads)} leads in r/{sub}")

    # Save
    new_count = save_leads(all_leads, OUTPUT_CSV, existing_keys)

    print("=" * 60)
    print(f"✅ Scraped {len(all_leads)} total matches")
    print(f"📝 Added {new_count} new leads to {OUTPUT_CSV}")
    print(f"📊 Total unique leads in CSV: {len(existing_keys)}")
    print("=" * 60)

    # Show top leads
    if all_leads:
        print("\n🎯 Top matches:")
        for lead in sorted(all_leads, key=lambda x: x.post_score, reverse=True)[:5]:
            prefix = "💬" if lead.is_comment else "📝"
            print(f"  {prefix} r/{lead.subreddit} | Score: {lead.post_score} | {lead.matched_text[:80]}")
            print(f"     {lead.post_url}")


if __name__ == "__main__":
    main()