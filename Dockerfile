# Use Python 3.13 slim image
FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install system dependencies needed for the app and Playwright
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN pip install uv

# Copy dependency files
COPY pyproject.toml uv.lock* ./

# Install Python dependencies
RUN uv sync --frozen

# Install Playwright browsers
RUN uv run playwright install --with-deps chromium

# Copy application code
COPY . .

# Create directory for generated images
RUN mkdir -p generated_images

# Expose the port the app runs on
EXPOSE 8000

# Run the application
CMD ["uv", "run", "python", "app.py"]
