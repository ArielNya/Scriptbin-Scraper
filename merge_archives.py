#!/usr/bin/env python3
"""
Archive Merger for Scriptbin-Scraper
Merges all individual author master_archive.json files into one unified collection.
"""

import json
from pathlib import Path
from rich.console import Console
from rich.table import Table

console = Console()

def merge_archives(base_dir: str = "scraped_scripts", output_file: str = "combined_archive.json"):
    base_path = Path(base_dir)
    if not base_path.exists():
        console.print(f"[bold red]Error:[/bold red] Directory '{base_dir}' not found.")
        return

    merged_data = []
    seen_ids = set()
    author_counts = {}

    # Find all master_archive.json files
    archive_files = list(base_path.glob("**/master_archive.json"))
    
    if not archive_files:
        console.print("[yellow]No master_archive.json files found to merge.[/yellow]")
        return

    console.print(f"[bold cyan]Merging {len(archive_files)} archives...[/bold cyan]")

    for archive_path in archive_files:
        author_name = archive_path.parent.name
        try:
            with open(archive_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            count = 0
            for item in data:
                script_id = item.get('id')
                # Ensure we don't add the same script twice if it appears in multiple archives
                if script_id not in seen_ids:
                    # Add author info if not already there
                    if 'author' not in item:
                        item['author'] = author_name
                    merged_data.append(item)
                    seen_ids.add(script_id)
                    count += 1
            
            author_counts[author_name] = count
        except Exception as e:
            console.print(f"[red]Error reading {archive_path}: {e}[/red]")

    # Save the combined file
    output_path = Path(output_file)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, indent=2, ensure_ascii=False)

    # Display summary table
    table = Table(title="Merge Summary")
    table.add_column("Author", style="cyan")
    table.add_column("Scripts Added", style="green")

    for author, count in author_counts.items():
        table.add_row(author, str(count))

    table.add_section()
    table.add_row("[bold]Total Unique Scripts[/bold]", f"[bold green]{len(merged_data)}[/bold green]")
    
    console.print(table)
    console.print(f"\n[bold green]Success![/bold green] Combined archive saved to [bold white]{output_file}[/bold white]")

if __name__ == "__main__":
    merge_archives()
