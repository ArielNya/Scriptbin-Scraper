#!/usr/bin/env python3
"""
Scriptbin Archiver 2.0
A robust, modern scraper for archiving user scripts from scriptbin.works.
Features: Pagination support, Metadata extraction, Markdown & JSON export, and a beautiful CLI.
"""

import os
import re
import json
import time
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
import argparse
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskID
from rich.table import Table
from rich.panel import Panel

console = Console()

class ScriptbinArchiver:
    def __init__(self, username: str, output_dir: str = "scraped_scripts", delay: float = 1.0, 
                 keywords: Optional[List[str]] = None, 
                 audience_filter: Optional[str] = None,
                 tags_filter: Optional[List[str]] = None):
        self.username = username
        self.base_url = "https://scriptbin.works"
        self.profile_url = f"{self.base_url}/u/{username}"
        self.output_dir = Path(output_dir) / username
        self.delay = delay
        self.keywords = [k.lower() for k in keywords] if keywords else None
        self.audience_filter = audience_filter.upper() if audience_filter else None
        self.tags_filter = [t.lower() for t in tags_filter] if tags_filter else None
        
        self.client = httpx.Client(
            headers={"User-Agent": "ScriptbinArchiver/2.0 (LO's Personal Archiver)"},
            timeout=30.0,
            follow_redirects=True
        )
        # Required parameter for access agreement
        self.access_params = {"__termsofaccessagree": "y"}
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _get(self, url: str, params: Optional[Dict] = None) -> httpx.Response:
        """Make a GET request with rate limiting and access agreement."""
        time.sleep(self.delay)
        merged_params = self.access_params.copy()
        if params:
            merged_params.update(params)
            
        response = self.client.get(url, params=merged_params)
        response.raise_for_status()
        return response

    def get_all_script_links(self) -> List[Dict[str, str]]:
        """Crawl the profile pages to find all script links, handling pagination."""
        script_links = []
        current_url = self.profile_url
        page_num = 1
        
        with console.status(f"[bold blue]Discovering scripts for {self.username}...") as status:
            while current_url:
                status.update(f"[bold blue]Discovering scripts on page {page_num}...")
                response = self._get(current_url)
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Find all script list items - they have IDs starting with 'scr-'
                list_scripts = soup.find(id='list-scripts')
                if list_scripts:
                    items = list_scripts.find_all('li', id=re.compile(r'^scr-'))
                    for item in items:
                        link = item.find('a', href=True)
                        if link:
                            href = link.get('href')
                            # Clean the href (remove access agreement if already present to avoid doubling)
                            clean_href = href.split('?')[0]
                            if clean_href not in [s['url'] for s in script_links]:
                                script_id = item.get('id').replace('scr-', '')
                                full_url = self.base_url + clean_href if clean_href.startswith('/') else clean_href
                                # Get title from the title-and-tags span or link text
                                title_span = item.select_one('.title-and-tags')
                                title = title_span.get_text(strip=True) if title_span else link.get_text(strip=True)
                                
                                script_links.append({
                                    'id': script_id,
                                    'url': full_url,
                                    'title': title
                                })
                
                # Check for pagination "Next" button
                next_page = soup.find('a', string=re.compile(r'Next', re.I))
                if next_page and next_page.get('href'):
                    href = next_page.get('href')
                    current_url = self.base_url + href if href.startswith('/') else href
                    page_num += 1
                else:
                    current_url = None
                    
        console.log(f"[bold green]Found {len(script_links)} scripts across {page_num} pages.")
        return script_links

    def scrape_script(self, script_info: Dict[str, str]) -> Dict[str, Any]:
        """Extract full details and content for a single script."""
        url = script_info['url']
        response = self._get(url)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Content extraction
        content = ""
        content_selectors = ['textarea.script-text', 'div.script-content', 'pre', 'div.content']
        for selector in content_selectors:
            el = soup.select_one(selector)
            if el:
                content = el.get_text()
                break
        
        if not content:
            # Fallback to paragraph joining if no specific container is found
            content = "\n\n".join([p.get_text() for p in soup.find_all('p')])

        # Metadata extraction
        title_el = soup.find(id='script-name-tr')
        if title_el:
            # Title is usually the first child or inside the span
            title = title_el.get_text(strip=True)
        else:
            title = script_info['title']
        
        # Audience Tag (e.g., [F4M])
        audience_match = re.search(r'\[([A-Z0-9]+4[A-Z0-9]+)\]', title + " " + content)
        audience = audience_match.group(1) if audience_match else "Unknown"
        
        # Tags, Views, etc. (finding badges/meta spans)
        # On script pages, tags are often in #script-bits
        bits_container = soup.find(id='script-bits')
        tags = []
        if bits_container:
            tags = [tag.get_text(strip=True) for tag in bits_container.select('.badge, .tag, a[href*="/tag/"]')]
        
        # Date extraction
        date_str = ""
        # Look for the generated text at the bottom or meta in #script-bits
        meta_text = bits_container.get_text() if bits_container else ""
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', meta_text)
        if date_match:
            date_str = date_match.group(1)
        
        # Also try <time> if it exists
        time_el = soup.find('time')
        if time_el and time_el.get('datetime'):
            date_str = time_el.get('datetime')
        
        return {
            "id": script_info['id'],
            "title": title,
            "url": url,
            "audience": audience,
            "tags": tags,
            "published_at": date_str,
            "content": content,
            "scraped_at": datetime.now().isoformat()
        }

    def save_markdown(self, data: Dict[str, Any]):
        """Save a script as a Markdown file with YAML frontmatter."""
        # Clean title for filename and truncate to avoid "File name too long" errors
        clean_title = re.sub(r'[^\w\s-]', '', data['title']).strip().replace(' ', '_')
        # Limit the title part to 150 chars to stay well under the 255-byte limit
        if len(clean_title) > 150:
            clean_title = clean_title[:147] + "..."
            
        filename = f"{data['id']}_{clean_title}.md"
        filepath = self.output_dir / filename
        
        # Build YAML frontmatter
        frontmatter = [
            "---",
            f"title: \"{data['title']}\"",
            f"id: {data['id']}",
            f"url: {data['url']}",
            f"audience: {data['audience']}",
            f"tags: {json.dumps(data['tags'])}",
            f"published_at: {data['published_at']}",
            f"scraped_at: {data['scraped_at']}",
            "---",
            ""
        ]
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(frontmatter))
            f.write(data['content'])

    def run(self):
        """Execute the full archiving process with filtering."""
        panel_text = f"[bold magenta]Scriptbin Archiver 2.0[/bold magenta]\n[cyan]Target User:[/cyan] {self.username}"
        if self.keywords: panel_text += f"\n[yellow]Keywords:[/yellow] {', '.join(self.keywords)}"
        if self.audience_filter: panel_text += f"\n[yellow]Audience:[/yellow] {self.audience_filter}"
        if self.tags_filter: panel_text += f"\n[yellow]Tags:[/yellow] {', '.join(self.tags_filter)}"
        
        console.print(Panel(panel_text, expand=False))
        
        links = self.get_all_script_links()
        if not links:
            console.print("[bold red]No scripts found. Please check the username.[/bold red]")
            return

        all_data = []
        skipped_count = 0
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task(f"[green]Processing scripts...", total=len(links))
            
            for link in links:
                try:
                    data = self.scrape_script(link)
                    
                    # Filtering Logic
                    matches = True
                    if self.keywords:
                        text_to_search = (data['title'] + " " + data['content']).lower()
                        if not any(k in text_to_search for k in self.keywords):
                            matches = False
                    
                    if self.audience_filter and data['audience'] != self.audience_filter:
                        matches = False
                        
                    if self.tags_filter:
                        script_tags = [t.lower() for t in data['tags']]
                        if not any(t in script_tags for t in self.tags_filter):
                            matches = False

                    if matches:
                        self.save_markdown(data)
                        all_data.append(data)
                    else:
                        skipped_count += 1
                        
                    progress.advance(task)
                except Exception as e:
                    console.log(f"[bold red]Error scraping {link['url']}: {str(e)}")
        
        # Save master JSON
        if all_data:
            json_path = self.output_dir / "master_archive.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, indent=2, ensure_ascii=False)
            
            console.print(f"\n[bold green]Success![/bold green] Archived {len(all_data)} scripts (Skipped {skipped_count}) to {self.output_dir}")
        else:
            console.print("\n[bold yellow]No scripts matched your filters.[/bold yellow]")

def main():
    parser = argparse.ArgumentParser(description="Scriptbin Profile Archiver")
    parser.add_argument("username", help="The Scriptbin username to archive")
    parser.add_argument("-o", "--output", default="scraped_scripts", help="Root directory for output")
    parser.add_argument("-d", "--delay", type=float, default=1.0, help="Delay between requests")
    parser.add_argument("-k", "--keywords", nargs="+", help="Keywords to filter scripts (case-insensitive)")
    parser.add_argument("-a", "--audience", help="Audience tag to filter for (e.g., F4M, M4A)")
    parser.add_argument("-t", "--tags", nargs="+", help="Tags to filter for (case-insensitive)")
    
    args = parser.parse_args()
    
    archiver = ScriptbinArchiver(args.username, args.output, args.delay, 
                                keywords=args.keywords, 
                                audience_filter=args.audience,
                                tags_filter=args.tags)
    archiver.run()

if __name__ == "__main__":
    main()
