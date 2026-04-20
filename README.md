# 🎭 Scriptbin-Scraper 2.0

A robust, modern Python-based archiver for [scriptbin.works](https://scriptbin.works). Designed for voice actors, scriptwriters, and data hoarders who need a clean, local, and searchable archive of their favorite scripts.

## ✨ Features

- **Profile Crawling**: Automatically handles pagination to scrape an entire user profile.
- **Rich Metadata**: Extracts title, script ID, audience tags (e.g., `[F4M]`), and custom tags.
- **Dual Format Export**:
  - **Markdown**: Each script gets its own `.md` file with **YAML frontmatter** for Obsidian or static site generators.
  - **JSON**: Generates a `master_archive.json` per author for programmatic use.
- **Advanced Filtering**: Filter scripts by keywords, audience, or specific tags directly from the CLI.
- **Archive Merger**: Combine multiple author archives into one unified collection with deduplication.
- **Sleek CLI**: Powered by `rich` for beautiful progress bars and tables.

## 🚀 Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/Scriptbin-Scraper.git
   cd Scriptbin-Scraper
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # or
   .\venv\Scripts\activate      # Windows
   ```

3. **Install dependencies**:
   ```bash
   pip install httpx beautifulsoup4 rich
   ```

## 🛠 Usage

### Scrape a User Profile
To archive everything from a specific user:
```bash
python script.py Username
```

### Advanced Filtering
Only archive `F4M` scripts containing the word "yandere" and tagged with "dubcon":
```bash
python script.py Username --audience F4M --keywords yandere --tags dubcon
```

### Merge Archives
Combine all individual author archives into one `combined_archive.json`:
```bash
python merge_archives.py
```

## 📁 Project Structure

```text
/
├── script.py               # The main scraper
├── merge_archives.py       # Utility to combine JSON archives
├── scraped_scripts/        # Your local archive (organized by author)
│   ├── Author_Name/
│   │   ├── 12345_Script_Title.md
│   │   └── master_archive.json
└── combined_archive.json   # Unified data from all authors
```

## ⚖️ License
This project is for personal archival purposes. Please respect the copyright of the original authors on Scriptbin.

---
*Built with ❤️ and a feral edge.*
