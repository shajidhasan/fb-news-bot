# FB News Bot

> **This is the code that powers [Jontrokotha](https://jontrokotha.live)** - social media platform dedicated to making technology news accessible to the Bengali speakers.

## Overview

FB News Bot is an automated news publishing system that fetches the latest tech stories from Hacker News, summarizes them using AI, generates eye-catching visual cards, and publishes them to Facebook. The system provides a clean REST API for seamless integration and automated content creation.

## Features

- 🔄 **Automated News Fetching**: Pulls the latest stories from Hacker News with customizable filters
- 🤖 **AI-Powered Summarization**: Generates concise, engaging summaries using advanced language models  
- 🎨 **Dynamic Image Generation**: Creates attractive visual cards for each news story
- 📱 **Facebook Integration**: Automatically posts content with proper captions and source links
- 🔒 **Secure API**: Bearer token authentication for all endpoints
- 📊 **RESTful API**: Clean, documented endpoints for external integration
- 🐳 **Docker Ready**: Containerized deployment with Docker Compose

## Architecture

The system is built with a modular architecture:

- **News Fetcher**: Retrieves and filters stories from Hacker News API
- **Article Summarizer**: Uses AI to create engaging summaries from article content
- **Image Generator**: Creates visual cards with headlines and branding
- **Facebook Poster**: Handles social media publishing and engagement
- **FastAPI Backend**: Provides REST API endpoints with authentication

## Quick Start

### Prerequisites

- Python 3.13+
- Docker & Docker Compose (optional)
- Facebook Page access token
- Google AI API key

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd fb-news-bot
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

3. **Install dependencies**
   ```bash
   uv sync
   ```

4. **Run the application**
   ```bash
   uv run app.py
   ```

### Docker Deployment

```bash
docker-compose up -d
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Authentication
All endpoints require Bearer token authentication via the `Authorization` header.

### GET `/`
Check server status and authentication.

### GET `/news`
Fetch latest news articles with filtering options:
- `limit`: Number of articles (max 100)
- `min_score`: Minimum Hacker News score
- `time_filter`: "24h", "week", or "all"

### POST `/publish`
Publish an article to Facebook:
```json
{
  "url": "https://example.com/article"
}
```

## Project Structure

```
├── src/
│   ├── article_summarizer/    # AI summarization logic
│   ├── facebook_poster/       # Facebook API integration
│   ├── image_generator/       # Visual card generation
│   └── news_fetcher/         # Hacker News API client
├── templates/                # HTML templates for image generation
├── generated_images/         # Output directory for created images
├── app.py                   # FastAPI application
├── docker-compose.yml       # Container orchestration
└── requirements.txt         # Python dependencies
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

